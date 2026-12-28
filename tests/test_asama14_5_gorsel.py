"""Asama 14.5 V kismi: dogrulama gorseli (bulanik yuz, serit, kanit entegrasyonu).
Ag, GPU, veritabani yok.

Calistirma:
    venv\\Scripts\\python.exe -m pytest tests/test_asama14_5_gorsel.py -q
"""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from vision.evidence import EpisodeTracker, EvidenceWriter, _Job  # noqa: E402
from vision.rules.engine import Candidate  # noqa: E402
from vision.source import Frame  # noqa: E402
from vision.stages.preprocess import letterbox  # noqa: E402
from vision.verify_image import (  # noqa: E402
    SEP_W, STRIP_H, blur_heads, build_strips, canvas_to_frame, head_region,
)


def _kp(cx, cy, d=10.0, conf=0.9):
    """17 noktalik iskelet: yalniz bas noktalari (0-4) dolu."""
    kp = np.zeros((17, 3))
    for i, (dx, dy) in enumerate([(0, 0), (-d, -d), (d, -d), (-2 * d, 0), (2 * d, 0)]):
        kp[i] = (cx + dx, cy + dy, conf)
    return kp


def _noise(h, w, seed=0):
    return np.random.default_rng(seed).integers(0, 256, (h, w, 3), dtype=np.uint8)


def test_canvas_to_frame_portrait_and_small() -> None:
    # 304x540 kare: scale 1, yanlarda (960-304)//2 = 328 px dolgu.
    out = canvas_to_frame(np.array([[328.0, 0.0], [328 + 304.0, 540.0]]), (540, 304))
    assert np.allclose(out, [[0, 0], [304, 540]])
    # 640x360 kare: scale 1.5, dolgu yok.
    out = canvas_to_frame(np.array([[960.0, 540.0], [150.0, 75.0]]), (360, 640))
    assert np.allclose(out, [[640, 360], [100, 50]])


def test_canvas_to_frame_roundtrip_with_letterbox() -> None:
    # Letterbox'a verilen karede isaretli piksel, cevrilen koordinatta bulunmali.
    for h, w in ((540, 304), (360, 640), (1080, 1920)):
        img = np.zeros((h, w, 3), np.uint8)
        px, py = w // 2, h // 3
        img[py - 1:py + 2, px - 1:px + 2] = 255
        lb = letterbox(img)
        ys, xs = np.nonzero(lb[:, :, 0] > 128)
        cx, cy = xs.mean(), ys.mean()
        back = canvas_to_frame(np.array([cx, cy]), (h, w))
        assert abs(back[0] - px) < 2 and abs(back[1] - py) < 2, (h, w, back)


def test_head_region_with_and_without_keypoints() -> None:
    reg = head_region(_kp(100, 80), [60, 60, 140, 260])
    assert reg[0] == "daire" and abs(reg[1] - 100) < 5 and reg[3] >= 6
    low = np.zeros((17, 3))   # guven yok -> kutunun ustu
    reg = head_region(low, [60, 60, 140, 260])
    assert reg == ("dikdortgen", 60.0, 60.0, 140.0, 120.0)
    assert head_region(None, [0, 0, 10, 100])[0] == "dikdortgen"


def test_blur_heads_changes_head_only() -> None:
    img = _noise(360, 640)
    person = {"bbox": [90, 60, 190, 340], "kp": _kp(140, 90)}
    out = blur_heads(img, [person])
    assert out is not img and (img == _noise(360, 640)).all(), "girdi degismemeli"
    assert not (out[70:110, 120:160] == img[70:110, 120:160]).all()
    assert (out[200:, :] == img[200:, :]).all() and (out[:, 400:] == img[:, 400:]).all()


