"""Asama 16 olcum araci (docs/ASAMA16_PLAN.md 1.3): hiz kosularini makine
durumuyla birlikte kaydeder.

Neden: ayni ayarla ardisik kosular 36 -> 11 FPS'e kayabildi (GPU'da acik oyun,
isil kisilma, arka plan sureclari). Sayi tek basina yetmez; kosunun yaninda
CPU gruplari, GPU durumu ve Windows islemci performansi da yazilir.

    venv/Scripts/python.exe -m eval.perf_probe preflight
    venv/Scripts/python.exe -m eval.perf_probe run --label A1 --out logs/perf16.jsonl \\
        --pilot fall_01,zone_01,police_run --bare --extra "--max-frames 1500"
    venv/Scripts/python.exe -m eval.perf_probe run --label T --out logs/perf16.jsonl -- python -c "print(1)"
    venv/Scripts/python.exe -m eval.perf_probe decode --source data/pilot/run_01.mp4 --hw --work old
    venv/Scripts/python.exe -m eval.perf_probe summary logs/perf16.jsonl --sentinel A

Islemci performans yuzdesi: Turkce Windows'ta `typeperf` Ingilizce sayac adini
kabul etmiyor; PDH `PdhAddEnglishCounterW` dil bagimsizdir, bu yuzden ctypes ile.
"""

from __future__ import annotations

import argparse
import ctypes
import json
import os
import re
import shlex
import statistics
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

import psutil

from scripts.run_pilot_cameras import (
    build_run_command, fetch_cameras, load_env_file, login, parse_cameras_arg,
    wants_loop, ws_port_for,
)

ROOT = Path(__file__).resolve().parent.parent
CPU_PERF_COUNTER = r"\Processor Information(_Total)\% Processor Performance"
DOCKER_EVERY_SEC = 10.0
SENTINEL_LIMIT = 0.10   # plan 1.2: nobetci degisimi bunu asarsa seri gecersiz

DOCKER_PREFIXES = ("vmmem", "com.docker.", "docker desktop", "wslservice", "wslhost")
BROWSER_PREFIXES = ("brave", "chrome", "msedge", "firefox")
HW_NAMES = {0: "yok", 1: "any", 2: "d3d11", 3: "vaapi", 4: "mfx"}


# --- saf ayristirma / gruplama ---------------------------------------------

def group_of(proc_name: str) -> str:
    """Surec adi -> grup. `goru` burada DEGIL, pid agacindan belirlenir."""
    name = proc_name.lower()
    if name.startswith(DOCKER_PREFIXES):
        return "docker"
    if name.startswith(BROWSER_PREFIXES):
        return "tarayici"
    return "diger"


def parse_docker_stats_line(line: str) -> tuple[str, float] | None:
    """`docker stats --format "{{json .}}"` satiri -> (ad, cekirdek). Bozuk satir None."""
    try:
        row = json.loads(line)
        return row["Name"], float(str(row["CPUPerc"]).strip().rstrip("%")) / 100.0
    except (ValueError, KeyError, TypeError):
        return None


def parse_gpu_line(line: str) -> dict | None:
    """`nvidia-smi --query-gpu=utilization.gpu,temperature.gpu,clocks.sm,power.draw` satiri."""
    try:
        util, temp, sm, power = [float(x) for x in line.split(",")[:4]]
    except ValueError:
        return None
    return {"util": util, "temp": temp, "sm_mhz": sm, "power_w": power}


_NUM = r"([\d.]+)"


