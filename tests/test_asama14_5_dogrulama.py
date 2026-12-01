"""Asama 14.5 (A parcasi): Gemini ile olay dogrulamasi -- agsiz, DB'siz.

api.llm.verify_event / check_model httpx.MockTransport ile, api.notify
_process_event sahte oturum + sahte verify_event ile olculur.

    venv\\Scripts\\python.exe -m pytest tests/test_asama14_5_dogrulama.py -q
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import api.llm as llm  # noqa: E402
import api.notify as notify  # noqa: E402
from api.db.models import AuditLog, Event, Notification  # noqa: E402
from api.db.migrate import MIGRATIONS  # noqa: E402
from api.llm import Verdict  # noqa: E402


# ------------------------------------------------------------------ yardimcilar
def _gemini(payload: dict | str) -> httpx.Response:
    text = payload if isinstance(payload, str) else json.dumps(payload)
    return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": text}]}}]})


@pytest.fixture()
def jpeg(tmp_path) -> Path:
    p = tmp_path / "x_vk.jpg"
    p.write_bytes(b"\xff\xd8\xff\xd9")
    return p


@pytest.fixture()
def gemini(monkeypatch):
    """Anahtar var, soguma sifir; handler'i kurar, gelen istekleri toplar."""
    monkeypatch.setattr(llm, "GEMINI_API_KEY", "k")
    monkeypatch.setattr(llm, "_cooldown_until", 0.0)
    monkeypatch.setattr(llm, "_model", "gemini-3.5-flash-lite")
    calls: list[httpx.Request] = []

    def kur(handler):
        def sar(req):
            calls.append(req)
            return handler(req)
        monkeypatch.setattr(llm, "_transport", httpx.MockTransport(sar))
        return calls
    return kur


# ------------------------------------------------------------------ verify_event
@pytest.mark.parametrize("karar", ["evet", "hayir", "belirsiz"])
def test_verify_event_kararlar(gemini, jpeg, karar) -> None:
    calls = gemini(lambda r: _gemini({"karar": karar, "guven": 0.9, "gerekce": "ok"}))
    v = llm.verify_event({"anomaly_type": "FALL"}, jpeg, "kirp")
    assert v == Verdict(karar, 0.9, "ok", "kirp")
    req = calls[0]
    assert req.headers["x-goog-api-key"] == "k"
    assert req.url.path.endswith("/models/gemini-3.5-flash-lite:generateContent")
    body = json.loads(req.content)
    parts = body["contents"][0]["parts"]
    assert parts[0]["inline_data"]["mime_type"] == "image/jpeg"
    assert parts[0]["inline_data"]["data"]
    assert "düşme hareketi sergiledi" in parts[1]["text"]
    cfg = body["generationConfig"]
    assert cfg["temperature"] == 0 and cfg["responseMimeType"] == "application/json"
    assert cfg["responseSchema"]["properties"]["karar"]["enum"] == ["evet", "hayir", "belirsiz"]
    assert "thinkingConfig" not in cfg   # model adinda "lite" var


def test_verify_event_lite_olmayan_modelde_dusunme_kapali(gemini, jpeg, monkeypatch) -> None:
    monkeypatch.setattr(llm, "_model", "gemini-3.5-flash")
    calls = gemini(lambda r: _gemini({"karar": "evet", "guven": 1, "gerekce": ""}))
    llm.verify_event({"anomaly_type": "RUN"}, jpeg, "tam")
    cfg = json.loads(calls[0].content)["generationConfig"]
    assert cfg["thinkingConfig"] == {"thinkingBudget": 0}


@pytest.mark.parametrize("govde", [
    "bozuk json", {"karar": "belki", "guven": 0.5, "gerekce": ""},
    {"karar": "evet", "guven": 1.5, "gerekce": ""}, {"karar": "evet"}, "[1, 2]",
])
def test_verify_event_bozuk_yanit_yok(gemini, jpeg, govde) -> None:
    gemini(lambda r: _gemini(govde))
    v = llm.verify_event({"anomaly_type": "FALL"}, jpeg, "kirp")
    assert v.karar == "yok" and v.guven is None and v.gorsel == "kirp"


def test_verify_event_429_sogutma_ortak(gemini, jpeg) -> None:
    calls = gemini(lambda r: httpx.Response(429, text="quota"))
    assert llm.verify_event({"anomaly_type": "FALL"}, jpeg, "kirp").karar == "yok"
    assert len(calls) == 1 and llm._cooldown_until > 0
    assert llm.verify_event({"anomaly_type": "FALL"}, jpeg, "kirp").gerekce == "kota sogutmasi"
    assert len(calls) == 1                                   # ikinci cagri aga cikmadi
    assert llm.generate_report({"anomaly_type": "FALL"})[1] == "template"   # rapor da susar
    assert len(calls) == 1


