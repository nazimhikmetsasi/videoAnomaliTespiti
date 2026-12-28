"""Acik veri kumelerinin etiketlerini `field_eval` bicimine cevirir (Asama 14B).

Saha cekimi yerine gecer. Klipler ve uretilen etiketler depo disinda durur
(varsayilan kok C:/veri/anomali); depoda yalniz bu donusturucu vardir.

    venv\\Scripts\\python.exe -m eval.open_data --root C:/veri/anomali
    venv\\Scripts\\python.exe -m eval.field_eval --clips C:/veri/anomali/behave --annotations C:/veri/anomali/etiket/behave --out logs/open_behave.json

- **CAVIAR** (elle cizilmis kutu + hareket etiketi). Koridor klipleri
  (`*cor`, `*front`) olculur. Lobi klipleri neredeyse tepeden bakan balik
  gozu kameradan: govde egimi orada dusme anlami tasimaz, ayri kumededir.
  LOITERING etiketi elle cizilmis kutulardan turetilir: kisi kendi boyu
  kadar alanin disina STALE_SEC'ten uzun cikmadan 30 sn kalmissa. Tanim
  kuralinkiyle aynidir; olculen sey tespit ve takibin bunu yakalayip
  yakalamadigidir, 30 sn esiginin dogrulugu degil.
- **BEHAVE** (`markup.txt`). Ayni olay grup basina ayri satirdir; tip basina
  birlestirilir. Uzun duran gruplar icin etiket yok, bu yuzden LOITERING
  bu kumede puanlanmaz (`score_types`).
- **GMDCSA-24**. Etiket klip duzeyindedir (dusme / gunluk hareket), dusme
  ani verilmez: FALL olayi klibin tamamidir. `light` alani karanlik
  cekimleri ayirir (gece ya da isik kapali).
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

from vision.stages.features import STALE_SEC

FPS = 25.0            # iki kume de 25 FPS
LOITER_SEC = 30.0
GAP_SEC = 0.5         # etiketteki kisa kopukluk ayni olaydir
MIN_SEC = 0.5         # daha kisa etiket parcasi olay sayilmaz

BEHAVE_TYPES = {"Fight": "FIGHT", "RunTogether": "RUN", "Chase": "RUN"}
_BEHAVE_ROW = re.compile(r";\s*(\d+)\s*;\s*(\d+)\s*;\s*([A-Za-z]+)")


def merge(spans: list[tuple[float, float]], gap: float = GAP_SEC) -> list[tuple[float, float]]:
    out: list[list[float]] = []
    for a, b in sorted(spans):
        if out and a - out[-1][1] <= gap:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [(a, b) for a, b in out]


def dwells(track: list[tuple[float, float, float, float]],
           min_sec: float = LOITER_SEC) -> list[tuple[float, float]]:
    """(sn, xc, yc, boy) listesinden min_sec'ten uzun yerinde kalislar."""
    out: list[tuple[float, float]] = []
    anchor = last_in = None
    prev_t = None

    def close() -> None:
        if anchor is not None and last_in - anchor[0] >= min_sec:
            out.append((anchor[0], last_in))

    for t, x, y, h in track:
        lost = prev_t is not None and t - prev_t > STALE_SEC
        inside = (anchor is not None
                  and ((x - anchor[1]) ** 2 + (y - anchor[2]) ** 2) ** 0.5 <= h)
        if anchor is None or lost or (not inside and t - last_in > STALE_SEC):
            close()
            anchor, last_in = (t, x, y), t
        elif inside:
            last_in = t
        prev_t = t
    close()
    return out


def _events(spans: dict[str, list[tuple[float, float]]]) -> list[dict]:
    return sorted(({"type": k, "start_sec": round(a, 2), "end_sec": round(b, 2)}
                   for k, v in spans.items() for a, b in merge(v) if b - a >= MIN_SEC),
                  key=lambda e: (e["start_sec"], e["type"]))


def caviar(xml: Path) -> tuple[str, list[dict]]:
    """CVML dosyasi -> (klip adi, olaylar)."""
    root = ET.parse(xml).getroot()
    tracks: dict[str, list] = defaultdict(list)
    frames: dict[tuple[str, str], list[float]] = defaultdict(list)
    for frame in root.iter("frame"):
        t = int(frame.get("number")) / FPS
        for obj in frame.iterfind("objectlist/object"):
            box, oid = obj.find("box"), obj.get("id")
            tracks[oid].append((t, *(float(box.get(k)) for k in ("xc", "yc", "h"))))
            if (obj.findtext(".//movement") or "").strip() == "running":
                frames["RUN", oid].append(t)
            if (obj.findtext(".//role") or "").strip() == "fighter":
                frames["FIGHT", oid].append(t)
    spans: dict[str, list] = defaultdict(list)
    for (kind, _), ts in frames.items():
        spans[kind] += merge([(t, t) for t in ts])
    for track in tracks.values():
        # Kural ilk adayi 30. saniyede uretir; olay o andan baslar.
        spans["LOITERING"] += [(a + LOITER_SEC, b + MIN_SEC) for a, b in dwells(track)]
    return root.get("name"), _events(spans)


