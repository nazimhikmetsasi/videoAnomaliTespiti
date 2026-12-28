"""Asama 4 oz kontrolu - broker'siz, assert tabanli, GPU gerektirmez.

Calistirma:
    venv\\Scripts\\python.exe tests/test_publish.py

CandidatePublisher testi kasitli olarak ulasilamayan bir bootstrap kullanir
(localhost:1) -- "goru dongusu Kafka yuzunden durmaz" kuralinin
(ASAMA4_PLAN.md SS2) kosulabilir kanitidir: bu satirlara istisna firlamadan
ulasilmasinin kendisi testtir.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from stream.filters import MIN_SEC_DEFAULT_MAP, session_passes  # noqa: E402
from vision.publish import (  # noqa: E402
    CandidatePublisher, EventLimiter, candidate_to_dict, tick_due)
from vision.rules.engine import Candidate  # noqa: E402

DEFAULT_MIN_HITS = 2


def _cand(track_ids: list[int], ts: float = 1.0, zone_name: str | None = None) -> Candidate:
    return Candidate(anomaly_type="ZONE_VIOLATION", track_ids=track_ids, score=0.83,
                      idx=10, ts=ts, metrics={"norm_speed": 1.5},
                      thresholds_used={"run_norm_speed": 1.8}, zone_name=zone_name)


def test_candidate_to_dict_track_key_sorted() -> None:
    body = candidate_to_dict(_cand([7, 3]), "cam-1", epoch_base=1000.0)
    assert body["track_key"] == "3-7", body["track_key"]        # siralanmis, tireli
    assert body["event_time"] == 1001.0, body["event_time"]     # epoch_base + ts
    assert body["zone_name"] is None
    json.dumps(body)   # tum govde seri hale gelebilmeli


def test_event_time_explicit_wins_else_epoch_base_plus_ts() -> None:
    c = _cand([1], ts=1.0)
    c.event_time = 5000.5
    assert candidate_to_dict(c, "cam-1", epoch_base=1000.0)["event_time"] == 5000.5
    assert candidate_to_dict(_cand([1], ts=1.0), "cam-1", epoch_base=1000.0)["event_time"] == 1001.0


def test_tick_body_and_last_event_time() -> None:
    pub = CandidatePublisher("localhost:1", "cam-t", queue_max=10)
    sent: list[dict] = []
    pub._produce = sent.append
    pub.tick(1234.5)
    assert sent == [{
        "schema": 1, "camera_id": "cam-t", "anomaly_type": "_TICK",
        "track_key": "_tick", "track_ids": [], "score": 0.0, "idx": -1,
        "ts": 0.0, "event_time": 1234.5, "zone_name": None,
        "decided_by": "rule", "metrics": {}, "thresholds_used": {},
    }], sent
    assert pub._last_event_time == 1234.5


def test_tick_policy_counts() -> None:
    def run(tick_sec: float) -> int:
        last, n = None, 0
        for t in (0.0, 0.4, 1.1, 1.5, 2.2):
            if tick_due(last, t, tick_sec):
                last, n = t, n + 1
        return n
    assert run(1.0) == 3
    assert run(0.0) == 0


def _events(stamps, **kw) -> list[float]:
    """Kesintisiz aday akisi -> sinirlayici -> Spark suzgeci; oturum baslangiclari."""
    from eval.tcn_eval import session_filter
    limiter = EventLimiter()
    sent = [c for ts in stamps for c in limiter([_cand([1], ts=ts, **kw)])]
    ts = [c.ts for c in session_filter(sent)]
    return [t for i, t in enumerate(ts) if i == 0 or t - ts[i - 1] >= 3.0]


def test_limiter_olay_surerken_kapanir_ve_dakikada_bir_yinelenir() -> None:
    """Spark oturumu ancak sessizlikte yayinlar: bolgede 2 dk duran kisinin
    alarmi kisi cikinca geliyordu."""
    for fps in (25, 5):
        limiter = EventLimiter()
        sent = [c.ts for i in range(125 * fps) for c in limiter([_cand([1], ts=i / fps)])]
        first = [t for t in sent if t < 60]
        assert first[0] == 0 and 3.0 <= first[-1] < 3.3
        assert _events(i / fps for i in range(125 * fps)) == pytest.approx([0, 60, 120], abs=0.3)


def test_limiter_kisa_olaya_ve_yeniden_girise_dokunmaz() -> None:
    kisa = [i / 25 for i in range(50)]                         # 2 sn
    limiter = EventLimiter()
    assert [c.ts for ts in kisa for c in limiter([_cand([1], ts=ts)])] == kisa
    # 20 sn durdu, 4 sn cikti, geri girdi: ikinci giris 60 sn beklemeden ayri olay
    assert _events([i / 25 for i in range(500)] + [24 + i / 25 for i in range(100)]) == [0, 24]


def test_limiter_aralikli_baslangic_olayi_yutmaz() -> None:
    """Ilk adaylardan sonra 2,8 sn bosluk: gonderilen dizi yine 3 sn'yi bulmali."""
    assert _events([0, 0.1] + [2.9 + i / 25 for i in range(500)]) == [0]


def test_limiter_iz_ve_tipleri_ayri_tutar() -> None:
    limiter = EventLimiter()
    for i in range(250):
        limiter([_cand([1], ts=i / 25)])
    assert limiter([_cand([1], ts=10.0)]) == []
    assert len(limiter([_cand([2], ts=10.0)])) == 1


def test_panelden_uzun_min_sec_olayi_sonsuza_dek_elemez() -> None:
    from stream.filters import MAX_EVENT_SEC, session_passes
    assert session_passes(10, MAX_EVENT_SEC, "FIGHT", 2, {"FIGHT": 8.0})


def test_candidate_publisher_unreachable_broker_does_not_raise() -> None:
    pub = CandidatePublisher("localhost:1", "cam-test", queue_max=10)
    pub([_cand([1]), _cand([2])])   # istisna firlatmamali
    pub.close(eos=True, timeout=2.0)   # bu da firlatmamali
    assert isinstance(pub.last_error, str)
    assert pub.failed >= 0 and pub.queued >= 0


def test_session_passes_fall_vs_normal_run() -> None:
    # docs/ASAMA4_PLAN.md SS0: gercek FALL 2 aday / 0.04 sn -- gecmeli.
    assert session_passes(2, 0.04, "FALL", DEFAULT_MIN_HITS, MIN_SEC_DEFAULT_MAP)
    # normal_01'in sahte RUN'i: 11 aday / 0.44 sn -- run min_sec 1.0'i gecmez, elenmeli.
    assert not session_passes(11, 0.44, "RUN", DEFAULT_MIN_HITS, MIN_SEC_DEFAULT_MAP)
    # Tek kare gurultusu: hits=1 hicbir zaman gecmez.
    assert not session_passes(1, 5.0, "FALL", DEFAULT_MIN_HITS, MIN_SEC_DEFAULT_MAP)


def main() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failed = 0
    for test in tests:
        try:
            test()
            print(f"  [OK]   {test.__name__}")
        except AssertionError as exc:
            failed += 1
            print(f"  [HATA] {test.__name__}: {exc}")
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print(f"  [HATA] {test.__name__}: {type(exc).__name__}: {exc}")
    print(f"\n  {len(tests) - failed}/{len(tests)} gecti")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
