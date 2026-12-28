"""Asama 16 (hiz), goru parcasi: fit_size / letterbox esdegerligi, VideoSource
`fit` + `hw_decode`, TensorRT motor yolu, check_batch, is parcacigi tablosu.
GPU ve TensorRT gerekmez.

    venv\\Scripts\\python.exe -m pytest tests/test_asama16_hiz.py -q
"""

from __future__ import annotations

import sys
import types
from pathlib import Path

import cv2
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import fetch_models  # noqa: E402
from vision import run as vrun  # noqa: E402
from vision.source import VideoSource  # noqa: E402
from vision.stages import pose_detector  # noqa: E402
from vision.stages.preprocess import fit_size, letterbox  # noqa: E402


# --- fit_size / letterbox -------------------------------------------------

@pytest.mark.parametrize("w,h,expected", [
    (3840, 2160, (960, 540)),
    (2160, 3840, (304, 540)),
    (1280, 720, (960, 540)),
    (640, 360, None),
    (960, 540, None),
])
def test_fit_size(w, h, expected):
    assert fit_size(w, h) == expected


@pytest.mark.parametrize("shape", [(3840, 2160, 3), (2160, 3840, 3)])
def test_letterbox_fit_bit_esdeger(shape):
    a = np.random.default_rng(0).integers(0, 256, shape, dtype=np.uint8)
    size = fit_size(shape[1], shape[0])
    small = cv2.resize(a, size, interpolation=cv2.INTER_LINEAR)
    assert np.array_equal(letterbox(a), letterbox(small))


def test_letterbox_ayni_boyutta_resize_cagirmaz(monkeypatch):
    def yasak(*_a, **_k):
        raise AssertionError("cv2.resize cagrildi")
    monkeypatch.setattr(cv2, "resize", yasak)
    out = letterbox(np.zeros((540, 960, 3), np.uint8))
    assert out.shape == (540, 960, 3)
    out = letterbox(np.zeros((540, 304, 3), np.uint8))   # dikey: yalniz dolgu
    assert out.shape == (540, 960, 3)


# --- VideoSource ----------------------------------------------------------

@pytest.fixture
def klip(tmp_path):
    path = tmp_path / "k.avi"
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), 25.0, (1920, 1080))
    for i in range(5):
        writer.write(np.full((1080, 1920, 3), 40 * i, np.uint8))
    writer.release()
    return str(path)


def _ilk_kare(src):
    with src:
        frame = src.read(timeout=5.0)
        buffered = src.snapshot()
    return frame, buffered


def test_videosource_fit(klip):
    frame, buffered = _ilk_kare(VideoSource(klip, fit=(960, 540)))
    assert frame.image.shape[:2] == (540, 960)
    assert buffered and buffered[0].image.shape[:2] == (540, 960)


def test_videosource_fit_yok_bugunku_davranis(klip):
    frame, buffered = _ilk_kare(VideoSource(klip))
    assert frame.image.shape[:2] == (1080, 1920)
    assert buffered[0].image.shape[:2] == (540, 960)      # eski _buffer_copy


def test_videosource_hw_decode(klip):
    src = VideoSource(klip, hw_decode=True)
    frame, _ = _ilk_kare(src)
    assert frame is not None
    assert isinstance(src.hw_accel, int) and src.hw_note


def test_videosource_hw_kapali_notu(klip):
    src = VideoSource(klip)
    assert src.hw_accel == 0 and src.hw_note == "kapali"


# --- PoseDetector / motor -------------------------------------------------

class SahteYOLO:
    kwargs: dict = {}

    def __init__(self, path):
        self.path = path
        self.predictor = None

    def to(self, _device):
        return self

    def predict(self, frames, **kwargs):
        SahteYOLO.kwargs = kwargs
        return [None] * len(frames)


def test_engine_quantize_gecilmez(monkeypatch):
    monkeypatch.setattr(pose_detector, "YOLO", SahteYOLO)
    det = pose_detector.PoseDetector("yok/model.engine", reid_feats=False)
    assert det.is_engine and "quantize" not in SahteYOLO.kwargs
    assert det.max_batch == pose_detector.ENGINE_DEFAULT_BATCH and det.max_batch_note


def test_pt_quantize_gecer(monkeypatch):
    monkeypatch.setattr(pose_detector, "YOLO", SahteYOLO)
    det = pose_detector.PoseDetector("yok/model.pt", reid_feats=False)
    assert not det.is_engine and SahteYOLO.kwargs["quantize"] == 16
    assert det.max_batch == sys.maxsize


def test_check_batch():
    assert vrun.check_batch(3, 6) is None
    assert vrun.check_batch(6, 6) is None
    assert "7" in vrun.check_batch(7, 6)
    assert vrun.check_batch(50, sys.maxsize) is None


# --- fetch_models --engine ------------------------------------------------

