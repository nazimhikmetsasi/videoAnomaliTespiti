"""Asama 17b (gorur tarafi): zemin kalibrasyonu, metre/sn hizi ve RUN uclu yolu.

    python -m pytest tests/test_asama17_ground.py -q
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from vision.rules.arbiter import moved  # noqa: E402
from vision.rules.engine import Thresholds  # noqa: E402
from vision.rules.run import FOLLOW_ANKLE, RunRule  # noqa: E402
from vision.stages.features import KP, FeatureEngine  # noqa: E402
from vision.stages.ground import GroundPlane  # noqa: E402
from vision.stages.preprocess import FRAME_H, FRAME_W  # noqa: E402
from vision.stages.tracker import Track  # noqa: E402

# Gorunum karesi (0-1) -> 10 m x 6 m'lik zemin.
CALIB = {"img": [[0, 0], [1, 0], [1, 1], [0, 1]],
         "world": [[0, 0], [10, 0], [10, 6], [0, 6]]}


def _walk(mps: float, calib, fps: int = 25, sec: float = 3.0):
    """Zeminde x ekseninde mps hizla giden pozsuz iz; (pencere, FeatureEngine)."""
    fe = FeatureEngine()
    fe.set_ground(calib)
    window = None
    for k in range(int(sec * fps) + 1):
        ts = k / fps
        cx = (0.05 + mps * ts / 10.0) * FRAME_W      # 10 m = kare genisligi
        bbox = np.array([cx - 20, 200.0, cx + 20, 400.0])
        window = fe([Track(1, bbox, 0.9, None)], k, ts, (FRAME_H, FRAME_W))[1]
    return window


def test_to_world_known_homography() -> None:
    plane = GroundPlane.from_calib(CALIB)
    assert np.allclose(plane.to_world(np.array([0.5, 0.5])), [5.0, 3.0], atol=1e-4)
    assert np.allclose(plane.to_world(np.array([[1.0, 1.0], [0.0, 0.5]])),
                       [[10.0, 6.0], [0.0, 3.0]], atol=1e-4)


def test_invalid_calibration_is_none() -> None:
    collinear = {"img": [[0, 0], [0.5, 0.5], [1, 1], [0, 1]], "world": CALIB["world"]}
    assert GroundPlane.from_calib(collinear) is None
    assert GroundPlane.from_calib({"img": CALIB["img"], "world": CALIB["world"][:3]}) is None
    assert GroundPlane.from_calib({"img": CALIB["img"]}) is None
    assert GroundPlane.from_calib({"img": CALIB["img"], "world": [[0, 0]] * 4}) is None
    fe = FeatureEngine()
    fe.set_ground({"img": CALIB["img"]})
    assert fe._ground is None


def test_ground_speed_and_run_at_3_mps() -> None:
    window = _walk(3.0, CALIB)
    assert abs(window.last.ground_speed - 3.0) < 0.05
    cand = RunRule().check(window, Thresholds())
    assert cand is not None and cand.anomaly_type == "RUN"
    assert abs(cand.metrics["ground_speed_median"] - 3.0) < 0.05


def test_no_run_at_1_2_mps() -> None:
    window = _walk(1.2, CALIB)
    assert abs(window.last.ground_speed - 1.2) < 0.05
    assert RunRule().check(window, Thresholds()) is None


def test_without_calibration_unchanged() -> None:
    window = _walk(3.0, None)
    assert all(f.ground_speed is None for f in window.frames)
    assert RunRule().check(window, Thresholds()) is None


def test_zemin_hizi_yuruyuste_adim_ve_model_kosusunu_eler() -> None:
    """Goruntude hizli gorunen yuruyen: kalibrasyon yoksa RUN, varsa degil."""
    for calib, beklenen in ((None, True), (CALIB, False)):
        window = _walk(1.5, calib)
        for f in window.frames:
            f.has_pose, f.limb_speed = True, 2.5
        assert (RunRule().check(window, Thresholds()) is not None) is beklenen
        assert moved(window, "RUN") is beklenen
    window = _walk(2.3, CALIB)                 # yuruyusten hizli: adim kaniti gecerli
    for f in window.frames:
        f.limb_speed = 2.5
    assert RunRule().check(window, Thresholds()) is not None


def _adim(govde: float, bacak: float, sec: float = 3.0):
    """Govde goruntude `govde`, ayak bilekleri govdeye gore +-`bacak` boy/sn gider."""
    fe, window, h, faz = FeatureEngine(), None, 200.0, 0.0
    for k in range(int(sec * 25) + 1):
        faz += bacak * h / 25 * (1 if (k // 10) % 2 else -1)
        cx = 200 + govde * h * k / 25
        kp = np.zeros((17, 3), dtype=np.float32)
        kp[:, :2], kp[:, 2] = (cx, 300.0), 0.9
        kp[KP["l_ank"], 0] += faz
        kp[KP["r_ank"], 0] -= faz
        window = fe([Track(1, np.array([cx - 40, 200.0, cx + 40, 400.0]), 0.9, kp)],
                    k, k / 25, (FRAME_H, FRAME_W))[1]
    return window


def test_kosu_kamera_takibinde_ayak_bileginden_yurume_ilerlemeden_sayilmaz() -> None:
    kosan, yuruyen = _adim(0.0, 1.8), _adim(0.9, 0.7)
    cand = RunRule().check(kosan, Thresholds())          # kamera kosani takip ediyor
    assert cand is not None and cand.metrics["ankle_speed_median"] >= FOLLOW_ANKLE
    assert cand.metrics["limb_speed_median"] < Thresholds().run_gait_speed
    assert np.median([f.limb_speed for f in yuruyen.frames]) > 1.5      # eski esikte RUN'di
    assert RunRule().check(yuruyen, Thresholds()) is None
