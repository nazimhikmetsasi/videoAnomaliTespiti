"""Yuz tanima hatti (ASAMA15_PLAN.md SS3.2): YuNet bulur, SFace gomer, iz basina
en iyi TOP_K gomme galeriyle eslesir.

Ana dongu yalniz `FaceTracker.offer()` cagirir (hizli: aralik dolmadiysa ya da
kare ham degilse aninda doner, kirpim ana dongude alinir); gomme arka plan is
parcaciginda hesaplanir. Fotograf saklanmaz, yalniz gomme tutulur.
"""

from __future__ import annotations

import queue
import threading
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from vision.evidence import POSE_BUFFER_SEC
from vision.verify_image import DET_MODEL, canvas_to_frame, head_region

REC_MODEL = "models/face_recognition_sface_2021dec.onnx"

MIN_FACE_PX = 40          # ham karede yuz genisligi; alti "taninmayan"
DET_SCORE = 0.8
TOP_K = 5
SAMPLE_SEC = 0.5          # iz basina en sik yuz denemesi
FACE_KNOWN = 0.40         # ChokePoint, 25 kisi: 0,45 uzakta tanimayi %81 -> %67 dusuruyor (docs/DURUM.md B6)
FACE_UNSURE = 0.30
HEAD_FRAC = 0.35          # bas noktasi yoksa kutunun ust %35'i
HEAD_PAD = 0.30
MIN_CROP_PX = 16
QUEUE_MAX = 8


@dataclass
class FaceSample:
    emb: np.ndarray        # L2 normalize, 128
    quality: float
    face_px: int
    ts: float


def _unit(v: np.ndarray) -> np.ndarray:
    v = np.asarray(v, dtype=np.float32).reshape(-1)
    return v / max(float(np.linalg.norm(v)), 1e-9)


