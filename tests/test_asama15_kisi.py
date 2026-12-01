"""Asama 15 (A parcasi): bilinen kisi -- API, sema, bildirim karari, panel. Ag/GPU yok.

Kisi CRUD'u sqlite bellek veritabaninda (yalniz ilgili uc tablo) ve sahte gomucuyle
kosar; gercek yuz modeli gerekmez. _process_event sahte oturumla olculur.

    venv\\Scripts\\python.exe -m pytest tests/test_asama15_kisi.py -q
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import api.notify as notify  # noqa: E402
from api.auth import current_user  # noqa: E402
from api.db.migrate import MIGRATIONS  # noqa: E402
from api.db.models import (AuditLog, DetectionSettings, Event, Evidence, FaceEmbedding,  # noqa: E402
                           KnownPerson, Notification)
from api.db.postgres import get_db  # noqa: E402
from api.faces import FaceEmbedding as Emb, FaceRejected, ModelsMissing  # noqa: E402
from api.main import app  # noqa: E402
from api.notify import CRITICAL, suppress_reason  # noqa: E402
from api.routers import persons as persons_router  # noqa: E402
from api.routers.events import persons_text  # noqa: E402
from api.schemas import EvidenceIn, SettingsPatch  # noqa: E402

BIL = {"track_id": 1, "durum": "bilinen", "kisi_id": 1, "ad": "Ali", "skor": 0.62, "yuz_px": 90, "ornek": 5}
BEL = {**BIL, "durum": "belirsiz"}
TAN = {"track_id": 2, "durum": "taninmayan", "kisi_id": None, "ad": None, "skor": None,
       "yuz_px": None, "ornek": 0}


# ------------------------------------------------------------ suppress_reason
@pytest.mark.parametrize("tip,persons,crit,beklenen", [
    ("RUN", [BIL], False, "bilinen kisi"),
    ("RUN", [BIL, BIL], False, "bilinen kisi"),
    ("RUN", [BIL, TAN], False, None),            # biri yabanci
    ("RUN", [BIL, BEL], False, None),            # belirsiz tanimayan sayilir
    ("RUN", [], False, None),                    # kanit gelmedi: gonder
    ("RUN", None, False, None),
    ("RUN", [BIL], True, "kritik filtre"),
    ("RUN", None, True, "kritik filtre"),
    ("FIGHT", [TAN], True, "kritik filtre"),
    ("FALL", [BIL], False, None),                # kritik tip bilinen kisiyle de gider
    ("FALL", [BIL], True, None),
    ("RUN_ZONE", [BIL], True, None),
    ("ZONE_VIOLATION", [BIL], False, "bilinen kisi"),
])
def test_suppress_reason_tablosu(tip, persons, crit, beklenen) -> None:
    assert suppress_reason(tip, persons, crit) == beklenen


def test_critical_kumesi() -> None:
    assert CRITICAL == {"FALL", "RUN_ZONE"}


# ------------------------------------------------------------- kisi CRUD (sqlite)
class _Gomucu:
    def embed(self, data: bytes) -> Emb:
        if data == b"yuzsuz":
            raise FaceRejected("yuz bulunamadi")
        v = np.full(128, 1.0, np.float32)
        return Emb(v / np.linalg.norm(v), 100)


@pytest.fixture()
def api_client():
    engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _fk(dbapi, _):
        dbapi.execute("PRAGMA foreign_keys=ON")

    KnownPerson.__table__.create(engine)
    FaceEmbedding.__table__.create(engine)
    with engine.begin() as c:
        c.execute(text("CREATE TABLE users (id INTEGER PRIMARY KEY)"))
        c.execute(text("INSERT INTO users (id) VALUES (1)"))
        c.execute(text("CREATE TABLE audit_log (id INTEGER PRIMARY KEY, user_id INT, action TEXT, "
                       "entity TEXT, entity_id INT, payload JSON, ip TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)"))
    Session = sessionmaker(engine)

    def db():
        with Session() as s:
            yield s

    rol = {"v": "admin"}
    app.dependency_overrides[get_db] = db
    app.dependency_overrides[current_user] = lambda: {"id": 1, "role": rol["v"]}
    app.dependency_overrides[persons_router.embedder_dep] = lambda: _Gomucu()
    client = TestClient(app)
    client.rol, client.Session = rol, Session
    yield client
    app.dependency_overrides.clear()


def _post(c, name="Ali", consent="true", photos=(b"foto",)):
    data = {"name": name}
    if consent is not None:
        data["consent"] = consent
    return c.post("/api/persons", data=data,
                  files=[("photos", (f"{i}.jpg", p, "image/jpeg")) for i, p in enumerate(photos)])


def test_riza_yoksa_422_ve_kayit_yok(api_client) -> None:
    assert _post(api_client, consent=None).status_code == 422
    assert _post(api_client, consent="false").status_code == 422
    assert api_client.get("/api/persons").json() == []


def test_yuzsuz_fotograf_422_kayit_yok(api_client) -> None:
    r = _post(api_client, photos=(b"yuzsuz",))
    assert r.status_code == 422 and "fotograf 1" in r.json()["detail"]
    assert api_client.get("/api/persons").json() == []


def test_foto_sayisi_siniri(api_client) -> None:
    assert _post(api_client, photos=[b"a"] * 6).status_code == 422


def test_kayit_liste_gomme_silme_audit(api_client) -> None:
    r = _post(api_client, photos=(b"a", b"yuzsuz", b"b"))      # biri reddedilir, ikisi kalir
    assert r.status_code == 201 and r.json()["embedding_count"] == 2
    pid = r.json()["id"]
    lst = api_client.get("/api/persons").json()
    assert lst[0]["name"] == "Ali" and lst[0]["embedding_count"] == 2
    emb = api_client.get("/api/persons/embeddings").json()
    assert emb[0]["id"] == pid and len(emb[0]["embeddings"]) == 2 and len(emb[0]["embeddings"][0]) == 128
    assert api_client.delete(f"/api/persons/{pid}").status_code == 204
    assert api_client.delete(f"/api/persons/{pid}").status_code == 404
    with api_client.Session() as s:
        assert s.query(FaceEmbedding).count() == 0                 # CASCADE
        acts = [(a.action, a.entity) for a in s.query(AuditLog).order_by(AuditLog.id)]
    assert acts == [("create", "known_person"), ("delete", "known_person")]


def test_roller(api_client) -> None:
    api_client.rol["v"] = "operator"
    assert api_client.get("/api/persons").status_code == 200
    assert api_client.get("/api/persons/embeddings").status_code == 200
    assert _post(api_client).status_code == 403
    assert api_client.delete("/api/persons/1").status_code == 403
    api_client.rol["v"] = "viewer"
    assert api_client.get("/api/persons").status_code == 403


def test_model_yoksa_503(api_client, monkeypatch) -> None:
    app.dependency_overrides.pop(persons_router.embedder_dep)

    def yok():
        raise ModelsMissing("yuz modelleri yuklu degil")
    monkeypatch.setattr(persons_router, "get_embedder", yok)
    r = _post(api_client)
    assert r.status_code == 503 and "yuz modelleri yuklu degil" in r.json()["detail"]


# ------------------------------------------------------------- sema / sozlesme
def test_evidence_persons_dogrulama() -> None:
    base = dict(camera_id="1", anomaly_type="RUN", track_key="t", start_time=1.0)
    assert EvidenceIn(**base).persons is None
    assert EvidenceIn(**base, persons=[BIL, TAN]).persons[0]["ad"] == "Ali"
    with pytest.raises(ValueError):
        EvidenceIn(**base, persons=[{**BIL, "durum": "belki"}])
    with pytest.raises(ValueError):
        EvidenceIn(**base, persons=[TAN] * 21)
    assert len(EvidenceIn(**base, persons=[TAN] * 20).persons) == 20


def test_sema_sutunlari_goc_ve_init() -> None:
    assert hasattr(Event, "persons") and hasattr(Evidence, "persons")
    assert hasattr(DetectionSettings, "critical_only")
    init = (ROOT / "infra" / "postgres" / "init.sql").read_text(encoding="utf-8")
    sql = " ".join(s for _, s in MIGRATIONS)
    for parca in ("critical_only", "evidence ADD COLUMN IF NOT EXISTS persons",
                  "events ADD COLUMN IF NOT EXISTS persons", "CREATE TABLE IF NOT EXISTS known_persons",
                  "CREATE TABLE IF NOT EXISTS face_embeddings", "CHECK (consent)"):
        assert parca in sql, parca
    for parca in ("CREATE TABLE known_persons", "CREATE TABLE face_embeddings", "critical_only",
                  "persons       JSONB", "persons        JSONB", "CHECK (consent)"):
        assert parca in init, parca
    assert "critical_only" in SettingsPatch.model_fields


def test_csv_kisiler_metni() -> None:
    assert persons_text([BIL, TAN]) == "bilinen:Ali(0.62);taninmayan"
    assert persons_text(None) == "" and persons_text([BEL]) == "belirsiz:Ali(0.62)"


# --------------------------------------------------- critical_only + _process_event
class _Res:
    def __init__(self, value=None, mapping=None, rows=()):
        self._v, self._m, self._r = value, mapping, list(rows)

    def scalar(self): return self._v
    def mappings(self): return self
    def first(self): return self._m
    def all(self): return self._r


class _Sess:
    def __init__(self, row, critical=False, known=True, rereads=()):
        self.row, self.critical, self.known = row, critical, known
        self.rereads = list(rereads)
        self.added, self.sql = [], []

    def execute(self, clause, params=None):
        sql = str(clause)
        self.sql.append(sql)
        if "FROM events e" in sql:
            return _Res(mapping=self.row)
        if "critical_only" in sql:
            return _Res(value=self.critical)
        if "known_persons" in sql:
            return _Res(value=self.known)
        if "SELECT persons" in sql:
            return _Res(value=self.rereads.pop(0) if self.rereads else None)
        if "armed" in sql:
            return _Res(value=True)
        return _Res()

    def add(self, obj): self.added.append(obj)
    def commit(self): pass
    def __enter__(self): return self
    def __exit__(self, *a): return False


def _row(**kw):
    base = {"camera_id": 3, "anomaly_type": "RUN", "confidence": 0.9, "duration_ms": 1200,
            "started_at": None, "track_ids": [7], "severity": "medium", "frame_path": None,
            "persons": None, "camera_name": "kam", "zone_name": None}
    base.update(kw)
    return base


@pytest.fixture()
def akis(monkeypatch):
    for k in list(notify._counters):
        notify._counters[k] = 0
    monkeypatch.setattr(notify, "LLM_VERIFY_MODE", "kapali")
    monkeypatch.setattr(notify, "LLM_VERIFY_WAIT_SEC", 3.0)
    monkeypatch.setattr(notify, "TELEGRAM_CHAT_ID", "chat")
    monkeypatch.setattr(notify, "TELEGRAM_BOT_TOKEN", "t")
    uykular: list[float] = []
    monkeypatch.setattr(notify, "_sleep", uykular.append)
    gonderilen: list[str] = []
    monkeypatch.setattr(notify, "_send_with_retry",
                        lambda chat, t, photo: (gonderilen.append(t), ("sent", ""))[1])
    monkeypatch.setattr(notify, "generate_report", lambda ctx: ("rapor", "template"))

    def kur(s):
        monkeypatch.setattr(notify, "SessionLocal", lambda: s)
    kur.gonderilen, kur.uykular = gonderilen, uykular
    return kur


def _skipped(s):
    return [(o.status, o.error) for o in s.added if isinstance(o, Notification)]


def test_bilinen_kisi_bastirilir(akis) -> None:
    s = _Sess(_row(persons=[BIL]))
    akis(s)
    notify._process_event(1)
    assert _skipped(s) == [("skipped", "bilinen kisi")] and akis.gonderilen == []
    assert akis.uykular == []                                   # kisi bilgisi vardi, beklenmez


def test_yabanci_gider(akis) -> None:
    s = _Sess(_row(persons=[BIL, TAN]))
    akis(s)
    notify._process_event(1)
    assert akis.gonderilen and [n for n in _skipped(s) if n[0] == "skipped"] == []


def test_kritik_filtre_bastirir_dusme_gecer(akis) -> None:
    s = _Sess(_row(), critical=True)
    akis(s)
    notify._process_event(1)
    assert _skipped(s) == [("skipped", "kritik filtre")] and akis.uykular == []
    s2 = _Sess(_row(anomaly_type="FALL", severity="critical", persons=[BIL]), critical=True)
    akis(s2)
    notify._process_event(1)
    assert len(akis.gonderilen) == 1 and _skipped(s2) == [("sent", None)]


def test_kisi_bilgisi_beklenir_gelince_bastirir(akis) -> None:
    s = _Sess(_row(), rereads=[None, [BIL]])
    akis(s)
    notify._process_event(1)
    assert akis.uykular == [1.0, 1.0] and _skipped(s) == [("skipped", "bilinen kisi")]


def test_bekleme_tavani_ve_gelmezse_gonder(akis) -> None:
    s = _Sess(_row())
    akis(s)
    notify._process_event(1)
    assert akis.uykular == [1.0, 1.0, 1.0] and len(akis.gonderilen) == 1


def test_bilinen_kisi_kayitli_degilse_beklenmez(akis) -> None:
    s = _Sess(_row(), known=False)
    akis(s)
    notify._process_event(1)
    assert akis.uykular == [] and len(akis.gonderilen) == 1


def test_critical_only_cozumu_sorgusu() -> None:
    s = _Sess(_row(), critical=True)
    assert notify._is_critical_only(s, 3) is True
    assert "COALESCE" in s.sql[0] and "camera_id = :cam" in s.sql[0] and "camera_id IS NULL" in s.sql[0]
    assert notify._is_critical_only(_Sess(_row(), critical=None), 3) is False


# ------------------------------------------------------------------------ panel
def test_panel_kisiler_sayfasi_ve_menu() -> None:
    html = (ROOT / "frontend" / "kisiler.html").read_text(encoding="utf-8")
    assert 'id="personSubmit"' in html and 'disabled=""' in html           # riza yokken pasif
    assert "yalnız yüz gömmesi saklanır, fotoğraf saklanmaz" in html
    assert 'src="js/kisiler.js?v=' in html
    js = (ROOT / "frontend" / "js" / "kisiler.js").read_text(encoding="utf-8")
    assert "_submit.disabled = !_consent.checked" in js and "/api/persons" in js
    app_js = (ROOT / "frontend" / "js" / "app.js").read_text(encoding="utf-8")
    assert "_addPeopleNav" in app_js and "instanceof FormData" in app_js
    assert "critical_only" in (ROOT / "frontend" / "js" / "ayarlar.js").read_text(encoding="utf-8")
    assert "ev.persons" in (ROOT / "frontend" / "js" / "olay-detay.js").read_text(encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
