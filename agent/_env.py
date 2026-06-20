"""Minimal .env loader — avoids a python-dotenv dependency.

Reads ``agent/.env`` (or a given path) and populates ``os.environ`` for any key
not already set. Intentionally tiny: ``KEY=VALUE`` lines, ``#`` comments, optional
surrounding quotes. Anything fancier should use a real dotenv library.
"""
from __future__ import annotations

import os
from pathlib import Path

_DEFAULT_ENV = Path(__file__).resolve().parent / ".env"


def load_env(path: str | os.PathLike[str] | None = None, *, override: bool = False) -> dict[str, str]:
    """Load KEY=VALUE pairs from a .env file into os.environ.

    Returns the parsed mapping. Existing environment values win unless
    ``override`` is set. Missing files are a no-op (returns ``{}``).
    """
    env_path = Path(path) if path is not None else _DEFAULT_ENV
    parsed: dict[str, str] = {}
    if not env_path.is_file():
        return parsed

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if not key:
            continue
        parsed[key] = value
        if override or key not in os.environ:
            os.environ[key] = value
    return parsed
