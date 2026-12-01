"""Telegram bildirimi: kuyruk + tek worker thread (ASAMA7_PLAN.md SS4).

Neden ayri is parcacigi: consumer.py'nin ana donguse SENKRONDUR ve offset
commit etmeden once bekler; 3-8 sn'lik bir Gemini + Telegram turu arkadaki
olaylarin veritabanina yazilmasini geciktirir. enqueue() bu yuzden mikro-
saniyeler icinde doner, gercek is bu dosyadaki worker thread'de olur:

    consumer dongusu --enqueue(event_id)--> Queue --> worker thread
       (bloklanmaz, us)                               LLM + Telegram

Kirmizi alarm zaten api/ws/alerts.py'den AYRI bir process olarak yayinlandigi
icin bu dosyanin gecikmesi operatorun ekranini hicbir kosulda geciktirmez.
"""

from __future__ import annotations

import datetime
import queue
import threading
import time
from pathlib import Path

import httpx
from sqlalchemy import text

import math

from api.config import (
    GEMINI_API_KEY, LLM_VERIFY_IMAGE, LLM_VERIFY_MIN_CONF, LLM_VERIFY_MODE,
    LLM_VERIFY_WAIT_SEC, NOTIFY_MIN_INTERVAL_SEC, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID,
)
from api.audit import write_audit
from api.db.models import Notification
from api.db.postgres import SessionLocal
from api.llm import VERIFIABLE, Verdict, generate_report, verify_event
from api.storage_paths import storage_path

# oge: (tur, event_id, ek); tur "event" | "outcome". None = durdurma isareti.
_queue: queue.Queue[tuple | None] = queue.Queue(maxsize=200)
_thread: threading.Thread | None = None

# testler MockTransport ile degistirir (SS8); None -- gercek agda varsayilan
# httpx tasiyicisi kullanilir.
_transport: httpx.BaseTransport | None = None
# testler yamalar (SS8 madde 3): gercek time.sleep hicbir testte cagrilmaz.
_sleep = time.sleep

_TIMEOUT_SEC = 10.0
_CAPTION_LIMIT = 1000

_counters = {"sent": 0, "failed": 0, "dropped": 0, "llm": 0, "template": 0,
             "skipped": 0}

# vision.stages.features.STALE_SEC'in aynasi (API imajinda vision yok):
# bundan uzun suredir gorulmeyen izin "hala yerde" demek dogru olmaz.
STALE_SEC = 3.6


def _put(item: tuple) -> None:
    """Kuyruk dolarsa EN ESKI oge dusurulur: kirmizi alarm zaten WebSocket'ten
    operatore gitti, burada kaybolan yalnizca telefon bildirimidir ve eski
    bir bildirim yenisinden degersizdir."""
    try:
        _queue.put_nowait(item)
    except queue.Full:
        try:
            _queue.get_nowait()
            _counters["dropped"] += 1
        except queue.Empty:
            pass
        try:
            _queue.put_nowait(item)
        except queue.Full:
            pass


def enqueue(event_id: int) -> None:
    """consumer.py'nin olay icin cagirdigi fonksiyon (SS4.5)."""
    _put(("event", event_id, None))


def enqueue_outcome(event_id: int, outcome: str, metrics: dict) -> None:
    """Dusme sonucu (13.4): alarmdan sonra, ayni tek isciden gider."""
    _put(("outcome", event_id, {"outcome": outcome, "metrics": metrics or {}}))


def _truncate_caption(text_: str) -> str:
    """Telegram caption siniri 1024 karakter -- SS4.2 geregi 1000'de kirpilir."""
    return text_ if len(text_) <= _CAPTION_LIMIT else text_[:_CAPTION_LIMIT] + "…"


def _resolve_photo_path(frame_path: str | None) -> Path | None:
    if not frame_path:
        return None
    path = storage_path(frame_path)
    if path is None or not path.is_file():
        return None
    return path


