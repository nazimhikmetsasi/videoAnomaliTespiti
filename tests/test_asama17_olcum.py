"""Asama 17 olcum araci: saf bolumleme / sayim / dizi fonksiyonlari (GPU ve veri yok)."""

from types import SimpleNamespace

from eval.geometry_eval import (build_report, count_by_segment, min_ncc_series,
                                parse_segments, percentiles, segment_index,
                                state_string, zone_total)

B = (23.0, 52.0)


def cand(ts, typ):
    return SimpleNamespace(ts=ts, anomaly_type=typ)


def test_segment_index_sinirlari():
    assert [segment_index(t, B) for t in (0, 22.99, 23, 51.9, 52, 60)] == [0, 0, 1, 1, 2, 2]


def test_parse_segments():
    assert parse_segments("10, 20") == (10.0, 20.0)


def test_sayim_ve_benzersiz_saniye():
    cands = [cand(1.1, "RUN"), cand(1.6, "RUN"), cand(30.0, "ZONE_VIOLATION"),
             (30.5, "LOITERING"), cand(60.0, "FALL")]
    r = count_by_segment(cands, B)
    assert r["ev1"]["count"] == {"RUN": 2}
    assert r["ev1"]["seconds"] == {"RUN": 1}          # ayni saniye tek sayilir
    assert zone_total(r["disari"]["count"]) == 2      # cift (ts, tip) de kabul
    assert r["ev2"]["count"] == {"FALL": 1}
    assert zone_total(r["ev2"]["count"]) == 0


def test_durum_dizisi():
    samples = [(0.0, False), (0.5, False), (1.0, False), (1.5, True),
               (2.0, True), (3.2, False)]
    assert state_string(samples) == "EDDE"           # saniyenin son karesi


def test_ncc_dizisi():
    samples = [(0.0, 0.95), (0.5, 0.31), (1.0, None), (2.0, 0.84), (2.5, 0.91)]
    assert min_ncc_series(samples) == [0.3, None, 0.8]


def test_percentiles():
    assert percentiles([])["n"] == 0
    p = percentiles([1.0, 2.0, 3.0])
    assert p["median"] == 2.0 and p["n"] == 3


def test_rapor_uretir():
    on = {"cands": [(30.0, "RUN")], "states": "ED", "min_ncc": [0.9, 0.2], "away_sec": 1.0,
          "switches": 1, "t_measured": percentiles([0.1]), "t_idle": percentiles([0.01])}
    off = {"cands": [(30.0, "RUN"), (31.0, "ZONE_VIOLATION")], "duration": 2}
    data = {"clips": {"zone_01": {"off": off, "on": on},
                      "normal_01": {"off": {"cands": []}, "on": dict(on, cands=[])}}}
    text = build_report(data, B)
    assert "`ED`" in text and "zone_01" in text and "normal_01" in text
