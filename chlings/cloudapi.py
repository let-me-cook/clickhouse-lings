"""ClickHouse Cloud management API: find the service, set its password, start and stop it.

Optional. Used only when `lings cloud login --api-key-file FILE` set up the connection.
cloud.json then remembers where the key file is (never the key itself) and which service to use.
"""
from __future__ import annotations

import base64
import hashlib
import json
import secrets
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = "https://api.clickhouse.cloud/v1"
IDLE_MINUTES = 60       # shorter saves credits, but going idle breaks an open clickhouse-client (minimum 5)


class CloudAPIError(Exception):
    pass


def read_key(path: str | Path) -> tuple[str, str]:
    """Key id and secret from a file with `...API_KEY=...` and `...API_SECRET=...` lines."""
    try:
        text = Path(path).expanduser().read_text(encoding="utf-8")
    except OSError as e:
        raise CloudAPIError(f"Cannot read the API key file {path}: {e.strerror}") from e
    vals = {}
    for line in text.splitlines():
        name, eq, value = line.partition("=")
        if eq:
            vals[name.strip().upper()] = value.strip().strip("\"'")
    key = next((v for n, v in vals.items() if n.endswith("API_KEY")), None)
    secret = next((v for n, v in vals.items() if n.endswith("API_SECRET")), None)
    if not key or not secret:
        raise CloudAPIError(f"{path} needs one line ending in API_KEY=... and one ending in API_SECRET=...")
    return key, secret


def call(key_file: str | Path, method: str, path: str, body: dict | None = None):
    token = base64.b64encode(":".join(read_key(key_file)).encode()).decode()
    req = urllib.request.Request(BASE + path, method=method,
                                 data=None if body is None else json.dumps(body).encode(),
                                 headers={"Authorization": f"Basic {token}", "Content-Type": "application/json",
                                          "User-Agent": "clickhouse-lings"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r).get("result")
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read()).get("error", "")
        except (ValueError, AttributeError):
            msg = ""
        raise CloudAPIError(f"ClickHouse Cloud API: HTTP {e.code} {msg}".strip()) from e
    except (urllib.error.URLError, TimeoutError) as e:
        raise CloudAPIError(f"ClickHouse Cloud API is not reachable: {getattr(e, 'reason', e)}") from e


def find_service(key_file: str, name: str | None = None) -> dict:
    """Connection details (without a password) for the only service, or for the one called `name`."""
    found = [(o["id"], s) for o in call(key_file, "GET", "/organizations")
             for s in call(key_file, "GET", f"/organizations/{o['id']}/services")]
    hits = [x for x in found if name in (None, x[1]["name"], x[1]["id"])]
    if len(hits) != 1:
        names = ", ".join(repr(s["name"]) for _, s in found) or "none"
        raise CloudAPIError(f"Pick one service with --service. Services this key can see: {names}")
    org, s = hits[0]
    ep = next(e for e in s["endpoints"] if e["protocol"] == "nativesecure")
    return {"host": ep["host"], "port": ep["port"], "secure": True, "user": "default",
            "service": s["name"], "api": {"key_file": str(Path(key_file).expanduser().resolve()),
                                          "path": f"/organizations/{org}/services/{s['id']}"}}


def new_password() -> str:
    return secrets.token_urlsafe(24) + "aA1!"


def set_password(api: dict, password: str) -> None:
    """Set the `default` user's password. Only hashes are sent."""
    raw = password.encode()
    call(api["key_file"], "PATCH", api["path"] + "/password", {
        "newPasswordHash": base64.b64encode(hashlib.sha256(raw).digest()).decode(),
        "newDoubleSha1Hash": hashlib.sha1(hashlib.sha1(raw).digest()).hexdigest()})


def set_idle(api: dict) -> None:
    """Let the service go idle (no compute billed) after IDLE_MINUTES without queries."""
    s = call(api["key_file"], "GET", api["path"])
    if not s.get("idleScaling") or s.get("idleTimeoutMinutes") != IDLE_MINUTES:
        call(api["key_file"], "PATCH", api["path"] + "/replicaScaling",
             {"idleScaling": True, "idleTimeoutMinutes": IDLE_MINUTES})


def state(api: dict) -> str:
    return call(api["key_file"], "GET", api["path"])["state"]


def _wait(api: dict, done: tuple[str, ...], timeout: float) -> str:
    t0 = time.time()
    while (s := state(api)) not in done and time.time() - t0 < timeout:
        time.sleep(5)
    return s


def start(api: dict, log=print) -> bool:
    """Start the service if it is stopped. Idle services wake up by themselves on connect."""
    s = state(api)
    if s == "stopping":
        s = _wait(api, ("stopped",), 300)
    if s == "stopped":
        log("Starting the Cloud service (this takes a minute or more) ...")
        call(api["key_file"], "PATCH", api["path"] + "/state", {"command": "start"})
        s = _wait(api, ("running", "idle", "partially_running"), 600)
    return s in ("running", "idle", "partially_running", "awaking", "starting", "degraded")


def stop(api: dict) -> str:
    """Tell the service to stop and return its state, without waiting minutes for 'stopped'."""
    if state(api) not in ("stopped", "stopping"):
        call(api["key_file"], "PATCH", api["path"] + "/state", {"command": "stop"})
        time.sleep(3)
    return _wait(api, ("stopping", "stopped"), 60)
