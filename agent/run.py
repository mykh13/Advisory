"""CLI entry for the fintech advisory ReAct agent.

Examples:
  # Offline smoke test — exercises the deterministic engine, NO network/key needed
  python -m agent.run --smoke

  # Live run against Gemini (reads GEMINI_API_KEY from agent/.env)
  python -m agent.run "I met Mr Tan. He wants to invest in unit trusts and set up a will for his kids."

  # Auto-approve gated writes (memory_update), prompted tool-calling mode
  python -m agent.run --auto-approve --tool-mode prompted "Give me my morning briefing"
"""
from __future__ import annotations

import argparse
import json
import os
import sys

from agent._env import load_env
from agent.data.seed import get_store
from agent.deps import AgentDeps
from agent.llm import DEFAULT_GEMINI_MODEL


def _approval(auto: bool):
    if auto:
        return lambda name, args: True

    def ask(name: str, args: dict) -> bool:
        resp = input(f"[approve] run gated tool {name}({json.dumps(args)})? [y/N] ").strip().lower()
        return resp in {"y", "yes"}

    return ask


def smoke() -> int:
    """Run the deterministic tools directly — no LLM, no network."""
    from agent.tools import briefing, learning, memory, needs, routing

    store = get_store()
    deps = AgentDeps(store=store, llm=None, advisor_id="adv_001", client_id="cli_001")

    print("=== SMOKE: deterministic engine (no network) ===\n")

    print("[memory_search]")
    print(json.dumps(memory.search(deps), indent=2, default=str))

    text = "Mr Tan wants to invest in unit trusts and set up a will for his children."
    print("\n[needs_detect] (keyword fallback)")
    detected = needs.detect(deps, text)
    print(json.dumps(detected, indent=2))

    print("\n[routing_route] per detected need (THE MOAT):")
    for code in detected["detected_needs"]:
        result = routing.route(deps, code)
        print(f"\n--- need: {code} -> class: {result.get('routing_class')} ---")
        print(json.dumps(result, indent=2, default=str))

    print("\n[learning_suggest] for investment_unit_trust:")
    print(json.dumps(learning.suggest(deps, "investment_unit_trust"), indent=2, default=str))

    print("\n[briefing_assemble]")
    print(json.dumps(briefing.assemble(deps), indent=2, default=str))

    print("\n=== SMOKE OK ===")
    return 0


def main(argv: list[str] | None = None) -> int:
    load_env()
    parser = argparse.ArgumentParser(description="Fintech advisory ReAct agent")
    parser.add_argument("task", nargs="*", help="the advisor request")
    parser.add_argument("--smoke", action="store_true", help="offline deterministic test (no LLM)")
    parser.add_argument("--model", default=os.getenv("LLM_MODEL", DEFAULT_GEMINI_MODEL))
    parser.add_argument(
        "--provider",
        default=os.getenv("LLM_PROVIDER", "custom"),
        help="registry provider (default: LLM_PROVIDER env or custom→Gemini compat)",
    )
    parser.add_argument(
        "--tool-mode",
        choices=["native", "prompted"],
        default=os.getenv("TOOL_MODE", "native"),
    )
    parser.add_argument("--advisor", default="adv_001")
    parser.add_argument("--client", default="cli_001")
    parser.add_argument("--session", default=None, help="resume or tag a session id (optional)")
    parser.add_argument("--max-steps", type=int, default=12)
    parser.add_argument("--auto-approve", action="store_true", help="auto-approve gated writes")
    parser.add_argument("--trace", action="store_true", help="write a JSONL trace under agent/traces/")
    args = parser.parse_args(argv)

    if args.smoke:
        return smoke()

    if not args.task:
        parser.error("provide a task, or use --smoke")

    from agent.llm import LLM
    from agent.loop import ReActAgent, Tracer

    try:
        llm = LLM.from_env(provider=args.provider, model=args.model)
    except Exception as exc:  # noqa: BLE001 - surface config errors plainly
        print(f"Failed to init LLM: {exc}", file=sys.stderr)
        print(
            "Set provider credentials in agent/.env (e.g. OPENROUTER_API_KEY, GEMINI_API_KEY), "
            "or use --smoke for an offline test.",
            file=sys.stderr,
        )
        return 2

    store = get_store()
    deps = AgentDeps(
        store=store,
        llm=llm,
        advisor_id=args.advisor,
        client_id=args.client,
        session_id=args.session,
    )
    agent = ReActAgent(
        llm,
        deps,
        tool_mode=args.tool_mode,
        tracer=Tracer(enabled=args.trace),
        approve=_approval(args.auto_approve),
    )
    result = agent.run(" ".join(args.task), max_steps=args.max_steps)
    print("\n=== RESULT ===")
    print(json.dumps(result, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
