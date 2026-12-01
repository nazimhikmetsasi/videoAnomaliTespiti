"""Hareketli kamera koruması: kamera bolgelerin cizildigi gorunumde mi?

Referans gorunume (ilk olcum) kisi maskeli NCC (docs/ASAMA17_PLAN.md SS1).
Esikler olcumden once secildi (NCC 0.5 = varyansin yarisi ortak); kliplere
gore ayarlanmadi. Saf: zaman parametre olarak gelir, kamera/ag yok.
"""

from __future__ import annotations

import cv2
import numpy as np

SMALL = (64, 36)
SAMPLE_SEC = 0.5          # en sik olcum
AWAY_NCC = 0.5            # altinda AWAY_SEC kalirsa "disarida"
HOME_NCC = 0.7            # ustunde HOME_SEC kalirsa "evde"
AWAY_SEC = HOME_SEC = 1.0
REF_EMA = 0.02            # evdeyken ve NCC >= 0.9 iken referans bu oranla guncellenir (isik kaymasi)
REF_UPDATE_NCC = 0.9
MIN_VISIBLE = 0.3         # kisiler kareyi kaplarsa (gorunur < %30) olcum yok, durum korunur
EPS = 1e-6


class CameraGuard:
    def __init__(self) -> None:
        self.away_sec = 0.0       # rapor: disarida gecen toplam sure
        self.switches = 0         # rapor: evde -> disarida gecis sayisi
        self._last_ts: float | None = None
        self.reset()

    def reset(self) -> None:
        """Referansi bir sonraki karede yeniden al (bolgeler degisti)."""
        self._ref: np.ndarray | None = None
        self._ref_vis: np.ndarray | None = None
        self._away = False
        self._pending_since: float | None = None
        self._next_ts: float | None = None
        self.last_ncc: float | None = None

    @property
    def away(self) -> bool:
        return self._away

    @property
    def state(self) -> str:
        return "disarida" if self._away else "evde"

    def update(self, canvas_bgr: np.ndarray, boxes_xyxy, ts: float) -> str:
        if self._last_ts is not None and self._away:
            self.away_sec += max(0.0, ts - self._last_ts)
        self._last_ts = ts
        if self._next_ts is not None and ts < self._next_ts - EPS:
            return self.state
        small, vis = _small(canvas_bgr, boxes_xyxy)
        if vis.mean() < MIN_VISIBLE:
            return self.state          # olcum yok, sonraki karede tekrar dene
        self._next_ts = ts + SAMPLE_SEC
        if self._ref is None:
            self._ref, self._ref_vis = small, vis
            return self.state
        common = vis & self._ref_vis
        if common.mean() < MIN_VISIBLE:
            return self.state
        ncc = _ncc(small[common], self._ref[common])
        if ncc is None:
            return self.state
        self.last_ncc = ncc
        self._decide(ncc, ts)
        if not self._away and ncc >= REF_UPDATE_NCC:
            blend = vis & self._ref_vis
            self._ref[blend] = (1 - REF_EMA) * self._ref[blend] + REF_EMA * small[blend]
            fresh = vis & ~self._ref_vis      # onceden maskeli hucreler dolar
            self._ref[fresh] = small[fresh]
            self._ref_vis |= vis
        return self.state

    def _decide(self, ncc: float, ts: float) -> None:
        # Karsi tarafa gecis adayi: AWAY_SEC / HOME_SEC kesintisiz surmeli.
        candidate = ncc < AWAY_NCC if not self._away else ncc >= HOME_NCC
        if not candidate:
            self._pending_since = None
            return
        if self._pending_since is None:
            self._pending_since = ts
        if ts - self._pending_since >= (HOME_SEC if self._away else AWAY_SEC) - EPS:
            self._away = not self._away
            self._pending_since = None
            if self._away:
                self.switches += 1


def _small(canvas_bgr: np.ndarray, boxes_xyxy) -> tuple[np.ndarray, np.ndarray]:
    gray = cv2.cvtColor(canvas_bgr, cv2.COLOR_BGR2GRAY) if canvas_bgr.ndim == 3 else canvas_bgr
    small = cv2.GaussianBlur(cv2.resize(gray, SMALL, interpolation=cv2.INTER_AREA),
                             (3, 3), 0).astype(np.float32)
    vis = np.ones((SMALL[1], SMALL[0]), dtype=bool)
    sx, sy = SMALL[0] / gray.shape[1], SMALL[1] / gray.shape[0]
    for x1, y1, x2, y2 in boxes_xyxy:
        # 1 hucre pay
        vis[max(0, int(y1 * sy) - 1):int(np.ceil(y2 * sy)) + 1,
            max(0, int(x1 * sx) - 1):int(np.ceil(x2 * sx)) + 1] = False
    return small, vis


def _ncc(a: np.ndarray, b: np.ndarray) -> float | None:
    a, b = a - a.mean(), b - b.mean()
    denom = float(np.sqrt((a * a).sum() * (b * b).sum()))
    return float((a * b).sum() / denom) if denom > 1e-6 else None   # duz goruntu: olcum yok
