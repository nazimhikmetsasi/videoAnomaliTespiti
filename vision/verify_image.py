"""Dogrulama gorseli (ASAMA14_5_PLAN.md SS2.1): olayin uc karesi, yuzler
bulaniklastirilmis, yan yana serit.

Gizlilik kaynakta saglanir: Gemini'ye yalniz bu gorsel gider, bulaniklastirilmamis
kare hicbir zaman dis servise cikmaz. Pose ornekleri 960x540 letterbox uzayinda
tutulur; tampon karesi ise o uzayla ayni olcekte ya da ham kucuk kare olabilir,
bu yuzden once `canvas_to_frame` ile kare uzayina cevrilir.
"""

from __future__ import annotations

import math
from pathlib import Path

import cv2
import numpy as np

from vision.source import Frame
from vision.stages.preprocess import FRAME_H, FRAME_W, _scaled

DET_MODEL = "models/face_detection_yunet_2023mar.onnx"
LEFT_FACE_SCORE = 0.4              # acik kalan yuz aramasi: fazla ortmek zararsiz, tanimadan (0,8) gevsek
HEAD_KP = (0, 1, 2, 3, 4)          # COCO: burun, gozler, kulaklar
KP_MIN_CONF = 0.3
STRIP_H = 360                      # serit yuksekligi (px)
OFFSETS_SEC = (-1.0, 0.0, 1.0)     # en guclu anin oncesi / ani / sonrasi
SEP_W = 4                          # parcalar arasi siyah ayrac
MATCH_IDX = 3                      # ornek eslemede en cok +-3 kare
CROP_PAD = 0.25
MOSAIC = 8