def _do_request(chat_id: str, text_: str, photo_path: Path | None) -> httpx.Response:
    """parse_mode GONDERILMEZ -- v1 dersi (SS4.2): Markdown ozel karakterleri
    kamera adinda gecince Telegram 400 donduruyordu."""
    base = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"
    with httpx.Client(transport=_transport, timeout=_TIMEOUT_SEC) as client:
        if photo_path is not None:
            with open(photo_path, "rb") as fh:
                files = {"photo": (photo_path.name, fh, "image/jpeg")}
                data = {"chat_id": chat_id, "caption": _truncate_caption(text_)}
                return client.post(f"{base}/sendPhoto", data=data, files=files)
        data = {"chat_id": chat_id, "text": text_}
        return client.post(f"{base}/sendMessage", data=data)


def _send_with_retry(chat_id: str, text_: str, photo_path: Path | None) -> tuple[str, str]:
    """SS4.3 yeniden deneme tablosu -- 3 deneme. 5xx/ag hatasi ustel geri
    cekilme (1 -> 2 -> 4 sn); 429 yanittaki retry_after kadar bekler (tavan
    30 sn); diger 4xx kalicidir, denenmez."""
    delay = 1.0
    last_error = ""
    for attempt in range(3):
        try:
            resp = _do_request(chat_id, text_, photo_path)
        except httpx.HTTPError as exc:
            last_error = str(exc)
            if attempt < 2:
                _sleep(delay)
                delay = min(delay * 2, 30.0)
            continue

        if resp.status_code == 200:
            try:
                ok = resp.json().get("ok")
            except ValueError:
                ok = False
            if ok:
                return "sent", ""
            last_error = resp.text[:240]
            break   # 200 ama ok degil -- Telegram govdesi bozuk, tekrar denemek anlamsiz
        if resp.status_code == 429:
            retry_after = 30.0
            try:
                retry_after = min(float(resp.json().get("parameters", {}).get("retry_after", 30)), 30.0)
            except (ValueError, TypeError, AttributeError):
                pass
            last_error = f"HTTP 429: {resp.text[:200]}"
            if attempt < 2:
                _sleep(retry_after)
            continue
        if 500 <= resp.status_code < 600:
            last_error = f"HTTP {resp.status_code}: {resp.text[:200]}"
            if attempt < 2:
                _sleep(delay)
                delay = min(delay * 2, 30.0)
            continue
        # diger 4xx: kalici hata, denenmez
        last_error = f"HTTP {resp.status_code}: {resp.text[:200]}"
        break
    return "failed", last_error[:240]


def _is_armed(db, camera_id: int) -> bool:
    """Kameraya ozel satir varsa o, yoksa global satir; ikisi de yoksa
    KURULU sayilir. Cozum sirasi api/routers/settings.py ile aynidir
    (kamera satiri globali ezer); burada tek sorguda COALESCE ile yapilir
    cunku bildirim yolunda ikinci bir gidis gelis gereksizdir.

    Varsayilanin True olmasi bilinclidir: bir arizada (satir silinmis,
    sutun yok) sistemin SESSIZLESMEMESI gerekir. Guvenlik sisteminde
    guvenli taraf gurultulu olandir."""
    value = db.execute(text("""
        SELECT COALESCE(
            (SELECT armed FROM detection_settings WHERE camera_id = :cam),
            (SELECT armed FROM detection_settings WHERE camera_id IS NULL),
            TRUE)
    """), {"cam": camera_id}).scalar()
    # None -> True. `bool(None)` False verirdi, yani sorgu beklenmedik bicimde
    # bos donerse sistem KENDILIGINDEN sessizlesirdi -- yukaridaki gerekcenin
    # tam tersi. COALESCE bunu zaten onler ama tek savunma birakilmaz.
    return True if value is None else bool(value)


