"""RUN kurali: surekliligi olan yuksek yatay hiz (PLAN.md #4).

Son 0.36 sn'deki karelerin en az %60'inda esik asilmali (25 FPS'te 10
karede 6) -- suzulme sarti tek karelik dedektor sicramasini eler.

SS10.3: norm_speed (goruntu yatay hizi) ozne kamera eksenine dogru/kameradan
uzaklasarak hareket ederse veya kamera ozneyi takip ederse gozlemlenemez
(olculen tepe: run_01 0.41, mixed_01 1.04, police_run 1.77 -- esik 1.80,
sabit kamerada bile kil payi altinda). limb_speed medyani (adim ritmi) kamera
geometrisinden bagimsizdir; ikinci, bagimsiz tetikleyici olarak eklendi.
"""

from __future__ import annotations

import math
import statistics

from vision.rules.engine import Candidate, Thresholds
from vision.stages.features import EPS, TrackWindow
from vision.stages.ground import GROUND_SEC, RUN_MPS, WALK_MPS

SPEED_SEC = 0.36     # yer degistirme kaniti penceresi; 25 FPS'te 10 kare
MIN_HIT_RATIO = 0.6  # penceredeki karelerin esigi asmasi gereken orani; 25 FPS'te 6/10
# Adim kanitinin penceresi yer degistirme kanitininkinden UZUNDUR. Olculdu:
# 10 karelik (0.36 sn) medyanda yuruyusun tek adimlik sicramasi kosu bandina giriyor
# (NORMAL p95 1.28, gercek kosu 1.45 -- ayrisma yok), 50 karede yuruyus
# p95'i 1.00'a duserken kosu 1.46'da kaliyor. Bedeli: kosu 2 saniye once
# degil, 2 saniye sonra bildirilir.
GAIT_SEC = 1.96      # 25 FPS'te 50 kare
# limb_speed goruntudeki hizdir: govdenin kendi ilerlemesini de icerir, yandan
# hizli yuruyen esigi asiyordu (esik 1.50 -> 1.90, docs/DURUM.md B5). Kamera
# kosani takip ederse govde goruntude durur ve adim 1.90'a varmaz (run_01 1.66);
# o durumu ayak bileginin GOVDEYE GORE hizi yakalar (run_01 2.00, takip edilen
# yuruyen zone_01 0.94). 1.2-1.6 arasi her deger ayni olaylari verdi.
FOLLOW_ANKLE = 1.5


def slow_on_ground(window: TrackWindow) -> bool:
    """Zemin kalibrasyonu varsa: son GROUND_SEC'in ortanca hizi yuruyus bandinda mi?"""
    speeds = [f.ground_speed for f in window.covering(GROUND_SEC) or ()
              if f.ground_speed is not None]
    return bool(speeds) and statistics.median(speeds) < WALK_MPS


class RunRule:
    def check(self, window: TrackWindow, th: Thresholds) -> Candidate | None:
        recent = window.covering(SPEED_SEC)
        if recent is None or slow_on_ground(window):
            return None

        speeds = [f.norm_speed for f in recent]
        gait_window = window.covering(GAIT_SEC)
        hits = sum(1 for s in speeds if s >= th.run_norm_speed)
        # Medyan, tepe degil: tek karelik keypoint sicramasi yuruyuste de
        # gait_median'i sisirebilir (olculen fall_01 5.34 sn: limb_speed 3.26).
        gait_median = (statistics.median(f.limb_speed for f in gait_window)
                       if gait_window is not None else 0.0)
        ankle_median = (statistics.median(f.ankle_speed for f in gait_window)
                        if gait_window is not None else 0.0)
        ground_median = self._ground_median(window)
        if (hits < math.ceil(MIN_HIT_RATIO * len(recent) - EPS)
                and gait_median < th.run_gait_speed and ankle_median < FOLLOW_ANKLE
                and ground_median is None):
            return None

        median = statistics.median(speeds)
        last = window.last
        score = max(median / th.run_norm_speed, gait_median / th.run_gait_speed,
                    ankle_median / FOLLOW_ANKLE)
        metrics = {"norm_speed_median": median, "norm_speed_max": max(speeds),
                   "limb_speed_median": gait_median, "ankle_speed_median": ankle_median}
        if ground_median is not None:
            score = max(score, ground_median / RUN_MPS)
            metrics["ground_speed_median"] = ground_median
        return Candidate(
            anomaly_type="RUN",
            track_ids=[window.track_id],
            score=max(0.0, min(score, 1.0)),
            idx=last.idx,
            ts=last.ts,
            metrics=metrics,
            thresholds_used={"run_norm_speed": th.run_norm_speed, "run_gait_speed": th.run_gait_speed,
                             "run_ankle_speed": FOLLOW_ANKLE},
        )

    @staticmethod
    def _ground_median(window: TrackWindow) -> float | None:
        """Uc. yol: zemin kalibrasyonu varsa metre/sn. Son GROUND_SEC karelerinin
        >= %60'inda hiz RUN_MPS'i asmali; saglanirsa medyan, yoksa None."""
        frames = window.covering(GROUND_SEC)
        if frames is None:
            return None
        speeds = [f.ground_speed for f in frames]
        fast = [s for s in speeds if s is not None and s >= RUN_MPS]
        if len(fast) < math.ceil(MIN_HIT_RATIO * len(frames) - EPS):
            return None
        return statistics.median(fast)