def test_verify_event_zaman_asimi_gorsel_yok_anahtar_yok(gemini, jpeg, tmp_path, monkeypatch) -> None:
    def zaman_asimi(req):
        raise httpx.ReadTimeout("t", request=req)
    gemini(zaman_asimi)
    assert llm.verify_event({"anomaly_type": "FALL"}, jpeg, "kirp").karar == "yok"
    assert llm.verify_event({"anomaly_type": "FALL"}, tmp_path / "yok.jpg", "kirp").karar == "yok"
    monkeypatch.setattr(llm, "GEMINI_API_KEY", "")
    assert llm.verify_event({"anomaly_type": "FALL"}, jpeg, "kirp").gerekce == "anahtar yok"


def test_verify_event_200_govdesinde_rate_kelimesi_sogutma_yapmaz(gemini, jpeg) -> None:
    gemini(lambda r: _gemini({"karar": "evet", "guven": 0.9, "gerekce": "accurate generated rate"}))
    assert llm.verify_event({"anomaly_type": "FALL"}, jpeg, "kirp").karar == "evet"
    assert llm._cooldown_until == 0.0


# ------------------------------------------------------------------ check_model
def test_check_model(monkeypatch) -> None:
    monkeypatch.setattr(llm, "GEMINI_MODEL", "gemini-3.5-flash-lite")
    monkeypatch.setattr(llm, "GEMINI_MODEL_FALLBACK", "gemini-flash-lite-latest")
    assert llm.check_model(lambda: ["models/gemini-3.5-flash-lite", "models/x"]) == "gemini-3.5-flash-lite"
    assert llm.check_model(lambda: ["models/x"]) == "gemini-flash-lite-latest"
    assert llm._model == "gemini-flash-lite-latest"

    def patlak():
        raise httpx.ConnectError("ag yok")
    assert llm.check_model(patlak) == "gemini-3.5-flash-lite"     # istisna yok, ana model kalir
    monkeypatch.setattr(llm, "GEMINI_API_KEY", "")
    assert llm.check_model() == "gemini-3.5-flash-lite"           # anahtar yok: aga cikmaz


def test_check_model_http_liste(monkeypatch) -> None:
    monkeypatch.setattr(llm, "GEMINI_API_KEY", "k")
    monkeypatch.setattr(llm, "GEMINI_MODEL", "m1")
    monkeypatch.setattr(llm, "GEMINI_MODEL_FALLBACK", "m2")
    monkeypatch.setattr(llm, "_transport", httpx.MockTransport(
        lambda r: httpx.Response(200, json={"models": [{"name": "models/m1"}]})
        if r.url.params.get("pageSize") == "200" else httpx.Response(400)))
    assert llm.check_model() == "m1"


# ------------------------------------------------------------------ saf kurallar
def test_lower_severity() -> None:
    assert [notify.lower_severity(s) for s in ("critical", "high", "medium", "low")] == \
        ["high", "medium", "low", "low"]


def test_apply_verdict() -> None:
    def v(karar, guven=0.9):
        return Verdict(karar, guven, "", "kirp")
    assert notify.apply_verdict("critical", v("evet"), "onem", 0.8) == ("critical", False, "")
    assert notify.apply_verdict("critical", v("yok"), "iptal", 0.8) == ("critical", False, "")
    assert notify.apply_verdict("critical", v("belirsiz"), "iptal", 0.8) == \
        ("high", False, " (doğrulama: belirsiz)")
    assert notify.apply_verdict("high", v("hayir"), "onem", 0.8) == \
        ("medium", False, " (doğrulama: hayır)")
    assert notify.apply_verdict("high", v("hayir", 0.9), "iptal", 0.8) == ("high", True, "")
    assert notify.apply_verdict("high", v("hayir", 0.5), "iptal", 0.8) == \
        ("medium", False, " (doğrulama: hayır)")


# ------------------------------------------------------------------ _process_event
class _Res:
    def __init__(self, value=None, mapping=None, rows=None):
        self._v, self._m, self._r = value, mapping, rows or []

    def scalar(self): return self._v
    def mappings(self): return self
    def first(self): return self._m
    def all(self): return self._r


class _Sess:
    def __init__(self, row, rereads=()):
        self.row, self.rereads = row, list(rereads)
        self.added, self.updates, self.sql = [], [], []

    def execute(self, clause, params=None):
        sql = str(clause)
        self.sql.append(sql)
        if "FROM events e" in sql:
            return _Res(mapping=self.row)
        if "SELECT frame_path" in sql:
            return _Res(value=self.rereads.pop(0) if self.rereads else None)
        if "armed" in sql:
            return _Res(value=True)
        if "verify_verdict" in sql:
            self.updates.append(params)
        return _Res()

    def add(self, obj): self.added.append(obj)
    def commit(self): pass
    def __enter__(self): return self
    def __exit__(self, *a): return False