# Asama 15: kritik filtre ve bilinen kisi bastirmasi (ASAMA15_PLAN.md SS4.4).
CRITICAL = {"FALL", "RUN_ZONE"}


def suppress_reason(anomaly_type: str, persons: list | None, critical_only: bool) -> str | None:
    """None = gonder; aksi halde 'kritik filtre' / 'bilinen kisi'. Kritik tipler
    bilinen kisiyle de gider (ailedeki birinin dusmesi bildirilmeli). persons
    bos/None (kanit gelmedi) -> gonder: belirsizlikte gurultulu taraf."""
    if anomaly_type in CRITICAL:
        return None
    if critical_only:
        return "kritik filtre"
    if persons and all(isinstance(p, dict) and p.get("durum") == "bilinen" for p in persons):
        return "bilinen kisi"
    return None


def _is_critical_only(db, camera_id: int) -> bool:
    """_is_armed ile ayni cozum: kamera satiri, yoksa genel satir, yoksa FALSE."""
    value = db.execute(text("""
        SELECT COALESCE(
            (SELECT critical_only FROM detection_settings WHERE camera_id = :cam),
            (SELECT critical_only FROM detection_settings WHERE camera_id IS NULL),
            FALSE)
    """), {"cam": camera_id}).scalar()
    return bool(value)


def _await_persons(db, event_id: int, persons: list | None, wait_sec: float) -> list | None:
    """Kisi bilgisi yoksa `wait_sec` boyunca 1 sn arayla olay satirini yeniden okur
    (kanit sonradan eslesebilir). Bilinen kisi hic kayitli degilse beklenmez:
    bastirilacak bir sey yok, her olayi bosuna geciktirmeyelim."""
    if persons or not db.execute(text("SELECT EXISTS (SELECT 1 FROM known_persons)")).scalar():
        return persons
    for _ in range(max(0, math.ceil(wait_sec))):
        _sleep(1.0)
        persons = db.execute(text("SELECT persons FROM events WHERE id = :id"),
                             {"id": event_id}).scalar()
        if persons:
            break
    return persons


_SEVERITY_DOWN = {"critical": "high", "high": "medium", "medium": "low", "low": "low"}


def lower_severity(severity: str | None) -> str | None:
    """Bir basamak dusurur (critical>high>medium>low); low ve bilinmeyen ayni kalir."""
    return _SEVERITY_DOWN.get(severity or "", severity)


def apply_verdict(severity: str | None, v: Verdict, mode: str,
                  min_conf: float) -> tuple[str | None, bool, str]:
    """(yeni_onem, iptal_mi, baslik_eki). evet/yok degisiklik yapmaz; belirsiz
    onemi dusurur; hayir `onem` kipinde onemi dusurur, `iptal` kipinde guven
    >= min_conf ise olayi iptal eder (altinda `onem` gibi)."""
    if v.karar == "hayir":
        if mode == "iptal" and (v.guven or 0.0) >= min_conf:
            return severity, True, ""
        return lower_severity(severity), False, " (doğrulama: hayır)"
    if v.karar == "belirsiz":
        return lower_severity(severity), False, " (doğrulama: belirsiz)"
    return severity, False, ""


def _verify_image_path(frame_path: str | None, kind: str) -> Path | None:
    """frames/x.jpg -> frames/x_vk.jpg (kirp) / x_vt.jpg (tam); dosya yoksa None."""
    if not frame_path:
        return None
    root, dot, ext = frame_path.rpartition(".")
    if not dot:
        return None
    path = storage_path(f"{root}_{'vk' if kind == 'kirp' else 'vt'}.{ext}")
    return path if path is not None and path.is_file() else None


