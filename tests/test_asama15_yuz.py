"""Asama 15 (yuz tanima), goru parcasi: head_crop, match, FaceTracker (sahte
motor), VideoSource ham kare araligi, evidence `persons`, pilot komutu.
Gercek model gerektirenler model dosyasi yoksa atlanir; ag / GPU gerekmez.

    venv\\Scripts\\python.exe -m pytest tests/test_asama15_yuz.py -q
"""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vision import face  # noqa: E402
from vision.evidence import EpisodeTracker, EvidenceWriter, _Job  # noqa: E402
from vision.face import (FACE_KNOWN, FACE_UNSURE, TOP_K, FaceSample,  # noqa: E402
                         FaceTracker, gallery_from_api, head_crop, match)
from vision.source import Frame, VideoSource  # noqa: E402
from vision.stages.tracker import Track  # noqa: E402


def _unit(v):
    v = np.asarray(v, dtype=np.float32)
    return v / np.linalg.norm(v)


def _emb(seed: int) -> np.ndarray:
    return _unit(np.random.default_rng(seed).normal(size=128))


# --- head_crop ------------------------------------------------------------

def test_head_crop_dikdortgen_ham_uzaya_cevirir():
    raw = np.zeros((1080, 1920, 3), np.uint8)
    raw[100:300, 800:1000] = 255                       # ham karede "bas" bolgesi
    # Letterbox 960x540 (olcek 0.5, dolgu yok): kutu ham (700,100)-(1100,900)
    crop = head_crop(raw, [350, 50, 550, 450], None)
    assert crop is not None
    h, w = crop.shape[:2]
    # ust %35 = 280 px + %30 pay iki yanda -> ~448; genislik 400 * 1.6 = 640
    assert 300 < h < 520 and 560 < w < 700
    assert crop.max() == 255                           # beyaz bas kirpimda


def test_head_crop_bas_noktasiyla_dairesel_bolge():
    raw = np.zeros((540, 960, 3), np.uint8)
    kp = np.zeros((17, 3))
    kp[0] = (480, 100, 0.9)
    kp[1] = (470, 90, 0.9)
    kp[2] = (490, 90, 0.9)
    crop = head_crop(raw, [400, 80, 560, 500], kp)
    assert crop is not None and abs(crop.shape[0] - crop.shape[1]) <= 10   # daire -> ~kare


def test_head_crop_cok_kucukse_none():
    raw = np.zeros((540, 960, 3), np.uint8)
    assert head_crop(raw, [10, 10, 14, 20], None) is None


def test_head_crop_kopya_doner():
    raw = np.zeros((540, 960, 3), np.uint8)
    crop = head_crop(raw, [300, 50, 500, 450], None)
    crop[:] = 7
    assert raw.max() == 0


# --- match ----------------------------------------------------------------

def test_match_bilinen_belirsiz_taninmayan():
    ali, veli = _emb(1), _emb(2)
    gallery = {1: ("Ali", ali[None, :]), 2: ("Veli", veli[None, :])}
    pid, name, score = match(ali, gallery)
    assert (pid, name) == (1, "Ali") and score > 0.99
    # Ali ile dik bir yone karistir -> kosinus ~0.35 (belirsiz bandi)
    diks = _unit(veli - ali * float(veli @ ali))
    karisik = _unit(0.35 * ali + np.sqrt(1 - 0.35 ** 2) * diks)
    pid, _, score = match(karisik, {1: ("Ali", ali[None, :])})
    assert pid == 1 and FACE_UNSURE <= score < FACE_KNOWN
    assert match(_emb(99), gallery)[2] < FACE_UNSURE
    assert match(ali, {}) == (None, None, 0.0)


def test_match_kisi_skoru_en_yuksek_gomme():
    a, b = _emb(3), _emb(4)
    gallery = {7: ("Ayse", np.stack([a, b]))}
    assert match(b, gallery)[2] > 0.99


def test_gallery_from_api_normalize_ve_bos_atlar():
    g = gallery_from_api([{"id": 1, "name": "Ali", "embeddings": [[3.0] + [0.0] * 127]},
                          {"id": 2, "name": "Bos", "embeddings": []}])
    assert list(g) == [1] and np.isclose(np.linalg.norm(g[1][1][0]), 1.0)


# --- FaceTracker (sahte motor) ---------------------------------------------

class SahteMotor:
    """Kirpimin ilk pikselinden kimlik/kalite uretir: piksel = kalite."""

    def __init__(self, emb):
        self.emb = emb
        self.calls = 0

    def embed(self, crop):
        self.calls += 1
        q = float(crop[0, 0, 0])
        if q == 0:
            return None
        return FaceSample(self.emb, q, 60, 0.0)


def _raw(value: int) -> np.ndarray:
    raw = np.full((1080, 1920, 3), value, np.uint8)
    return raw


def _track(tid=1):
    return Track(track_id=tid, bbox=np.array([350.0, 50.0, 550.0, 450.0]), conf=0.9, keypoints=None)


