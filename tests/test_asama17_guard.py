"""Asama 17a (gorur tarafi): hareketli kamera korumasi ve bolge kurallarinin askiya alinmasi.

    python -m pytest tests/test_asama17_guard.py -q
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from vision.rules.engine import RuleEngine, Thresholds, Zone  # noqa: E402
from vision.stages.camera_guard import CameraGuard  # noqa: E402
from vision.stages.features import FrameFeatures, TrackWindow  # noqa: E402

W, H = 960, 540
STEP = 0.1     # kare araligi, sn


def _scene() -> np.ndarray:
    rng = np.random.default_rng(1)
    small = rng.integers(0, 255, (54, 96), dtype=np.uint8)
    img = np.kron(small, np.ones((10, 10), dtype=np.uint8))
    return np.dstack([img] * 3)


def _run(guard: CameraGuard, scene, t0: float, sec: float, boxes=()) -> str:
    state = guard.state
    for k in range(int(round(sec / STEP)) + 1):
        state = guard.update(scene, boxes, t0 + k * STEP)
    return state


def test_static_scene_with_moving_person_stays_home() -> None:
    scene, guard = _scene(), CameraGuard()
    for k in range(60):
        frame = scene.copy()
        x = 100 + 10 * k
        frame[200:400, x:x + 60] = 255          # kisi
        guard.update(frame, [(x, 200, x + 60, 400)], k * STEP)
    assert not guard.away and guard.switches == 0
    assert guard.last_ncc > 0.9


def test_shift_goes_away_then_returns_home() -> None:
    scene, guard = _scene(), CameraGuard()
    _run(guard, scene, 0.0, 2.0)
    shifted = np.roll(scene, 240, axis=1)
    assert _run(guard, shifted, 2.1, 0.4) == "evde"          # 1 sn dolmadi
    assert _run(guard, shifted, 2.5, 1.2) == "disarida"
    assert guard.switches == 1 and guard.away
    assert _run(guard, scene, 4.0, 0.4) == "disarida"
    assert _run(guard, scene, 4.5, 1.2) == "evde"
    assert guard.away_sec > 1.0


def test_person_filling_frame_keeps_state() -> None:
    scene, guard = _scene(), CameraGuard()
    _run(guard, scene, 0.0, 2.0)
    covered = np.full_like(scene, 128)
    full = [(0, 0, W, H)]
    assert _run(guard, covered, 2.1, 3.0, full) == "evde"
    assert guard.last_ncc > 0.9        # olcum yapilmadi, son deger kaldi


def test_reset_retakes_reference() -> None:
    scene, guard = _scene(), CameraGuard()
    _run(guard, scene, 0.0, 2.0)
    shifted = np.roll(scene, 240, axis=1)
    _run(guard, shifted, 2.1, 1.6)
    assert guard.away
    guard.reset()
    assert not guard.away and guard.last_ncc is None
    assert _run(guard, shifted, 4.0, 2.0) == "evde"          # yeni gorunum referans


def _feat(ts: float, foot) -> FrameFeatures:
    return FrameFeatures(
        idx=int(ts * 25), ts=ts, has_pose=True, height=200.0,
        centroid=np.array([500.0, 300.0]), foot=np.array(foot, dtype=float), aspect=0.4,
        norm_speed=3.0, norm_vy=0.0, body_tilt=0.0, spine_angle=0.0, knee_angle=180.0,
        limb_speed=0.0)


def _window(tid: int, foot, fall: bool = False, sec: float = 2.0) -> TrackWindow:
    w = TrackWindow(tid, maxlen=1000, retain_sec=1e9)
    for k in range(int(sec * 25) + 1):
        f = _feat(k / 25, foot)
        if fall:
            f.body_tilt, f.norm_vy = 80.0, 3.0
        w.append(f)
    return w


def _zone() -> Zone:
    sq = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], dtype=np.float32)
    return Zone("alan", "forbidden", sq)


def test_suspended_cuts_zone_rules_not_run_or_fall() -> None:
    engine = RuleEngine(zones=[_zone()])
    windows = {1: _window(1, (0.5, 0.5))}
    types = {c.anomaly_type for c in engine(windows)}
    assert {"ZONE_VIOLATION", "RUN"} <= types
    engine.zones_suspended = True
    types = {c.anomaly_type for c in engine(windows)}
    assert types == {"RUN"}
    fall = {c.anomaly_type for c in engine({2: _window(2, (0.5, 0.5), fall=True)})}
    assert "FALL" in fall
    engine.zones_suspended = False
    assert "ZONE_VIOLATION" in {c.anomaly_type for c in engine(windows)}


def test_suspend_resets_loiter_state() -> None:
    engine = RuleEngine(zones=[_zone()], thresholds=Thresholds(loiter_sec=1))
    engine({1: _window(1, (0.5, 0.5), sec=2.0)})
    assert engine._loiter._state
    engine.zones_suspended = True
    assert not engine._loiter._state
