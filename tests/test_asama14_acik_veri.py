"""Asama 14B: acik veri etiketlerinin cevrimi (eval/open_data.py)."""

import numpy as np

from eval.open_data import behave, caviar, dwells, gmdcsa_light, merge


def test_merge_kisa_boslugu_kapatir():
    assert merge([(5, 6), (0, 1), (1.4, 2)]) == [(0, 2), (5, 6)]


def test_dwell_yurume_sayilmaz_kisa_sapma_sayaci_bozmaz():
    dur = [(float(t), 100.0, 100.0, 50.0) for t in range(41)]
    assert dwells(dur) == [(0.0, 40.0)]
    sapma = [(t, 300.0 if 10 <= t <= 12 else x, y, h) for t, x, y, h in dur]
    assert dwells(sapma) == [(0.0, 40.0)]
    uzun = [(t, 300.0 if 10 <= t <= 20 else x, y, h) for t, x, y, h in dur]
    assert dwells(uzun) == []
    assert dwells([(float(t), 20.0 * t, 100.0, 50.0) for t in range(41)]) == []
    kopuk = [s for s in dur if not 15 <= s[0] <= 25]
    assert dwells(kopuk) == []


def test_behave_gruplari_birlestirir_ve_klibe_kaydirir():
    m = ("[0] [1] ;1100 ;1200 ;Fight\n[1] [0] ;1105 ;1225 ;Fight\n"
         "[2] ;1300 ;1350 ;RunTogether\n[2] ;1300 ;1350 ;Chase //(1)\n"
         "[3] ;1000 ;1500 ;InGroup\n[3] ;9000 ;9100 ;Fight\n")
    assert behave(m, 1000, 1000) == [
        {"type": "FIGHT", "start_sec": 4.0, "end_sec": 9.0},
        {"type": "RUN", "start_sec": 12.0, "end_sec": 14.0}]
    assert behave(m, 5000, 1000) is None        # etiketsiz klip, olaysiz klip degildir
    assert behave("[3] ;1000 ;1500 ;InGroup\n", 1000, 1000) == []


def test_caviar_kosu_ve_oyalanma(tmp_path):
    def obj(i, x, mov):
        return (f'<object id="{i}"><box xc="{x}" yc="50" w="20" h="40"/><hypothesislist><hypothesis>'
                f"<movement>{mov}</movement><role>walker</role></hypothesis></hypothesislist></object>")
    rows = "".join(
        f'<frame number="{k}"><objectlist>{obj(0, 100, "inactive")}'
        f'{obj(1, k, "running") if 250 <= k < 300 else ""}</objectlist></frame>'
        for k in range(0, 1001))
    f = tmp_path / "x1gt.xml"
    f.write_text(f'<dataset name="Deneme1cor">{rows}</dataset>', encoding="utf-8")
    name, events = caviar(f)
    assert name == "Deneme1cor"
    assert [(e["type"], e["start_sec"]) for e in events] == [("RUN", 10.0), ("LOITERING", 30.0)]


def test_gmdcsa_isik(tmp_path):
    f = tmp_path / "s4_fall.csv"
    f.write_text("File Name,Length,Time,Attire,Description\n01.mp4,04,Day (Lights On),x,a\n"
                 "02.mp4,02,Day (Lights Off),x,b\n03.mp4,06,Night,x,c\n04.mp4,06 sec,a. b\n",
                 encoding="utf-8")
    assert gmdcsa_light(f) == {"01": "light", "02": "dark", "03": "dark"}


# ------------------------------------------------------------- egitim kumesi
def _iz(boylar, en=40.0, fps=25.0) -> dict:
    n = len(boylar)
    bbox = np.array([[0.0, 0.0, en, h] for h in boylar], np.float32)
    return {"fps": np.float64(fps), "n_frames": np.int64(n), "frame": np.arange(n, dtype=np.int32),
            "track": np.ones(n, np.int32), "bbox": bbox, "kp": np.ones((n, 17, 3), np.float32),
            "has_pose": np.ones(n, bool), "event_frames": np.zeros(0, np.int32)}


def test_dusme_ani_izden_bulunur_yuruyus_normal_olur() -> None:
    from eval.open_train import split_fall
    fall, walk = split_fall(_iz([100.0] * 100 + [60.0] * 50))     # 4. sn'de alcaliyor
    assert fall["event_frames"].min() == 100 and len(fall["frame"]) == 150
    assert walk["frame"].max() < 100 - 12 and not walk["event_frames"].size
    # Hic alcalmayan kisi FALL vermez, tamami yuruyustur
    fall, walk = split_fall(_iz([100.0, 97.0] * 60))
    assert len(fall["frame"]) == 0 and len(walk["frame"]) == 120


def test_koridor_bolmesi_ayni_sahnenin_iki_kamerasini_ayirmaz() -> None:
    from eval.open_train import corridor_train
    stems = [s + k for s in ("A1", "A2", "B1", "B2") for k in ("cor", "front")]
    assert corridor_train(stems) == {"A1cor", "A1front", "B1cor", "B1front"}


def test_dogrulama_klibinin_yuruyusu_egitime_sizmaz(tmp_path) -> None:
    from eval.open_train import build
    from models.tcn import CLASSES
    for c in CLASSES:
        (tmp_path / "t" / c).mkdir(parents=True)
    (tmp_path / "ham").mkdir()
    for i in range(6):
        np.savez(tmp_path / "t" / "FALL" / f"casia_{i}.npz", **_iz([100.0] * 100 + [60.0] * 50))
    np.savez(tmp_path / "ham" / "zz_gmdcsa_s1_adl_01.npz", **_iz([100.0] * 80))
    build(tmp_path / "t", tmp_path / "ham", tmp_path / "b2")
    normal = {p.stem for p in (tmp_path / "b2" / "NORMAL").glob("*.npz")}
    assert normal == {"zz_gmdcsa_s1_adl_01", *(f"zz_yuruyus_casia_{i}" for i in (1, 2, 3, 4))}
    assert len(list((tmp_path / "b2" / "FALL").glob("*.npz"))) == 6
