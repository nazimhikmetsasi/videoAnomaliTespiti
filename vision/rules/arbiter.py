"""Asama 9.4: HybridArbiter — kural motoru + TCN modeli tek karar mercii.

`RuleEngine` ile AYNI imza (`__call__(windows) -> list[Candidate]`), boylece
`vision/run.py` tek satir degisir ve model yokken hicbir sey degismez.

Karar tablosu (docs/ASAMA9_PLAN.md SS9.4):

    model guveni < tcn_min_conf        -> yalnizca kural adaylari  (rule)
    model NORMAL disi + kural sessiz   -> HAREKET sarti + model    (model)
    model ve kural ayni tipte          -> tek aday, skor maksimum  (hybrid)
    ZONE_VIOLATION / LOITERING         -> her zaman kural          (rule)
    FIGHT                              -> cift modeli (models/pair.py) varsa
                                          karar onun; yoksa TCN + YAKINLIK

FIGHT'in ayri tutulmasi: model TEK izi siniflandirir, kavga ikili bir
olaydir. Bu yuzden modelin FIGHT oyu ancak iz YAKIN bir ciftin parcasiysa
aday uretir (`fight.close_pairs`).

Onceden model FIGHT'i tek basina HIC uretemiyordu; sart kuralin de ayni
tipte aday vermesiydi. Asama 11'de olculdu ki kuralin uzuv hizi sarti
FIGHT'i NORMAL'den ayirmiyor (0.5 ve ustu her esikte NORMAL orani daha
yuksek, en uzun ardisik seri 1 kare) -- yani calismayan bir kurala
baglanmak modelin FIGHT duyarliligini sifira cakiyordu (holdout F1: kural
0.12, model 0.00). Yakinlik sarti ise tutuyor. Ayrim buradan geliyor.

HAREKET sarti (2026-12-28, acik veri): model ayakta duran insanlara 0.9
ustu guvenle FALL/RUN/FIGHT diyor, yani guven esigi bunlari ayirmiyor.
Nedenlerinden biri egitim etiketi: CASIA dusme kliplerinin yuruyus kismi
da FALL sayilmis. Model tek basinayken penceredeki fiziksel hareket de
istenir. Kuralin da gordugu olaya dokunulmaz.

CIFT MODELI (2026-12-28): TCN karsidaki kisiyi gormedigi icin kavgayi
tokalasmadan ayiramiyordu. `pair_classifier` verilirse TCN'in FIGHT oyu
kullanilmaz; yakin her cift birlikte puanlanir ve aday iki izi de tasir.
"""

from __future__ import annotations

import itertools
import time

import numpy as np

from models.pair import pair_features
from models.tcn import resample
from vision.rules.engine import Candidate, RuleEngine
from vision.rules.fight import close_pairs, pair_proximity
from vision.rules.run import slow_on_ground
from vision.stages.features import EPS, TrackWindow

MODEL_TYPES = ("FALL", "RUN")     # model bunlari tek izle uretebilir
PAIR_TYPES = ("FIGHT",)           # bunlar icin ayrica YAKIN cift sarti aranir
RULE_ONLY = ("ZONE_VIOLATION", "LOITERING", "WRONG_DIRECTION")
# Ayar kumesinde (egitim izleri + GMDCSA kisi 1-2) secildi: Spark suzgecinden
# sonra gercek olay kaybi en az, yanlis en dusuk. FALL'da CASIA'nin acili
# kamerasinda 9 klipten 2'si, yandan kamerada (kisi izde hic alcalmiyor) 5'i duser.
MODEL_MIN_FALL_VY = 0.4   # penceredeki en yuksek asagi hiz, boy/sn (kural esigi 1.2)
# Uzuv hizinin pencere %90'ligi, boy/sn. FIGHT 0.8: kavga kliplerinin %93-100'u
# asiyor, koridorda yakin duran pencerelerin %20'si. Guven esigini yukseltmek
# yerine bu secildi: egitimde olmayan kumede guven 0.95 kavgayi 26'dan 8'e
# dusuruyor, 0.8 uzuv hizi 26'da birakiyor (docs/DURUM.md B3).
MODEL_MIN_LIMB = {"RUN": 0.4, "FIGHT": 0.8}
PAIR_MIN_CONF = 0.8       # cift modeli esigi; egitimden cikarilan kumelerde secildi (B4)
MODEL_EVERY_SEC = 0.2   # iki model kosusu arasi en az sure; 25 FPS'te 5 kare