def _await_verify_image(db, event_id: int, frame_path: str | None, kind: str,
                        wait_sec: float) -> Path | None:
    """Gorsel yoksa `wait_sec` boyunca 1 sn arayla olay satirini yeniden okur
    (frame_path sonradan gelebilir). Bekleme `_sleep` ile, testte gercek uyku yok."""
    path = _verify_image_path(frame_path, kind)
    for _ in range(max(0, math.ceil(wait_sec))):
        if path is not None:
            break
        _sleep(1.0)
        frame_path = db.execute(text("SELECT frame_path FROM events WHERE id = :id"),
                                {"id": event_id}).scalar()
        path = _verify_image_path(frame_path, kind)
    return path


def _count_verify(karar: str) -> None:
    key = f"verify_{karar}"
    _counters[key] = _counters.get(key, 0) + 1


def _process_event(event_id: int) -> None:
    """SS4.6 sirasi: rapor ONCE yazilir (Telegram tamamen kapali olsa bile
    panel raporu gorur), sonra alicilar cozulup gonderilir."""
    with SessionLocal() as db:
        row = db.execute(
            text("""
                SELECT e.camera_id, e.anomaly_type, e.confidence, e.duration_ms,
                       e.started_at, e.track_ids, e.severity, e.frame_path, e.persons,
                       c.name AS camera_name, z.name AS zone_name
                FROM events e
                JOIN cameras c ON c.id = e.camera_id
                LEFT JOIN zones z ON z.id = e.zone_id
                WHERE e.id = :id
            """), {"id": event_id},
        ).mappings().first()
        if row is None:
            return   # olay bulunamadi -- SS4.6 disi bir durum, sessizce cik

        # Kur/Birak (TEZ_KAPSAM.txt Faz 1). Evde modunda tespit, kanit ve
        # olay kaydi AYNEN surer; kesilen yalnizca disari bildirimdir.
        # LLM cagrisindan ONCE bakilir: kimseye gitmeyecek bir rapor icin
        # kota harcanmaz.
        if not _is_armed(db, row["camera_id"]):
            _counters["skipped"] += 1
            db.add(Notification(event_id=event_id, channel="telegram", target="-",
                                 status="skipped", error="evde modu"))
            db.commit()
            return

        # Asama 15: kritik filtre / bilinen kisi -- dogrulamadan ONCE (kota harcanmaz).
        critical_only = _is_critical_only(db, row["camera_id"])
        persons = row.get("persons")
        if row["anomaly_type"] not in CRITICAL and not critical_only:
            persons = _await_persons(db, event_id, persons, LLM_VERIFY_WAIT_SEC)
        reason = suppress_reason(row["anomaly_type"], persons, critical_only)
        if reason is not None:
            _counters["skipped"] += 1
            db.add(Notification(event_id=event_id, channel="telegram", target="-",
                                 status="skipped", error=reason))
            db.commit()
            return

        ctx = {
            "event_id": event_id,
            "camera_name": row["camera_name"],
            "anomaly_type": row["anomaly_type"],
            "zone_name": row["zone_name"],
            "confidence": row["confidence"],
            "duration_sec": (row["duration_ms"] or 0) / 1000.0,
            "started_at": row["started_at"],
            "track_count": len(row["track_ids"] or []),
            "severity": row["severity"],
        }

        # Asama 14.5: bulanik gorselle Gemini dogrulamasi (rapordan once; iptal
        # edilecek olay icin rapor kotasi harcanmaz). Anahtar yoksa yapilmaz.
        title_tag = ""
        if (LLM_VERIFY_MODE in ("onem", "iptal") and GEMINI_API_KEY
                and row["anomaly_type"] in VERIFIABLE):
            kind = "tam" if LLM_VERIFY_IMAGE == "tam" else "kirp"
            image = _await_verify_image(db, event_id, row["frame_path"], kind,
                                        LLM_VERIFY_WAIT_SEC)
            verdict = (verify_event(ctx, image, kind) if image is not None
                       else Verdict("yok", None, "gorsel yok", kind))
            _count_verify(verdict.karar)
            new_sev, cancel, title_tag = apply_verdict(
                row["severity"], verdict, LLM_VERIFY_MODE, LLM_VERIFY_MIN_CONF)
            db.execute(text("""
                UPDATE events SET verify_verdict = :v, verify_conf = :c,
                       verify_reason = :r, verify_image = :i, severity = :s,
                       status = CASE WHEN CAST(:x AS BOOLEAN) THEN 'false_positive' ELSE status END
                WHERE id = :id
            """), {"v": verdict.karar, "c": verdict.guven, "r": verdict.gerekce,
                   "i": verdict.gorsel or None, "s": new_sev, "x": cancel, "id": event_id})
            ctx["severity"] = new_sev
            if cancel:
                # actor sistem: kullanici yok, user_id NULL; kimlik payload'da
                write_audit(db, user_id=None, action="olay_dogrulama_iptal", entity="event",
                            entity_id=event_id,
                            payload={"actor": "sistem", "gerekce": verdict.gerekce,
                                     "guven": verdict.guven, "gorsel": verdict.gorsel})
                _counters["skipped"] += 1
                db.add(Notification(event_id=event_id, channel="telegram", target="-",
                                    status="skipped", error="dogrulama: hayir"))
                db.commit()
                return
            db.commit()
            row = {**row, "severity": new_sev}

        report_text, mode = generate_report(ctx)
        _counters[mode] += 1

        db.execute(text("UPDATE events SET llm_report_tr = :t WHERE id = :id"),
                   {"t": report_text, "id": event_id})
        db.commit()

        recipients = [r[0] for r in db.execute(text(
            "SELECT telegram_chat_id FROM users WHERE is_active AND "
            "telegram_chat_id IS NOT NULL AND telegram_chat_id <> ''")).all()]
        if not recipients and TELEGRAM_CHAT_ID:
            recipients = [TELEGRAM_CHAT_ID]   # SS4.1: tez demosu icin tek alici yedegi
        if not recipients:
            print(f"  bildirim kanali yapilandirilmamis, olay {event_id} atlandi")
            return
        if not TELEGRAM_BOT_TOKEN:
            print(f"  TELEGRAM_BOT_TOKEN bos, olay {event_id} icin gonderim atlandi")
            return

        header = f"🚨 {(row['severity'] or '').upper()} — {row['camera_name']}{title_tag}\n"
        full_text = header + report_text
        photo_path = _resolve_photo_path(row["frame_path"])
        for chat_id in recipients:
            status_, error = _send_with_retry(chat_id, full_text, photo_path)
            _counters[status_] += 1
            db.add(Notification(event_id=event_id, channel="telegram", target=chat_id,
                                 status=status_, error=(error or None)))
        db.commit()


