"""Model agirliklarini `models/` altina indirir.

Agirliklar `.gitignore`'da (`*.pt`, `*.onnx`) — depo klonlandiktan sonra bu
betik bir kez calistirilir.

    venv/Scripts/python.exe scripts/fetch_models.py

Neler iniyor:

- `yolo26s-pose.pt`   tek kamera varsayilani
- `yolo26n-pose.pt`   coklu kamera / dusuk butce yedegi
- `yolo26s-reid.onnx` gorunum (ReID) agi — YOLO26 end2end oldugu icin
  dedektorun bedava govde oznitelikleri BoT-SORT'a baglanamiyor
- `yolov8s-pose.pt`   ablation karsilastirmasi (tez tablosu)
- YuNet + SFace       yuz tanima (`--faces`), ~0,2 + ~37 MB

`--engine` ek olarak FP16 TensorRT motoru uretir (`pip install tensorrt-cu12`
gerekir; motor makineye ve TensorRT surumune baglidir):

    venv/Scripts/python.exe scripts/fetch_models.py --engine
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

MODELS = (
    "yolo26s-pose.pt",
    "yolo26n-pose.pt",
    "yolo26s-reid.onnx",
    "yolov8s-pose.pt",
)
# Yuz tanima (Asama 15): opencv_zoo, Apache 2.0. Ultralytics'in indiricisi
# bunlari bilmez, duz HTTP ile inerler.
FACE_MODELS = {
    "face_detection_yunet_2023mar.onnx":
        "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/"
        "face_detection_yunet_2023mar.onnx",
    "face_recognition_sface_2021dec.onnx":
        "https://github.com/opencv/opencv_zoo/raw/main/models/face_recognition_sface/"
        "face_recognition_sface_2021dec.onnx",
}
MODELS_DIR = Path(__file__).resolve().parent.parent / "models"


def build_engine(weights: Path = MODELS_DIR / "yolo26s-pose.pt", *, batch: int = 6) -> Path:
    """FP16 TensorRT motoru: models/yolo26s-pose.engine.
    Girdi (B, 3, 544, 960): hat 960x540 letterbox veriyor, 544'e tamamlanir."""
    try:
        import tensorrt  # noqa: F401
    except ImportError:
        # export'a girilmez: ultralytics eksik paketi kendisi kurmaya calisir.
        raise SystemExit("  HATA: tensorrt kurulu degil -- pip install tensorrt-cu12 gerekli")
    import shutil
    import tempfile

    from ultralytics import YOLO

    # TensorRT'nin ONNX ayristiricisi Windows'ta ASCII olmayan yolu acamiyor
    # ("Masaüstü" -> "Input file cannot be found"; olculdu). Disa aktarma
    # ASCII gecici dizinde yapilir, yalniz motor geri tasinir.
    weights = Path(weights)
    with tempfile.TemporaryDirectory(prefix="engine_") as tmp:
        src = Path(tmp) / weights.name
        shutil.copy2(weights, src)
        out = YOLO(str(src)).export(format="engine", half=True, imgsz=(544, 960),
                                    dynamic=True, batch=batch, device=0, simplify=False)
        target = weights.with_suffix(".engine")
        shutil.move(str(out), target)
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Model agirliklarini indirir")
    parser.add_argument("--engine", action="store_true",
                        help="yolo26s-pose.pt'den FP16 TensorRT motoru uret")
    args = parser.parse_args(argv)
    from ultralytics.utils.downloads import attempt_download_asset

    MODELS_DIR.mkdir(exist_ok=True)
    for name in MODELS:
        target = MODELS_DIR / name
        if target.exists():
            print(f"  [VAR]  {name}")
            continue
        # attempt_download_asset calisma dizinine yazar; oraya gecici olarak gecilir.
        attempt_download_asset(str(target))
        status = "[INDI]" if target.exists() else "[HATA]"
        print(f"  {status} {name}")

    import urllib.request
    for name, url in FACE_MODELS.items():
        target = MODELS_DIR / name
        if not target.exists():
            urllib.request.urlretrieve(url, target)
        print(f"  [{'VAR' if target.exists() else 'HATA'}]  {name}")

    missing = [n for n in (*MODELS, *FACE_MODELS) if not (MODELS_DIR / n).exists()]
    if missing:
        print(f"\n  inmeyen: {', '.join(missing)}")
        return 1
    total = len(MODELS) + len(FACE_MODELS)
    print(f"\n  {total}/{total} model hazir: {MODELS_DIR}")
    if args.engine:
        engine = build_engine()
        print(f"  motor hazir: {engine} ({engine.stat().st_size / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
