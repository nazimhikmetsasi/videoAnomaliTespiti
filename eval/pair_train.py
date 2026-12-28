"""Kavga cift modelini egitir (models/pair.py; Asama 14B, B4).

    venv\\Scripts\\python.exe -m eval.pair_train

Kaynaklar: `eval/open_train.py` ciktisindaki UT, BIT, CASIA ve koridor
klipleri + Surveillance Camera Fight Dataset (Akti ve ark., 2019, MIT).
Sonuncunun klipleri ortak YouTube videolarindan kesilmis; bolme kaynak videoya
gore yapilir, her ucuncu kaynak testtir ve egitime girmez.

Her klip dusuk kare hizli kopyalariyla girer (`AUGMENT_FPS`): yalniz 25 FPS'le
egitilen model 5 FPS'te BEHAVE'deki 6 kavganin 2'sini yakaliyordu.
"""

from __future__ import annotations

import argparse
import collections
import itertools
import re
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import torch

from models.pair import FEATURES, WEIGHTS_PATH, fill, network, pair_features
from models.tcn import AUGMENT_FPS, augment_keep
from vision.rules.arbiter import MODEL_EVERY_SEC
from vision.rules.engine import Thresholds
from vision.rules.fight import pair_proximity
from vision.stages.features import EPS, FeatureEngine
from vision.stages.tracker import Track

SETS = ("utint", "bitint", "casia", "koridor", "surv")
WARMUP_SEC = 0.6        # 2 sn'lik klipte izleyici kisiyi onaylayana kadar ilk kare bekletilir
SEEDS, STEPS = 5, 400
WORKERS = 3             # her surec torch yukler; fazlasi bellegi doldurur


def surv_test(listing: str, stems: set[str]) -> set[str]:
    """videos.txt -> test klipleri. Ortak klibi olan kaynaklar tek kaynak sayilir."""
    groups: list[set[str]] = []
    current: set[str] = set()
    for line in listing.splitlines():
        if row := re.match(r"\s*(nofi|fi)\s*0*(\d+)\s*:", line):
            current.add(f"{row[1]}{int(row[2]):03}")
        elif line.strip().startswith("http"):
            groups.append(current := set())
    listed = set().union(*groups)
    for first, last in ((62, 76), (77, 91)):      # CamNet ve Synopsis: listede yalniz aralik var
        groups.append({f"nofi{i:03}" for i in range(first, last + 1)} - listed)
    merged: list[set[str]] = []
    for group in filter(None, groups):
        shared = [g for g in merged if g & group]
        merged = [g for g in merged if not g & group] + [group.union(*shared)]
    merged.sort(key=min)
    return set().union(*merged[2::3]) & stems


def clip_pairs(d: dict, keep: np.ndarray | None = None) -> list[np.ndarray]:
    """Iz dosyasi -> yakin ciftlerin oznitelikleri, canlidaki siklikta.
    keep: kalan kaynak kareleri (dusuk kare hizi); None = hepsi."""
    rows, engine, th, last = collections.defaultdict(list), FeatureEngine(), Thresholds(), None
    for j, f in enumerate(d["frame"]):
        if keep is None or keep[f]:
            rows[int(f)].append(j)
    out = []
    for f in sorted(rows):
        ts = f / float(d["fps"])
        windows = engine([Track(track_id=int(d["track"][j]), bbox=d["bbox"][j], conf=1.0,
                                keypoints=d["kp"][j] if d["has_pose"][j] else None,
                                keypoints_smoothed=None) for j in rows[f]], f, ts, (540, 960))
        if last is not None and ts - last < MODEL_EVERY_SEC - EPS:
            continue
        last = ts
        for a, b in itertools.combinations(windows.values(), 2):
            if pair_proximity(a, b) < th.fight_proximity and (x := pair_features(a, b)) is not None:
                out.append(x)
    return out


def clip_rows(path: Path) -> list[np.ndarray]:
    """Klip + dusuk kare hizli kopyalari."""
    with np.load(path) as z:
        d = {k: z[k] for k in z.files}
    fps, n, seed = float(d["fps"]), int(d["n_frames"]), zlib.crc32(path.stem.encode())
    out = clip_pairs(d)
    for rate in AUGMENT_FPS:
        if rate < fps:
            out += clip_pairs(d, augment_keep(n, fps, rate, seed))
    return out


