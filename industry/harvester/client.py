"""The PC's door to the site: JSON over HTTPS with the agent token."""
from __future__ import annotations

import json
import urllib.error
import urllib.request


class Offline(Exception):
    """The site could not be reached or refused; the tick ends and the next
    tick tries again (never a retry loop inside a tick)."""


class Client:
    def __init__(self, base: str, token: str, timeout: int = 60):
        self.base = base.rstrip("/") + "/industry/api/"
        self.token = token
        self.timeout = timeout

    def _call(self, method, path, body=None):
        data = json.dumps(body, default=str).encode("utf-8") if body is not None else None
        req = urllib.request.Request(self.base + path.lstrip("/"), data=data, method=method, headers={
            "Authorization": f"Bearer {self.token}", "Content-Type": "application/json",
            "Accept": "application/json", "User-Agent": "industry-harvester"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                return json.loads(r.read().decode("utf-8") or "null")
        except urllib.error.HTTPError as exc:
            if exc.code == 409:
                return None
            raise Offline(f"{method} {path}: HTTP {exc.code}") from exc
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            raise Offline(f"{method} {path}: {exc}") from exc

    def get(self, path):
        return self._call("GET", path)

    def post(self, path, body):
        return self._call("POST", path, body)

    def patch(self, path, body):
        return self._call("PATCH", path, body)
