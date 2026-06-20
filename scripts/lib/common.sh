#!/usr/bin/env bash
# Shared helpers for fintech service scripts.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
PID_DIR="${SCRIPT_DIR}/.pids"
LOG_DIR="${SCRIPT_DIR}/logs"
VENV_PYTHON="${PROJECT_ROOT}/.venv/bin/python"

BACKEND_PORT="${BACKEND_PORT:-8000}"
FRONTEND_PORT="${FRONTEND_PORT:-3000}"

ensure_dirs() {
  mkdir -p "${PID_DIR}" "${LOG_DIR}"
}

pid_file() {
  echo "${PID_DIR}/$1.pid"
}

log_file() {
  echo "${LOG_DIR}/$1.log"
}

is_running() {
  local name="$1"
  local pf
  pf="$(pid_file "${name}")"
  if [[ ! -f "${pf}" ]]; then
    return 1
  fi
  local pid
  pid="$(cat "${pf}")"
  if [[ -z "${pid}" ]]; then
    return 1
  fi
  if kill -0 "${pid}" 2>/dev/null; then
    return 0
  fi
  rm -f "${pf}"
  return 1
}

require_venv() {
  if [[ ! -x "${VENV_PYTHON}" ]]; then
    echo "error: missing venv at ${PROJECT_ROOT}/.venv" >&2
    echo "Create it from ${PROJECT_ROOT} and install dependencies first." >&2
    exit 1
  fi
}

require_pnpm() {
  if ! command -v pnpm >/dev/null 2>&1; then
    echo "error: pnpm not found in PATH" >&2
    exit 1
  fi
}

stop_service() {
  local name="$1"
  local pf
  pf="$(pid_file "${name}")"

  if ! is_running "${name}"; then
    echo "${name}: not running"
    rm -f "${pf}"
    return 0
  fi

  local pid
  pid="$(cat "${pf}")"
  echo "${name}: stopping pid ${pid}..."
  kill "${pid}" 2>/dev/null || true

  local i=0
  while kill -0 "${pid}" 2>/dev/null && [[ "${i}" -lt 20 ]]; do
    sleep 0.5
    i=$((i + 1))
  done

  if kill -0 "${pid}" 2>/dev/null; then
    echo "${name}: force killing pid ${pid}..."
    kill -9 "${pid}" 2>/dev/null || true
  fi

  rm -f "${pf}"
  echo "${name}: stopped"
}

start_backend() {
  ensure_dirs
  require_venv

  if is_running backend; then
    echo "backend: already running (pid $(cat "$(pid_file backend)"), port ${BACKEND_PORT})"
    return 0
  fi

  cd "${PROJECT_ROOT}"
  nohup "${VENV_PYTHON}" -m uvicorn backend.app.main:app \
    --host 127.0.0.1 \
    --port "${BACKEND_PORT}" \
    >>"$(log_file backend)" 2>&1 &
  echo $! >"$(pid_file backend)"
  echo "backend: started pid $(cat "$(pid_file backend)") -> http://127.0.0.1:${BACKEND_PORT}"
  echo "backend: logs -> $(log_file backend)"
}

start_frontend() {
  ensure_dirs
  require_pnpm

  if is_running frontend; then
    echo "frontend: already running (pid $(cat "$(pid_file frontend)"), port ${FRONTEND_PORT})"
    return 0
  fi

  cd "${PROJECT_ROOT}/frontend"
  nohup pnpm dev -- -p "${FRONTEND_PORT}" >>"$(log_file frontend)" 2>&1 &
  echo $! >"$(pid_file frontend)"
  echo "frontend: started pid $(cat "$(pid_file frontend)") -> http://localhost:${FRONTEND_PORT}"
  echo "frontend: logs -> $(log_file frontend)"
}

agent_info() {
  cat <<EOF
agent: CLI tool (not a long-running server)

  Smoke test (offline):
    cd ${PROJECT_ROOT} && ${VENV_PYTHON} -m agent.run --smoke

  Live CLI run:
    cd ${PROJECT_ROOT} && ${VENV_PYTHON} -m agent.run --auto-approve "your task here"

  HTTP API (agent embedded in backend):
    POST http://127.0.0.1:${BACKEND_PORT}/chat

  Env: agent/.env (GEMINI_API_KEY or GOOGLE_API_KEY)
EOF
}

start_agent() {
  require_venv
  agent_info
  echo ""
  echo "agent: no daemon to start — use backend /chat or run agent.run directly"
}

stop_agent() {
  echo "agent: no daemon to stop (CLI-only; chat runs inside backend)"
}

usage_start() {
  cat <<EOF
Usage: $(basename "$0") [backend|frontend|agent|all]

  backend   FastAPI on port ${BACKEND_PORT} (default)
  frontend  Next.js dev server on port ${FRONTEND_PORT} (default)
  agent     Show CLI / API usage (not a daemon)
  all       Start backend + frontend
EOF
}

usage_stop() {
  cat <<EOF
Usage: $(basename "$0") [backend|frontend|agent|all]

  backend   Stop FastAPI
  frontend  Stop Next.js dev server
  agent     No-op (CLI-only)
  all       Stop backend + frontend
EOF
}
