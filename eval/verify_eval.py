"""Gemini olay dogrulamasi on olcumu (ASAMA14_5_PLAN.md SS5).

Pilot kliplerden uretilmis kanit satirlarini (evidence + Mongo pose_sequences)
etiketli referansla karsilastirir, her epizotun dogrulama gorselini
(`frames/<kok>_vk.jpg` kirpim, `_vt.jpg` tam) gercek Gemini'ye sorar ve
karar sayilarini GT-TP / GT-FP ayrimiyla raporlar.

    venv/Scripts/python.exe -m eval.verify_eval --since-id 0 --dry-run
    venv/Scripts/python.exe -m eval.verify_eval --since-id 812 --out logs/verify145.json
    venv/Scripts/python.exe -m eval.verify_eval --report logs/verify145.json

Referans: Mongo `best_ts` sahne zamani dongude artmaya devam eder; kliptaki
konum = best_ts mod klip suresi. Ayni tipte aciklamali olayin +-1 sn payi
konumu kapsiyorsa GT-TP, kapsamiyorsa GT-FP. Kotu sonuc guzellestirilmez,
esik oynatilmaz.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

TOLERANCE_SEC = 1.0
KARARLAR = ("evet", "hayir", "belirsiz", "yok")
ART_ARDA_YOK_SINIRI = 5
ROOT = Path(__file__).resolve().parents[1]


def label_episode(anomaly_type: str, best_ts: float, clip_len: float,
                  ann_events: list[dict], eval_end: float | None) -> str | None:
    """"tp" | "fp" | None (eval_end sonrasi: atlanir). Konum klip suresine
    gore dongulenir; RUN_ZONE, RUN aciklamasiyla da eslesir."""
    pos = best_ts % clip_len if clip_len > 0 else best_ts
    if eval_end is not None and pos >= eval_end:
        return None
    types = {anomaly_type} | ({"RUN"} if anomaly_type == "RUN_ZONE" else set())
    for ev in ann_events:
        if ev["type"] in types and (ev["start_sec"] - TOLERANCE_SEC <= pos
                                    <= ev["end_sec"] + TOLERANCE_SEC):
            return "tp"
    return "fp"


def summarize(rows: list[dict], min_conf: float) -> str:
    """Uc Markdown tablo: karar sayilari, iptal kipi, onem kipi."""
    out: list[str] = []
    sayi: dict[tuple, Counter] = defaultdict(Counter)
    for r in rows:
        sayi[(r["gorsel"], r["gt"])][r["karar"]] += 1
    out += ["### 1. Gorsel x GT x karar", "",
            "| gorsel | GT | evet | hayir | belirsiz | yok | gorsel yok |",
            "|---|---|---|---|---|---|---|"]
    for (g, gt), c in sorted(sayi.items()):
        out.append(f"| {g} | {gt.upper()} | {c['evet']} | {c['hayir']} | "
                   f"{c['belirsiz']} | {c['yok']} | {c['gorsel yok']} |")

    out += ["", f"### 2. `iptal` kipi (guven >= {min_conf})", "",
            "| gorsel | elenen yanlis alarm (GT-FP, hayir) | GT-FP toplam | "
            "kaybedilen gercek olay (GT-TP, hayir) | GT-TP toplam |",
            "|---|---|---|---|---|"]
    onem = ["", "### 3. `onem` kipinde onemi dusen gercek olay (GT-TP, hayir/belirsiz)", "",
            "| gorsel | dusen | GT-TP toplam |", "|---|---|---|"]
    for g in sorted({r["gorsel"] for r in rows}):
        def n(gt, kararlar, esik=0.0):
            return sum(1 for r in rows if r["gorsel"] == g and r["gt"] == gt
                       and r["karar"] in kararlar and (r["guven"] or 0.0) >= esik)
        fp_top = sum(1 for r in rows if r["gorsel"] == g and r["gt"] == "fp")
        tp_top = sum(1 for r in rows if r["gorsel"] == g and r["gt"] == "tp")
        out.append(f"| {g} | {n('fp', ('hayir',), min_conf)} | {fp_top} | "
                   f"{n('tp', ('hayir',), min_conf)} | {tp_top} |")
        onem.append(f"| {g} | {n('tp', ('hayir', 'belirsiz'))} | {tp_top} |")
    return "\n".join(out + onem)


def load_env() -> None:
    """.env once calisma dizininde (worktree'den ana dizinde kosarken), sonra depoda."""
    for path in (Path.cwd() / ".env", ROOT / ".env"):
        if not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


def clip_length(path: Path) -> float | None:
    import cv2
    cap = cv2.VideoCapture(str(path))
    try:
        n, fps = cap.get(cv2.CAP_PROP_FRAME_COUNT), cap.get(cv2.CAP_PROP_FPS)
    finally:
        cap.release()
    return n / fps if n > 0 and fps > 0 else None


def select_episodes(since_id: int, per_group: int, pilot_dir: Path,
                    ann_dir: Path) -> tuple[list[dict], Counter]:
    """Postgres + Mongo'dan etiketli epizotlari secer; atlananlari sayar."""
    import psycopg
    from bson import ObjectId
    from pymongo import MongoClient

    from api.config import MONGO_DB, MONGO_URL
    from api.llm import VERIFIABLE
    from eval.latency_watch import dsn
    from eval.pilot_eval import load_annotation

    atla: Counter = Counter()
    anns: dict[str, tuple] = {}
    with psycopg.connect(dsn()) as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT e.id, c.name, e.anomaly_type, e.frame_path, e.mongo_ref "
            "FROM evidence e JOIN cameras c ON c.id = e.camera_id "
            "WHERE e.id > %s AND e.frame_path IS NOT NULL AND e.mongo_ref IS NOT NULL "
            "ORDER BY e.id", (since_id,))
        satirlar = cur.fetchall()
    mongo = MongoClient(MONGO_URL, serverSelectionTimeoutMS=5000)[MONGO_DB]

    gruplar: dict[tuple, int] = defaultdict(int)
    secilen: list[dict] = []
    for eid, kamera, tip, frame_path, ref in satirlar:
        if tip not in VERIFIABLE:
            continue
        if kamera not in anns:
            ap, vp = ann_dir / f"{kamera}.json", pilot_dir / f"{kamera}.mp4"
            anns[kamera] = None
            if ap.is_file() and vp.is_file():
                length = clip_length(vp)
                if length:
                    anns[kamera] = (*load_annotation(ap), length)
        if anns[kamera] is None:
            atla["etiketsiz kamera"] += 1
            continue
        events, eval_end, length = anns[kamera]
        doc = mongo.pose_sequences.find_one({"_id": ObjectId(ref)}, {"best_ts": 1})
        if not doc or doc.get("best_ts") is None:
            atla["best_ts yok"] += 1
            continue
        best_ts = float(doc["best_ts"])
        gt = label_episode(tip, best_ts, length, events, eval_end)
        if gt is None:
            atla["eval_end sonrasi"] += 1
            continue
        anahtar = (kamera, tip, gt)
        if per_group and gruplar[anahtar] >= per_group:
            continue
        gruplar[anahtar] += 1
        secilen.append({"evidence_id": eid, "kamera": kamera, "tip": tip,
                        "best_ts": best_ts, "konum": round(best_ts % length, 2),
                        "gt": gt, "frame_path": frame_path})
    return secilen, atla