def behave(markup: str, first: int, frames: int) -> list[dict] | None:
    """markup.txt satirlari -> [first, first + frames) icindeki olaylar.
    Klipte hic satir yoksa None: "olay yok" degil, "etiket yok"."""
    if not any(first <= int(m[1]) < first + frames for m in _BEHAVE_ROW.finditer(markup)):
        return None
    spans: dict[str, list] = defaultdict(list)
    for m in _BEHAVE_ROW.finditer(markup):
        a, b, kind = int(m[1]), int(m[2]), BEHAVE_TYPES.get(m[3])
        if kind and first <= a < first + frames and b > a:
            spans[kind].append(((a - first) / FPS, (b - first) / FPS))
    return _events(spans)


def gmdcsa_light(table: Path) -> dict[str, str]:
    """Klip no -> "dark" / "light"; 1. kisinin tablosunda bilgi yok."""
    rows = list(csv.reader(table.read_text(encoding="utf-8", errors="replace").splitlines()))[1:]
    out = {}
    for row in rows:
        when = row[2].lower() if len(row) > 4 else ""
        if when.startswith(("day", "night")):
            dark = when.startswith("night") or "off" in when
            out[Path(row[0].strip()).stem] = "dark" if dark else "light"
    return out


def write(out: Path, stem: str, video: Path, events: list[dict], **extra) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{stem}.json").write_text(
        json.dumps({"video": str(video), **extra, "events": events}, indent=1), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Acik veri etiketlerini cevirir")
    ap.add_argument("--root", default="C:/veri/anomali")
    root = Path(ap.parse_args(argv).root)
    count: dict[tuple[str, str], int] = defaultdict(int)

    def tally(group: str, events: list[dict]) -> None:
        count[group, "klip"] += 1
        for e in events:
            count[group, e["type"]] += 1

    clips = {p.stem: p for p in (root / "caviar").rglob("*.mpg")}
    seen: dict[str, list[dict]] = defaultdict(list)
    for xml in sorted((root / "caviar").rglob("*gt*.xml")):
        name, events = caviar(xml)
        if name not in clips:
            print(f"  UYARI: {xml.name}: '{name}' adli klip yok, atlandi")
            continue
        seen[name] += events          # Fight_OneManDown'in uc ayri etiket dosyasi var
    for name, events in seen.items():
        spans: dict[str, list] = defaultdict(list)
        for e in events:
            spans[e["type"]].append((e["start_sec"], e["end_sec"]))
        group = "caviar_koridor" if name.endswith(("cor", "front")) else "caviar_lobi"
        events = _events(spans)
        write(root / "etiket" / group, name, clips[name], events)
        tally(group, events)

    markup = (root / "behave" / "markup.txt").read_text(encoding="latin-1")
    for clip in sorted((root / "behave").glob("*.avi")):
        first, last = map(int, clip.stem.split("-"))
        events = behave(markup, first, last - first + 1)
        if events is None:
            (root / "etiket" / "behave" / f"{clip.stem}.json").unlink(missing_ok=True)
            print(f"  UYARI: {clip.name}: etiket yok, puanlanmaz")
            continue
        write(root / "etiket" / "behave", clip.stem, clip, events,
              score_types=["FALL", "FIGHT", "RUN"])
        tally("behave", events)

    import cv2
    for table in sorted((root / "gmdcsa24").glob("s*.csv")):
        light = gmdcsa_light(table)
        for clip in sorted((root / "gmdcsa24" / "klip").glob(f"{table.stem}_*.mp4")):
            cap = cv2.VideoCapture(str(clip))
            dur = cap.get(cv2.CAP_PROP_FRAME_COUNT) / (cap.get(cv2.CAP_PROP_FPS) or 30.0)
            cap.release()
            events = _events({"FALL": [(0.0, dur)]} if table.stem.endswith("fall") else {})
            write(root / "etiket" / "gmdcsa24", clip.stem, clip, events,
                  light=light.get(clip.stem.rsplit("_", 1)[1], "unknown"))
            tally("gmdcsa24", events)

    for (group, kind), n in sorted(count.items()):
        print(f"  {group:16}{kind:10}{n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
