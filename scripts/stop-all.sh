#!/usr/bin/env bash
# Stop backend + frontend.
set -euo pipefail
exec "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/stop.sh" all
