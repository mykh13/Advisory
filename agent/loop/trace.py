"""Per-step trace logging — the eval dataset + time-travel debugger.

Each step appends one JSON line: the context sent, the model response, and every
tool call with its result. Mirrors the reference agent's tracer.
"""
from __future__ import annotations

import json
import os
from datetime import datetime
from typing import Any


class Tracer:
    def __init__(self, run_dir: str = "traces", enabled: bool = True):
        self.enabled = enabled
        self._step = 0
        self.path = ""
        if not enabled:
            return
        os.makedirs(run_dir, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        self.path = os.path.join(run_dir, f"run-{stamp}.jsonl")

    def log(self, record: dict[str, Any]) -> None:
        if not self.enabled:
            return
        self._step += 1
        record = {"step": self._step, "ts": datetime.now().isoformat(), **record}
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")
