"""The ReAct loop — hand-rolled, no agent framework.

Supports two tool-calling modes so any OpenAI-compatible model works (Gemini via
its compat layer uses ``native``):
  - native  : OpenAI tools= API + structured tool_calls
  - prompted: the model emits a JSON action we parse (small / non-tool models)

Per turn:
  1. render the dynamic SESSION CONTEXT (Layer 2) and append it
  2. ask the model (native tools OR prompted JSON)
  3. execute the tool call(s), gating writes via the human-in-the-loop approval
  4. feed results back; repeat until finish, a final answer, or max_steps

The model orchestrates (decides which tools to call); the deterministic routing
tool decides the partner. The loop never computes a routing decision itself.
"""
from __future__ import annotations

import json
from typing import Any, Callable

from agent.deps import AgentDeps
from agent.history import load_recent_turn_pairs, new_session_id, save_run
from agent.llm import LLM, LLMError, _extract_json_object
from agent.loop import context as ctx
from agent.loop.trace import Tracer
from agent.tools import registry as toolkit

ApprovalFn = Callable[[str, dict[str, Any]], bool]
EmitFn = Callable[[dict[str, Any]], None]


class ReActAgent:
    def __init__(
        self,
        llm: LLM,
        deps: AgentDeps,
        *,
        tool_mode: str = "native",
        tracer: Tracer | None = None,
        approve: ApprovalFn | None = None,
        verbose: bool = True,
        emit: EmitFn | None = None,
    ) -> None:
        self.llm = llm
        self.deps = deps
        self.tool_mode = tool_mode
        self.tracer = tracer or Tracer(enabled=False)
        self.approve = approve or (lambda name, args: True)
        self.verbose = verbose
        self.emit = emit or (lambda ev: None)

    # ------------------------------------------------------------------ #
    def _say(self, *a: Any) -> None:
        if self.verbose:
            print(*a, flush=True)

    def _run_tool(self, name: str, args: dict[str, Any]) -> Any:
        if toolkit.requires_confirmation(name) and not self.approve(name, args):
            self._say(f"[gate] {name} declined")
            self.emit({"type": "gate", "name": name, "args": args, "status": "declined"})
            return {"error": "declined by human"}
        self._say(f"[act ] {name}({json.dumps(args, ensure_ascii=False)})")
        self.emit({"type": "act", "name": name, "args": args})
        try:
            result = toolkit.execute(self.deps, name, args)
        except Exception as exc:  # surface tool errors back to the model
            self._say(f"[err ] {exc}")
            self.emit({"type": "error", "name": name, "message": str(exc)})
            return {"error": str(exc)}
        self.emit({"type": "result", "name": name, "result": result})
        return result

    # ------------------------------------------------------------------ #
    def run(self, task: str, max_steps: int = 12) -> dict[str, Any]:
        session_id = self.deps.session_id or new_session_id()
        self.deps.session_id = session_id

        short_term = load_recent_turn_pairs(
            self.deps.advisor_id,
            self.deps.client_id,
            exclude_session_id=session_id,
        )
        system_prompt = ctx.build_system_prompt(self.deps, short_term_turns=short_term)

        messages: list[dict[str, Any]] = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": ctx.build_user_message(task)},
        ]
        self._say(f"\n=== TASK ({self.tool_mode}): {task} ===")
        self._say(f"[session] {session_id} · short-term turns: {len(short_term)}")
        self.emit({"type": "task", "task": task, "mode": self.tool_mode, "session_id": session_id})

        scoped = toolkit.scoped_tool_schemas()
        result: dict[str, Any] | None = None
        for step in range(1, max_steps + 1):
            # Layer 2: fresh session context each turn (reflects tool writes).
            env = ctx.build_session_context(self.deps)
            if self.tool_mode == "prompted":
                env += "\n\n" + ctx.build_tool_protocol(scoped)
            messages.append({"role": "user", "content": env})

            if self.tool_mode == "native":
                done, ret = self._step_native(messages, scoped, step)
            else:
                done, ret = self._step_prompted(messages, step)
            if done:
                result = ret or {}
                result["session_id"] = session_id
                self.emit({"type": "done", **result})
                break
        else:
            self._say("\n=== STOPPED (max steps) ===")
            result = {"status": "max_steps", "steps": max_steps, "session_id": session_id}
            self.emit({"type": "done", **result})

        history_path = save_run(
            session_id=session_id,
            advisor_id=self.deps.advisor_id,
            client_id=self.deps.client_id,
            messages=messages,
            metadata={
                "task": task,
                "tool_mode": self.tool_mode,
                "status": result.get("status", "unknown"),
                "summary": result.get("summary", ""),
                "answer": result.get("answer", ""),
                "steps": result.get("steps", max_steps),
            },
            model=self.llm.model,
            provider=getattr(self.llm.runtime, "provider", None),
            task=task,
        )
        result["history_path"] = str(history_path)
        return result

    # ---- native tool-calling step ----
    def _step_native(self, messages, scoped, step) -> tuple[bool, dict[str, Any] | None]:
        request_msgs = json.loads(json.dumps(messages))
        try:
            result = self.llm.create(messages, tools=scoped)
        except LLMError as exc:
            self._say(f"[fatal] LLM error: {exc}")
            return True, {"status": "error", "error": str(exc)}

        assistant = dict(result.raw_message or {})
        assistant.setdefault("role", "assistant")
        if assistant.get("content") is None:
            assistant["content"] = ""
        messages.append(assistant)

        if result.content:
            self._say(f"\n[think] {result.content}")
            self.emit({"type": "think", "text": result.content})

        self._trace(step, "native", request_msgs, result, scoped)

        if not result.tool_calls:
            self._say("\n=== DONE (final answer) ===")
            return True, {"status": "answered", "answer": result.content}

        for tc in result.tool_calls:
            fn = tc.get("function", {}) or {}
            name = fn.get("name", "")
            try:
                args = json.loads(fn.get("arguments") or "{}")
            except json.JSONDecodeError:
                args = {}
            tool_result = self._run_tool(name, args)
            messages.append({
                "role": "tool",
                "tool_call_id": tc.get("id", ""),
                "content": json.dumps(tool_result, ensure_ascii=False, default=str),
            })
            if toolkit.is_terminal(name):
                summary = (tool_result or {}).get("summary", "")
                self._say(f"\n=== FINISHED: {summary} ===")
                return True, {"status": "finished", "summary": summary}
        return False, None

    # ---- prompted (JSON-in-text) step ----
    def _step_prompted(self, messages, step) -> tuple[bool, dict[str, Any] | None]:
        request_msgs = json.loads(json.dumps(messages))
        try:
            result = self.llm.create(messages, tools=None)
        except LLMError as exc:
            self._say(f"[fatal] LLM error: {exc}")
            return True, {"status": "error", "error": str(exc)}

        content = result.content or ""
        messages.append({"role": "assistant", "content": content})
        self._trace(step, "prompted", request_msgs, result, [])

        action = _extract_json_object(content)
        if not action or "tool" not in action:
            self._say(f"\n[think] {content}")
            self._say("\n=== DONE (no actionable JSON) ===")
            return True, {"status": "answered", "answer": content}

        if action.get("thought"):
            self.emit({"type": "think", "text": str(action["thought"])})
            self._say(f"\n[think] {action['thought']}")

        name = action["tool"]
        args = action.get("args", {}) or {}
        tool_result = self._run_tool(name, args)
        messages.append({
            "role": "user",
            "content": f"TOOL_RESULT {name}:\n{json.dumps(tool_result, ensure_ascii=False, default=str)}",
        })
        if toolkit.is_terminal(name):
            summary = (tool_result or {}).get("summary", "")
            self._say(f"\n=== FINISHED: {summary} ===")
            return True, {"status": "finished", "summary": summary}
        return False, None

    # ------------------------------------------------------------------ #
    def _trace(self, step, mode, request_msgs, result, scoped) -> None:
        self.tracer.log({
            "mode": mode,
            "model": self.llm.model,
            "request": {"messages": request_msgs, "tools": scoped},
            "response": {
                "content": result.content,
                "tool_calls": result.tool_calls,
            },
            "usage": result.usage,
        })
