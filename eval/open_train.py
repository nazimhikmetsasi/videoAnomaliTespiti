"""TCN egitim kumesini acik veriyle kurar ve CASIA dusme etiketini duzeltir (Asama 14B, B2).

    venv\\Scripts\\python.exe -m eval.open_train
    venv\\Scripts\\python.exe -m models.tcn --train --tracks D:/veri/anomali/egitim/b2

- **CASIA dusme klipleri** klip duzeyinde etiketliydi; dusme oncesi yuruyus de
  FALL sayiliyordu ve model yuruyeni dusuyor saniyordu. Dusme ani izden
  turetilir (`fall_frames`), oncesi NORMAL olur. Kisinin izde hic alcalmadigi
  klipler (yandan ve tepeden kamera) FALL vermez.
- **GMDCSA-24** kisi 1-2: dusme ayni sekilde ayrilir, gunluk hareket NORMAL.
  Kisi 3-4 testtir.
- **CAVIAR koridor**: senaryolarin yarisi (`corridor_train`) NORMAL. Otekiler
  testtir; ayni sahnenin iki kamerasi (`cor` / `front`) ayni tarafta kalir.

Eklenen dosyalar `zz_` ile baslar: `models/tcn.py` bolmeyi ada gore siralanmis
listenin her 5. klibiyle yapar, eski kliplerin tarafi boylece degismez.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

import numpy as np

from eval.extract_sequences import clip_tracks, pack
from models.tcn import CLASSES, VAL_EVERY

PEAK_SEC = 2.0        # boyun kiyaslandigi gecmis; TCN penceresi kadar
DROP_RATIO = 0.8      # boy, gecmisteki tepenin bu oranina inerse kisi alcalmistir
MARGIN_SEC = 0.5      # dusmeye bu kadar kala biten kisim yuruyus sayilir
PER_SAMPLE = ("frame", "track", "bbox", "kp", "has_pose")


def fall_frames(d: dict[str, np.ndarray]) -> np.ndarray:
    """Kisinin alcaldigi ya da yattigi (en > boy) kaynak kareleri."""
    out: set[int] = set()
    for tid in np.unique(d["track"]):
        idx = np.flatnonzero(d["track"] == tid)
        ts = d["frame"][idx] / float(d["fps"])
        w = d["bbox"][idx, 2] - d["bbox"][idx, 0]
        h = d["bbox"][idx, 3] - d["bbox"][idx, 1]
        for k, i in enumerate(idx):
            peak = h[(ts >= ts[k] - PEAK_SEC) & (ts <= ts[k])].max()
            if h[k] <= DROP_RATIO * peak or w[k] > h[k]:
                out.add(int(d["frame"][i]))
    return np.array(sorted(out), np.int32)


def _cut(d: dict, keep: np.ndarray) -> dict:
    return {**d, **{k: d[k][keep] for k in PER_SAMPLE}, "event_frames": np.zeros(0, np.int32)}


def split_fall(d: dict) -> tuple[dict, dict]:
    """Klip duzeyinde etiketli dusme -> (FALL, dusme oncesi yuruyus)."""
    events = fall_frames(d)
    if not events.size:
        return _cut(d, np.zeros(len(d["frame"]), bool)), _cut(d, np.ones(len(d["frame"]), bool))
    walk = d["frame"] < events.min() - MARGIN_SEC * float(d["fps"])
    return {**d, "event_frames": events}, _cut(d, walk)


def corridor_train(stems: list[str]) -> set[str]:
    """Egitime giden koridor klipleri: ada gore siralanmis senaryolarin tek siradakileri."""
    scene = lambda s: s.removesuffix("cor").removesuffix("front")  # noqa: E731
    chosen = set(sorted({scene(s) for s in stems})[::2])
    return {s for s in stems if scene(s) in chosen}


def _load(path: Path) -> dict:
    with np.load(path) as z:
        return {k: z[k] for k in z.files}


def build(tracks: Path, raw: Path, out: Path) -> None:
    for name in CLASSES:
        shutil.copytree(tracks / name, out / name)

    def save(cls: str, stem: str, d: dict) -> None:
        if len(d["frame"]) or cls == "FALL":      # bos FALL dosyasi sirayi korur
            np.savez(out / cls / f"{stem}.npz", **d)

    for i, path in enumerate(sorted((tracks / "FALL").glob("*.npz"))):
        d = _load(path)
        if d["event_frames"].size:                # URFD: kare bazli etiketi var
            continue
        fall, walk = split_fall(d)
        save("FALL", path.stem, fall)
        if i % VAL_EVERY:                         # dogrulama klibinin yuruyusu egitime sizmasin
            save("NORMAL", f"zz_yuruyus_{path.stem}", walk)
    for path in sorted(raw.glob("*.npz")):
        d = _load(path)
        if "_fall_" in path.stem:
            fall, walk = split_fall(d)
            save("FALL", path.stem, fall)
            save("NORMAL", f"zz_yuruyus_{path.stem}", walk)
        else:
            save("NORMAL", path.stem, d)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Acik verili TCN egitim kumesi")
    ap.add_argument("--tracks", default="data/tracks")
    ap.add_argument("--root", default="D:/veri/anomali")
    args = ap.parse_args(argv)
    root = Path(args.root)
    raw, out = root / "egitim" / "ham", root / "egitim" / "b2"
    if out.exists():
        print(f"  HATA: {out} zaten var; eski dosya karismasin diye once silinmeli")
        return 1

    corridor = {p.stem: p for p in (root / "caviar" / "koridor").glob("*.mpg")}
    chosen = corridor_train(list(corridor))
    clips = {f"zz_koridor_{s}": p for s, p in corridor.items() if s in chosen}
    clips |= {f"zz_gmdcsa_{p.stem}": p
              for p in (root / "gmdcsa24" / "klip").glob("s[12]_*.mp4")}
    raw.mkdir(parents=True, exist_ok=True)
    todo = {n: p for n, p in sorted(clips.items()) if not (raw / f"{n}.npz").exists()}
    if todo:
        from vision.stages.pose_detector import DEFAULT_WEIGHTS, PoseDetector
        detector = PoseDetector(DEFAULT_WEIGHTS)
        for n, (name, path) in enumerate(todo.items(), 1):
            np.savez(raw / f"{name}.npz", **pack(*clip_tracks(path, detector), None))
            print(f"  {n}/{len(todo)} {name}", flush=True)
    build(Path(args.tracks), raw, out)
    print("  " + "  ".join(f"{c}={len(list((out / c).glob('*.npz')))}" for c in CLASSES))
    return 0


if __name__ == "__main__":
    sys.exit(main())
