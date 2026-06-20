#!/usr/bin/env bash
# Start backend + frontend (and print agent CLI/API info).
set -euo pipefail
exec "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/start.sh" all
