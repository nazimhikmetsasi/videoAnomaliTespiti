"""Kavga modeli: iki kisinin birbirine gore hareketi (Asama 14B, B4).

TCN tek kisinin iskeletini gorur, karsisindakini gormez; vurmayi tokalasmadan
ayiramiyordu (egitimde olmayan BIT kumesinde AUC 0,52, yani rastgele). Burada
yakin bir ciftin son 1 sn'si ortak ozniteliklerle ozetlenir ve kucuk bir ag
puanlar. TCN'in 2 sn'lik kesintisiz izi de gerekmez: kavgada iz sik kopuyor.

Egitim: `python -m eval.pair_train`. Agirlik yoksa kavga karari TCN'de kalir.
"""

from __future__ import annotations

import warnings
from pathlib import Path

import numpy as np
import torch

from vision.stages.features import TrackWindow

WEIGHTS_PATH = Path(__file__).resolve().parent / "pair.pt"
PAIR_SEC = 1.0          # bakilan sure
MIN_SPAN_SEC = 0.6      # ciftin birlikte gorulmesi gereken en az sure
MIN_FRAMES = 4
KP_MIN = 0.3
BODY, WRISTS, ANKLES = (0, 5, 6, 11, 12), (9, 10), (15, 16)   # COCO-17; BODY: bas ve govde
FEATURES = (
    "mesafe_ortanca", "mesafe_min", "mesafe_std", "mesafe_degisim", "yaklasma_hizi_p90",
    "uzuv_p90_max", "uzuv_p90_min", "uzuv_ortanca_max", "uzuv_ortanca_min",
    "hiz_max", "hiz_min", "dikey_hiz_max", "dikey_hiz_min", "egim_max", "egim_min",
    "bilek_govde_min", "bilek_govde_ortanca", "bilek_govde_hizi_p90", "ayak_govde_min",
    "bilek_govde_std", "boy_orani")
MASKED = slice(15, 20)  # poz yoksa bos kalan oznitelikler; bosluk da girdidir


def _reach(a: np.ndarray | None, b: np.ndarray | None, limbs: tuple[int, ...]) -> float:
    """a'nin uzuvlarindan b'nin bas/govdesine en kisa mesafe, px."""
    if a is None or b is None:
        return np.nan
    p = [a[k, :2] for k in limbs if a[k, 2] >= KP_MIN]
    q = [b[k, :2] for k in BODY if b[k, 2] >= KP_MIN]
    return min(float(np.linalg.norm(u - v)) for u in p for v in q) if p and q else np.nan


def pair_features(wi: TrackWindow, wj: TrackWindow) -> np.ndarray | None:
    """(len(FEATURES),) ya da cift yeterince birlikte gorulmediyse None.
    Iki kisinin sirasi sonucu degistirmez."""
    fi = {f.idx: f for f in wi.since(PAIR_SEC)}
    fj = {f.idx: f for f in wj.since(PAIR_SEC)}
    common = sorted(fi.keys() & fj.keys())
    if len(common) < MIN_FRAMES or fi[common[-1]].ts - fi[common[0]].ts < MIN_SPAN_SEC:
        return None
    a, b = [fi[k] for k in common], [fj[k] for k in common]
    h = float(np.mean([x.height + y.height for x, y in zip(a, b)])) / 2
    if h <= 0:
        return None
    dt = np.maximum(np.diff([x.ts for x in a]), 1e-3)
    dist = np.array([np.linalg.norm(x.centroid - y.centroid) for x, y in zip(a, b)]) / h

    def reach(limbs: tuple[int, ...]) -> np.ndarray:
        return np.array([[_reach(x.keypoints, y.keypoints, limbs),
                          _reach(y.keypoints, x.keypoints, limbs)] for x, y in zip(a, b)]) / h

    def pct(name: str, q: float) -> list[float]:
        return [float(np.percentile(np.abs([getattr(f, name) for f in side]), q)) for side in (a, b)]

    hand, leg = reach(WRISTS), reach(ANKLES)
    limb90, limb50 = pct("limb_speed", 90), pct("limb_speed", 50)
    speed, vy, tilt = pct("norm_speed", 50), pct("norm_vy", 90), pct("body_tilt", 90)
    ends = (a[-1].height, b[-1].height)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)      # tumu bos: NaN kalir, maskelenir
        out = [np.median(dist), dist.min(), dist.std(), dist[-1] - dist[0],
               np.percentile(np.abs(np.diff(dist) / dt), 90),
               max(limb90), min(limb90), max(limb50), min(limb50), max(speed), min(speed),
               max(vy), min(vy), max(tilt), min(tilt),
               np.nanmin(hand), np.nanmedian(hand),
               np.nanpercentile(np.abs(np.diff(hand, axis=0) / dt[:, None]), 90),
               np.nanmin(leg), np.nanstd(hand), min(ends) / max(max(ends), 1e-6)]
    return np.array(out, dtype=np.float32)


def network(n_in: int) -> torch.nn.Sequential:
    nn = torch.nn
    return nn.Sequential(nn.Linear(n_in, 32), nn.ReLU(), nn.Dropout(0.3),
                         nn.Linear(32, 16), nn.ReLU(), nn.Linear(16, 1))


def fill(x: np.ndarray, median: np.ndarray) -> np.ndarray:
    """Bos oznitelik -> egitim ortancasi + "bostu" isareti."""
    gap = ~np.isfinite(x)
    return np.concatenate([np.where(gap, median, x), gap[:, MASKED]], axis=1).astype(np.float32)


class PairClassifier:
    """(N, oznitelik) -> (N,) kavga olasiligi. Islemcide kosar: ag cok kucuk."""

    def __init__(self, path: Path = WEIGHTS_PATH) -> None:
        saved = torch.load(path, map_location="cpu", weights_only=True)
        if tuple(saved["features"]) != FEATURES:
            raise ValueError("pair.pt baska ozniteliklerle egitilmis; eval.pair_train ile yeniden egit")
        self.median, self.mean, self.std = (saved[k].numpy() for k in ("median", "mean", "std"))
        self.nets = []
        for state in saved["nets"]:
            net = network(len(self.mean))
            net.load_state_dict(state)
            self.nets.append(net.eval())

    def __call__(self, x: np.ndarray) -> np.ndarray:
        z = torch.from_numpy(np.clip((fill(x, self.median) - self.mean) / self.std, -5, 5))
        with torch.no_grad():
            return torch.stack([torch.sigmoid(net(z)[:, 0]) for net in self.nets]).mean(0).numpy()
