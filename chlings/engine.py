"""Which container CLI runs ClickHouse, and how to create/start/stop the container.

Default: wslc (WSL Containers, built into Windows). ClickHouse then runs alone in
wslc's own lightweight VM; the runner itself is plain Windows Python. Docker still
works as a fallback (set LINGS_ENGINE=docker, e.g. inside a WSL distro with Docker).

ClickHouse Cloud: after `lings cloud login` the "container" is a small client-only one
(no server, just clickhouse-client), and that client connects to the Cloud service. Every
other module keeps running `<cli> exec <container> clickhouse-client ...` as before.

The wslc CLI is docker-compatible for everything used here (run, exec -i/-it,
start, stop, ps, logs, volumes, -p, -v, -m, --ulimit).
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
LOCAL_CONTAINER = os.environ.get("LINGS_CONTAINER", "clickhouse-lings")
CLIENT_CONTAINER = "clickhouse-lings-client"        # used only for ClickHouse Cloud
CLIENT_VOLUME = "clickhouse-lings-client-files"
CLIENT_MEMORY = "1G"
CLIENT_CONFIG = "/root/.lings-client.xml"           # inside the client container
USER_FILES = "/var/lib/clickhouse/user_files"
CLOUD_FILE = Path(os.environ.get("LINGS_CLOUD_FILE") or ROOT / ".lings" / "cloud.json")
IMAGE = os.environ.get("LINGS_IMAGE", "clickhouse/clickhouse-server:26.11")
VOLUME = "clickhouse-lings-data"
MEMORY = os.environ.get("LINGS_MEMORY", "4G")   # container cap; server.xml caps ClickHouse at 3 GB


def _detect() -> list[str]:
    want = os.environ.get("LINGS_ENGINE", "").strip().lower()
    if want == "docker":
        return ["docker"]
    for exe in ("wslc", "wslc.exe"):          # wslc.exe = called from inside WSL via interop
        if want in ("", "wslc") and shutil.which(exe):
            return [exe]
    if want in ("", "docker") and shutil.which("docker"):
        return ["docker"]
    return ["wslc" if want in ("", "wslc") else want]


CLI = _detect()
NAME = "docker" if CLI[0] == "docker" else "wslc"


# ------------------------------------------------------------------ target: local or Cloud

def load_cloud() -> dict | None:
    """Saved Cloud connection ({enabled, host, port, secure, user, password}), or None."""
    try:
        return json.loads(CLOUD_FILE.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def save_cloud(conn: dict) -> None:
    CLOUD_FILE.parent.mkdir(exist_ok=True)
    CLOUD_FILE.touch(mode=0o600)
    CLOUD_FILE.write_text(json.dumps(conn, indent=2), encoding="utf-8")


CLOUD: dict | None = None       # the active Cloud connection; None = local server
CONTAINER = LOCAL_CONTAINER     # the container clickhouse-client runs in


def set_target(conn: dict | None) -> None:
    global CLOUD, CONTAINER
    CLOUD = conn
    CONTAINER = CLIENT_CONTAINER if conn else LOCAL_CONTAINER


_saved = load_cloud()
if _saved and _saved.get("enabled"):
    set_target(_saved)


def client_cmd() -> list[str]:
    return ["clickhouse-client"] + (["--config-file", CLIENT_CONFIG] if CLOUD else [])


def write_client_config() -> bool:
    """Put the connection details in the client container (via stdin, never on a command line)."""
    c = CLOUD
    xml = f"""<config>
