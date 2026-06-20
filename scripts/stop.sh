#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/common.sh
source "${SCRIPT_DIR}/lib/common.sh"

service="${1:-all}"

case "${service}" in
  backend)
    stop_service backend
    ;;
  frontend)
    stop_service frontend
    ;;
  agent)
    stop_agent
    ;;
  all)
    stop_service frontend
    stop_service backend
    stop_agent
    ;;
  -h | --help | help)
    usage_stop
    ;;
  *)
    echo "error: unknown service '${service}'" >&2
    usage_stop >&2
    exit 1
    ;;
esac
