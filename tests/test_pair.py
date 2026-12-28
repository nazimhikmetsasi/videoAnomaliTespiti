"""Kavga cift modeli (models/pair.py) ve hakemle birlesimi. Agirlik gerekmez."""


import numpy as np
import pytest
import torch

from eval.pair_train import fit, surv_test
from models import pair
from models.pair import FEATURES, PairClassifier, pair_features
from test_arbiter import FakeRules, FakeTCN, _cand, _feat, _pair_windows
from vision.rules.arbiter import HybridArbiter
from vision.stages.features import TrackWindow

KAVGA = [0.02, 0.03, 0.05, 0.90]


def _hakem(puan: float, kural=(), tcn=KAVGA) -> HybridArbiter:
    return HybridArbiter(FakeRules(list(kural)), FakeTCN(tcn), min_conf=0.60, every_sec=0.0,
                         pair_classifier=lambda x: np.full(len(x), puan))


def test_oznitelik_kisi_sirasindan_bagimsiz() -> None:
    w = _pair_windows(150.0)
    w[1].frames[-1].limb_speed = 9.0
    w[1].frames[-3].keypoints[9, 0] = 480.0
    ab, ba = pair_features(w[1], w[2]), pair_features(w[2], w[1])
    assert ab.shape == (len(FEATURES),)
    np.testing.assert_allclose(ab, ba, rtol=1e-5)


def test_birlikte_az_gorulen_ciftte_oznitelik_yok() -> None:
    w = _pair_windows(150.0)
    kisa = TrackWindow(3)
    for i in range(40, 50):                    # 0,36 sn
        kisa.append(_feat(i, cx=600.0))
    assert pair_features(w[1], kisa) is None


def test_pozsuz_cift_puanlanir() -> None:
    w = _pair_windows(150.0)
    for f in w[2].frames:
        f.keypoints = None
    x = pair_features(w[1], w[2])
    assert np.isnan(x[pair.MASKED]).all() and np.isfinite(np.delete(x, range(15, 20))).all()


def test_cift_modeli_varken_tcn_fight_oyu_sayilmaz() -> None:
    assert _hakem(0.5)(_pair_windows(150.0)) == []


def test_cift_adayi_iki_izi_tasir() -> None:
    out = _hakem(0.9, tcn=[0.9, 0.03, 0.05, 0.02])(_pair_windows(150.0))
    assert [(c.anomaly_type, c.track_ids, c.decided_by) for c in out] == [("FIGHT", [1, 2], "model")]
    assert out[0].score == pytest.approx(0.9)


def test_uzak_cift_puanlanmaz() -> None:
    assert _hakem(0.9)(_pair_windows(400.0)) == []


def test_kural_ve_cift_modeli_tek_adayda_birlesir() -> None:
    out = _hakem(0.9, kural=[_cand("FIGHT", [2, 1])])(_pair_windows(150.0))
    assert [(c.decided_by, c.metrics["pair_conf"]) for c in out] == [("hybrid", pytest.approx(0.9))]


def test_model_onaylamazsa_kural_adayi_kalir() -> None:
    out = _hakem(0.1, kural=[_cand("FIGHT", [1, 2])])(_pair_windows(150.0))
    assert [c.decided_by for c in out] == ["rule"]


def test_diger_tipler_tcn_ile_surer() -> None:
    out = _hakem(0.1, tcn=[0.05, 0.90, 0.03, 0.02])(_pair_windows(150.0))
    assert {c.anomaly_type for c in out} == {"FALL"}


def test_egit_kaydet_yukle(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("eval.pair_train.STEPS", 60)
    rng = np.random.default_rng(0)
    y = np.repeat([0, 1], 60)
    x = rng.normal(size=(120, len(FEATURES))).astype(np.float32) + 3 * y[:, None]
    x[::7, 16] = np.nan
    klip = np.array([f"k{i // 6}" for i in range(120)])
    torch.save(fit(x, y, np.repeat("a", 120), klip), tmp_path / "pair.pt")
    p = PairClassifier(tmp_path / "pair.pt")(x)
    assert p[y == 1].min() > p[y == 0].max()


def test_baska_oznitelikle_egitilmis_agirlik_reddedilir(tmp_path) -> None:
    torch.save({"features": ["eski"], "nets": []}, tmp_path / "pair.pt")
    with pytest.raises(ValueError):
        PairClassifier(tmp_path / "pair.pt")


def test_agirlik_yoksa_karar_tcnde_kalir(monkeypatch, tmp_path, capsys) -> None:
    from vision import camera
    monkeypatch.setattr(pair.PairClassifier, "__init__",
                        lambda self: torch.load(tmp_path / "yok.pt"))
    assert camera._pair_classifier() is None
    assert "karar TCN'de" in capsys.readouterr().out


def test_ortak_klipli_kaynaklar_ayni_tarafta() -> None:
    liste = "\n".join(["http://a", "fi001: 0 - 1", "nofi001: 0 - 1", "http://b", "nofi001: 2 - 3",
                       "fi002: 0 - 1", "http://c", "fi003: 0 - 1", "http://d", "fi004: 0 - 1"])
    hepsi = {"fi001", "fi002", "fi003", "fi004", "nofi001"}
    # gruplar: {fi001, fi002, nofi001}, {fi003}, {fi004}, CamNet, Synopsis -> ucuncusu test
    assert surv_test(liste, hepsi) == {"fi004"}
