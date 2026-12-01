"""Asama 17 olcumu: hareketli kamera korumasi (docs/ASAMA17_PLAN.md SS3).

Her klip iki kez kosulur: koruma kapali (`zones_suspended` hep False) ve
acik (CameraGuard karari `zones_suspended`'a). Hat vision/camera.py ile ayni
sira: takip -> duzlestirme -> koruma (bir onceki karenin iz kutulariyla) ->
oznitelik -> kural/hakem -> upgrade_run_in_zone. Esik oynatilmaz.

    venv/Scripts/python.exe -m eval.geometry_eval --out logs/geo17.json
    venv/Scripts/python.exe -m eval.geometry_eval --clip normal_01
    venv/Scripts/python.exe -m eval.geometry_eval --report logs/geo17.json
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

TYPES = ("FALL", "RUN", "ZONE_VIOLATION", "RUN_ZONE", "LOITERING",
         "WRONG_DIRECTION", "FIGHT")
ZONE_TYPES = ("ZONE_VIOLATION", "RUN_ZONE", "LOITERING", "WRONG_DIRECTION")
SEGMENT_NAMES = ("ev1", "disari", "ev2")
DEFAULT_SEGMENTS = (23.0, 52.0)      # ev1 [0,23) disari [23,52) ev2 [52,son)
SEGMENT_CLIP = "zone_01"


# ---------------------------------------------------------------- saf yardimcilar
def parse_segments(text: str) -> tuple[float, float]:
    """'23,52' -> (23.0, 52.0): ev1 / dis / ev2 sinirlari (sn)."""
    a, b = (float(x) for x in text.split(","))
    if not 0 <= a < b:
        raise ValueError("segments: 0 <= a < b olmali")
    return a, b


def segment_index(ts: float, bounds: tuple[float, float]) -> int:
    return 0 if ts < bounds[0] else 1 if ts < bounds[1] else 2


def per_second(samples: list[tuple[float, object]], reduce) -> dict[int, object]:
    """(ts, deger) ornekleri int(ts) saniyesine toplanir; reduce(liste) -> deger."""
    groups: dict[int, list] = defaultdict(list)
    for ts, v in samples:
        groups[int(ts)].append(v)
    return {s: reduce(v) for s, v in groups.items()}


def state_string(samples: list[tuple[float, bool]]) -> str:
    """Saniye basina durum: saniyenin SON karesindeki durum; 'E' evde, 'D' disarida."""
    last = per_second(samples, lambda v: v[-1])
    return "".join("D" if last[s] else "E" for s in sorted(last))


def min_ncc_series(samples: list[tuple[float, float | None]]) -> list[float | None]:
    """Saniye basina en dusuk NCC (olcum yoksa None), 1 ondalik."""
    low = per_second(samples, lambda v: min((x for x in v if x is not None), default=None))
    return [None if low[s] is None else round(low[s], 1) for s in sorted(low)]


def count_by_segment(cands, bounds: tuple[float, float]) -> dict:
    """cands: .ts ve .anomaly_type'li ya da (ts, tip) ciftleri.
    Doner: {bolum: {"count": {tip: n}, "seconds": {tip: benzersiz saniye sayisi}}}."""
    out = {n: {"count": defaultdict(int), "secs": defaultdict(set)} for n in SEGMENT_NAMES}
    for c in cands:
        ts, typ = (c if isinstance(c, (tuple, list)) else (c.ts, c.anomaly_type))
        seg = out[SEGMENT_NAMES[segment_index(ts, bounds)]]
        seg["count"][typ] += 1
        seg["secs"][typ].add(int(ts))
    return {n: {"count": dict(v["count"]), "seconds": {t: len(s) for t, s in v["secs"].items()}}
            for n, v in out.items()}


def zone_total(counts: dict) -> int:
    return sum(counts.get(t, 0) for t in ZONE_TYPES)


def percentiles(ms: list[float]) -> dict:
    if not ms:
        return {"n": 0, "median": None, "p95": None}
    return {"n": len(ms), "median": round(float(np.median(ms)), 4),
            "p95": round(float(np.percentile(ms, 95)), 4)}


# ---------------------------------------------------------------------- olcum
def run_clip(path: Path, detector, classifier, zones, guard_on: bool, min_conf: float) -> dict:
    from eval.tcn_eval import build_engine
    from vision.rules.zone import upgrade_run_in_zone
    from vision.source import VideoSource
    from vision.stages.camera_guard import CameraGuard
    from vision.stages.features import FeatureEngine
    from vision.stages.preprocess import Preprocessor
    from vision.stages.smoother import Smoother
    from vision.stages.tracker import Tracker

    preprocess, smoother, features = Preprocessor(), Smoother(), FeatureEngine()
    tracker = Tracker(device=detector.device)
    engine = build_engine("hybrid", zones, classifier, min_conf)
    guard = CameraGuard()
    cands: list[tuple[float, str]] = []
    states: list[tuple[float, bool]] = []
    nccs: list[tuple[float, float | None]] = []
    t_meas: list[float] = []
    t_idle: list[float] = []
    last_boxes: list = []
    ts = 0.0
    with VideoSource(str(path)) as source:
        while True:
            frame = source.read()
            if frame is None:
                if source.eof.is_set():
                    break
                continue
            ts = frame.idx / source.fps
            image = preprocess(frame.image)
            tracks = smoother(tracker.update(detector([image])[0], image, ts), ts)
            if guard_on:
                before = guard._next_ts      # ponytail: ozel alan; olculen/olculmeyen ayrimi icin
                t0 = time.perf_counter()
                guard.update(image, last_boxes, ts)
                ms = (time.perf_counter() - t0) * 1000
                (t_meas if guard._next_ts != before else t_idle).append(ms)
                engine.zones_suspended = guard.away
                states.append((ts, guard.away))
                nccs.append((ts, guard.last_ncc))
            windows = features(tracks, frame.idx, ts, image.shape[:2])
            found = engine(windows)
            if not engine.zones_suspended:
                found = upgrade_run_in_zone(found, windows, engine.zones, time.time())
            cands.extend((round(c.ts, 3), c.anomaly_type) for c in found)
            last_boxes = [t.bbox for t in tracks]
    out = {"cands": cands, "duration": round(ts, 2)}
    if guard_on:
        out.update(states=state_string(states), min_ncc=min_ncc_series(nccs),
                   away_sec=round(guard.away_sec, 2), switches=guard.switches,
                   t_measured=percentiles(t_meas), t_idle=percentiles(t_idle))
    return out


# ---------------------------------------------------------------------- rapor
def fmt_ncc(series: list) -> str:
    return " ".join("-" if v is None else f"{v:.1f}" for v in series)


def build_report(data: dict, bounds: tuple[float, float]) -> str:
    clips = data["clips"]
    lines = ["# Asama 17 olcum: kamera korumasi", "",
             "## 1. Koruma zaman cizelgesi", "",
             "| klip | disarida (sn) | gecis | durum/sn (E evde, D disarida) | en dusuk NCC/sn |",
             "|---|---|---|---|---|"]
    for name, c in clips.items():
        on = c["on"]
        lines.append(f"| {name} | {on['away_sec']:.1f} | {on['switches']} | "
                     f"`{on['states']}` | {fmt_ncc(on['min_ncc'])} |")
    if SEGMENT_CLIP in clips:
        c = clips[SEGMENT_CLIP]
        off, on = (count_by_segment(c[k]["cands"], bounds) for k in ("off", "on"))
        lines += ["", f"## 2. {SEGMENT_CLIP}: bolumler "
                  f"(ev1 0-{bounds[0]:g}, disari {bounds[0]:g}-{bounds[1]:g}, "
                  f"ev2 {bounds[1]:g}-son sn)", "",
                  "Hucre: aday sayisi (benzersiz saniye). Sol kapali, sag acik.", "",
                  "| bolum | " + " | ".join(TYPES) + " | bolge tipi toplam |",
                  "|---|" + "---|" * (len(TYPES) + 1)]
        for seg in SEGMENT_NAMES:
            cells = []
            for t in TYPES:
                a, b = off[seg], on[seg]
                cells.append(f"{a['count'].get(t, 0)} ({a['seconds'].get(t, 0)}) / "
                             f"{b['count'].get(t, 0)} ({b['seconds'].get(t, 0)})")
            lines.append(f"| {seg} | " + " | ".join(cells) +
                         f" | {zone_total(off[seg]['count'])} / {zone_total(on[seg]['count'])} |")
        lines += ["", "## 3. RUN ve kamera hareketi (bilgi; degistirilmez)", "",
                  f"disari bolumunde RUN adayi: kapali {off['disari']['count'].get('RUN', 0)}, "
                  f"acik {on['disari']['count'].get('RUN', 0)}"]
    lines += ["", "## 3. Diger kliplerde toplam aday farki (acik - kapali)", "",
              "| klip | kapali | acik | fark | disarida (sn) |", "|---|---|---|---|---|"]
    for name, c in clips.items():
        if name == SEGMENT_CLIP:
            continue
        a, b = len(c["off"]["cands"]), len(c["on"]["cands"])
        lines.append(f"| {name} | {a} | {b} | {b - a:+d} | {c['on']['away_sec']:.1f} |")
    lines += ["", "## 4. CameraGuard.update suresi (ms)", "",
              "| klip | olcumlu n | medyan | p95 | olcumsuz n | medyan | p95 |",
              "|---|---|---|---|---|---|---|"]
    for name, c in clips.items():
        m, i = c["on"]["t_measured"], c["on"]["t_idle"]
        lines.append(f"| {name} | {m['n']} | {m['median']} | {m['p95']} | "
                     f"{i['n']} | {i['median']} | {i['p95']} |")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Asama 17 kamera korumasi olcumu")
    parser.add_argument("--clips", default="data/pilot")
    parser.add_argument("--clip", default="", help="tek klip adi (uzantisiz)")
    parser.add_argument("--zones", default="eval/zones.json")
    parser.add_argument("--weights", default="")
    parser.add_argument("--segments", default=",".join(f"{x:g}" for x in DEFAULT_SEGMENTS),
                        help="ev1/disari ve disari/ev2 sinirlari, sn")
    parser.add_argument("--min-conf", type=float, default=0.60)
    parser.add_argument("--out", default="")
    parser.add_argument("--report", default="", help="json'dan olcmeden ozetle")
    args = parser.parse_args()
    bounds = parse_segments(args.segments)

    if args.report:
        print(build_report(json.loads(Path(args.report).read_text(encoding="utf-8")), bounds))
        return 0

    from models.tcn import TCNClassifier
    from vision.run import load_zones
    from vision.stages.pose_detector import PoseDetector

    weights = args.weights or ("models/yolo26s-pose.engine"
                               if Path("models/yolo26s-pose.engine").exists()
                               else "models/yolo26s-pose.pt")
    detector = PoseDetector(weights)
    classifier = TCNClassifier(detector.device)
    paths = sorted(Path(args.clips).glob("*.mp4"))
    if args.clip:
        paths = [p for p in paths if p.stem == args.clip]
    clips = {}
    for path in paths:
        zones = load_zones(args.zones, path.stem) if args.zones else []
        print(f"  {path.stem}", flush=True)
        clips[path.stem] = {
            "off": run_clip(path, detector, classifier, zones, False, args.min_conf),
            "on": run_clip(path, detector, classifier, zones, True, args.min_conf)}
    data = {"meta": {"argv": sys.argv[1:], "weights": weights,
                     "started": time.strftime("%Y-%m-%d %H:%M")}, "clips": clips}
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(data, indent=1), encoding="utf-8")
    print("\n" + build_report(data, bounds))
    return 0


if __name__ == "__main__":
    sys.exit(main())