def _fmt_saat(started_at: object) -> str:
    # api/llm.py::_format_zaman ile ayni yerel saat donusumu
    if isinstance(started_at, datetime.datetime):
        return started_at.astimezone().strftime("%H:%M:%S")
    return "bilinmiyor"


def _sn(metrics: dict, key: str) -> int:
    try:
        return round(float(metrics.get(key)))
    except (TypeError, ValueError):
        return 0


def outcome_text(outcome: str, camera_name: str, started_at: object, metrics: dict) -> str | None:
    """Dusme sonucu sablonlari (plan 13.4 SS4.4). LLM yok; unknown -> None."""
    metrics = metrics or {}
    saat = _fmt_saat(started_at)
    if outcome == "down":
        try:
            stale = float(metrics.get("last_seen_ago_sec", 0.0)) > STALE_SEC
        except (TypeError, ValueError):
            stale = False
        if stale:
            body = (f"{saat}'teki düşmeden sonra kişinin kalktığı görülmedi. "
                    f"Son {_sn(metrics, 'last_seen_ago_sec')} sn'dir kamerada görünmüyor; "
                    f"son görüldüğünde yerdeydi.")
        else:
            body = (f"{saat}'teki düşmeden {_sn(metrics, 'decided_after_sec')} sn sonra "
                    f"kişi hâlâ yerde.")
        return f"⚠️ KALKAMADI — {camera_name}\n{body}"
    if outcome == "recovered":
        return (f"✅ KALKTI — {camera_name}\n{saat}'teki düşmeden "
                f"{_sn(metrics, 'recovered_after_sec')} sn sonra kişi ayağa kalktı. "
                f"Önem yüksek'e indirildi.")
    return None