def _scene(n=3, h=360, w=640):
    """n kare (1 sn arayla duvar saati), iki kisi; letterbox-uzayi ornekleri."""
    sc = 1.5
    frames, samples = [], []
    for i in range(n):
        img = _noise(h, w, seed=i)
        frames.append(Frame(idx=i * 25, ts=100.0 + i, image=img))
        for tid, x in ((1, 150), (2, 450)):
            cx, cy = (x + 10 * i) * sc, 70 * sc
            samples.append({"track_id": tid, "idx": i * 25 + 1, "ts": float(i),
                            "bbox": [cx - 40, cy - 30, cx + 40, cy + 240],
                            "kp": _kp(cx, cy, d=8).tolist()})
    return frames, samples


def test_build_strips_two_strips_other_heads_blurred() -> None:
    frames, samples = _scene()
    res = build_strips(frames, samples, {1}, best_wall_ts=101.0)
    assert res is not None
    kirp, tam = res
    assert kirp.shape[0] == STRIP_H and tam.shape[0] == STRIP_H
    assert tam.shape[1] == 3 * round(640 * STRIP_H / 360) + 2 * SEP_W
    assert kirp.shape[1] < tam.shape[1]
    # Olayda olmayan 2 nolu izin basi da bulanik: tam serit ortanca parcasinda
    # (x=460,y=70 civari) gurultu yerine duz mozaik hucreleri var.
    part_w = round(640 * STRIP_H / 360)
    mid = tam[:, part_w + SEP_W: 2 * part_w + SEP_W]
    y0, x0 = int(70 * STRIP_H / 360), int(460 * STRIP_H / 360)
    head = mid[y0 - 6:y0 + 6, x0 - 6:x0 + 6]
    noise = mid[200:212, 20:32]
    def renk(a):
        return len(np.unique(a.reshape(-1, 3), axis=0))
    # Mozaik bolgesi birkac duz hucredir; gurultu bolgesinde neredeyse her piksel farkli.
    assert renk(head) < 0.3 * renk(noise)
    # Ayrac siyah.
    assert (tam[:, part_w:part_w + SEP_W] == 0).all()


def test_build_strips_blurs_head_when_tracker_missed_person() -> None:
    """Izleyici 2 nolu kisiyi orta karede kacirsa da basi ortulur."""
    frames, samples = _scene()
    mid_idx = min(frames, key=lambda f: abs(f.ts - 101.0)).idx
    for keep in (lambda s: abs(s["idx"] - mid_idx) > 8,      # iki yanda ornek var
                 lambda s: s["idx"] < mid_idx - 8):          # yalniz oncesi var
        kalan = [s for s in samples if s["track_id"] == 1 or keep(s)]
        assert any(s["track_id"] == 2 for s in kalan)
        _, tam = build_strips(frames, kalan, {1}, best_wall_ts=101.0)
        part_w = round(640 * STRIP_H / 360)
        mid = tam[:, part_w + SEP_W: 2 * part_w + SEP_W]
        y0, x0 = int(70 * STRIP_H / 360), int(460 * STRIP_H / 360)
        head, noise = mid[y0 - 6:y0 + 6, x0 - 6:x0 + 6], mid[200:212, 20:32]
        renk = lambda a: len(np.unique(a.reshape(-1, 3), axis=0))  # noqa: E731
        assert renk(head) < 0.3 * renk(noise)


def test_untracked_face_is_covered_in_final_strip(tmp_path, monkeypatch) -> None:
    """Hic iz almamis kisi: serit uzerinde bulunan yuz mozaiklenir."""
    from vision import verify_image as vi
    model = tmp_path / "yunet.onnx"
    model.write_bytes(b"x")
    monkeypatch.setattr(vi, "DET_MODEL", str(model))
    yuz = np.zeros((1, 15), np.float32)
    yuz[0, :4] = (200, 100, 40, 40)                          # 2x uzayda
    sahte = SimpleNamespace(detect=lambda im: (1, yuz))
    monkeypatch.setattr(vi.cv2, "FaceDetectorYN", SimpleNamespace(create=lambda *a: sahte))
    once = _noise(360, 640)
    son = vi._cover_left_faces(once.copy())
    assert not (son[50:70, 100:120] == once[50:70, 100:120]).all()
    assert (son[100:] == once[100:]).all() and (son[:, 200:] == once[:, 200:]).all()