def _frame(ts, raw):
    return Frame(idx=int(ts * 10), ts=ts, image=np.zeros((540, 960, 3), np.uint8), raw=raw)


def test_tracker_en_iyi_k_ve_aralik():
    eng = SahteMotor(_emb(5))
    ft = FaceTracker(eng)
    ft.start()
    for i in range(8):                       # 4 sn, 0.5 sn'de bir kare uygun
        ft.offer("c", _frame(i * 0.5, _raw(10 + i)), [_track()])
        ft.offer("c", _frame(i * 0.5 + 0.2, _raw(200)), [_track()])   # aralik dolmadi
    ft.stop()
    assert eng.calls == 8
    kalite = sorted(s.quality for s in ft._samples[("c", 1)])
    assert len(kalite) == TOP_K and kalite == [13.0, 14.0, 15.0, 16.0, 17.0]
    ident = ft.identity("c", 1)
    assert ident["ornek"] == TOP_K and ident["yuz_px"] == 60


def test_tracker_ham_kare_yoksa_aninda_doner():
    eng = SahteMotor(_emb(5))
    ft = FaceTracker(eng)
    ft.offer("c", _frame(0.0, None), [_track()])
    assert ft.attempts == 0 and ft._q.qsize() == 0


def test_tracker_kuyruk_doluysa_dusurur():
    ft = FaceTracker(SahteMotor(_emb(5)))        # is parcacigi YOK: kuyruk dolar
    for i in range(12):
        ft.offer("c", _frame(float(i), _raw(50)), [_track(i)])
    assert ft.attempts == face.QUEUE_MAX and ft.dropped == 12 - face.QUEUE_MAX


def test_tracker_kimlik_durumlari():
    ali = _emb(6)
    ft = FaceTracker(SahteMotor(ali))
    ft.set_gallery({1: ("Ali", ali[None, :])})
    ft.start()
    ft.offer("c", _frame(0.0, _raw(50)), [_track(1)])
    ft.stop()
    ident = ft.identity("c", 1)
    assert ident["durum"] == "bilinen" and ident["kisi_id"] == 1 and ident["ad"] == "Ali"
    assert ident["skor"] > 0.99
    bos = ft.identity("c", 99)                   # hic gomme yok
    assert bos == {"durum": "taninmayan", "kisi_id": None, "ad": None,
                   "skor": None, "yuz_px": None, "ornek": 0}
    ft.set_gallery({2: ("Veli", _emb(77)[None, :])})
    assert ft.identity("c", 1)["durum"] == "taninmayan"


def test_tracker_yuzsuz_kirpim_sayilir():
    ft = FaceTracker(SahteMotor(_emb(5)))
    ft.start()
    ft.offer("c", _frame(0.0, _raw(0)), [_track()])     # kalite 0 -> yuz yok
    ft.stop()
    assert ft.no_face == 1 and ft.tracks_embedded == 0


def test_tracker_kaybolan_iz_silinir():
    ft = FaceTracker(SahteMotor(_emb(5)))
    ft.start()
    ft.offer("c", _frame(0.0, _raw(50)), [_track(1)])
    ft.stop()
    assert ft.identity("c", 1)["ornek"] == 1
    ft.offer("c", _frame(face.POSE_BUFFER_SEC + 5.0, _raw(50)), [_track(2)])
    assert ft.identity("c", 1)["ornek"] == 0


# --- VideoSource ham kare --------------------------------------------------

@pytest.fixture
def klip(tmp_path):
    path = tmp_path / "k.avi"
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), 25.0, (1920, 1080))
    for i in range(30):
        writer.write(np.full((1080, 1920, 3), 5 * i, np.uint8))
    writer.release()
    return str(path)


def _oku(src, n):
    out = []
    with src:
        while len(out) < n and (f := src.read(timeout=5.0)) is not None:
            out.append(f)
        return out, src.snapshot()


def test_raw_kapaliyken_hic_ham_kare_yok(klip):
    kareler, _ = _oku(VideoSource(klip, fit=(960, 540)), 10)
    assert kareler and all(f.raw is None for f in kareler)


def test_raw_aralik_ve_tampon(klip):
    # Aralik 0.0001 sn: her kare ham; tamponda ham kare OLMAMALI.
    kareler, tampon = _oku(VideoSource(klip, fit=(960, 540), raw_every_sec=1e-4), 10)
    assert all(f.raw is not None and f.raw.shape[:2] == (1080, 1920) for f in kareler)
    assert all(f.image.shape[:2] == (540, 960) for f in kareler)
    assert tampon and all(f.raw is None for f in tampon)


def test_raw_aralik_dolmadan_yeni_ham_yok(klip):
    # Dosya hizli okunur (30 kare << 60 sn): yalniz ILK kare ham tasir.
    kareler, _ = _oku(VideoSource(klip, fit=(960, 540), raw_every_sec=60.0), 30)
    assert sum(f.raw is not None for f in kareler) == 1 and kareler[0].raw is not None


