"""Yuz gomlemesi (Asama 15): OpenCV YuNet (bulma) + SFace (128 boyutlu gomme).

vision/face.py'nin kucuk bir kopyasi -- API imaji vision/'u icermez. Modeller
ortamdan: FACE_DET_MODEL, FACE_REC_MODEL (docker-compose: ./models:/models:ro).
Fotograf diske YAZILMAZ; yalniz L2 normalize gomme doner.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

import numpy as np

FACE_DET_MODEL = os.getenv("FACE_DET_MODEL", "/models/face_detection_yunet_2023mar.onnx")
FACE_REC_MODEL = os.getenv("FACE_REC_MODEL", "/models/face_recognition_sface_2021dec.onnx")

MAX_SIDE = 1280        # uzun kenar bunu asarsa kucultulur
DET_SCORE = 0.8
MIN_FACE_PX = 80       # kayit fotografinda yuz genisligi alt siniri


class ModelsMissing(RuntimeError):
    """Model dosyalari ya da OpenCV yok."""


class FaceRejected(ValueError):
    """Fotograf kullanilamaz (yuz yok, birden cok yuz, kucuk yuz, bozuk dosya)."""


@dataclass
class FaceEmbedding:
    emb: np.ndarray    # (128,) float32, L2 normalize
    face_px: int


class FaceEmbedder:
    def __init__(self, det_path: str = FACE_DET_MODEL, rec_path: str = FACE_REC_MODEL) -> None:
        try:
            import cv2
        except ImportError as exc:
            raise ModelsMissing("yuz modelleri yuklu degil (opencv yok)") from exc
        if not (os.path.isfile(det_path) and os.path.isfile(rec_path)):
            raise ModelsMissing("yuz modelleri yuklu degil")
        self._cv2 = cv2
        self._det = cv2.FaceDetectorYN.create(det_path, "", (320, 320), DET_SCORE, 0.3, 50)
        self._rec = cv2.FaceRecognizerSF.create(rec_path, "")

    def embed(self, data: bytes) -> FaceEmbedding:
        """Tek yuzlu fotograf -> gomme. Aksi halde FaceRejected."""
        cv2 = self._cv2
        img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            raise FaceRejected("fotograf okunamadi")
        h, w = img.shape[:2]
        scale = MAX_SIDE / max(h, w)
        if scale < 1.0:
            img = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
            h, w = img.shape[:2]
        self._det.setInputSize((w, h))
        _, faces = self._det.detect(img)
        if faces is None or len(faces) == 0:
            raise FaceRejected("yuz bulunamadi")
        if len(faces) > 1:
            raise FaceRejected("fotografta birden cok yuz var")
        face = faces[0]
        face_px = int(face[2])
        if face_px < MIN_FACE_PX:
            raise FaceRejected(f"yuz cok kucuk ({face_px} px, en az {MIN_FACE_PX})")
        emb = np.asarray(self._rec.feature(self._rec.alignCrop(img, face)), dtype=np.float32).reshape(-1)
        norm = float(np.linalg.norm(emb))
        if norm > 0:
            emb = emb / norm
        return FaceEmbedding(emb.astype(np.float32), face_px)


_embedder: FaceEmbedder | None = None


def get_embedder() -> FaceEmbedder:
    """Tembel tekil. Testler bagimliligi app.dependency_overrides ile degistirir."""
    global _embedder
    if _embedder is None:
        _embedder = FaceEmbedder()
    return _embedder