def test_build_strips_none_without_event_track_samples() -> None:
    frames, samples = _scene()
    assert build_strips(frames, samples, {7}, 101.0) is None
    assert build_strips(frames, [], {1}, 101.0) is None
    assert build_strips([], samples, {1}, 101.0) is None


def test_build_strips_matches_nearest_idx_within_three() -> None:
    frames, samples = _scene()
    far = [dict(s, idx=s["idx"] + 10) for s in samples]   # +-3 disinda
    assert build_strips(frames, far, {1}, 101.0) is None


def _cand(track_ids, ts, score=0.5):
    return Candidate(anomaly_type="FALL", track_ids=track_ids, score=score,
                     idx=int(ts * 25), ts=ts, metrics={}, thresholds_used={})


def _writer(tmp_path, frames):
    source = SimpleNamespace(fps=25.0, snapshot=lambda: frames)
    w = EvidenceWriter(source, storage_dir=str(tmp_path))
    w._post_evidence = lambda *a, **k: None
    return w


def _episode(wall_ts=101.0):
    tr = EpisodeTracker(gap_sec=3.0, min_hits=1)
    for sc_ts in (0.0, 1.0, 2.0):
        tr.update("cam1", [_cand([1], sc_ts, score=0.9 if sc_ts == 1.0 else 0.3)],
                  now_ts=sc_ts, wall_ts=100.0 + sc_ts)
    return tr.update("cam1", [], now_ts=6.0)[0]


def test_close_episode_collects_all_tracks_around_best() -> None:
    from vision.evidence import _PoseBuffer
    w = _writer(Path("unused"), [])
    w._pose[("cam1", 1)] = _PoseBuffer()
    w._pose[("cam1", 2)] = _PoseBuffer()
    w._pose[("cam2", 3)] = _PoseBuffer()
    for t in (0.0, 1.0, 2.0, 5.0):
        for key in (("cam1", 1), ("cam1", 2), ("cam2", 3)):
            w._pose[key].add({"idx": int(t * 25), "ts": t, "bbox": [0, 0, 1, 1], "kp": None})
    ep = _episode()   # en guclu an sahne zamani 1.0
    got = w._collect_all_tracks("cam1", ep)
    assert {(s["track_id"], s["ts"]) for s in got} == {
        (tid, t) for tid in (1, 2) for t in (0.0, 1.0, 2.0)}


def test_write_job_writes_pair_and_survives_failure(tmp_path) -> None:
    frames, samples = _scene()
    w = _writer(tmp_path, frames)
    ep = _episode()
    w._write_job(_Job(ep, frames, False, [], samples))
    names = sorted(p.stem for p in (tmp_path / "frames").iterdir())
    stem = names[0]
    assert names == [stem, f"{stem}_vk", f"{stem}_vt"]
    assert w.verify_images == 1 and w.verify_image_failed == 0
    vt = cv2.imread(str(tmp_path / "frames" / f"{stem}_vt.jpg"))
    assert vt is not None and vt.shape[0] == STRIP_H

    # Olay izi ornegi yok -> dosya yazilmaz, sayac degismez.
    w2 = _writer(tmp_path / "b", frames)
    w2._write_job(_Job(ep, frames, False, [], []))
    assert not list((tmp_path / "b" / "frames").glob("*_v*.jpg"))
    assert w2.verify_images == 0 and w2.verify_image_failed == 0

    # Istisna kanit yazimini durdurmaz.
    w3 = _writer(tmp_path / "c", frames)
    bad = [dict(s, bbox=None) for s in samples]
    w3._write_job(_Job(ep, frames, False, [], bad))
    assert w3.verify_image_failed == 1 and "dogrulama gorseli" in w3.last_error
    assert w3.written_frames == 1