def _row(**kw):
    base = {"camera_id": 3, "anomaly_type": "FALL", "confidence": 0.9, "duration_ms": 1200,
            "started_at": None, "track_ids": [7], "severity": "critical",
            "frame_path": "frames/a.jpg", "camera_name": "kam", "zone_name": None}
    base.update(kw)
    return base


@pytest.fixture()
def akis(monkeypatch, tmp_path):
    """notify'i DB/ag/uyku olmadan kurar; gorsel tmp_path altinda."""
    for k in list(notify._counters):
        notify._counters[k] = 0
    (tmp_path / "frames").mkdir()
    (tmp_path / "frames" / "a_vk.jpg").write_bytes(b"x")
    monkeypatch.setattr(notify, "storage_path", lambda rel: tmp_path / rel)
    monkeypatch.setattr(notify, "GEMINI_API_KEY", "k")
    monkeypatch.setattr(notify, "LLM_VERIFY_MODE", "onem")
    monkeypatch.setattr(notify, "LLM_VERIFY_IMAGE", "kirp")
    monkeypatch.setattr(notify, "LLM_VERIFY_MIN_CONF", 0.8)
    monkeypatch.setattr(notify, "LLM_VERIFY_WAIT_SEC", 3.0)
    monkeypatch.setattr(notify, "TELEGRAM_CHAT_ID", "")
    monkeypatch.setattr(notify, "TELEGRAM_BOT_TOKEN", "t")
    uykular: list[float] = []
    monkeypatch.setattr(notify, "_sleep", uykular.append)
    gonderilen: list[str] = []
    monkeypatch.setattr(notify, "_send_with_retry",
                        lambda chat, text_, photo: (gonderilen.append(text_), ("sent", ""))[1])
    monkeypatch.setattr(notify, "generate_report", lambda ctx: ("rapor", "template"))
    cagrilar: list = []

    def kur(session, verdict=None):
        monkeypatch.setattr(notify, "SessionLocal", lambda: session)
        monkeypatch.setattr(notify, "TELEGRAM_CHAT_ID", "chat")

        def sahte(ctx, path, kind):
            cagrilar.append((ctx, path, kind))
            return verdict
        monkeypatch.setattr(notify, "verify_event", sahte)
    kur.cagrilar, kur.gonderilen, kur.uykular = cagrilar, gonderilen, uykular
    kur.tmp = tmp_path
    return kur


def test_onem_kipi_hayir_onemi_dusurur_basliga_ek(akis) -> None:
    s = _Sess(_row())
    akis(s, Verdict("hayir", 0.95, "yok", "kirp"))
    notify._process_event(1)
    assert s.updates[0]["v"] == "hayir" and s.updates[0]["s"] == "high" and s.updates[0]["x"] is False
    assert s.updates[0]["i"] == "kirp"
    assert akis.gonderilen[0].startswith("🚨 HIGH — kam (doğrulama: hayır)\n")
    assert akis.cagrilar[0][1] == akis.tmp / "frames" / "a_vk.jpg"
    assert notify._counters["verify_hayir"] == 1
    assert [type(o) for o in s.added] == [Notification]


def test_belirsiz_dusurur_evet_dokunmaz(akis) -> None:
    s = _Sess(_row(anomaly_type="RUN", severity="medium"))
    akis(s, Verdict("belirsiz", 0.4, "", "kirp"))
    notify._process_event(1)
    assert s.updates[0]["s"] == "low"
    assert "(doğrulama: belirsiz)" in akis.gonderilen[0]
    s2 = _Sess(_row())
    akis(s2, Verdict("evet", 0.9, "", "kirp"))
    notify._process_event(1)
    assert s2.updates[0]["s"] == "critical" and "doğrulama" not in akis.gonderilen[1]


def test_iptal_kipi_hayir_iptal_audit_telegram_yok(akis, monkeypatch) -> None:
    monkeypatch.setattr(notify, "LLM_VERIFY_MODE", "iptal")
    s = _Sess(_row())
    akis(s, Verdict("hayir", 0.9, "kimse yok", "kirp"))
    monkeypatch.setattr(notify, "generate_report",
                        lambda ctx: (_ for _ in ()).throw(AssertionError("rapor uretilmemeli")))
    notify._process_event(1)
    assert s.updates[0]["x"] is True and s.updates[0]["s"] == "critical"
    assert akis.gonderilen == []
    audit = [o for o in s.added if isinstance(o, AuditLog)][0]
    assert audit.user_id is None and audit.action == "olay_dogrulama_iptal"
    assert audit.entity_id == 1 and audit.payload["actor"] == "sistem"
    n = [o for o in s.added if isinstance(o, Notification)][0]
    assert (n.status, n.target, n.error) == ("skipped", "-", "dogrulama: hayir")