def test_build_engine_export_cagrisi(monkeypatch, tmp_path):
    cagri = {}

    class Y:
        def __init__(self, w):
            cagri["w"] = w

        def export(self, **kw):
            cagri.update(kw)
            motor = Path(cagri["w"]).with_suffix(".engine")
            motor.write_bytes(b"motor")
            return str(motor)

    (tmp_path / "a.pt").write_bytes(b"agirlik")
    monkeypatch.setitem(sys.modules, "tensorrt", types.ModuleType("tensorrt"))
    monkeypatch.setattr("ultralytics.YOLO", Y)
    out = fetch_models.build_engine(tmp_path / "a.pt", batch=4)
    # Disa aktarma gecici kopyadan yapilir (TensorRT ASCII olmayan yolu
    # acamiyor), motor agirligin yanina tasinir.
    assert Path(cagri["w"]).parent != tmp_path
    assert out == tmp_path / "a.engine" and out.read_bytes() == b"motor"
    assert cagri["format"] == "engine" and cagri["half"] is True
    assert cagri["imgsz"] == (544, 960) and cagri["dynamic"] is True
    assert cagri["batch"] == 4 and cagri["simplify"] is False


def test_build_engine_tensorrt_yoksa_export_yok(monkeypatch):
    monkeypatch.setitem(sys.modules, "tensorrt", None)    # import -> ImportError

    def yasak(*_a, **_k):
        raise AssertionError("export'a girildi")
    monkeypatch.setattr("ultralytics.YOLO", yasak)
    with pytest.raises(SystemExit) as exc:
        fetch_models.build_engine()
    assert "tensorrt-cu12" in str(exc.value)


def test_main_engine_bayragi(monkeypatch, tmp_path):
    for name in (*fetch_models.MODELS, *fetch_models.FACE_MODELS):
        (tmp_path / name).write_bytes(b"x")
    eng = tmp_path / "e.engine"
    eng.write_bytes(b"x")
    monkeypatch.setattr(fetch_models, "MODELS_DIR", tmp_path)
    monkeypatch.setattr(fetch_models, "build_engine", lambda: eng)
    assert fetch_models.main(["--engine"]) == 0


# --- is parcacigi tablosu -------------------------------------------------

def test_thread_cpu_rows():
    before = {1: ("MainThread", 1.0), 2: ("capture", 0.0), 3: ("", 0.0)}
    after = {1: ("MainThread", 11.0), 2: ("capture", 2.0), 3: ("", 3.0),
             4: ("", 1.0), 5: ("capture", 1.0)}
    rows = vrun.thread_cpu_rows(before, after, 10.0)
    assert rows[0] == ("MainThread", 10.0, 1.0)
    assert rows[1] == ("capture", 3.0, pytest.approx(0.3))
    assert rows[-1] == ("yerel (2 adet)", 4.0, pytest.approx(0.4))


def test_thread_cpu_snapshot_gercek():
    snap = vrun.thread_cpu_snapshot()
    assert snap and all(isinstance(v[0], str) and v[1] >= 0 for v in snap.values())
    assert any(name == "MainThread" for name, _ in snap.values())


# --- kalici httpx istemcisi -----------------------------------------------

def test_settings_client_kalici_istemci(monkeypatch):
    import httpx
    from vision.rules.engine import RuleEngine
    from vision.settings_client import SettingsClient

    client = SettingsClient("http://x", "kam", RuleEngine(), token="t")
    used = []

    def fake_get(url, **kw):
        used.append(client._http)
        raise httpx.ConnectError("yok")
    monkeypatch.setattr(client._http, "get", fake_get)
    http = client._http
    client._poll_once()
    client._poll_once()
    assert used == [http] * 4 and client.failures == 4
    assert http.auth is not None        # jeton: tests/test_api_auth.py
    client.stop()
    assert http.is_closed


def test_health_client_kalici_istemci(monkeypatch):
    import httpx
    from vision.health_client import HealthClient

    client = HealthClient("http://x", "kam", VideoSource("rtsp://ornek/akis"))
    used = []

    def fake_patch(url, **kw):
        used.append(client._http)
        raise httpx.ConnectError("yok")
    monkeypatch.setattr(client._http, "patch", fake_patch)
    http = client._http
    client._beat_once()
    client._beat_once()
    assert used == [http, http] and client.failures == 2
    client.stop()
    assert http.is_closed


def test_pilot_komutu_motoru_yalniz_verilince_gecer():
    from scripts.run_pilot_cameras import build_run_command
    ortak = dict(settings_url="http://x", settings_token="t", loop=True)
    cmd = build_run_command(["fall_01"], ["data/pilot/fall_01.mp4"], 8001, **ortak)
    assert "--model" not in cmd
    cmd = build_run_command(["fall_01"], ["data/pilot/fall_01.mp4"], 8001,
                            model="models/yolo26s-pose.engine", **ortak)
    assert cmd[cmd.index("--model") + 1] == "models/yolo26s-pose.engine"
