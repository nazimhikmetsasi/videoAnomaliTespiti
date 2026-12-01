"""Asama 14.5 olcum araci: epizot etiketleme ve ozet sayimi (ag / veritabani yok)."""

from eval.verify_eval import label_episode, summarize

EVS = [{"type": "NORMAL", "start_sec": 0.0, "end_sec": 5.0},
       {"type": "FALL", "start_sec": 5.2, "end_sec": 6.8},
       {"type": "RUN", "start_sec": 10.0, "end_sec": 12.0}]


def test_tp_fp_ve_sinir():
    assert label_episode("FALL", 6.0, 20.0, EVS, None) == "tp"
    assert label_episode("FALL", 7.8, 20.0, EVS, None) == "tp"     # bitis + 1 sn
    assert label_episode("FALL", 7.81, 20.0, EVS, None) == "fp"
    assert label_episode("FALL", 4.2, 20.0, EVS, None) == "tp"     # baslangic - 1 sn
    assert label_episode("FALL", 4.19, 20.0, EVS, None) == "fp"
    assert label_episode("FIGHT", 6.0, 20.0, EVS, None) == "fp"    # tip uyusmuyor


def test_dongu_eval_end_ve_run_zone():
    assert label_episode("FALL", 3 * 20.0 + 6.0, 20.0, EVS, None) == "tp"
    assert label_episode("FALL", 6.0, 20.0, EVS, 5.0) is None
    assert label_episode("FALL", 40.0 + 6.0, 20.0, EVS, 5.0) is None
    assert label_episode("RUN_ZONE", 11.0, 20.0, EVS, None) == "tp"
    assert label_episode("RUN", 6.0, 20.0, EVS, None) == "fp"


def _r(gorsel, gt, karar, guven):
    return {"gorsel": gorsel, "gt": gt, "karar": karar, "guven": guven}


def test_ozet_iptal_ve_onem():
    rows = [_r("kirp", "fp", "hayir", 0.9), _r("kirp", "fp", "hayir", 0.5),
            _r("kirp", "tp", "hayir", 0.95), _r("kirp", "tp", "belirsiz", 0.6),
            _r("tam", "fp", "evet", 0.9), _r("tam", "tp", "hayir", 0.4)]
    t = summarize(rows, 0.8).splitlines()
    kirp2 = next(s for s in t if s.startswith("| kirp | 1 | 2 | 1 | 2 |"))
    tam2 = next(s for s in t if s.startswith("| tam | 0 | 1 | 0 | 1 |"))
    assert kirp2 and tam2
    assert "| kirp | 2 | 2 |" in t      # onem: hayir + belirsiz
    assert "| tam | 1 | 1 |" in t
