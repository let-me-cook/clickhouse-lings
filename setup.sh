#!/usr/bin/env bash
# Start ClickHouse and load the shared practice datasets.
# Safe to re-run: already-loaded datasets are skipped.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

case "$PWD" in
  /mnt/[a-z]/*) echo "ERROR: $PWD is on a Windows drive. Move the project into the WSL filesystem (e.g. ~/clickhouse-lings)." >&2; exit 1;;
esac
command -v docker >/dev/null || { echo "ERROR: docker not found. Install Docker Engine inside WSL." >&2; exit 1; }
docker info >/dev/null 2>&1 || { echo "ERROR: Docker daemon not reachable. Try: sudo systemctl start docker" >&2; exit 1; }
docker compose version >/dev/null 2>&1 || { echo "ERROR: 'docker compose' plugin missing." >&2; exit 1; }
command -v python3 >/dev/null || { echo "ERROR: python3 not found." >&2; exit 1; }

echo "==> Starting ClickHouse (docker compose up -d --wait)"
docker compose up -d --wait

echo "==> ClickHouse $(docker exec clickhouse-lings clickhouse-client -q 'SELECT version()') is up"
echo "==> Loading datasets (first run downloads ~1.7 GB from public S3; takes a while)"
export LINGS_ENGINE=docker   # this script is the Docker route; the runner would otherwise prefer wslc.exe
mkdir -p data/snapshot
./lings setup "$@"

echo
echo "All set. Next steps:"
echo "  ./lings list      # see exercises and progress"
echo "  ./lings next      # start the next exercise"
echo "  ./lings client    # open clickhouse-client"