class FaceEngine:
    """YuNet + SFace; tek is parcaciginda calisir (OpenCV DNN GIL birakir)."""

    def __init__(self, det_path: str = DET_MODEL, rec_path: str = REC_MODEL) -> None:
        # OpenCV Windows'ta ASCII olmayan yolu ("Masaustu") acamiyor: bayt olarak
        # okuyup tampondan olusturulur.
        det, rec = (np.frombuffer(Path(p).read_bytes(), np.uint8) for p in (det_path, rec_path))
        self._det = cv2.FaceDetectorYN.create("onnx", det, np.empty(0, np.uint8),
                                              (320, 320), DET_SCORE, 0.3, 5000)
        self._rec = cv2.FaceRecognizerSF.create("onnx", rec, np.empty(0, np.uint8))

    def embed(self, head_bgr: np.ndarray) -> FaceSample | None:
        """Bas kirpimindaki en yuksek skorlu yuz; yuz_px < MIN_FACE_PX ise None.
        Kalite = yuz_px * keskinlik (hizali 112x112'de Laplacian varyansi)
        * cephe (goz-burun simetrisi, 0-1)."""
        h, w = head_bgr.shape[:2]
        self._det.setInputSize((w, h))
        _, faces = self._det.detect(head_bgr)
        if faces is None or len(faces) == 0:
            return None
        face = faces[int(np.argmax(faces[:, 14]))]
        face_px = int(face[2])
        if face_px < MIN_FACE_PX:
            return None
        aligned = self._rec.alignCrop(head_bgr, face[:-1])
        emb = _unit(self._rec.feature(aligned))
        sharp = float(cv2.Laplacian(cv2.cvtColor(aligned, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var())
        eye_d = max(float(np.hypot(face[4] - face[6], face[5] - face[7])), 1e-6)
        off = abs(float(face[8]) - (face[4] + face[6]) / 2) / eye_d
        frontal = float(np.clip(1.0 - 2.0 * off, 0.0, 1.0))
        return FaceSample(emb, face_px * sharp * frontal, face_px, 0.0)


def head_crop(raw: np.ndarray, canvas_bbox, kp) -> np.ndarray | None:
    """Letterbox kutusunu ham kareye cevirir (`verify_image.canvas_to_frame`),
    bas bolgesi = kutunun ust %35'i (bas noktalari varsa onlarin cevresi,
    `verify_image.head_region` ile ayni), %30 pay. Kopya doner."""
    hw = raw.shape[:2]
    bbox = canvas_to_frame(np.asarray(canvas_bbox, dtype=np.float64).reshape(2, 2), hw).reshape(4)
    kpf = None
    if kp is not None:
        kpf = np.array(kp, dtype=np.float64)
        kpf[:, :2] = canvas_to_frame(kpf[:, :2], hw)
    reg = head_region(kpf, bbox)
    if reg[0] == "daire":
        _, cx, cy, r = reg
        x1, y1, x2, y2 = cx - r, cy - r, cx + r, cy + r
    else:
        _, x1, y1, x2, _ = reg
        y2 = y1 + HEAD_FRAC * (bbox[3] - bbox[1])
    px, py = HEAD_PAD * (x2 - x1), HEAD_PAD * (y2 - y1)
    h, w = hw
    x1, y1 = max(0, int(x1 - px)), max(0, int(y1 - py))
    x2, y2 = min(w, int(x2 + px) + 1), min(h, int(y2 + py) + 1)
    if x2 - x1 < MIN_CROP_PX or y2 - y1 < MIN_CROP_PX:
        return None
    return raw[y1:y2, x1:x2].copy()


def match(emb_mean: np.ndarray, gallery: dict) -> tuple[int | None, str | None, float]:
    """Iz gommesi = en iyi k'nin ortalamasi (L2 normalize). Kisi skoru = o
    kisinin gommeleriyle en yuksek kosinus. En iyi kisi ve skoru; bos galeri
    (None, None, 0.0)."""
    best: tuple[int | None, str | None, float] = (None, None, 0.0)
    q = _unit(emb_mean)
    for pid, (name, embs) in gallery.items():
        e = np.asarray(embs, dtype=np.float32).reshape(-1, q.size)
        if not len(e):
            continue
        s = float((e @ q).max())
        if best[0] is None or s > best[2]:
            best = (pid, name, s)
    return best


def gallery_from_api(items: list[dict]) -> dict[int, tuple[str, np.ndarray]]:
    """API yaniti -> galeri (L2 normalize). Gommesi olmayan oge atlanir."""
    out: dict[int, tuple[str, np.ndarray]] = {}
    for it in items:
        embs = np.asarray(it.get("embeddings") or [], dtype=np.float32)
        if embs.ndim != 2 or not len(embs):
            continue
        norm = np.maximum(np.linalg.norm(embs, axis=1, keepdims=True), 1e-9)
        out[int(it["id"])] = (str(it.get("name", "")), embs / norm)
    return out


class FaceTracker:
    """Kamera+iz basina en iyi TOP_K ornek. Arka plan is parcacigi + sinirli
    kuyruk (doluysa dusur ve say). Ana dongu yalniz `offer()` cagirir."""

    def __init__(self, engine, sample_sec: float = SAMPLE_SEC) -> None:
        self.engine = engine
        self.sample_sec = sample_sec
        self._q: queue.Queue = queue.Queue(maxsize=QUEUE_MAX)
        self._lock = threading.Lock()
        self._last: dict[tuple[str, int], float] = {}
        self._samples: dict[tuple[str, int], list[FaceSample]] = {}
        self._gallery: dict = {}
        self._embedded: set[tuple[str, int]] = set()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.attempts = 0        # kuyruga giren yuz denemesi
        self.dropped = 0         # kuyruk dolu diye atilan
        self.no_face = 0         # yuz yok / cok kucuk
        self.errors = 0

    @property
    def tracks_embedded(self) -> int:
        return len(self._embedded)

    def start(self) -> None:
        self._thread = threading.Thread(target=self._loop, name="face", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Kuyruktaki isler bitince cikar."""
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=10.0)

    def set_gallery(self, gallery: dict[int, tuple[str, np.ndarray]]) -> None:
        """kisi_id -> (ad, gommeler NxD, L2 normalize). Atomik atama."""
        self._gallery = gallery

    def offer(self, camera_id: str, frame, tracks) -> None:
        raw = getattr(frame, "raw", None)
        if raw is None:
            return
        for t in tracks:
            key = (camera_id, t.track_id)
            if frame.ts - self._last.get(key, -1e18) < self.sample_sec:
                continue
            self._last[key] = frame.ts
            crop = head_crop(raw, t.bbox, t.keypoints)
            if crop is None:
                continue
            try:
                self._q.put_nowait((key, crop, frame.ts))
                self.attempts += 1
            except queue.Full:
                self.dropped += 1
        # Kaybolan izin ornekleri silinir (POSE_BUFFER_SEC sessizlik).
        stale = [k for k, ts in self._last.items() if frame.ts - ts > POSE_BUFFER_SEC]
        if stale:
            with self._lock:
                for k in stale:
                    self._last.pop(k, None)
                    self._samples.pop(k, None)

    def _loop(self) -> None:
        while True:
            try:
                key, crop, ts = self._q.get(timeout=0.2)
            except queue.Empty:
                if self._stop.is_set():
                    return
                continue
            try:
                s = self.engine.embed(crop)
            except Exception:  # noqa: BLE001
                self.errors += 1
                continue
            if s is None:
                self.no_face += 1
                continue
            s.ts = ts
            with self._lock:
                lst = self._samples.setdefault(key, [])
                lst.append(s)
                lst.sort(key=lambda x: -x.quality)
                del lst[TOP_K:]
                self._embedded.add(key)

    def identity(self, camera_id: str, track_id: int) -> dict:
        """{'durum', 'kisi_id', 'ad', 'skor', 'yuz_px', 'ornek'}; gomme yoksa
        durum 'taninmayan', skor None. Belirsiz taninmayan sayilir (bildirim
        tarafinda guvenli yon)."""
        with self._lock:
            lst = list(self._samples.get((camera_id, track_id), ()))
        out = {"durum": "taninmayan", "kisi_id": None, "ad": None, "skor": None,
               "yuz_px": None, "ornek": len(lst)}
        if not lst:
            return out
        out["yuz_px"] = max(s.face_px for s in lst)
        pid, name, score = match(np.mean([s.emb for s in lst], axis=0), self._gallery)
        if pid is None:
            return out
        out["skor"] = round(score, 4)
        if score >= FACE_KNOWN:
            out.update(durum="bilinen", kisi_id=pid, ad=name)
        elif score >= FACE_UNSURE:
            out.update(durum="belirsiz", kisi_id=pid, ad=name)
        return out

    def persons(self, camera_id: str, track_ids: list[int]) -> list[dict]:
        """Evidence govdesi `persons` ogeleri."""
        return [{"track_id": int(t), **self.identity(camera_id, int(t))} for t in track_ids]
