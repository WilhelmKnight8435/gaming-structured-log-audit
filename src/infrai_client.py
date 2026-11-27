import json
import os
import time
import urllib.parse
import urllib.request
from types import SimpleNamespace
from typing import Any


BASE_URL = "https://api.infrai.cc"


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: dict[str, Any], status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


def call(method: str, path: str, payload: dict[str, Any] | None = None,
         query: dict[str, str] | None = None) -> dict[str, Any]:
    key = os.environ["INFRAI_API_KEY"]
    url = f"{BASE_URL}{path}"
    if query:
        url += "?" + urllib.parse.urlencode({k: v for k, v in query.items() if v})
    body = None if payload is None else json.dumps(payload).encode()
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    for attempt in range(4):
        request = urllib.request.Request(url, data=body, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                status = response.status
                raw = response.read()
        except urllib.error.HTTPError as response:
            status = response.code
            raw = response.read()
        except OSError:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)
            continue
        if status == 429 and attempt < 3:
            retry_after = response.headers.get("Retry-After")
            delay = retry_after or str(2 ** attempt)
            time.sleep(float(delay))
            continue
        envelope = json.loads(raw.decode())
        if not envelope.get("ok"):
            error = envelope.get("error") or {}
            raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
        return envelope.get("data", {})
    raise RuntimeError("request retry limit reached")


infrai = SimpleNamespace(
    logs=SimpleNamespace(
        ingest=lambda **fields: call("POST", "/v1/logs/ingest", fields),
        search=lambda **params: call("GET", "/v1/logs/search", query={k: str(v) for k, v in params.items()}),
    ),
    account=SimpleNamespace(
        whoami=lambda: call("GET", "/v1/account/whoami"),
        keys=SimpleNamespace(list=lambda: call("GET", "/v1/account/keys/list")),
    ),
)