def gorsel_yolu(frame_path: str, tur: str, storage: Path) -> Path | None:
    from api.storage_paths import storage_path
    p = Path(frame_path)
    ek = "_vk" if tur == "kirp" else "_vt"
    yol = storage_path((p.parent / f"{p.stem}{ek}{p.suffix}").as_posix())
    return yol if yol and yol.is_file() else None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Gemini dogrulama on olcumu")
    ap.add_argument("--since-id", type=int, default=0, help="evidence.id sonrasi")
    ap.add_argument("--per-group", type=int, default=6,
                    help="(kamera, tip, GT) basina en cok epizot; 0 = sinirsiz")
    ap.add_argument("--images", default="kirp,tam")
    ap.add_argument("--sleep", type=float, default=4.5, help="istekler arasi sn")
    ap.add_argument("--min-conf", type=float, default=0.8)
    ap.add_argument("--storage", default="storage", help="depo koku (varsayilan: ./storage)")
    ap.add_argument("--pilot-dir", default="data/pilot")
    ap.add_argument("--out", default="", help="JSON cikti yolu")
    ap.add_argument("--report", default="", help="var olan JSON'u yeniden ozetle")
    ap.add_argument("--dry-run", action="store_true",
                    help="epizotlari ve GT'lerini bas, istek atma")
    args = ap.parse_args(argv)

    if args.report:
        data = json.loads(Path(args.report).read_text(encoding="utf-8"))
        print(summarize(data["rows"], args.min_conf))
        return 0

    load_env()
    os.environ["STORAGE_DIR"] = str(Path(args.storage).resolve())  # api importundan once
    pilot_dir = Path(args.pilot_dir)
    if not pilot_dir.is_absolute():
        pilot_dir = Path.cwd() / pilot_dir
    ann_dir = ROOT / "eval" / "annotations"
    secilen, atla = select_episodes(args.since_id, args.per_group, pilot_dir, ann_dir)
    turler = [t.strip() for t in args.images.split(",") if t.strip()]
    print(f"  secilen epizot: {len(secilen)}   atlanan: {dict(atla) or 0}")

    rows: list[dict] = []
    model = ""
    if not args.dry_run:
        from api import llm
        model = llm.check_model()
        print(f"  model: {model}")
    art_arda_yok = 0
    ilk_istek = True
    for ep in secilen:
        for tur in turler:
            yol = gorsel_yolu(ep["frame_path"], tur, Path(args.storage))
            satir = {"evidence_id": ep["evidence_id"], "kamera": ep["kamera"],
                     "tip": ep["tip"], "best_ts": ep["best_ts"], "konum": ep["konum"],
                     "gt": ep["gt"], "gorsel": tur, "karar": "gorsel yok",
                     "guven": None, "gerekce": ""}
            if yol is None:
                rows.append(satir)
                if args.dry_run:
                    print(f"  #{ep['evidence_id']:<6} {ep['kamera']:<10} {ep['tip']:<9} "
                          f"{ep['gt'].upper()} konum {ep['konum']:6.2f}  {tur}: gorsel yok")
                continue
            if args.dry_run:
                print(f"  #{ep['evidence_id']:<6} {ep['kamera']:<10} {ep['tip']:<9} "
                      f"{ep['gt'].upper()} konum {ep['konum']:6.2f}  {tur}: {yol.name}")
                continue
            if not ilk_istek:
                time.sleep(args.sleep)
            ilk_istek = False
            v = llm.verify_event({"anomaly_type": ep["tip"]}, yol, tur)
            satir.update(karar=v.karar, guven=v.guven, gerekce=v.gerekce)
            rows.append(satir)
            print(f"  #{ep['evidence_id']:<6} {ep['kamera']:<10} {ep['tip']:<9} "
                  f"{ep['gt'].upper()} {tur}: {v.karar} {v.guven} {v.gerekce}", flush=True)
            art_arda_yok = art_arda_yok + 1 if v.karar == "yok" else 0
            if art_arda_yok >= ART_ARDA_YOK_SINIRI:
                print(f"\n  DURDURULDU: art arda {art_arda_yok} 'yok' "
                      f"(son gerekce: {v.gerekce}); kota/anahtar/ag sorunu olabilir")
                break
        if art_arda_yok >= ART_ARDA_YOK_SINIRI:
            break

    if args.out and not args.dry_run:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        meta = {"argv": sys.argv[1:] if argv is None else argv, "model": model,
                "since_id": args.since_id, "atlanan": dict(atla)}
        out.write_text(json.dumps({"meta": meta, "rows": rows}, ensure_ascii=False,
                                  indent=1), encoding="utf-8")
        print(f"  yazildi: {out}")
    print("\n" + summarize(rows, args.min_conf))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
