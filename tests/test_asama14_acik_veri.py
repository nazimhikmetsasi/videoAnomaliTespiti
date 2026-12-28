"""Asama 14B: acik veri etiketlerinin cevrimi (eval/open_data.py)."""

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
