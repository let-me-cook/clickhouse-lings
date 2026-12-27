"""Which container CLI runs ClickHouse, and how to create/start/stop the container.

Default: wslc (WSL Containers, built into Windows). ClickHouse then runs alone in
wslc's own lightweight VM; the runner itself is plain Windows Python. Docker still
works as a fallback (set LINGS_ENGINE=docker, e.g. inside a WSL distro with Docker).

ClickHouse Cloud: after `lings cloud login` the "container" is a small client-only one
(no server, just clickhouse-client), and that client connects to the Cloud service. Every
other module keeps running `<cli> exec <container> clickhouse-client ...` as before.

macOS: ClickHouse Cloud only, and no container at all. The native `clickhouse` binary runs
directly on the Mac (NATIVE below), and exercise files live in .lings/user_files.

The wslc CLI is docker-compatible for everything used here (run, exec -i/-it,
start, stop, ps, logs, volumes, -p, -v, -m, --ulimit).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from xml.sax.saxutils import escape

from . import cloudapi

ROOT = Path(__file__).resolve().parent.parent
LOCAL_CONTAINER = os.environ.get("LINGS_CONTAINER", "clickhouse-lings")
CLIENT_CONTAINER = "clickhouse-lings-client"        # used only for ClickHouse Cloud
CLIENT_VOLUME = "clickhouse-lings-client-files"
CLIENT_MEMORY = "1G"
CONTAINER_FILES = "/var/lib/clickhouse/user_files"  # the path the exercise texts use
CLOUD_FILE = Path(os.environ.get("LINGS_CLOUD_FILE") or ROOT / ".lings" / "cloud.json")
IMAGE = os.environ.get("LINGS_IMAGE", "clickhouse/clickhouse-server:26.11")
VOLUME = "clickhouse-lings-data"
# Exercise files that are also in the repo, so a Cloud server can read them with url().
PUBLIC_DIR = ROOT / "data" / "files"
PUBLIC_URL = os.environ.get("LINGS_FILES_URL",
                            "https://raw.githubusercontent.com/let-me-cook/clickhouse-lings/main/data/files")
MEMORY = os.environ.get("LINGS_MEMORY", "4G")   # container cap; server.xml caps ClickHouse at 3 GB


def _detect() -> list[str]:
    want = os.environ.get("LINGS_ENGINE", "").strip().lower()
    if want == "docker":
        return ["docker"]
    if want == "native" or (not want and sys.platform == "darwin"):
        return [shutil.which("clickhouse") or "clickhouse"]
    for exe in ("wslc", "wslc.exe"):          # wslc.exe = called from inside WSL via interop
        if want in ("", "wslc") and shutil.which(exe):
            return [exe]
    if want in ("", "docker") and shutil.which("docker"):
        return ["docker"]
    return ["wslc" if want in ("", "wslc") else want]


CLI = _detect()
NATIVE = Path(CLI[0]).name == "clickhouse"          # no container: run the binary on this machine
NAME = "native" if NATIVE else "docker" if CLI[0] == "docker" else "wslc"
CLIENT_CONFIG = str(ROOT / ".lings" / "client.xml") if NATIVE else "/root/.lings-client.xml"
USER_FILES = str(ROOT / ".lings" / "user_files") if NATIVE else CONTAINER_FILES
NO_LOCAL_SERVER = ("On this machine lings only works with ClickHouse Cloud (there is no local server). "
                   "Connect with `lings cloud login`, or `lings cloud on` if you did before.")


def tool_cmd(tool: str, *, tty: bool = False, workdir: str | None = None) -> list[str]:
    """Command line that runs `clickhouse-client` or `clickhouse-local` where the files are.

    Without a container the caller has to start it in `workdir` itself.
    """
    if NATIVE:
        # UTC like the container and Cloud; otherwise dates in files shift by the machine's time zone.
        cmd = ["/usr/bin/env", "TZ=UTC"] + CLI + [tool.removeprefix("clickhouse-")]
        # Otherwise all clickhouse-local processes share one locked directory and only one can run.
        return cmd + ["--tmp"] if tool == "clickhouse-local" else cmd
    return CLI + ["exec", "-it" if tty else "-i"] + (["-w", workdir] if workdir else []) + [CONTAINER, tool]


def public_url(path: str) -> str | None:
    """URL of an exercise file ('ex04/products.csv') when the Cloud service can fetch it itself."""
    return f"{PUBLIC_URL}/{path}" if CLOUD and (PUBLIC_DIR / path).is_file() else None


def use_public_files(sql: str) -> str:
    """On Cloud, turn file('exNN/...') into url('https://...') for files that are online."""
    return re.sub(r"\bfile\('(ex\d\d/[^']+)'",
                  lambda m: f"url('{url}'" if (url := public_url(m[1])) else m[0], sql)


def make_dir(path: str) -> None:
    """Create a directory for exercise files."""
    if NATIVE:
        Path(path).mkdir(parents=True, exist_ok=True)
    else:
        _cli("exec", CONTAINER, "mkdir", "-p", path)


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
PASSWORD_CHANGED = 0.0          # when this run set a new Cloud password; it takes a moment to apply
CONTAINER = LOCAL_CONTAINER     # the container clickhouse-client runs in


def set_target(conn: dict | None) -> None:
    global CLOUD, CONTAINER
    CLOUD = conn
    CONTAINER = CLIENT_CONTAINER if conn else LOCAL_CONTAINER


_saved = load_cloud()
if _saved and _saved.get("enabled"):
    set_target(_saved)


def client_cmd(tty: bool = False) -> list[str]:
    if not CLOUD:
        return tool_cmd("clickhouse-client", tty=tty)
    # In the files folder, so FROM INFILE 'exNN/...' works. Without a container the caller goes there.
    return tool_cmd("clickhouse-client", tty=tty, workdir=USER_FILES) + ["--config-file", CLIENT_CONFIG]


def write_client_config() -> bool:
    """Put the connection details where the client runs (never on a command line)."""
    c = CLOUD
    xml = f"""<config>