def parse_report(text: str) -> dict:
    """Gorunun rapor metninden olculer. Bulunmayan alan None; hata atmaz.

    Cok kamerada her `GERCEK DONGU RAPORU - <ad>` bolumu ayri kameradir; tek
    kamerada baslikta ad yoktur. TOPLAM / TCN / dedektor / is parcacigi tablosu
    kameradan bagimsizdir.
    """
    def blank(name):
        return {"name": name, "fps": None, "infer_ms": None, "pre_ms": None,
                "loop_ms": None, "pace_lag": None, "hw": None}

    cams: list[dict] = []
    pre = cur = blank(None)   # basliksiz metin (sahte komut) icin yedek bolum
    for line in text.splitlines():
        m = re.match(r"\s*ASAMA 2 - GERCEK DONGU RAPORU(?:\s+-\s+(.+?))?\s*$", line)
        if m:
            cur = blank(m.group(1))
            cams.append(cur)
            continue
        for key, pat in (("fps", rf"gercek FPS\s*:\s*{_NUM}"),
                         ("pace_lag", rf"pace_lag\s*:\s*{_NUM}"),
                         ("infer_ms", rf"cikarim\s+{_NUM}\s+{_NUM}"),
                         ("pre_ms", rf"on isleme\s+{_NUM}\s+{_NUM}"),
                         ("loop_ms", rf"dongu toplam\s+{_NUM}\s+{_NUM}")):
            m = re.match(r"\s*" + pat, line)
            if m and cur[key] is None:
                cur[key] = float(m.group(1))
        m = re.match(r"\s*donanimla cozme\s*:\s*(\S.*?)\s*$", line)
        if m and cur["hw"] is None:
            cur["hw"] = m.group(1)

    if not cams and any(v is not None for k, v in pre.items() if k != "name"):
        cams.append(pre)
    total = re.search(rf"TOPLAM:\s*(\d+) kamera,\s*{_NUM} FPS", text)
    det = re.search(r"^\s*dedektor:\s*(.+?)\s*$", text, re.M)
    threads: list[dict] = []
    in_table = False
    for line in text.splitlines():
        if "IS PARCACIGI CPU" in line:
            in_table = True
            continue
        if not in_table:
            continue
        m = re.match(rf"\s+(\S.*?)\s+{_NUM}\s+{_NUM}\s*$", line)
        if m:
            threads.append({"ad": m.group(1), "cpu_sn": float(m.group(2)),
                            "cekirdek": float(m.group(3))})
        elif line.strip():
            break
    return {
        "cams": cams,
        "total_fps": float(total.group(2)) if total else None,
        "tcn": "TCN hakemi acik" in text,
        "detector": det.group(1) if det else None,
        "threads": threads or None,
    }


def build_pilot_command(cams: list[tuple[int, str, str, str]], names: list[str], *,
                        settings_url: str, token: str, bare: bool = False,
                        extra: str = "", code_root: Path | None = None) -> list[str]:
    """--pilot komutu: dagitimdaki komutun aynisi (`build_run_command`); `bare`
    yalniz --source/--camera-id/--rules/--loop birakir (WS, Kafka, kanit, esik,
    kalp atisi yok). `code_root` verilirse `-m vision.run` yerine kod kokunu
    en one alan `-c` sarmalayici: `-m` calisma dizinini one koyar, ana dizinin
    kodu kazanirdi."""
    by_name = {n: (cid, src, stype) for cid, n, src, stype in cams}
    sources = [by_name[n][1] for n in names]
    loop = any(wants_loop(by_name[n][2], True) for n in names)
    if bare:
        cmd = [sys.executable, "-u", "-m", "vision.run",
               "--source", ",".join(sources), "--camera-id", ",".join(names), "--rules"]
        if loop:
            cmd.append("--loop")
    else:
        cmd = build_run_command(names, sources, ws_port_for(by_name[names[0]][0]),
                                settings_url=settings_url, settings_token=token, loop=loop)
    if code_root is not None:
        i = cmd.index("-m")
        snippet = (f"import sys, runpy; sys.path.insert(0, {str(code_root)!r}); "
                   "sys.argv=['vision.run']+sys.argv[1:]; "
                   "runpy.run_module('vision.run', run_name='__main__')")
        cmd = cmd[:i] + ["-c", snippet] + cmd[i + 2:]
    return cmd + (shlex.split(extra) if extra else [])


def label_group(label: str) -> str:
    """Etiketin YALNIZ son rakami atilir: A1 -> A, C01 -> C0 (nabiz kosulu C'den
    ayri kalir; plandaki 'sondaki rakamlar' okunusu C01'i C'ye katardi)."""
    return label[:-1] if label and label[-1].isdigit() else label