def canvas_to_frame(xy: np.ndarray, frame_hw: tuple[int, int],
                    box: tuple[int, int] = (FRAME_W, FRAME_H)) -> np.ndarray:
    """Letterbox (960x540) koordinatini tampon karesine cevirir.
    scale/pad letterbox'in kendi yuvarlamasiyla (`preprocess._scaled`)."""
    h, w = frame_hw
    new_w, new_h, scale = _scaled(w, h, box[0], box[1])
    pad = np.array([(box[0] - new_w) // 2, (box[1] - new_h) // 2], dtype=np.float64)
    return (np.asarray(xy, dtype=np.float64) - pad) / scale


def head_region(kp: np.ndarray | None, bbox) -> tuple:
    """('daire', cx, cy, r) ya da ('dikdortgen', x1, y1, x2, y2).
    r = max(2 * bas noktalarinin en buyuk ikili uzakligi, 0.6 * omuz araligi,
    0.15 * kutunun uzun kenari, 8). Uzun kenar: yere dusen kiside kutu
    yuksekligi kuculur ama bas kuculmez; yakin kisi ve tek bas noktasinda
    (pilot `fall_01` dusme ani, yalniz kulak guvenilir) 0.10 bile basi
    kapatmadi. Daha cok ortmek gizlilikte dogru yondur."""
    x1, y1, x2, y2 = (float(v) for v in bbox)
    if kp is not None:
        k = np.asarray(kp, dtype=np.float64)
        pts = [k[i, :2] for i in HEAD_KP if i < len(k) and k[i, 2] >= KP_MIN_CONF]
        if pts:
            span = max((math.dist(a, b) for a in pts for b in pts), default=0.0)
            cx, cy = np.mean(pts, axis=0)
            # Omuz alt siniri: bas kadraj kenarinda / hareket bulanikken bas
            # noktalari birbirine yakin cikiyor, mozaik yuzun yalniz ortasini
            # kapatiyordu (pilot fall_01, dusme ani). Bas ~ omuz araliginin yarisi.
            shoulder = 0.0
            if len(k) > 6 and k[5, 2] >= KP_MIN_CONF and k[6, 2] >= KP_MIN_CONF:
                shoulder = 0.6 * math.dist(k[5, :2], k[6, :2])
            return ("daire", float(cx), float(cy),
                    max(2.0 * span, 0.15 * max(x2 - x1, y2 - y1), shoulder, 8.0))
    return ("dikdortgen", x1, y1, x2, y1 + 0.3 * (y2 - y1))


def _mosaic(image: np.ndarray, region: tuple) -> None:
    h, w = image.shape[:2]
    if region[0] == "daire":
        _, cx, cy, r = region
        x1, y1, x2, y2 = cx - r, cy - r, cx + r, cy + r
    else:
        _, x1, y1, x2, y2 = region
    x1, y1 = max(0, int(math.floor(x1))), max(0, int(math.floor(y1)))
    x2, y2 = min(w, int(math.ceil(x2))), min(h, int(math.ceil(y2)))
    if x2 <= x1 or y2 <= y1:
        return
    roi = image[y1:y2, x1:x2]
    small = cv2.resize(roi, (MOSAIC, MOSAIC), interpolation=cv2.INTER_LINEAR)
    big = cv2.resize(small, (x2 - x1, y2 - y1), interpolation=cv2.INTER_NEAREST)
    if region[0] == "daire":
        mask = np.zeros(roi.shape[:2], np.uint8)
        cv2.circle(mask, (int(round(cx - x1)), int(round(cy - y1))), int(math.ceil(r)), 255, -1)
        roi[mask > 0] = big[mask > 0]
    else:
        roi[:] = big


def blur_heads(image: np.ndarray, people: list[dict]) -> np.ndarray:
    """Her kisinin bas bolgesini mozaikler (8x8'e kucult, geri buyut);
    kopya doner. people: [{'bbox': [x1,y1,x2,y2], 'kp': [[x,y,c]*17] | None}],
    koordinatlar CERCEVE uzayinda."""
    out = image.copy()
    for p in people:
        _mosaic(out, head_region(p.get("kp"), p["bbox"]))
    return out


def _to_frame(s: dict, hw: tuple[int, int]) -> dict:
    bbox = canvas_to_frame(np.array(s["bbox"], dtype=np.float64).reshape(2, 2), hw).reshape(4)
    kp = None
    if s.get("kp") is not None:
        kp = np.array(s["kp"], dtype=np.float64)
        kp[:, :2] = canvas_to_frame(kp[:, :2], hw)
    return {"bbox": bbox, "kp": kp}


def _people_at(samples_by_track: dict[int, list[dict]], idx: int, hw: tuple[int, int]) -> dict[int, dict]:
    """Her iz icin idx'e en yakin (<= MATCH_IDX) ornek, kare uzayina cevrilmis."""
    out: dict[int, dict] = {}
    for tid, lst in samples_by_track.items():
        s = min(lst, key=lambda s: abs(s["idx"] - idx))
        if abs(s["idx"] - idx) > MATCH_IDX:
            continue
        out[tid] = _to_frame(s, hw)
    return out


def _gap_heads(samples_by_track: dict[int, list[dict]], idx: int, hw: tuple[int, int]) -> list[tuple]:
    """Izleyicinin o an kacirdigi kisiler (+-MATCH_IDX icinde ornek yok): bas
    bolgesi bosluktan onceki ve sonraki ornegin baslarini birlikte orten
    dikdortgendir. Tek yanda ornek varsa bolge kendi boyu kadar genisler:
    kisi o yerden uzaklasmis olabilir. Bu olmadan yuz ACIK gidiyordu
    (BEHAVE / GMDCSA-24, 14B B7)."""
    out: list[tuple] = []
    for lst in samples_by_track.values():
        if min(abs(s["idx"] - idx) for s in lst) <= MATCH_IDX:
            continue
        before = [s for s in lst if s["idx"] < idx]
        after = [s for s in lst if s["idx"] > idx]
        ends = ([max(before, key=lambda s: s["idx"])] if before else []) + \
               ([min(after, key=lambda s: s["idx"])] if after else [])
        boxes = []
        for p in (_to_frame(s, hw) for s in ends):
            r = head_region(p["kp"], p["bbox"])
            boxes.append(r[1:] if r[0] == "dikdortgen"
                         else (r[1] - r[3], r[2] - r[3], r[1] + r[3], r[2] + r[3]))
        x1, y1 = min(b[0] for b in boxes), min(b[1] for b in boxes)
        x2, y2 = max(b[2] for b in boxes), max(b[3] for b in boxes)
        pad = 0.5 * max(x2 - x1, y2 - y1) if len(boxes) == 1 else 0.0
        out.append(("dikdortgen", x1 - pad, y1 - pad, x2 + pad, y2 + pad))
    return out


def _fit_h(img: np.ndarray) -> np.ndarray:
    h, w = img.shape[:2]
    return cv2.resize(img, (max(1, round(w * STRIP_H / h)), STRIP_H), interpolation=cv2.INTER_AREA)


def _strip(parts: list[np.ndarray]) -> np.ndarray:
    sep = np.zeros((STRIP_H, SEP_W, 3), np.uint8)
    row: list[np.ndarray] = []
    for p in parts:
        if row:
            row.append(sep)
        row.append(_fit_h(p))
    return np.hstack(row)


def _cover_left_faces(strip: np.ndarray) -> np.ndarray:
    """Son katman: hic iz almamis kisinin (onu kapali, yeni girmis) yeri
    bilinmez, yuzu seritte aranip mozaiklenir (yerinde degistirir). Yuzler
    10-20 px oldugu icin 2 kat buyutulur. Model dosyasi yoksa atlanir."""
    if not Path(DET_MODEL).is_file():
        return strip
    h, w = strip.shape[:2]
    # Bayt olarak okunur: OpenCV Windows'ta ASCII olmayan yolu acamiyor. Kamera
    # basina ayri kanit is parcacigi var, dedektor paylasilmaz (dosya 230 KB).
    det = cv2.FaceDetectorYN.create("onnx", np.frombuffer(Path(DET_MODEL).read_bytes(), np.uint8),
                                    np.empty(0, np.uint8), (2 * w, 2 * h), LEFT_FACE_SCORE)
    _, faces = det.detect(cv2.resize(strip, (2 * w, 2 * h), interpolation=cv2.INTER_CUBIC))
    for f in faces if faces is not None else ():
        x, y, fw, fh = (float(v) / 2 for v in f[:4])
        _mosaic(strip, ("dikdortgen", x - 0.3 * fw, y - 0.3 * fh, x + 1.3 * fw, y + 1.3 * fh))
    return strip


def build_strips(frames: list[Frame], samples: list[dict], event_tracks: set[int],
                 best_wall_ts: float) -> tuple[np.ndarray, np.ndarray] | None:
    """(kirp, tam). OFFSETS_SEC anlarina en yakin uc tampon karesi; her karede
    o karenin idx'ine sahip (yoksa +-3 kare icindeki en yakin) TUM iz
    ornekleriyle baslar bulaniklastirilir; o an ornegi olmayan izlerin basi
    boslugun iki ucundan ortulur (`_gap_heads`), hic izi olmayan
    yuz son seritte aranir (`_cover_left_faces`). kirp: olayin izlerinin uc karedeki
    birlesik kutusu + %25 pay, uc karede AYNI cerceve (hareket gorunsun);
    tam: kare oldugu gibi. Ikisi de STRIP_H yuksekligine olceklenip yan yana,
    4 px siyah ayracla. Olayin izine ait hic ornek yoksa None (gorsel yok,
    dogrulama yok -- gizlilik once)."""
    if not frames or not any(s["track_id"] in event_tracks for s in samples):
        return None
    by_track: dict[int, list[dict]] = {}
    for s in samples:
        by_track.setdefault(s["track_id"], []).append(s)

    blurred: list[np.ndarray] = []
    boxes: list[np.ndarray] = []
    for off in OFFSETS_SEC:
        f = min(frames, key=lambda f: abs(f.ts - (best_wall_ts + off)))
        people = _people_at(by_track, f.idx, f.image.shape[:2])
        img = blur_heads(f.image, list(people.values()))
        for region in _gap_heads(by_track, f.idx, f.image.shape[:2]):
            _mosaic(img, region)
        blurred.append(img)
        boxes += [p["bbox"] for t, p in people.items() if t in event_tracks]
    if not boxes:
        return None

    h, w = blurred[0].shape[:2]
    b = np.array(boxes)
    x1, y1, x2, y2 = b[:, 0].min(), b[:, 1].min(), b[:, 2].max(), b[:, 3].max()
    px, py = CROP_PAD * (x2 - x1), CROP_PAD * (y2 - y1)
    cx1, cy1 = max(0, int(math.floor(x1 - px))), max(0, int(math.floor(y1 - py)))
    cx2, cy2 = min(w, int(math.ceil(x2 + px))), min(h, int(math.ceil(y2 + py)))
    if cx2 - cx1 < 2 or cy2 - cy1 < 2:
        return None
    crops = [im[cy1:cy2, cx1:cx2] for im in blurred]
    return _cover_left_faces(_strip(crops)), _cover_left_faces(_strip(blurred))