<host>{escape(c["host"])}</host><port>{int(c.get("port", 9440))}</port>
<secure>{1 if c.get("secure", True) else 0}</secure>
<user>{escape(c["user"])}</user><password>{escape(c["password"])}</password>
<openSSL><client><loadDefaultCAFile>true</loadDefaultCAFile><verificationMode>strict</verificationMode>
<invalidCertificateHandler><name>RejectCertificateHandler</name></invalidCertificateHandler></client></openSSL>
</config>"""
    if NATIVE:
        p = Path(CLIENT_CONFIG)
        p.parent.mkdir(exist_ok=True)
        p.touch(mode=0o600)
        p.write_text(xml, encoding="utf-8")
        return True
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
    if NATIVE:
        return "missing"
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
            p = subprocess.run(client_cmd() + ["-q", "SELECT 1"], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL,
                               timeout=60 if CLOUD else 30)
        except subprocess.TimeoutExpired:
            err = "the connection timed out"
            continue
        if p.returncode == 0 and p.stdout.strip() == "1":
            return True
        err = p.stderr.strip()
        if CLOUD and "AUTHENTICATION_FAILED" in err and time.time() > PASSWORD_CHANGED + 90:
            log("ClickHouse Cloud rejected the user name or password.")
            return False
        time.sleep(1.5)
    if CLOUD:
        log(f"No answer from {CLOUD['host']}: {(err.splitlines() or ['unknown error'])[0][:300]}")
        log("Check the host name, that the service isn't stopped, and that its IP access list allows you.")
    return False


def _up_cloud(log) -> bool:
    if NATIVE:
        if not shutil.which(CLI[0]):
            log("The `clickhouse` program is not installed. Install it with: brew install --cask clickhouse")
            return False
        make_dir(USER_FILES)
    elif (s := state()) != "running":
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
        log("Could not write the connection settings for clickhouse-client.")
        return False
    if CLOUD.get("api"):
        try:
            if not cloudapi.start(CLOUD["api"], log):
                log("The Cloud service did not start; check it in the Cloud console.")
                return False
        except cloudapi.CloudAPIError as e:
            log(str(e))         # the service may be running anyway, so still try to connect
    log(f"Connecting to {CLOUD['host']} (an idle service takes a moment to wake up) ...")
    return _wait_ready(120, log)


def up(log=print) -> bool:
    """Create or start the container and wait until ClickHouse answers."""
    if CLOUD:
        return _up_cloud(log)
    if NATIVE:
        log(NO_LOCAL_SERVER)
        return False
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
    if NATIVE:
        log("Nothing to stop: clickhouse-client only runs while a command needs it.")
        return True
    if state(container) != "running":
        log(f"Container '{container}' is not running.")
        return True
    p = _cli("stop", container, timeout=120)
    if p.returncode != 0:
        log((p.stderr or p.stdout).strip())
    return p.returncode == 0


def forget_client() -> None:
    """Remove the client's copy of the Cloud password (with its container, if there is one)."""
    if NATIVE:
        Path(CLIENT_CONFIG).unlink(missing_ok=True)
        return
    if state(CLIENT_CONTAINER) != "missing":
        _cli("stop", CLIENT_CONTAINER, timeout=120)
        _cli("rm", CLIENT_CONTAINER, timeout=120)


def recreate(log=print) -> bool:
    """Drop and re-create the container (data lives in the volume, so it is kept)."""
    if state() != "missing":
        _cli("stop", CONTAINER, timeout=120)
        _cli("rm", CONTAINER, timeout=120)
    return up(log)
