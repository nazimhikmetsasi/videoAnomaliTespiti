"""Zemin kalibrasyonu: ayak noktasi -> metre (docs/ASAMA17_PLAN.md SS2.2).

Duz zemin varsayilir; merdiven / egim yanlis hiz verir.
"""

from __future__ import annotations

import cv2
import numpy as np

RUN_MPS = 2.5             # kosu: >= 2,5 m/s (hizli yuruyus ~1,5-2,0)
WALK_MPS = 2.0            # altinda kosu yok (BEHAVE: etiketli kosular >= 2,2, yanlislar <= 1,9)
GROUND_SEC = 1.0          # hiz penceresi


def _has_collinear_triple(pts: np.ndarray) -> bool:
    for i in range(4):
        a, b, c = np.delete(pts, i, axis=0).astype(float)
        if abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) < 1e-6:
            return True
    return False


class GroundPlane:
    def __init__(self, matrix: np.ndarray) -> None:
        self._m = matrix

    @classmethod
    def from_calib(cls, calib: dict) -> "GroundPlane | None":
        """{"img": [[x,y]x4] (0-1), "world": [[X,Y]x4] (m)}; gecersizse None."""
        try:
            img = np.array(calib["img"], dtype=np.float32)
            world = np.array(calib["world"], dtype=np.float32)
            if img.shape != (4, 2) or world.shape != (4, 2):
                return None
            if not (np.isfinite(img).all() and np.isfinite(world).all()):
                return None
            if _has_collinear_triple(img) or _has_collinear_triple(world):
                return None
            m = cv2.getPerspectiveTransform(img, world)
        except (KeyError, TypeError, ValueError, cv2.error):
            return None
        if m is None or not np.isfinite(m).all() or abs(np.linalg.det(m)) < 1e-9:
            return None
        return cls(m)

    def to_world(self, foot_norm: np.ndarray) -> np.ndarray:
        """(2,) -> (2,) ya da (N, 2) -> (N, 2); metre."""
        pts = np.asarray(foot_norm, dtype=np.float32)
        out = cv2.perspectiveTransform(pts.reshape(-1, 1, 2), self._m).reshape(-1, 2)
        return out[0] if pts.ndim == 1 else out