def fit(x: np.ndarray, y: np.ndarray, sets: np.ndarray, clips: np.ndarray) -> dict:
    """Agirliklar: iki sinif esit, sinif icinde kume x klip esit."""
    median = np.nanmedian(np.where(np.isfinite(x), x, np.nan), axis=0)
    z = fill(x, median)
    mean, std = z.mean(0), z.std(0) + 1e-6
    windows = collections.Counter(clips)
    per_set = collections.Counter({c: (s, k) for c, s, k in zip(clips, sets, y)}.values())
    w = np.array([1 / windows[c] / per_set[s, k] for c, s, k in zip(clips, sets, y)])
    for k in (0, 1):
        w[y == k] /= w[y == k].sum()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    xt = torch.tensor(np.clip((z - mean) / std, -5, 5), device=device)
    yt = torch.tensor(y, dtype=torch.float32, device=device)
    wt = torch.tensor(w, dtype=torch.float32, device=device)
    nets = []
    for seed in range(SEEDS):
        torch.manual_seed(seed)
        net = network(z.shape[1]).to(device)
        opt = torch.optim.AdamW(net.parameters(), 3e-3, weight_decay=0.05)
        for _ in range(STEPS):
            opt.zero_grad()
            loss = torch.nn.functional.binary_cross_entropy_with_logits(
                net(xt)[:, 0], yt, weight=wt, reduction="sum")
            loss.backward()
            opt.step()
        nets.append({k: v.cpu() for k, v in net.state_dict().items()})
    return {"features": list(FEATURES), "nets": nets,
            **{k: torch.tensor(v, dtype=torch.float32) for k, v in
               (("median", median), ("mean", mean), ("std", std))}}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Kavga cift modeli egitimi")
    ap.add_argument("--root", default="D:/veri/anomali")
    ap.add_argument("--out", default=str(WEIGHTS_PATH))
    args = ap.parse_args(argv)
    root = Path(args.root)
    surv, tracks = root / "survfight" / "ham", root / "survfight" / "iz"
    tracks.mkdir(parents=True, exist_ok=True)
    videos = sorted(surv.glob("*/*.mp4"))
    if todo := [p for p in videos if not (tracks / f"{p.stem}.npz").exists()]:
        from eval.extract_sequences import clip_tracks, pack
        from vision.stages.pose_detector import DEFAULT_WEIGHTS, PoseDetector
        detector = PoseDetector(DEFAULT_WEIGHTS)
        for path in todo:
            np.savez(tracks / f"{path.stem}.npz",
                     **pack(*clip_tracks(path, detector, WARMUP_SEC), None))
    test = surv_test((surv / "videos.txt").read_text(encoding="utf-8", errors="replace"),
                     {p.stem for p in videos})
    files = [(name.removeprefix("zz_").split("_")[0], cls == "FIGHT", name, p)
             for cls in ("NORMAL", "FIGHT")
             for p in sorted((root / "egitim" / "b2" / cls).glob("*.npz")) for name in (p.stem,)]
    files += [("surv", p.stem.startswith("fi"), p.stem, p)
              for p in sorted(tracks.glob("*.npz")) if p.stem not in test]
    files = [f for f in files if f[0] in SETS]
    with ProcessPoolExecutor(WORKERS) as pool:
        found = list(pool.map(clip_rows, [f[3] for f in files], chunksize=8))
    x, y, sets, clips = [], [], [], []
    for (source, fight, name, _), rows in zip(files, found):
        x += rows
        y += [int(fight)] * len(rows)
        sets += [source] * len(rows)
        clips += [name] * len(rows)
    y = np.array(y)
    print(f"  {len(set(clips))} klip, cift penceresi: kavga {int(y.sum())}, diger {int((y == 0).sum())}")
    torch.save(fit(np.array(x), y, np.array(sets), np.array(clips)), args.out)
    print(f"  kaydedildi: {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
