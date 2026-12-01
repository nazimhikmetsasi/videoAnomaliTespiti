"""Yuz tanima on olcumu (ASAMA15_PLAN.md SS6, madde 1-3).

Mevcut kliplerden yuz bulunabilirligi, kosinus dagilimi ve yuz boyutu taramasi.
Esigi DEGISTIRMEZ, yalniz raporlar.

    venv/Scripts/python.exe -m eval.face_eval --out logs/face15.json
    venv/Scripts/python.exe -m eval.face_eval --limit-bit 3 --every 15 --out logs/face15_deneme.json
    venv/Scripts/python.exe -m eval.face_eval --report logs/face15.json

Yontem: her klipten `--every` karede bir kare, `FaceEngine` dedektoruyle tum
yuzler. Klip ici kimlik grubu: ardisik orneklerde yuz merkezinin en yakin
eslesmesi (kutu genisliginin 1,0 kati icindeyse ayni grup, degilse yeni grup;
ayni karede iki yuz ayni gruba girmez). Ayni kisi = ayni grup, farkli kare;
farkli kisi = ayni karede iki grup (+ yalniz pilotta farkli klipler; BIT'te
ayni oyuncu birden cok klipte olabilir, klipler arasi cift YOK).
Gruplar yalniz bu olcum icindir: gercek kimlik etiketi yok.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from vision.face import (DET_MODEL, FACE_KNOWN, FACE_UNSURE, MIN_FACE_PX,  # noqa: E402
                         REC_MODEL, FaceEngine)

SIZES = (20, 30, 40, 50, 60, 80)
MIN_SWEEP_PX = 60          # boyut taramasina giren dogal yuz genisligi
MIN_GROUP = 3              # grup basina en az ornek (>= MIN_FACE_PX)
GROUP_DIST = 1.0           # ayni grup: merkez mesafesi < GROUP_DIST * genislik
REGION = 3.0               # yuz kutusunun kati kadar bolge kirpilir
PAIR_CAP = 300             # grup basina / toplam cift ust siniri
DATASETS = ("pilot", "bit", "casia", "urfd")


# --- saf yardimcilar (model gerektirmez) ---------------------------------------

def percentile(vals, q: float) -> float | None:
    return float(np.percentile(vals, q)) if len(vals) else None


def rate(num: int, den: int) -> float | None:
    return num / den if den else None


def dist_summary(vals) -> dict:
    """min / medyan / p90 / en buyuk; bos liste -> None'lar."""
    return {"n": len(vals), "min": percentile(vals, 0), "medyan": percentile(vals, 50),
            "p90": percentile(vals, 90), "max": percentile(vals, 100)}


def group_faces(frames: list[list[tuple[float, float, float]]]) -> list[list[int]]:
    """Kare basina (cx, cy, w) listesi -> ayni bicimde grup numaralari.
    Her yuz, son konumu en yakin ve mesafesi < GROUP_DIST * w olan, o karede
    henuz kullanilmamis gruba girer; yoksa yeni grup."""
    last: dict[int, tuple[float, float]] = {}
    out: list[list[int]] = []
    for faces in frames:
        used: set[int] = set()
        ids: list[int] = []
        for cx, cy, w in faces:
            best, bd = None, GROUP_DIST * w
            for g, (gx, gy) in last.items():
                d = float(np.hypot(cx - gx, cy - gy))
                if g not in used and d < bd:
                    best, bd = g, d
            if best is None:
                best = len(last)
            used.add(best)
            last[best] = (cx, cy)
            ids.append(best)
        out.append(ids)
    return out


def make_pairs(items: list[dict], cross_clip: bool = False, cap: int = PAIR_CAP,
               seed: int = 0) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
    """items: {clip, frame, group}. Indeks cifti dondurur: (ayni, farkli).
    Ayni = ayni klip + ayni grup + farkli kare (grup basina en cok `cap`).
    Farkli = ayni klip + ayni kare + farkli grup; cross_clip aciksa ek olarak
    farkli klipler (rastgele, en cok `cap`)."""
    rng = np.random.default_rng(seed)
    by_group: dict[tuple, list[int]] = defaultdict(list)
    by_frame: dict[tuple, list[int]] = defaultdict(list)
    for i, it in enumerate(items):
        by_group[(it["clip"], it["group"])].append(i)
        by_frame[(it["clip"], it["frame"])].append(i)
    same: list[tuple[int, int]] = []
    for idx in by_group.values():
        cand = [(a, b) for k, a in enumerate(idx) for b in idx[k + 1:]
                if items[a]["frame"] != items[b]["frame"]]
        if len(cand) > cap:
            cand = [cand[j] for j in rng.choice(len(cand), cap, replace=False)]
        same += cand
    diff = [(a, b) for idx in by_frame.values() for k, a in enumerate(idx)
            for b in idx[k + 1:] if items[a]["group"] != items[b]["group"]]
    if cross_clip:
        n = len(items)
        extra: set[tuple[int, int]] = set()
        for _ in range(cap * 20):
            if len(extra) >= cap or n < 2:
                break
            a, b = (int(x) for x in rng.integers(0, n, 2))
            if a != b and items[a]["clip"] != items[b]["clip"]:
                extra.add((min(a, b), max(a, b)))
        diff += sorted(extra)
    return same, diff


