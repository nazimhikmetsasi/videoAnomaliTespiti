"""Asama 16 olcum araci testleri (GPU, Docker, ag gerekmez)."""
import json
import sys
from pathlib import Path

from eval import perf_probe as pp

SINGLE = """
==============================================================
ASAMA 2 - GERCEK DONGU RAPORU
==============================================================
  kare sayisi          : 1500  (122.0 sn)
  gercek FPS           : 12.3
  pace_lag             : 0.12 sn
  donanimla cozme      : d3d11

  asama                 medyan ms     p95 ms
  on isleme                   1.7        2.9
  cikarim                    14.2       18.0
  takip                       2.0        3.0
    ^ TCN cikarimi            0.9        1.2
  dongu toplam               60.1       75.3

  TCN hakemi acik (tcn_min_conf=0.6)
  dedektor: models/yolo26s-pose.engine (tensorrt fp16)

  IS PARCACIGI CPU (--perf-threads, 182.4 sn)
    MainThread                       95.1     0.52
    capture                          41.0     0.22
    yerel (23 adet)                 120.3     0.66
"""


def multi_report():
    parts = []
    for name, fps in (("fall_01", 11.0), ("zone_01", 12.5)):
        parts.append(f"""
ASAMA 2 - GERCEK DONGU RAPORU - {name}
  gercek FPS           : {fps}
  cikarim                    10.5       12.0
  on isleme                   1.1        2.0
  dongu toplam               40.0       50.0
""")
    parts.append("\n  TOPLAM: 2 kamera, 23.5 FPS (kamera basina ortalama 11.8)\n")
    return "".join(parts)


def test_parse_single_camera():
    r = pp.parse_report(SINGLE)
    assert len(r["cams"]) == 1
    c = r["cams"][0]
    assert c["name"] is None
    assert (c["fps"], c["pace_lag"], c["hw"]) == (12.3, 0.12, "d3d11")
    assert (c["infer_ms"], c["pre_ms"], c["loop_ms"]) == (14.2, 1.7, 60.1)
    assert r["tcn"] is True
    assert r["detector"] == "models/yolo26s-pose.engine (tensorrt fp16)"
    assert r["total_fps"] is None


def test_parse_threads_table():
    t = pp.parse_report(SINGLE)["threads"]
    assert [x["ad"] for x in t] == ["MainThread", "capture", "yerel (23 adet)"]
    assert t[0]["cpu_sn"] == 95.1 and t[2]["cekirdek"] == 0.66


def test_parse_multi_camera():
    r = pp.parse_report(multi_report())
    assert [c["name"] for c in r["cams"]] == ["fall_01", "zone_01"]
    assert [c["fps"] for c in r["cams"]] == [11.0, 12.5]
    assert r["total_fps"] == 23.5
    assert r["tcn"] is False and r["threads"] is None
    assert r["cams"][0]["pace_lag"] is None and r["cams"][0]["hw"] is None


def test_parse_empty_does_not_raise():
    r = pp.parse_report("")
    assert r["cams"] == [] and r["total_fps"] is None and r["detector"] is None


def test_group_of():
    assert pp.group_of("vmmemWSL") == "docker"
    assert pp.group_of("com.docker.backend.exe") == "docker"
    assert pp.group_of("Docker Desktop.exe") == "docker"
    assert pp.group_of("wslservice.exe") == "docker"
    assert pp.group_of("brave.exe") == "tarayici"
    assert pp.group_of("msedge.exe") == "tarayici"
    assert pp.group_of("python.exe") == "diger"


def test_docker_stats_line():
    line = json.dumps({"Name": "kafka", "CPUPerc": "123.50%"})
    assert pp.parse_docker_stats_line(line) == ("kafka", 1.235)
    assert pp.parse_docker_stats_line("bozuk") is None
    assert pp.parse_docker_stats_line('{"Name": "x"}') is None


def test_gpu_line():
    g = pp.parse_gpu_line("37, 71, 1695, 42.50")
    assert g == {"util": 37.0, "temp": 71.0, "sm_mhz": 1695.0, "power_w": 42.5}
    assert pp.parse_gpu_line("N/A, 1") is None


def test_cpu_perf_none_off_windows(monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    c = pp.CpuPerf()
    assert c.read() is None


def rows(spec):
    return [{"label": lb, "fps_total": f} for lb, f in spec]


def test_summary_grouping_and_sentinel():
    out = "\n".join(pp.summarize(rows([("A1", 30.0), ("B1", 25.0), ("C01", 20.0),
                                       ("C1", 18.0), ("A2", 29.0)]), "A"))
    assert "grup A " in out and "grup B " in out
    assert "grup C0" in out and "n=1" in out        # C01 ayri grup
    assert "seri gecerli" in out and "-3.3%" in out


def test_summary_sentinel_invalid():
    out = "\n".join(pp.summarize(rows([("A1", 30.0), ("A2", 24.0)]), "A"))
    assert "SERI GECERSIZ" in out


def test_summary_tolerates_missing_fields():
    out = pp.summarize([{"label": "X1", "fps_total": None}], "A")
    assert any("X1" in ln for ln in out)


CAMS = [(1, "fall_01", "data/pilot/fall_01.mp4", "file"),
        (2, "zone_01", "data/pilot/zone_01.mp4", "file"),
        (3, "police_run", "data/pilot/police_run.mp4", "file")]


def test_pilot_bare_command():
    cmd = pp.build_pilot_command(CAMS, ["fall_01", "zone_01"], settings_url="http://x",
                                 token="t", bare=True, extra="--max-frames 1500")
    assert cmd[1:4] == ["-u", "-m", "vision.run"]
    assert cmd[cmd.index("--source") + 1] == "data/pilot/fall_01.mp4,data/pilot/zone_01.mp4"
    assert cmd[cmd.index("--camera-id") + 1] == "fall_01,zone_01"
    assert "--rules" in cmd and "--loop" in cmd
    assert cmd[-2:] == ["--max-frames", "1500"]
    for flag in ("--ws", "--kafka", "--evidence", "--settings-url", "--heartbeat-sec"):
        assert flag not in cmd


def test_pilot_full_command_matches_deployment():
    cmd = pp.build_pilot_command(CAMS, ["fall_01"], settings_url="http://x", token="t")
    for flag in ("--ws", "--kafka", "--evidence", "--settings-token", "--rules"):
        assert flag in cmd


def test_pilot_code_root_wrapper():
    root = Path("C:/kod/kok")
    cmd = pp.build_pilot_command(CAMS, ["fall_01"], settings_url="http://x", token="t",
                                 bare=True, extra="--max-frames 5", code_root=root)
    assert "-m" not in cmd and cmd[1:3] == ["-u", "-c"]
    assert "runpy.run_module('vision.run'" in cmd[3] and "kok" in cmd[3]
    assert cmd[4] == "--source" and cmd[-2:] == ["--max-frames", "5"]
