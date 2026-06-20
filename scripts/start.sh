#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/common.sh
source "${SCRIPT_DIR}/lib/common.sh"

service="${1:-all}"

case "${service}" in
  backend)
    start_backend
    ;;
  frontend)
    start_frontend
    ;;
  agent)
    start_agent
    ;;
  all)
    start_backend
    start_frontend
    echo ""
    start_agent
    ;;
  -h | --help | help)
    usage_start
    ;;
  *)
    echo "error: unknown service '${service}'" >&2
    usage_start >&2
    exit 1
    ;;
esac