def test_iptal_kipi_esik_alti_onem_gibi(akis, monkeypatch) -> None:
    monkeypatch.setattr(notify, "LLM_VERIFY_MODE", "iptal")
    s = _Sess(_row())
    akis(s, Verdict("hayir", 0.5, "", "kirp"))
    notify._process_event(1)
    assert s.updates[0]["x"] is False and s.updates[0]["s"] == "high"
    assert len(akis.gonderilen) == 1


def test_kapali_kip_ve_dogrulanmayan_tip(akis, monkeypatch) -> None:
    monkeypatch.setattr(notify, "LLM_VERIFY_MODE", "kapali")
    s = _Sess(_row())
    akis(s, Verdict("hayir", 1.0, "", "kirp"))
    notify._process_event(1)
    assert akis.cagrilar == [] and s.updates == []
    monkeypatch.setattr(notify, "LLM_VERIFY_MODE", "onem")
    s2 = _Sess(_row(anomaly_type="LOITERING"))
    akis(s2, Verdict("hayir", 1.0, "", "kirp"))
    notify._process_event(1)
    assert akis.cagrilar == [] and s2.updates == []
    assert len(akis.gonderilen) == 2


def test_gorsel_yok_bekler_sonra_yok_yazar(akis) -> None:
    (akis.tmp / "frames" / "a_vk.jpg").unlink()
    s = _Sess(_row(), rereads=["frames/a.jpg", "frames/a.jpg", "frames/a.jpg"])
    akis(s, Verdict("hayir", 1.0, "", "kirp"))
    notify._process_event(1)
    assert akis.uykular == [1.0, 1.0, 1.0]            # 3 sn tavan, gercek uyku yok
    assert akis.cagrilar == []
    assert s.updates[0]["v"] == "yok" and s.updates[0]["r"] == "gorsel yok"
    assert s.updates[0]["s"] == "critical"
    assert "doğrulama" not in akis.gonderilen[0]


def test_gorsel_beklerken_gelir(akis, monkeypatch) -> None:
    (akis.tmp / "frames" / "a_vk.jpg").unlink()
    s = _Sess(_row(frame_path=None), rereads=["frames/a.jpg"])
    akis(s, Verdict("evet", 0.9, "", "kirp"))

    def uyku(sn):
        (akis.tmp / "frames" / "a_vk.jpg").write_bytes(b"x")
    monkeypatch.setattr(notify, "_sleep", uyku)
    notify._process_event(1)
    assert len(akis.cagrilar) == 1 and s.updates[0]["v"] == "evet"


def test_tam_gorsel_adi(akis, monkeypatch) -> None:
    monkeypatch.setattr(notify, "LLM_VERIFY_IMAGE", "tam")
    (akis.tmp / "frames" / "a_vt.jpg").write_bytes(b"x")
    s = _Sess(_row())
    akis(s, Verdict("evet", 0.9, "", "tam"))
    notify._process_event(1)
    assert akis.cagrilar[0][1].name == "a_vt.jpg" and akis.cagrilar[0][2] == "tam"


# ------------------------------------------------------------------ sema
def test_sema_sutunlari_ve_goc() -> None:
    cols = {"verify_verdict", "verify_conf", "verify_reason", "verify_image"}
    assert cols <= {c.name for c in Event.__table__.columns}
    init = (Path(__file__).resolve().parents[1] / "infra" / "postgres" / "init.sql").read_text(
        encoding="utf-8")
    assert all(c in init for c in cols)
    sql = " ".join(s for _, s in MIGRATIONS)
    assert all(f"ADD COLUMN IF NOT EXISTS {c}" in sql for c in cols)
    assert "DROP CONSTRAINT IF EXISTS events_verify_verdict_check" in sql
    assert "('evet', 'hayir', 'belirsiz', 'yok')" in sql and "('evet', 'hayir', 'belirsiz', 'yok')" in init


def test_event_out_ve_csv_alanlari() -> None:
    from api.routers.events import CSV_HEADER
    from api.schemas import EventOut
    assert {"verify_verdict", "verify_conf", "verify_reason", "verify_image"} <= set(EventOut.model_fields)
    assert CSV_HEADER[-4:] == ["dogrulama", "dogrulama_guven", "dogrulama_gerekce", "dogrulama_gorsel"]


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
