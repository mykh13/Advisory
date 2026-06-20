#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/common.sh
source "${SCRIPT_DIR}/lib/common.sh"

echo "fintech services (ports: backend=${BACKEND_PORT}, frontend=${FRONTEND_PORT})"
echo ""

for svc in backend frontend; do
  if is_running "${svc}"; then
    echo "${svc}: running (pid $(cat "$(pid_file "${svc}")"))"
  else
    echo "${svc}: stopped"
  fi
done

echo "agent: CLI-only (see ./start.sh agent)"
