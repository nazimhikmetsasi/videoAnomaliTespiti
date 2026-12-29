"""Asama 10.5 oz kontrolu: uzun kosu ozetinin ilk saat / son saat ayrimi.

Kosu gerektirmez -- sentetik CSV ile olculur. Onemli olan ozetin CURUMEYI
dogru yerden okumasi: 8 saatlik kayitta "ilk saat" ve "son saat" farkli
satir kumeleridir, ortalama alinirsa sizinti gorunmez.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx  # noqa: E402
import pytest  # noqa: E402

from scripts import soak_test  # noqa: E402
from scripts.soak_test import FIELDS, report, sample  # noqa: E402


def _csv(tmp_path: Path, rows: list[dict]) -> Path:
    path = tmp_path / "soak.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    return path


def _row(dakika: float, **over) -> dict:
    row = {k: 0 for k in FIELDS}
    row.update(ts=f"t{dakika}", gecen_dk=dakika, kamera=4, fps_toplam=24.0,
               fps_min=5.8, infer_ms_ort=19.0, goru_rss_mb=2600.0,
               gpu_mb=2100.0, olay_sayisi=1000, storage_mb=50.0)
    row.update(over)
    return row


def test_ozet_ilk_ve_son_saati_ayirir(tmp_path, capsys) -> None:
    rows = ([_row(m, goru_rss_mb=2600.0) for m in (0, 30, 60)]
            + [_row(m, goru_rss_mb=2600.0) for m in (120, 240)]
            + [_row(m, goru_rss_mb=5200.0) for m in (420, 450, 480)])
    assert report(_csv(tmp_path, rows)) == 0
    out = capsys.readouterr().out
    assert "8.0 saat" in out
    # RSS ikiye katlandi: ozet bunu +%100 olarak GORMELI (ortalama alsaydi
    # sizinti seyrelir ve tabloda kaybolurdu).
    assert "+100.0%" in out


def test_tek_satirli_kayit_ozetlenmez(tmp_path, capsys) -> None:
    assert report(_csv(tmp_path, [_row(0)])) == 1
    assert "en az 2 satir" in capsys.readouterr().out


def test_aday_artip_olay_artmayan_kamera_uyarilir(tmp_path, capsys) -> None:
    rows = [_row(0, kamera_ozet="cam1:10:5;cam2:10:5"),
            _row(30, kamera_ozet="cam1:50:5;cam2:40:9;cam3:7:0")]
    assert report(_csv(tmp_path, rows)) == 0
    out = capsys.readouterr().out
    assert "UYARI: cam1 aday uretiyor, olay uretmiyor" in out
    assert "UYARI: cam2" not in out
    # cam3 gec basladi: ilk satirda yok, 0'dan sayilir, olay yok -> uyari
    assert "UYARI: cam3" in out


def test_eski_csv_sutunsuz_cokmez(tmp_path, capsys) -> None:
    path = tmp_path / "old.csv"
    fields = [f for f in FIELDS if f != "kamera_ozet"]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for m in (0, 30):
            writer.writerow({k: v for k, v in _row(m).items() if k in fields})
    assert report(path) == 0
    out = capsys.readouterr().out
    assert "UYARI" not in out and "olay sayisi" in out


def test_hata_yaniti_olcumu_cokertmez(tmp_path) -> None:
    """401 govdesi {"detail": ...}: onceden AttributeError ile 12. saatte
    betik kapaniyordu; ana dongu yalniz httpx.HTTPError yakalar."""
    http = httpx.Client(transport=httpx.MockTransport(
        lambda r: httpx.Response(401, json={"detail": "suresi gecmis"})))
    with pytest.raises(httpx.HTTPError):
        sample("http://x", http, tmp_path, 0.0)


def test_parcali_kosu_sureleri_toplar_curumeyi_en_uzun_parcada_olcer(tmp_path, capsys) -> None:
    rows = [_row(0, goru_rss_mb=9000.0, olay_sayisi=100, kamera_ozet="cam1:10:50"),
            _row(120, goru_rss_mb=9000.0, olay_sayisi=110, kamera_ozet="cam1:40:60"),
            # goru yeniden basladi: aday sayaci sifirdan, olaylar veritabaninda kaldi
            _row(0, goru_rss_mb=2000.0, olay_sayisi=110, kamera_ozet="cam1:0:60"),
            _row(300, goru_rss_mb=2500.0, olay_sayisi=120),
            _row(780, goru_rss_mb=3000.0, olay_sayisi=130, kamera_ozet="cam1:25:80")]
    assert report(_csv(tmp_path, rows)) == 0
    out = capsys.readouterr().out
    assert "15.0 saat, 2 parca" in out
    assert "13.0 saat" in out and "+50.0%" in out       # 2000 -> 3000, ilk parca karismadi
    assert "100 -> 130" in out
    assert out.split("cam1")[1].split()[:2] == ["55", "30"]     # (30+25) aday, (10+20) olay


def test_uyku_yeni_parca_acar(tmp_path, monkeypatch) -> None:
    """Bilgisayar 2 saat uyursa o sure kosuya sayilmaz."""
    clock = {"t": 0.0}
    naps = iter([60, 60, 7200, 60, 60])
    monkeypatch.setattr(soak_test.time, "time", lambda: clock["t"])
    monkeypatch.setattr(soak_test.time, "sleep",
                        lambda _s: clock.update(t=clock["t"] + next(naps, 60)))
    monkeypatch.setattr(soak_test, "load_env", lambda _p: {"ADMIN_PASSWORD": "x"})
    monkeypatch.setattr(soak_test, "login", lambda _b, _p: "jeton")
    monkeypatch.setattr(soak_test, "sample", lambda _b, _h, _s, started: _row(
        round((clock["t"] - started) / 60, 1)))
    path = tmp_path / "uyku.csv"
    monkeypatch.setattr(sys, "argv", ["soak_test.py", "--hours", "0.1", "--csv", str(path)])
    assert soak_test.main() == 0
    with path.open(encoding="utf-8") as handle:
        dk = [float(r["gecen_dk"]) for r in csv.DictReader(handle)]
    assert dk[:4] == [0.0, 1.0, 2.0, 0.0]
    assert max(dk) < 10