<host>{escape(c["host"])}</host><port>{int(c.get("port", 9440))}</port>
<secure>{1 if c.get("secure", True) else 0}</secure>
<user>{escape(c["user"])}</user><password>{escape(c["password"])}</password>
<openSSL><client><loadDefaultCAFile>true</loadDefaultCAFile><verificationMode>strict</verificationMode>
<invalidCertificateHandler><name>RejectCertificateHandler</name></invalidCertificateHandler></client></openSSL>
</config>"""
    p = subprocess.run(CLI + ["exec", "-i", CONTAINER, "sh", "-c", f"umask 077; cat > {CLIENT_CONFIG}"],
                       input=xml, capture_output=True, text=True, encoding="utf-8", timeout=60)
    return p.returncode == 0


# ------------------------------------------------------------------ container lifecycle

def host_path(p: Path) -> str:
    """Path as the container CLI expects it (Windows path for wslc called from WSL)."""
    if CLI[0] == "wslc.exe" and sys.platform.startswith("linux"):
        return subprocess.run(["wslpath", "-w", str(p)], capture_output=True, text=True).stdout.strip()
    return str(p)


def _cli(*args: str, timeout: float = 600) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(CLI + list(args), capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=timeout)
    except FileNotFoundError:
        sys.exit(f"`{CLI[0]}` not found. Install WSL Containers with `wsl --update` "
                 "(or set LINGS_ENGINE=docker to use Docker).")


def state(container: str | None = None) -> str:
    """'running', 'stopped' or 'missing'."""
    # Both docker and wslc print one JSON object per container with --format json.
    container = container or CONTAINER
    p = _cli("ps", "-a", "--format", "json", timeout=60)
    for line in p.stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            c = json.loads(line)
        except json.JSONDecodeError:
            continue
        names = str(c.get("Names") or c.get("Name") or "").lstrip("/").split(",")
        if container in names:
            st = str(c.get("State") or c.get("Status") or "").lower()
            return "running" if st.startswith(("running", "up")) else "stopped"
    return "missing"


def _run_args() -> list[str]:
    if CLOUD:
        return ["run", "-d", "--name", CONTAINER, "-m", CLIENT_MEMORY,
                "-v", f"{CLIENT_VOLUME}:{USER_FILES}", "--entrypoint", "sleep", IMAGE, "infinity"]
    cfg = ROOT / "config"
    snap = ROOT / "data" / "snapshot"
    snap.mkdir(parents=True, exist_ok=True)
    args = ["run", "-d", "--name", CONTAINER, "-m", MEMORY,
            "--ulimit", "nofile=262144:262144",
            "-e", "CLICKHOUSE_SKIP_USER_SETUP=1",
            "-p", "127.0.0.1:8123:8123", "-p", "127.0.0.1:9000:9000",
            "-v", f"{VOLUME}:/var/lib/clickhouse",
            "-v", f"{host_path(cfg / 'server.xml')}:/etc/clickhouse-server/config.d/lings.xml:ro",
            "-v", f"{host_path(cfg / 'users.xml')}:/etc/clickhouse-server/users.d/lings.xml:ro",
            # Outside /var/lib/clickhouse: the image's entrypoint chowns that tree.
            "-v", f"{host_path(snap)}:/snapshot:ro"]
    return args + [IMAGE]


def _wait_ready(timeout: float = 90, log=print) -> bool:
    t0 = time.time()
    err = ""
    while time.time() - t0 < timeout:
        try:
            p = _cli("exec", "-i", CONTAINER, *client_cmd(), "-q", "SELECT 1", timeout=60 if CLOUD else 30)
        except subprocess.TimeoutExpired:
            err = "the connection timed out"
            continue
        if p.returncode == 0 and p.stdout.strip() == "1":
            return True
        err = p.stderr.strip()
        if CLOUD and "AUTHENTICATION_FAILED" in err:
            log("ClickHouse Cloud rejected the user name or password.")
            return False
        time.sleep(1.5)
    if CLOUD:
        log(f"No answer from {CLOUD['host']}: {(err.splitlines() or ['unknown error'])[0][:300]}")
        log("Check the host name, that the service isn't stopped, and that its IP access list allows you.")
    return False


def _up_cloud(log) -> bool:
    s = state()
    if s != "running":
        if s == "missing":
            log(f"Creating the client container '{CONTAINER}' ({NAME}) ...")
            _cli("volume", "create", CLIENT_VOLUME)
            p = _cli(*_run_args(), timeout=1800)
        else:
            p = _cli("start", CONTAINER)
        if p.returncode != 0:
            log((p.stderr or p.stdout).strip())
            return False
    if not write_client_config():
        log("Could not write the connection settings into the client container.")
        return False
    log(f"Connecting to {CLOUD['host']} (an idle service takes a moment to wake up) ...")
    return _wait_ready(120, log)


def up(log=print) -> bool:
    """Create or start the container and wait until ClickHouse answers."""
    if CLOUD:
        return _up_cloud(log)
    s = state()
    if s == "running":
        return _wait_ready(30)
    if s == "stopped":
        log(f"Starting ClickHouse ({NAME} container '{CONTAINER}') ...")
        p = _cli("start", CONTAINER)
    else:
        log(f"Creating ClickHouse ({NAME} container '{CONTAINER}', {IMAGE}) ...")
        _cli("volume", "create", VOLUME)
        p = _cli(*_run_args(), timeout=1800)   # may pull the image on first run
    if p.returncode != 0:
        log((p.stderr or p.stdout).strip())
        return False
    if _wait_ready():
        return True
    log("ClickHouse did not come up. Last log lines:")
    log("\n".join(_cli("logs", CONTAINER).stdout.splitlines()[-15:]))
    return False


def down(log=print, container: str | None = None) -> bool:
    container = container or CONTAINER
    if state(container) != "running":
        log(f"Container '{container}' is not running.")
        return True
    p = _cli("stop", container, timeout=120)
    if p.returncode != 0:
        log((p.stderr or p.stdout).strip())
    return p.returncode == 0


def forget_client() -> None:
    """Remove the client container (it holds the Cloud password)."""
    if state(CLIENT_CONTAINER) != "missing":
        _cli("stop", CLIENT_CONTAINER, timeout=120)
        _cli("rm", CLIENT_CONTAINER, timeout=120)


def recreate(log=print) -> bool:
    """Drop and re-create the container (data lives in the volume, so it is kept)."""
    if state() != "missing":
        _cli("stop", CONTAINER, timeout=120)
        _cli("rm", CONTAINER, timeout=120)
    return up(log)