def summarize(rows: list[dict], sentinel: str | None = None) -> list[str]:
    """JSONL satirlari -> tablo + grup ozeti + nobetci kurali (plan 1.2)."""
    f = lambda v, nd=1: "-" if v is None else f"{v:.{nd}f}"
    out = [f"{'etiket':<10}{'FPS':>7}{'cik ms':>8}{'dongu ms':>9}{'pace':>6}"
           f"{'cpu':>6}{'goru':>6}{'dock':>6}{'gpuC':>6}{'smMHz':>7}{'cpu%':>6}  tcn"]
    groups: dict[str, list[float]] = {}
    for r in rows:
        cpu, gpu = r.get("cpu") or {}, r.get("gpu") or {}
        first = lambda k: (r.get(k) or [None])[0]
        out.append(f"{r['label']:<10}{f(r.get('fps_total')):>7}{f(first('infer_ms_med')):>8}"
                   f"{f(first('loop_ms_med')):>9}{f(first('pace_lag'), 2):>6}"
                   f"{f(cpu.get('total_cores')):>6}{f(cpu.get('goru')):>6}{f(cpu.get('docker')):>6}"
                   f"{f(gpu.get('temp_mean'), 0):>6}{f(gpu.get('sm_mhz'), 0):>7}"
                   f"{f(r.get('cpu_perf_pct'), 0):>6}  {'T' if r.get('tcn') else '-'}")
        if r.get("fps_total") is not None:
            groups.setdefault(label_group(r["label"]), []).append(r["fps_total"])
    out.append("")
    for g, v in groups.items():
        out.append(f"  grup {g:<8} n={len(v)}  ortalama {statistics.mean(v):.1f}  "
                   f"en dusuk {min(v):.1f}  en yuksek {max(v):.1f}")
    if sentinel is not None:
        v = groups.get(sentinel, [])
        if len(v) < 2:
            out.append(f"  nobetci {sentinel}: en az 2 kosu gerekir (var: {len(v)})")
        else:
            change = (v[-1] - v[0]) / v[0]
            verdict = ("SERI GECERSIZ (mutlak sayi degil, yalniz yan yana farklar yorumlanir)"
                       if abs(change) > SENTINEL_LIMIT else "seri gecerli")
            out.append(f"  nobetci {sentinel}: ilk {v[0]:.1f} -> son {v[-1]:.1f}  "
                       f"degisim {change * 100:+.1f}%  {verdict}")
    return out


# --- makine olculeri --------------------------------------------------------

class CpuPerf:
    """Windows `% Processor Performance` (100 alti = kisilma, ustu = turbo).
    Sorgu bir kez acilir; oran sayaci icin iki toplama gerekir."""

    def __init__(self) -> None:
        self.query = ctypes.c_void_p()
        self.counter = ctypes.c_void_p()
        self.ok = False
        if sys.platform != "win32":
            return
        try:
            pdh = ctypes.windll.pdh
            if pdh.PdhOpenQueryW(None, 0, ctypes.byref(self.query)) != 0 or \
               pdh.PdhAddEnglishCounterW(self.query, CPU_PERF_COUNTER, 0,
                                         ctypes.byref(self.counter)) != 0:
                raise OSError("PDH sayaci acilamadi")
            pdh.PdhCollectQueryData(self.query)
            self.ok = True
        except (OSError, AttributeError) as exc:
            print(f"  UYARI: islemci performans yuzdesi okunamiyor ({exc})")

    def read(self) -> float | None:
        if not self.ok:
            return None

        class _Val(ctypes.Structure):
            _fields_ = [("status", ctypes.c_ulong), ("double", ctypes.c_double)]

        pdh = ctypes.windll.pdh
        val = _Val()
        if pdh.PdhCollectQueryData(self.query) != 0 or \
           pdh.PdhGetFormattedCounterValue(self.counter, 0x200, None, ctypes.byref(val)) != 0 \
           or val.status != 0:
            return None
        return val.double

    def close(self) -> None:
        if self.ok:
            ctypes.windll.pdh.PdhCloseQuery(self.query)
            self.ok = False