def _recipients(db) -> list[str]:
    recipients = [r[0] for r in db.execute(text(
        "SELECT telegram_chat_id FROM users WHERE is_active AND "
        "telegram_chat_id IS NOT NULL AND telegram_chat_id <> ''")).all()]
    if not recipients and TELEGRAM_CHAT_ID:
        recipients = [TELEGRAM_CHAT_ID]   # SS4.1: tez demosu icin tek alici yedegi
    return recipients


def _process_outcome(event_id: int, outcome: str, metrics: dict) -> None:
    """LLM yok, sabit sablon: kota harcanmaz, gecikme yok."""
    with SessionLocal() as db:
        row = db.execute(
            text("""
                SELECT e.camera_id, e.started_at, c.name AS camera_name
                FROM events e JOIN cameras c ON c.id = e.camera_id
                WHERE e.id = :id
            """), {"id": event_id},
        ).mappings().first()
        if row is None:
            return
        body = outcome_text(outcome, row["camera_name"], row["started_at"], metrics)
        if body is None:
            return
        if not _is_armed(db, row["camera_id"]):
            _counters["skipped"] += 1
            db.add(Notification(event_id=event_id, channel="telegram", target="-",
                                 status="skipped", error="evde modu"))
            db.commit()
            return
        recipients = _recipients(db)
        if not recipients:
            print(f"  bildirim kanali yapilandirilmamis, olay {event_id} sonucu atlandi")
            return
        if not TELEGRAM_BOT_TOKEN:
            print(f"  TELEGRAM_BOT_TOKEN bos, olay {event_id} sonucu icin gonderim atlandi")
            return
        for chat_id in recipients:
            status_, error = _send_with_retry(chat_id, body, None)
            _counters[status_] += 1
            db.add(Notification(event_id=event_id, channel="telegram", target=chat_id,
                                 status=status_, error=(error or None)))
        db.commit()


def _worker_loop() -> None:
    """Kuyruktan bir olay ISLER; govde ASLA olmez (SS4.5) -- genis except
    bilincli: bu iplik olurse bildirimler sessizce keser. ponytail: hiz siniri
    kuyruk ogesi (olay) basina uygulanir, ayni olayin birden fazla alicisi
    arasinda beklenmez -- coklu alicili demo yok, tek yapilandirilmis hedef
    yeterli; coklu alici gerekirse gonderim basina tasin."""
    last_sent = 0.0
    while True:
        item = _queue.get()
        if item is None:
            break
        kind, event_id, extra = item
        wait = NOTIFY_MIN_INTERVAL_SEC - (time.monotonic() - last_sent)
        if wait > 0:
            _sleep(wait)
        try:
            if kind == "outcome":
                _process_outcome(event_id, extra["outcome"], extra["metrics"])
            else:
                _process_event(event_id)
        except Exception as exc:  # noqa: BLE001 -- SS4.5: iplik asla olmemeli
            print(f"  bildirim isleme hatasi (event {event_id}): {exc}")
        last_sent = time.monotonic()


def start() -> None:
    global _thread
    _thread = threading.Thread(target=_worker_loop, daemon=True)
    _thread.start()


def stop(timeout: float = 15.0) -> None:
    _queue.put(None)
    if _thread is not None:
        _thread.join(timeout=timeout)
    print(f"  bildirim kapandi -- gonderilen {_counters['sent']}  basarisiz {_counters['failed']}  "
          f"dusen {_counters['dropped']}  llm {_counters['llm']}  sablon {_counters['template']}")