def test_raw_kucultme_yoksa_ham_gorselin_kendisi(klip):
    kareler, tampon = _oku(VideoSource(klip, raw_every_sec=1e-4), 3)
    assert kareler[0].raw is kareler[0].image
    assert tampon[0].raw is None and tampon[0].image.shape[1] == 960   # tampon yine kucuk


# --- evidence `persons` -----------------------------------------------------

def _cand(track_ids, ts):
    from vision.rules.engine import Candidate
    return Candidate(anomaly_type="FALL", track_ids=track_ids, score=0.9, idx=int(ts * 25),
                     ts=ts, metrics={}, thresholds_used={})


class _SahteHttp:
    def __init__(self):
        self.bodies = []

    def post(self, url, json):
        self.bodies.append(json)
        return SimpleNamespace(raise_for_status=lambda: None)


def _kapanan_epizot(tracks):
    tr = EpisodeTracker(gap_sec=3.0, min_hits=1)
    tr.update("cam1", [_cand(tracks, 0.0)], now_ts=0.0)
    return tr.update("cam1", [], now_ts=3.5)[0]


def test_evidence_govdesine_persons_girer():
    ali = _emb(8)
    ft = FaceTracker(SahteMotor(ali))
    ft.set_gallery({1: ("Ali", ali[None, :])})
    ft.start()
    ft.offer("cam1", _frame(0.0, _raw(50)), [_track(1)])
    ft.stop()
    source = SimpleNamespace(fps=25.0, snapshot=lambda: [])
    w = EvidenceWriter(source, storage_dir="unused", api_base_url="http://x", face_tracker=ft)
    w._http = _SahteHttp()
    ep = _kapanan_epizot([1, 2])
    w._close_episode("cam1", ep)
    job = w._queue.get_nowait()
    assert [p["track_id"] for p in job.persons] == [1, 2]
    assert job.persons[0]["durum"] == "bilinen" and job.persons[1]["durum"] == "taninmayan"
    w._write_job(job)
    body = w._http.bodies[0]
    assert body["persons"] == job.persons
    assert set(body["persons"][0]) == {"track_id", "durum", "kisi_id", "ad", "skor",
                                       "yuz_px", "ornek"}


def test_evidence_yuz_kapaliyken_govdede_persons_yok():
    source = SimpleNamespace(fps=25.0, snapshot=lambda: [])
    w = EvidenceWriter(source, storage_dir="unused", api_base_url="http://x")
    w._http = _SahteHttp()
    w._write_job(_Job(episode=_kapanan_epizot([1]), frames=[], truncated=True, pose_samples=[]))
    assert "persons" not in w._http.bodies[0]


# --- pilot komutu ------------------------------------------------------------

def test_pilot_komutu_faces_yalniz_verilince():
    from scripts.run_pilot_cameras import build_run_command, default_faces
    ortak = dict(settings_url="http://x", settings_token="t", loop=True)
    assert "--faces" not in build_run_command(["a"], ["a.mp4"], 8001, **ortak)
    assert "--faces" in build_run_command(["a"], ["a.mp4"], 8001, faces=True, **ortak)
    assert isinstance(default_faces(), bool)


def test_default_faces_iki_model_de_varsa(monkeypatch, tmp_path):
    from scripts import run_pilot_cameras as rpc
    monkeypatch.setattr(rpc, "ROOT", tmp_path)
    assert not rpc.default_faces()
    (tmp_path / "models").mkdir()
    (tmp_path / "models" / rpc.FACE_MODEL_FILES[0]).write_bytes(b"x")
    assert not rpc.default_faces()
    (tmp_path / "models" / rpc.FACE_MODEL_FILES[1]).write_bytes(b"x")
    assert rpc.default_faces()


# --- galeri yoklamasi --------------------------------------------------------

def test_galeri_yoklamasi_hata_esigi_bozmaz():
    import httpx
    from vision.settings_client import SettingsClient
    ft = FaceTracker(SahteMotor(_emb(5)))
    c = SettingsClient("http://x", "cam", SimpleNamespace(), face_tracker=ft)
    c._http = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(404)))
    c._poll_gallery()
    assert c.gallery_failures == 1 and c.failures == 0 and ft._gallery == {}
    c._gallery_next = 0.0
    veri = [{"id": 3, "name": "Ali", "embeddings": [_emb(1).tolist()]}]
    c._http = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json=veri)))
    c._poll_gallery()
    assert list(ft._gallery) == [3] and c.gallery_loaded == 1
    c._poll_gallery()                                  # 30 sn dolmadi: istek yok
    assert c.gallery_loaded == 1


# --- gercek model (yoksa atlanir) --------------------------------------------

_MODELLER = (ROOT / face.DET_MODEL).is_file() and (ROOT / face.REC_MODEL).is_file()


@pytest.mark.skipif(not _MODELLER, reason="yuz modelleri models/ altinda yok")
def test_gercek_motor_yuzsuz_goruntude_none():
    eng = face.FaceEngine(ROOT / face.DET_MODEL, ROOT / face.REC_MODEL)
    assert eng.embed(np.full((200, 200, 3), 128, np.uint8)) is None
