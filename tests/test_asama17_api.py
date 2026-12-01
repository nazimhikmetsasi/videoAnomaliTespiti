"""Asama 17 (A parcasi): kamera geometrisi API'si, goc, saglik alanlari, panel. Ag/GPU yok.

    venv\\Scripts\\python.exe -m pytest tests/test_asama17_api.py -q
"""

from __future__ import annotations

import datetime
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import create_engine, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from api.auth import current_user  # noqa: E402
from api.db.migrate import MIGRATIONS  # noqa: E402
from api.db.models import Camera  # noqa: E402
from api.db.postgres import get_db  # noqa: E402
from api.main import app  # noqa: E402
from api.routers import cameras as cameras_router  # noqa: E402
from api.routers.health import _to_health_out  # noqa: E402
from api.schemas import GroundCalib  # noqa: E402



@compiles(JSONB, "sqlite")
def _jsonb_sqlite(*_a, **_k) -> str:   # yalniz bu test: sqlite'ta JSONB yok
    return "JSON"


IMG = [[0.1, 0.9], [0.9, 0.9], [0.8, 0.5], [0.2, 0.5]]
WORLD = [[0.0, 0.0], [4.0, 0.0], [4.0, 6.0], [0.0, 6.0]]
CALIB = {"img": IMG, "world": WORLD}


@pytest.fixture()
def api_client(monkeypatch):
    engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    Camera.__table__.create(engine)
    with engine.begin() as c:
        c.execute(text("CREATE TABLE audit_log (id INTEGER PRIMARY KEY, user_id INT, action TEXT, "
                       "entity TEXT, entity_id INT, payload JSON, ip TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)"))
        c.execute(text("INSERT INTO cameras (id, name, source, source_type, width, height, target_fps, "
                       "is_active, status, motion_guard) VALUES (1, 'zone_01', 'x', 'file', 960, 540, 25, 1, 'offline', 0)"))
    Session = sessionmaker(engine)

    def db():
        with Session() as s:
            yield s

    def resolve(db_, raw):   # sqlite'ta `::text` yok; ayni anlam
        row = db_.execute(text("SELECT id FROM cameras WHERE CAST(id AS TEXT) = :c OR name = :c"),
                          {"c": raw}).first()
        return row[0] if row else None

    monkeypatch.setattr(cameras_router, "resolve_camera_id", resolve)
    rol = {"v": "admin"}
    app.dependency_overrides[get_db] = db
    app.dependency_overrides[current_user] = lambda: {"id": 1, "role": rol["v"]}
    client = TestClient(app)
    client.rol, client.engine = rol, engine
    yield client
    app.dependency_overrides.clear()


def test_get_varsayilan_ad_ve_id(api_client) -> None:
    for ref in ("zone_01", "1"):
        r = api_client.get(f"/api/cameras/{ref}/geometry")
        assert r.status_code == 200 and r.json() == {"motion_guard": False, "ground_calib": None}
    assert api_client.get("/api/cameras/yok/geometry").status_code == 404


def test_put_get_silme_ve_audit(api_client) -> None:
    r = api_client.put("/api/cameras/zone_01/geometry", json={"motion_guard": True, "ground_calib": CALIB})
    assert r.status_code == 200 and r.json()["ground_calib"] == CALIB
    assert api_client.get("/api/cameras/1/geometry").json() == {"motion_guard": True, "ground_calib": CALIB}
    r = api_client.put("/api/cameras/1/geometry", json={"motion_guard": True, "ground_calib": None})
    assert r.json() == {"motion_guard": True, "ground_calib": None}
    with api_client.engine.connect() as c:
        rows = c.execute(text("SELECT action, entity, entity_id FROM audit_log")).all()
    assert rows == [("update", "camera_geometry", 1)] * 2


def test_yetki(api_client) -> None:
    api_client.rol["v"] = "operator"
    assert api_client.get("/api/cameras/1/geometry").status_code == 200
    assert api_client.put("/api/cameras/1/geometry", json={"motion_guard": True}).status_code == 403
    api_client.rol["v"] = "viewer"
    assert api_client.get("/api/cameras/1/geometry").status_code == 403


