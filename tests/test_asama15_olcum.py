"""Asama 15 yuz olcum aracinin saf yardimcilari (model / veri gerekmez).

    venv\\Scripts\\python.exe -m pytest tests/test_asama15_olcum.py -q
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval.face_eval import dist_summary, group_faces, make_pairs, percentile, rate  # noqa: E402


def test_gruplama_iki_kisi_sicrama_yok():
    # sol ve sag yuz yavasca kayar, genislik 60
    frames = [[(100 + 5 * i, 100, 60.0), (400 - 5 * i, 100, 60.0)] for i in range(5)]
    ids = group_faces(frames)
    assert {g for f in ids for g in f} == {0, 1}
    assert all(f[0] != f[1] for f in ids)
    assert [f[0] for f in ids] == [0] * 5


def test_gruplama_uzak_yuz_yeni_grup():
    assert group_faces([[(100, 100, 50.0)], [(500, 100, 50.0)]]) == [[0], [1]]


def test_cift_ayni_kare_farkli_grup_ve_klipler_arasi_yok():
    items = [{"clip": c, "frame": f, "group": g}
             for c in ("a", "b") for f in (0, 5) for g in (0, 1)]
    same, diff = make_pairs(items, cross_clip=False)
    assert all(items[x]["clip"] == items[y]["clip"] for x, y in same + diff)
    assert all(items[x]["group"] == items[y]["group"] and items[x]["frame"] != items[y]["frame"]
               for x, y in same)
    assert all(items[x]["frame"] == items[y]["frame"] and items[x]["group"] != items[y]["group"]
               for x, y in diff)
    assert len(same) == 4 and len(diff) == 4


def test_cift_pilot_klipler_arasi_farkli():
    items = [{"clip": c, "frame": 0, "group": 0} for c in ("a", "b", "b")]
    _, diff = make_pairs(items, cross_clip=True, cap=10)
    assert diff and all(items[x]["clip"] != items[y]["clip"] for x, y in diff)


def test_oran_ve_yuzdelik():
    assert rate(1, 4) == 0.25 and rate(0, 0) is None
    assert percentile([], 50) is None and percentile([1, 2, 3], 50) == 2
    d = dist_summary([40, 60, 80])
    assert (d["n"], d["min"], d["medyan"], d["max"]) == (3, 40, 60, 80)