# --- model katmani -----------------------------------------------------------------

def _unit(v) -> np.ndarray:
    v = np.asarray(v, dtype=np.float32).reshape(-1)
    return v / max(float(np.linalg.norm(v)), 1e-9)


def detect_faces(engine: FaceEngine, img: np.ndarray) -> list[np.ndarray]:
    """Esik ustu tum yuzler (YuNet satirlari); `FaceEngine` dedektoru."""
    h, w = img.shape[:2]
    engine._det.setInputSize((w, h))
    _, faces = engine._det.detect(img)
    return [] if faces is None else list(faces)


def embed_face(engine: FaceEngine, img: np.ndarray, face: np.ndarray) -> np.ndarray:
    return _unit(engine._rec.feature(engine._rec.alignCrop(img, face[:-1])))


def region_of(img: np.ndarray, face: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Yuz cevresinde REGION katli bolge ve yuz satirinin bolgeye gore kopyasi."""
    x, y, w, h = (float(v) for v in face[:4])
    cx, cy, half = x + w / 2, y + h / 2, REGION * max(w, h) / 2
    x1, y1 = max(0, int(cx - half)), max(0, int(cy - half))
    x2, y2 = min(img.shape[1], int(cx + half)), min(img.shape[0], int(cy + half))
    f = face.copy()
    f[0] -= x1
    f[1] -= y1
    f[4:14:2] -= x1
    f[5:15:2] -= y1
    return img[y1:y2, x1:x2].copy(), f


def shrink_embed(engine: FaceEngine, region: np.ndarray, face: np.ndarray, target: int):
    """Bolgeyi yuz genisligi `target` olacak kadar kucultur, yeniden bulur ve
    gomer. Yuz bulunamazsa None. Beklenen konuma en yakin yuz alinir."""
    k = target / float(face[2])
    small = cv2.resize(region, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    found = detect_faces(engine, small)
    if not found:
        return None
    c = ((face[0] + face[2] / 2) * k, (face[1] + face[3] / 2) * k)
    best = min(found, key=lambda f: float(np.hypot(f[0] + f[2] / 2 - c[0], f[1] + f[3] / 2 - c[1])))
    return embed_face(engine, small, best)


def scan_clip(engine: FaceEngine, path: Path, every: int) -> dict:
    """Klipten ornek kareler: ornek = [{frame, group, w, emb, region, face}].
    Gruplar klip icindir. emb yalniz w >= MIN_FACE_PX, region yalniz
    w >= MIN_SWEEP_PX icin dolu."""
    cap = cv2.VideoCapture(str(path))
    frames: list[list[tuple[float, float, float]]] = []
    raws: list[tuple[int, np.ndarray, list[np.ndarray]]] = []
    i = sampled = 0
    while cap.grab():
        if i % every == 0:
            ok, img = cap.retrieve()
            if ok:
                sampled += 1
                faces = detect_faces(engine, img)
                if faces:
                    raws.append((i, img, faces))
                    frames.append([(f[0] + f[2] / 2, f[1] + f[3] / 2, float(f[2])) for f in faces])
        i += 1
    cap.release()
    out = []
    for (idx, img, faces), gids in zip(raws, group_faces(frames)):
        for f, g in zip(faces, gids):
            s = {"frame": idx, "group": g, "w": float(f[2]), "emb": None, "region": None, "face": None}
            if f[2] >= MIN_FACE_PX:
                s["emb"] = embed_face(engine, img, f)
            if f[2] >= MIN_SWEEP_PX:
                s["region"], s["face"] = region_of(img, f)
            out.append(s)
    return {"ornek_kare": sampled, "bulunan_kare": len(raws), "ornek": out}


def clip_list(root: Path, dataset: str, limit_bit: int, limit_other: int) -> list[Path]:
    if dataset == "pilot":
        return sorted((root / "data/pilot").glob("*.mp4"))
    pat = {"bit": "bitint_*.mp4", "casia": "casia_*.mp4", "urfd": "urfd_*.mp4"}[dataset]
    files = sorted((root / "data/train").glob("*/" + pat), key=lambda p: p.name)
    return files[: limit_bit if dataset == "bit" else limit_other]


def valid_groups(samples: list[dict]) -> dict[int, list[dict]]:
    """Grup -> >= MIN_FACE_PX ornekleri; MIN_GROUP'tan az olan gruplar atilir."""
    g: dict[int, list[dict]] = defaultdict(list)
    for s in samples:
        if s["emb"] is not None:
            g[s["group"]].append(s)
    return {k: v for k, v in g.items() if len(v) >= MIN_GROUP}


def evaluate(engine: FaceEngine, scans: dict[str, tuple[str, dict]], sizes) -> dict:
    """scans: klip adi -> (veri kumesi, scan_clip sonucu)."""
    avail = []
    for ds in DATASETS:
        sc = [r for d, r in scans.values() if d == ds]
        if not sc:
            continue
        avail.append({"veri": ds, "klip": len(sc), "ornek_kare": sum(r["ornek_kare"] for r in sc),
                      "yuz_bulunan_kare": sum(r["bulunan_kare"] for r in sc),
                      "yuz_px": dist_summary([s["w"] for r in sc for s in r["ornek"]])})

    # Gecerli gruplu ornekler ve ciftler.
    clips: dict[str, str] = {}
    items: list[dict] = []
    samples: list[dict] = []
    for name, (ds, r) in scans.items():
        clips[name] = ds
        for g, lst in valid_groups(r["ornek"]).items():
            for s in lst:
                s["klip"] = name
                items.append({"clip": name, "frame": s["frame"], "group": g})
                samples.append(s)
    pilot_idx = [k for k, it in enumerate(items) if clips[it["clip"]] == "pilot"]
    pset = set(pilot_idx)
    other_idx = [k for k in range(len(items)) if k not in pset]
    same: list[tuple[int, int]] = []
    diff: list[tuple[int, int]] = []
    for sel, cross in ((pilot_idx, True), (other_idx, False)):
        s_, d_ = make_pairs([items[k] for k in sel], cross_clip=cross)
        same += [(sel[a], sel[b]) for a, b in s_]
        diff += [(sel[a], sel[b]) for a, b in d_]
    same_c = [float(samples[a]["emb"] @ samples[b]["emb"]) for a, b in same]
    diff_c = [float(samples[a]["emb"] @ samples[b]["emb"]) for a, b in diff]
    natural = {"ayni_n": len(same_c), "farkli_n": len(diff_c),
               "ayni_medyan": percentile(same_c, 50), "ayni_p5": percentile(same_c, 5),
               "farkli_p95": percentile(diff_c, 95), "farkli_p99": percentile(diff_c, 99),
               "farkli_max": percentile(diff_c, 100)}
    thr = {"FACE_KNOWN": FACE_KNOWN, "FACE_UNSURE": FACE_UNSURE,
           "oneri_known_p99": natural["farkli_p99"], "oneri_unsure_p95": natural["farkli_p95"]}

    # Boyut taramasi: galeri = grubun dogal en buyuk 3 yuzunun ortalamasi.
    by_key: dict[tuple, list[dict]] = defaultdict(list)
    for s in samples:
        by_key[(s["klip"], s["group"])].append(s)
    gal: dict[tuple, np.ndarray] = {}
    gal_ids: set[int] = set()
    frame_groups: dict[tuple, list[tuple]] = defaultdict(list)
    for key, lst in by_key.items():
        top = sorted(lst, key=lambda s: -s["w"])[:3]
        gal[key] = _unit(np.mean([s["emb"] for s in top], axis=0))
        gal_ids |= {id(s) for s in top}
        for s in lst:
            frame_groups[(key[0], s["frame"])].append(key)
    queries = [s for s in samples if s["region"] is not None and id(s) not in gal_ids]
    sweep = []
    for size in sizes:
        att = found = 0
        same_s: list[float] = []
        diff_s: list[float] = []
        for s in queries:
            if size >= s["w"]:
                continue
            att += 1
            e = shrink_embed(engine, s["region"], s["face"], size)
            if e is None:
                continue
            found += 1
            own = (s["klip"], s["group"])
            same_s.append(float(e @ gal[own]))
            diff_s += [float(e @ gal[k]) for k in frame_groups[(s["klip"], s["frame"])] if k != own]
        row = {"s": size, "denenen": att, "bulunan": found, "bulma": rate(found, att),
               "ayni_n": len(same_s), "farkli_n": len(diff_s),
               "ayni_medyan": percentile(same_s, 50), "farkli_p95": percentile(diff_s, 95),
               "farkli_p99": percentile(diff_s, 99), "farkli_max": percentile(diff_s, 100)}
        for ad, t in (("known", FACE_KNOWN), ("unsure", FACE_UNSURE)):
            row[f"dogru_{ad}"] = rate(sum(v >= t for v in same_s), len(same_s))
            row[f"yanlis_{ad}"] = rate(sum(v >= t for v in diff_s), len(diff_s))
        sweep.append(row)

    return {"musait": avail, "dogal": natural, "esik": thr, "tarama": sweep,
            "meta": {"klip_sayilari": {d: sum(1 for v in clips.values() if v == d) for d in DATASETS},
                     "grup_sayilari": {n: len(valid_groups(r["ornek"])) for n, (_, r) in scans.items()},
                     "ayni_cift": len(same), "farkli_cift": len(diff),
                     "sorgu_ornek": len(queries)}}


# --- rapor -------------------------------------------------------------------------

def _f(v, nd: int = 3) -> str:
    return "-" if v is None else f"{v:.{nd}f}"


def render(res: dict) -> str:
    o = ["### 1. Yuz bulunabilirligi", "",
         "| veri | klip | ornek kare | yuzlu kare | yuz sayisi | px min | px medyan | px p90 |",
         "|---|---|---|---|---|---|---|---|"]
    for a in res["musait"]:
        d = a["yuz_px"]
        o.append(f"| {a['veri']} | {a['klip']} | {a['ornek_kare']} | {a['yuz_bulunan_kare']} | {d['n']} "
                 f"| {_f(d['min'], 0)} | {_f(d['medyan'], 0)} | {_f(d['p90'], 0)} |")
    n = res["dogal"]
    o += ["", f"### 2. Dogal boyut kosinus (yuz >= {MIN_FACE_PX} px)", "",
          "| ayni n | farkli n | ayni medyan | ayni p5 | farkli p95 | farkli p99 | farkli max |",
          "|---|---|---|---|---|---|---|",
          f"| {n['ayni_n']} | {n['farkli_n']} | {_f(n['ayni_medyan'])} | {_f(n['ayni_p5'])} "
          f"| {_f(n['farkli_p95'])} | {_f(n['farkli_p99'])} | {_f(n['farkli_max'])} |",
          "", "### 3. Esik onerisi (degistirilmedi)", "",
          "| sabit / oneri | deger |", "|---|---|"]
    t = res["esik"]
    o += [f"| FACE_KNOWN (mevcut) | {t['FACE_KNOWN']:.2f} |",
          f"| onerilen known = farkli p99 | {_f(t['oneri_known_p99'])} |",
          f"| FACE_UNSURE (mevcut) | {t['FACE_UNSURE']:.2f} |",
          f"| onerilen unsure = farkli p95 | {_f(t['oneri_unsure_p95'])} |",
          "", "### 4. Boyut taramasi (yuz genisligi s, galeri = dogal en buyuk 3)", "",
          "| s | denenen | bulma | ayni medyan | farkli p95 | farkli p99 | farkli max "
          "| known dogru | known yanlis | unsure dogru | unsure yanlis |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in res["tarama"]:
        o.append(f"| {r['s']} | {r['denenen']} | {_f(r['bulma'], 2)} | {_f(r['ayni_medyan'])} "
                 f"| {_f(r['farkli_p95'])} | {_f(r['farkli_p99'])} | {_f(r['farkli_max'])} "
                 f"| {_f(r['dogru_known'], 2)} | {_f(r['yanlis_known'], 3)} "
                 f"| {_f(r['dogru_unsure'], 2)} | {_f(r['yanlis_unsure'], 3)} |")
    m = res["meta"]
    o += ["", f"Cift: ayni {m['ayni_cift']}, farkli {m['farkli_cift']}; sorgu ornegi "
              f"{m['sorgu_ornek']}; klip {m['klip_sayilari']}"]
    return "\n".join(o)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data-root", default=".", help="data/ ve models/ klasorlerinin ustu")
    ap.add_argument("--every", type=int, default=5)
    ap.add_argument("--sizes", default=",".join(map(str, SIZES)))
    ap.add_argument("--limit-bit", type=int, default=60)
    ap.add_argument("--limit-other", type=int, default=10, help="casia / urfd klip siniri")
    ap.add_argument("--out", default=None)
    ap.add_argument("--report", default=None, help="olcmeden bu JSON'u ozetle")
    a = ap.parse_args(argv)

    if a.report:
        print(render(json.loads(Path(a.report).read_text(encoding="utf-8"))["sonuc"]))
        return 0

    root = Path(a.data_root)
    engine = FaceEngine(str(root / DET_MODEL), str(root / REC_MODEL))
    sizes = [int(x) for x in a.sizes.split(",") if x]
    scans: dict[str, tuple[str, dict]] = {}
    t0 = time.time()
    for ds in DATASETS:
        for p in clip_list(root, ds, a.limit_bit, a.limit_other):
            scans[f"{ds}/{p.name}"] = (ds, scan_clip(engine, p, a.every))
            print(f"[{time.time() - t0:6.1f}s] {ds}/{p.name}", file=sys.stderr, flush=True)
    res = evaluate(engine, scans, sizes)
    print(render(res))
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(
            {"argv": sys.argv[1:] if argv is None else argv, "sonuc": res},
            ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