@pytest.mark.parametrize("calib", [
    {"img": IMG[:3], "world": WORLD[:3]},                                # 3 nokta
    {"img": IMG + [[0.5, 0.5]], "world": WORLD + [[1.0, 1.0]]},          # 5 nokta
    {"img": [[0.1, 0.9], [0.9, 0.9], [0.8, 1.5], [0.2, 0.5]], "world": WORLD},   # 0-1 disi
    {"img": [[0.1, 0.5], [0.5, 0.5], [0.9, 0.5], [0.2, 0.9]], "world": WORLD},   # img uc nokta dogrusal
    {"img": IMG, "world": [[0.0, 0.0], [1.0, 0.0], [2.0, 0.0], [0.0, 6.0]]},     # world uc nokta dogrusal
])
def test_gecersiz_kalibrasyon_422(api_client, calib) -> None:
    r = api_client.put("/api/cameras/1/geometry", json={"motion_guard": False, "ground_calib": calib})
    assert r.status_code == 422
    assert api_client.get("/api/cameras/1/geometry").json()["ground_calib"] is None


def test_422_turkce_mesaj() -> None:
    with pytest.raises(ValidationError) as ei:
        GroundCalib(img=IMG[:3], world=WORLD[:3])
    assert "tam 4 nokta" in str(ei.value)
    with pytest.raises(ValidationError, match="sonlu"):
        GroundCalib(img=IMG, world=[[0, 0], [float("nan"), 0], [4, 6], [0, 6]])
    with pytest.raises(ValidationError) as ei:
        GroundCalib(img=IMG, world=[[0, 0], [1, 0], [2, 0], [0, 6]])
    assert "dogrusal" in str(ei.value)


def test_goc_ve_init_sql() -> None:
    sqls = dict(MIGRATIONS)
    assert "IF NOT EXISTS motion_guard BOOLEAN NOT NULL DEFAULT FALSE" in sqls["cameras.motion_guard"]
    assert "IF NOT EXISTS ground_calib JSONB" in sqls["cameras.ground_calib"]
    init = (ROOT / "infra" / "postgres" / "init.sql").read_text(encoding="utf-8")
    assert "motion_guard BOOLEAN      NOT NULL DEFAULT FALSE" in init and "ground_calib JSONB" in init


def test_saglik_konum_alanlari() -> None:
    cam = Camera(id=1, name="zone_01", source="x", source_type="file")
    now = datetime.datetime.now(datetime.timezone.utc)
    doc = {"ts": now, "fps_actual": 10.0, "konum": "disarida", "konum_ncc": 0.31}
    out = _to_health_out(cam, doc, now)
    assert out.konum == "disarida" and out.konum_ncc == 0.31
    out = _to_health_out(cam, {"ts": now}, now)
    assert out.konum is None and out.konum_ncc is None
    assert _to_health_out(cam, None, now).konum is None


# ------------------------------------------------------------------- panel
def _src(name: str) -> str:
    return (ROOT / "frontend" / "js" / name).read_text(encoding="utf-8")


def test_panel_bolgeler_geometri_kipi() -> None:
    src = _src("bolgeler.js")
    assert "/geometry" in src and "Hareketli kamera (PTZ)" in src and "Zemin kalibrasyonu" in src
    assert "calibMode" in src


def test_panel_canli_rozet_sabit_metin() -> None:
    assert 'hold.textContent = "BÖLGELER ASKIDA"' in _src("index.js")
    live = _src("live.js")
    assert 'doc.konum === "disarida"' in live


def test_panel_derleme_guncel() -> None:
    import hashlib
    import re
    for page, js in (("bolgeler.html", "bolgeler.js"), ("index.html", "index.js"),
                     ("bolgeler.html", "live.js"), ("index.html", "live.js")):
        html = (ROOT / "frontend" / page).read_text(encoding="utf-8")
        m = re.search(rf'js/{re.escape(js)}\?v=([0-9a-f]{{8}})', html)
        data = (ROOT / "frontend" / "js" / js).read_bytes().replace(b"\r\n", b"\n")
        assert m and m.group(1) == hashlib.sha256(data).hexdigest()[:8], f"{page}: {js} derlemesi eski"
