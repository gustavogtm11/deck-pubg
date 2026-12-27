"""Simple local pairing for trusted home-LAN use."""
from __future__ import annotations

import json
import secrets
import string
from pathlib import Path

from storage import APP_DIR


class PairingManager:
    def __init__(self, path: Path | None = None):
        self.path = path or (APP_DIR / "pairing.json")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.exists():
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self.code = data["code"]
            self.token = data["token"]
        else:
            self.code = "".join(secrets.choice(string.digits) for _ in range(6))
            self.token = secrets.token_urlsafe(32)
            self._save()

    def _save(self):
        self.path.write_text(json.dumps({"code": self.code, "token": self.token}), encoding="utf-8")

    def pair(self, code: str) -> str | None:
        if not secrets.compare_digest(str(code).strip(), self.code):
            return None
        return self.token

    def verify(self, token: str | None) -> bool:
        return bool(token) and secrets.compare_digest(str(token), self.token)