def window_tensor(window: TrackWindow) -> np.ndarray | None:
    """TrackWindow -> (50, 53) zaman izgarasi (son kareden 1.96 sn geriye);
    iz o kadar eski degil, cok pozsuz ya da bbox'siz kare varsa None."""
    frames = list(window.frames)
    if any(f.bbox is None for f in frames):
        return None
    ts = np.array([f.ts for f in frames])
    bbox = np.array([f.bbox for f in frames], dtype=np.float64)
    kp = np.zeros((len(frames), 17, 3), dtype=np.float64)
    for i, f in enumerate(frames):
        if f.keypoints is not None:
            kp[i] = f.keypoints
    has_pose = np.array([f.keypoints is not None for f in frames])
    return resample(ts, bbox, kp, has_pose, t_end=window.last.ts)


def moved(window: TrackWindow, label: str) -> bool:
    """Penceredeki hareket modelin soyledigi tipe yetiyor mu?"""
    if label == "FALL":
        return max(f.norm_vy for f in window.frames) >= MODEL_MIN_FALL_VY
    if label == "RUN" and slow_on_ground(window):
        return False
    return float(np.percentile([f.limb_speed for f in window.frames], 90)) >= MODEL_MIN_LIMB[label]


class HybridArbiter:
    """`classifier=None` verilirse davranis birebir `RuleEngine`dir."""

    def __init__(self, engine: RuleEngine, classifier=None, *,
                 min_conf: float = 0.60, every_sec: float = MODEL_EVERY_SEC,
                 pair_classifier=None) -> None:
        self.engine = engine
        self.classifier = classifier
        self.pair_classifier = pair_classifier
        self.min_conf = min_conf
        self.every_sec = every_sec
        # Kare indeksi degil son kosunun ts'i: canlida atlanan kareler idx evresini
        # kaydirip modeli hic kosturmayabiliyordu.
        self._last_model_ts: float | None = None
        self.model_runs = 0          # vision/run.py raporu icin
        self.model_windows = 0
        self.model_ms: list[float] = []

    # RuleEngine ile ayni yuzey — run.py ve SettingsClient bunlara bakiyor.
    @property
    def thresholds(self):
        return self.engine.thresholds

    @thresholds.setter
    def thresholds(self, value) -> None:
        self.engine.thresholds = value

    @property
    def zones(self):
        return self.engine.zones

    @property
    def zones_suspended(self) -> bool:
        return self.engine.zones_suspended

    @zones_suspended.setter
    def zones_suspended(self, value: bool) -> None:
        self.engine.zones_suspended = value

    def set_zones(self, zones) -> None:
        self.engine.set_zones(zones)

    def __call__(self, windows: dict[int, TrackWindow]) -> list[Candidate]:
        candidates = self.engine(windows)
        if self.classifier is None or not windows:
            return candidates
        ts = next(iter(windows.values())).last.ts
        if self._last_model_ts is not None and ts - self._last_model_ts < self.every_sec - EPS:
            return candidates
        self._last_model_ts = ts
        verdicts = self._classify(windows)
        return self._merge(candidates, verdicts, windows)

    def _classify(self, windows: dict[int, TrackWindow]) -> dict[int, tuple[str, float]]:
        """Iz -> (sinif, olasilik). Tek toplu cagri; iz basina ayri cagri degil."""
        track_ids, tensors = [], []
        for track_id, window in windows.items():
            tensor = window_tensor(window)
            if tensor is not None:
                track_ids.append(track_id)
                tensors.append(tensor)
        if not tensors:
            return {}
        t0 = time.perf_counter()
        probs = self.classifier(np.stack(tensors))
        self.model_ms.append((time.perf_counter() - t0) * 1000)
        self.model_runs += 1
        self.model_windows += len(tensors)
        classes = self.classifier.classes
        return {track_id: (classes[int(row.argmax())], float(row.max()))
                for track_id, row in zip(track_ids, probs)}

    def _pair_scores(self, windows: dict[int, TrackWindow]) -> dict[tuple[int, int], float]:
        """Yakin cift -> kavga olasiligi (yalniz esigi gecenler)."""
        pairs, rows = [], []
        for a, b in itertools.combinations(windows.values(), 2):
            if pair_proximity(a, b) < self.thresholds.fight_proximity:
                x = pair_features(a, b)
                if x is not None:
                    pairs.append((min(a.track_id, b.track_id), max(a.track_id, b.track_id)))
                    rows.append(x)
        if not rows:
            return {}
        return {pair: float(p) for pair, p in zip(pairs, self.pair_classifier(np.stack(rows)))
                if p >= PAIR_MIN_CONF}

    def _merge(self, candidates: list[Candidate], verdicts: dict[int, tuple[str, float]],
               windows: dict[int, TrackWindow]) -> list[Candidate]:
        merged: list[Candidate] = []
        boosted: set[int] = set()
        by_pair = self.pair_classifier is not None
        fights = self._pair_scores(windows) if by_pair else {}
        for cand in candidates:
            if cand.anomaly_type in RULE_ONLY:
                merged.append(cand)
                continue
            if by_pair and cand.anomaly_type in PAIR_TYPES:
                conf = fights.pop(tuple(sorted(cand.track_ids)), 0.0)
                key, limit, agrees = "pair_conf", PAIR_MIN_CONF, []
            else:
                agrees = [tid for tid in cand.track_ids
                          if verdicts.get(tid, ("", 0.0))[0] == cand.anomaly_type
                          and verdicts[tid][1] >= self.min_conf]
                conf = max((verdicts[tid][1] for tid in agrees), default=0.0)
                key, limit = "tcn_conf", self.min_conf
            if conf:
                cand.decided_by = "hybrid"
                cand.score = max(cand.score, conf)
                cand.metrics = {**cand.metrics, key: conf}
                cand.thresholds_used = {**cand.thresholds_used,
                                        key.replace("_conf", "_min_conf"): limit}
                boosted.update(agrees)
            merged.append(cand)

        for pair, conf in fights.items():
            last = windows[pair[0]].last
            merged.append(Candidate(
                anomaly_type="FIGHT", track_ids=list(pair), score=conf, idx=last.idx, ts=last.ts,
                metrics={"pair_conf": conf}, thresholds_used={"pair_min_conf": PAIR_MIN_CONF},
                decided_by="model"))

        pairs = close_pairs(windows, self.thresholds) if verdicts and not by_pair else set()
        for track_id, (label, conf) in verdicts.items():
            if conf < self.min_conf or track_id in boosted:
                continue
            if label in PAIR_TYPES:
                if track_id not in pairs:
                    continue        # kavga ikili bir olaydir: yakin cift yoksa aday yok
            elif label not in MODEL_TYPES:
                continue
            if not moved(windows[track_id], label):
                continue
            last = windows[track_id].last
            merged.append(Candidate(
                anomaly_type=label,
                track_ids=[track_id],
                score=conf,
                idx=last.idx,
                ts=last.ts,
                metrics={"tcn_conf": conf},
                thresholds_used={"tcn_min_conf": self.min_conf},
                decided_by="model",
            ))
        return merged