def query_gpu() -> dict | None:
    try:
        res = subprocess.run(
            ["nvidia-smi", "--query-gpu=utilization.gpu,temperature.gpu,clocks.sm,power.draw",
             "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    lines = res.stdout.strip().splitlines()
    return parse_gpu_line(lines[0]) if res.returncode == 0 and lines else None


def query_docker_stats() -> dict[str, float] | None:
    """Yavas (~2 sn): cagiran ayri is parcacigindan kullanir."""
    try:
        res = subprocess.run(["docker", "stats", "--no-stream", "--format", "{{json .}}"],
                             capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    if res.returncode != 0:
        return None
    rows = [parse_docker_stats_line(ln) for ln in res.stdout.splitlines() if ln.strip()]
    return {n: c for n, c in (r for r in rows if r)}


class ProcSampler:
    """Surec CPU'su, grup basina cekirdek. `cpu_percent(None)` ilk cagrida 0
    dondurur; Process nesneleri orneklemler arasi onbellekte tutulur."""

    def __init__(self, root_pid: int) -> None:
        self.root_pid = root_pid
        self.cache: dict[int, psutil.Process] = {}
        self.primed = False

    def sample(self) -> dict | None:
        try:
            pids = {self.root_pid} | {c.pid for c in
                                      psutil.Process(self.root_pid).children(recursive=True)}
        except psutil.Error:
            pids = {self.root_pid}
        out = {"goru": 0.0, "docker": 0.0, "tarayici": 0.0, "diger": 0.0, "erisilemedi": 0}
        seen: dict[int, psutil.Process] = {}
        for p in psutil.process_iter():
            if p.pid == 0:
                continue
            proc = self.cache.get(p.pid, p)
            seen[p.pid] = proc
            try:
                cores = proc.cpu_percent(None) / 100.0
                group = "goru" if p.pid in pids else group_of(proc.name())
            except psutil.AccessDenied:
                out["erisilemedi"] += 1
                continue
            except psutil.Error:
                continue
            out[group] += cores
        self.cache = seen
        first, self.primed = not self.primed, True
        if first:
            return None
        out["total_cores"] = psutil.cpu_percent() / 100.0 * (psutil.cpu_count() or 1)
        return out


def aggregate(samples: list[dict]) -> dict:
    keys = ("total_cores", "goru", "docker", "tarayici", "diger")
    res = {k: round(statistics.mean(s[k] for s in samples), 3) if samples else None for k in keys}
    res["erisilemedi"] = max((s["erisilemedi"] for s in samples), default=0)
    return res


# --- alt komutlar -----------------------------------------------------------

def _path(base: Path, p: str) -> Path:
    q = Path(p)
    return q if q.is_absolute() else base / q


def append_json(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def cmd_preflight(_args) -> int:
    print("== GPU uygulamalari ==")
    try:
        res = subprocess.run(["nvidia-smi", "--query-compute-apps=pid,process_name",
                              "--format=csv,noheader"], capture_output=True, text=True, timeout=10)
        apps = [ln for ln in res.stdout.splitlines() if ln.strip()]
    except (OSError, subprocess.SubprocessError):
        apps = None
        print("  nvidia-smi yok / calismadi")
    for ln in apps or []:
        exe = ln.split(",", 1)[-1].strip().replace("\\", "/").rsplit("/", 1)[-1].lower()
        print(f"  {'UYARI: ' if exe != 'python.exe' else ''}{ln.strip()}")
    if apps == []:
        print("  (GPU'yu kullanan uygulama yok)")
    gpu = query_gpu()
    if gpu:
        print(f"  GPU: %{gpu['util']:.0f} kullanim, {gpu['temp']:.0f} C, SM {gpu['sm_mhz']:.0f} MHz")

    print("== Guc ==")
    bat = psutil.sensors_battery()
    if bat is None:
        print("  pil bilgisi yok")
    else:
        print(f"  {'adaptor takili' if bat.power_plugged else 'UYARI: adaptor TAKILI DEGIL'} (pil %{bat.percent:.0f})")
    perf = CpuPerf()
    time.sleep(1.0)
    val = perf.read()
    perf.close()
    print(f"  islemci performansi: {'okunamadi' if val is None else f'%{val:.0f}'}")

    print("== En cok CPU yiyen 8 surec (3 sn) ==")
    procs = list(psutil.process_iter())
    for p in procs:
        try:
            p.cpu_percent(None)
        except psutil.Error:
            pass
    time.sleep(3.0)
    rows = []
    for p in procs:
        try:
            if p.pid:
                rows.append((p.cpu_percent(None) / 100.0, p.name()))
        except psutil.Error:
            pass
    for cores, name in sorted(rows, reverse=True)[:8]:
        warn = "  UYARI: tarayici" if group_of(name) == "tarayici" else ""
        print(f"  {cores:5.2f} cekirdek  {name}{warn}")

    print("== Docker ==")
    try:
        res = subprocess.run(["docker", "ps", "--format", "{{.Names}}\t{{.Status}}"],
                             capture_output=True, text=True, timeout=20)
        print(res.stdout.rstrip() or "  (calisan kapsayici yok)" if res.returncode == 0
              else "  docker ps basarisiz")
    except (OSError, subprocess.SubprocessError):
        print("  docker yok")
    return 0


def _build_run_cmd(args, cmd_tail: list[str], data_root: Path, env: dict) -> list[str] | None:
    if cmd_tail:
        return cmd_tail
    if not args.pilot:
        print("  HATA: ya --pilot ya da -- <komut> ver")
        return None
    password = env.get("ADMIN_PASSWORD")
    if not password:
        print("  HATA: ADMIN_PASSWORD .env'de yok")
        return None
    try:
        token = login(args.settings_url, args.admin_user, password)
        cams = fetch_cameras(args.settings_url, token)
        names = parse_cameras_arg(args.pilot, [c[1] for c in cams])
    except Exception as exc:  # httpx hatalari + bilinmeyen kamera adi
        print(f"  HATA: kaynaklar API'den alinamadi ({exc}); yigin duraklatildiysa "
              "kaynaklari `-- python -u -m vision.run ...` ile acik ver")
        return None
    code_root = Path(args.code_root).resolve() if args.code_root else None
    return build_pilot_command(cams, names, settings_url=args.settings_url, token=token,
                               bare=args.bare, extra=args.extra, code_root=code_root)


def cmd_run(args, cmd_tail: list[str]) -> int:
    data_root = Path(args.data_root).resolve()
    env = {**os.environ, **load_env_file(data_root / ".env"), "PYTHONIOENCODING": "utf-8"}
    cmd = _build_run_cmd(args, cmd_tail, data_root, env)
    if cmd is None:
        return 1
    log_path = data_root / "logs" / f"perf16_{args.label}.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    shown = " ".join(c if len(c) < 90 else c[:60] + "..." for c in cmd)
    print(f"  kosu {args.label}: {shown}")

    started = datetime.now()
    t0 = time.monotonic()
    proc = subprocess.Popen(cmd, cwd=str(data_root), env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    lines: list[str] = []

    def pump() -> None:
        with open(log_path, "w", encoding="utf-8") as fh:
            for line in proc.stdout:
                lines.append(line)
                fh.write(line)
                fh.flush()
                sys.stdout.buffer.write(line.encode(sys.stdout.encoding or "utf-8", "replace"))
                sys.stdout.buffer.flush()

    reader = threading.Thread(target=pump, daemon=True)
    reader.start()

    docker_acc: dict[str, list[float]] = {}
    stop = threading.Event()

    def docker_loop() -> None:
        while not stop.is_set():
            stats = query_docker_stats()
            for n, c in (stats or {}).items():
                docker_acc.setdefault(n, []).append(c)
            stop.wait(DOCKER_EVERY_SEC)

    threading.Thread(target=docker_loop, daemon=True).start()

    sampler, perf = ProcSampler(proc.pid), CpuPerf()
    samples: list[dict] = []
    gpus: list[dict] = []
    perfs: list[float] = []
    sampler.sample()
    while proc.poll() is None:
        time.sleep(args.interval)
        s = sampler.sample()
        if s:
            samples.append(s)
        g = query_gpu()
        if g:
            gpus.append(g)
        v = perf.read()
        if v is not None:
            perfs.append(v)
    stop.set()
    perf.close()
    reader.join(timeout=5)
    duration = time.monotonic() - t0

    rep = parse_report("".join(lines))
    cams = rep["cams"]
    fps_per = [c["fps"] for c in cams]
    fps_total = rep["total_fps"] if rep["total_fps"] is not None else (
        fps_per[0] if len(cams) == 1 else None)
    mean = lambda key: round(statistics.mean(g[key] for g in gpus), 1) if gpus else None
    row = {
        "label": args.label, "cmd": cmd, "code_root": args.code_root or str(data_root),
        "started": started.isoformat(timespec="seconds"), "duration_sec": round(duration, 1),
        "exit_code": proc.returncode, "tcn": rep["tcn"], "detector": rep["detector"],
        "fps_total": fps_total, "fps_per_cam": fps_per,
        "infer_ms_med": [c["infer_ms"] for c in cams], "loop_ms_med": [c["loop_ms"] for c in cams],
        "pre_ms_med": [c["pre_ms"] for c in cams], "pace_lag": [c["pace_lag"] for c in cams],
        "hw_decode": [c["hw"] for c in cams],
        "cpu": aggregate(samples),
        "docker_by_container": {n: round(statistics.mean(v), 3) for n, v in docker_acc.items()},
        "gpu": {"util": mean("util"), "temp_mean": mean("temp"),
                "temp_max": max((g["temp"] for g in gpus), default=None),
                "sm_mhz": mean("sm_mhz"), "power_w": mean("power_w")} if gpus else None,
        "cpu_perf_pct": round(statistics.mean(perfs), 1) if perfs else None,
        "threads": rep["threads"], "n_samples": len(samples),
    }
    append_json(_path(data_root, args.out), row)
    print(f"\n  kosu {args.label} bitti: kod {proc.returncode}, {duration:.0f} sn, "
          f"FPS {fps_total}, cpu {row['cpu']['total_cores']} cekirdek -> {args.out}")
    return 0


def _fit_size(w: int, h: int) -> tuple[int, int] | None:
    """Gorunun `fit_size`i varsa o (tek yuvarlama kaynagi); yoksa ayni hesap."""
    try:
        from vision.stages.preprocess import fit_size
        return fit_size(w, h)
    except ImportError:
        scale = min(960 / w, 540 / h)
        return None if scale >= 1 else (max(1, round(w * scale)), max(1, round(h * scale)))


def _open_cap(source: str, hw: bool):
    import cv2
    if hw:
        return cv2.VideoCapture(source, cv2.CAP_FFMPEG,
                                [cv2.CAP_PROP_HW_ACCELERATION, cv2.VIDEO_ACCELERATION_ANY])
    return cv2.VideoCapture(source)


def _work(img, mode: str):
    import cv2
    if mode == "old":      # vision/source.py _buffer_copy ile ayni
        h, w = img.shape[:2]
        if w > 960:
            return cv2.resize(img, (960, max(1, round(h * 960 / w))), interpolation=cv2.INTER_AREA)
    elif mode == "new":
        size = _fit_size(img.shape[1], img.shape[0])
        if size:
            return cv2.resize(img, size, interpolation=cv2.INTER_LINEAR)
    return img


def decode_diff(source: str, n: int) -> int:
    """Ilk n kareyi yazilim ve donanimla cozer; kare basina en buyuk piksel farki."""
    import numpy as np
    sw, hw = _open_cap(source, False), _open_cap(source, True)
    diffs = []
    for _ in range(n):
        ok1, a = sw.read()
        ok2, b = hw.read()
        if not (ok1 and ok2):
            break
        diffs.append(int(np.abs(a.astype(np.int16) - b.astype(np.int16)).max()))
    sw.release()
    hw.release()
    print(f"  fark ({len(diffs)} kare): en buyuk {max(diffs, default=0)}, "
          f"sifir olmayan kare {sum(1 for d in diffs if d)}")
    return 0


def cmd_decode(args) -> int:
    import cv2
    if args.diff:
        return decode_diff(args.source, args.diff)
    cap = _open_cap(args.source, args.hw)
    if not cap.isOpened():
        print(f"  HATA: acilamadi: {args.source}")
        return 1
    accel = int(cap.get(cv2.CAP_PROP_HW_ACCELERATION))
    size = (int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))
    me = psutil.Process()
    cpu0, t0 = me.cpu_times(), time.perf_counter()
    per_frame: list[float] = []
    while not args.frames or len(per_frame) < args.frames:
        t = time.perf_counter()
        ok, img = cap.read()
        if not ok:
            break
        _work(img, args.work)
        per_frame.append((time.perf_counter() - t) * 1000)
    wall = time.perf_counter() - t0
    cpu1 = me.cpu_times()
    cap.release()
    n = len(per_frame)
    if not n:
        print("  HATA: hic kare okunamadi")
        return 1
    srt = sorted(per_frame)
    row = {"label": args.label, "source": args.source, "hw": args.hw, "work": args.work,
           "size": list(size), "hw_accel": accel, "hw_name": HW_NAMES.get(accel, str(accel)),
           "frames": n, "wall_sec": round(wall, 2), "fps": round(n / wall, 1),
           "cores": round(((cpu1.user - cpu0.user) + (cpu1.system - cpu0.system)) / wall, 2),
           "ms_med": round(statistics.median(per_frame), 2),
           "ms_p95": round(srt[min(n - 1, int(n * 0.95))], 2)}
    print(f"  {row['source']}  {size[0]}x{size[1]}  hw={args.hw} ({row['hw_name']})  work={args.work}\n"
          f"  {n} kare, {wall:.1f} sn, {row['fps']} kare/sn, {row['cores']} cekirdek, "
          f"kare medyan {row['ms_med']} ms, p95 {row['ms_p95']} ms")
    if args.out:
        append_json(_path(Path(args.data_root).resolve(), args.out), row)
    return 0


def cmd_summary(args) -> int:
    rows = [json.loads(ln) for ln in Path(args.path).read_text(encoding="utf-8").splitlines()
            if ln.strip()]
    print("\n".join(summarize(rows, args.sentinel)))
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    tail: list[str] = []
    if "--" in argv:
        i = argv.index("--")
        argv, tail = argv[:i], argv[i + 1:]
    p = argparse.ArgumentParser(description="Asama 16 hiz olcum araci")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("preflight")
    r = sub.add_parser("run")
    r.add_argument("--label", required=True)
    r.add_argument("--out", default="logs/perf16.jsonl")
    r.add_argument("--interval", type=float, default=2.0)
    r.add_argument("--code-root", default="")
    r.add_argument("--pilot", default="")
    r.add_argument("--bare", action="store_true")
    r.add_argument("--extra", default="")
    r.add_argument("--data-root", default=str(ROOT))
    r.add_argument("--settings-url", default="http://localhost:8000")
    r.add_argument("--admin-user", default="admin")
    d = sub.add_parser("decode")
    d.add_argument("--source", required=True)
    d.add_argument("--hw", action="store_true")
    d.add_argument("--work", choices=("none", "old", "new"), default="none")
    d.add_argument("--frames", type=int, default=0)
    d.add_argument("--diff", type=int, default=0)
    d.add_argument("--label", default="decode")
    d.add_argument("--out", default="")
    d.add_argument("--data-root", default=str(ROOT))
    s = sub.add_parser("summary")
    s.add_argument("path")
    s.add_argument("--sentinel", default=None)
    args = p.parse_args(argv)
    if args.cmd == "preflight":
        return cmd_preflight(args)
    if args.cmd == "run":
        return cmd_run(args, tail)
    if args.cmd == "decode":
        return cmd_decode(args)
    return cmd_summary(args)


if __name__ == "__main__":
    sys.exit(main())
