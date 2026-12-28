"""API jetonu: 401 gelince bir kez yeniden giris yapan httpx kimligi.

Jeton 12 saatte dolar (`JWT_EXPIRE_MINUTES`). Yenilenmezse esik/bolge
yoklamasi, kalp atisi ve kanit gonderimi sessizce 401 alir: kamera panelde
cevrimdisi gorunur, olaylar kanitsiz kalir. Ayni hata Spark tarafinda Asama
12.2'de cozulmustu (`stream/spark_job.py`).
"""

from __future__ import annotations

import os
import time
from functools import lru_cache

import httpx

# API 15 dakikada 10 basarisiz giriste hesabi kilitler; basarisiz giristen
# sonra o kadar beklenir ki kullanicinin kendi girisi engellenmesin.
RETRY_SEC = 900.0


class ApiAuth(httpx.Auth):
    requires_response_body = True

    def __init__(self, base_url: str, token: str, *, password: str,
                 username: str = "admin", clock=time.monotonic) -> None:
        self._login_url = f"{base_url.rstrip('/')}/api/auth/login"
        self._token, self._clock = token, clock
        self._form = {"username": username, "password": password}
        self._retry_at = float("-inf")

    def auth_flow(self, request: httpx.Request):
        if self._token:
            request.headers["Authorization"] = f"Bearer {self._token}"
        response = yield request
        if (response.status_code != 401 or not self._form["password"]
                or self._clock() < self._retry_at):
            return
        login = yield httpx.Request("POST", self._login_url, data=self._form)
        if login.status_code != 200:
            self._retry_at = self._clock() + RETRY_SEC
            print(f"  [api] yeniden giris yapilamadi: HTTP {login.status_code}")
            return
        self._token = login.json()["access_token"]
        request.headers["Authorization"] = f"Bearer {self._token}"
        yield request


@lru_cache(maxsize=None)
def api_auth(base_url: str, token: str) -> ApiAuth:
    """Surec basina tek kimlik: bir istemcinin yeniledigi jetonu digerleri de kullanir."""
    return ApiAuth(base_url, token, password=os.getenv("ADMIN_PASSWORD", ""))
