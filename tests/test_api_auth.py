"""Jeton 12 saatte dolar (JWT_EXPIRE_MINUTES); uzun kosuda goru istemcileri
kendiliginden yeniden giris yapmali."""

from __future__ import annotations

import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from vision.api_auth import ApiAuth  # noqa: E402


class _SahteApi:
    """Yalniz `gecerli` jetonu kabul eder; giris yeni jeton verir."""

    def __init__(self, giris_kodu: int = 200) -> None:
        self.gecerli, self.giris_kodu = "yeni", giris_kodu
        self.girisler: list[str] = []
        self.govdeler: list[bytes] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/auth/login":
            self.girisler.append(request.content.decode())
            return httpx.Response(self.giris_kodu, json={"access_token": self.gecerli})
        if request.headers.get("Authorization") != f"Bearer {self.gecerli}":
            return httpx.Response(401, json={"detail": "suresi gecmis"})
        self.govdeler.append(request.content)
        return httpx.Response(200, json={"tamam": True})


def _istemci(api, auth) -> httpx.Client:
    return httpx.Client(auth=auth, transport=httpx.MockTransport(api))


def test_dolan_jeton_yenilenir_ve_istek_govdesiyle_tekrarlanir() -> None:
    api = _SahteApi()
    http = _istemci(api, ApiAuth("http://x", "eski", password="p"))
    assert http.patch("http://x/api/a", json={"n": 1}).status_code == 200
    assert api.govdeler == [b'{"n":1}'] or api.govdeler == [b'{"n": 1}']
    assert http.get("http://x/api/b").status_code == 200
    assert len(api.girisler) == 1       # yeni jeton saklandi


def test_giris_basarisizsa_israr_etmez() -> None:
    # API 15 dakikada 10 hatada hesabi kilitler: her yoklamada denenirse
    # kullanici panele giremez hale gelir.
    api, saat = _SahteApi(giris_kodu=401), [0.0]
    http = _istemci(api, ApiAuth("http://x", "eski", password="p", clock=lambda: saat[0]))
    for _ in range(50):
        assert http.get("http://x/api/a").status_code == 401
    assert len(api.girisler) == 1
    saat[0] = 901.0
    http.get("http://x/api/a")
    assert len(api.girisler) == 2


def test_parola_yoksa_eski_davranis() -> None:
    api = _SahteApi()
    http = _istemci(api, ApiAuth("http://x", "eski", password=""))
    assert http.get("http://x/api/a").status_code == 401
    assert api.girisler == []


def test_uc_istemci_de_yeniden_giris_yapar(monkeypatch) -> None:
    from vision.evidence import EvidenceWriter
    from vision.health_client import HealthClient
    from vision.settings_client import SettingsClient

    monkeypatch.setenv("ADMIN_PASSWORD", "p")
    istemciler = [SettingsClient("http://x", "k", None, token="t"),
                  HealthClient("http://x", "k", None, token="t"),
                  EvidenceWriter(None, api_base_url="http://x", token="t")]
    auths = {id(c._http.auth) for c in istemciler}
    assert len(auths) == 1 and isinstance(istemciler[0]._http.auth, ApiAuth)
