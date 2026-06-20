"""Tests for JSON history storage and Layer 1 context composition."""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from agent.data.seed import get_store
from agent.deps import AgentDeps
from agent.history import (
    extract_dialogue_turns,
    filter_messages_for_history,
    load_recent_turn_pairs,
    save_run,
    short_term_turn_limit,
)
from agent.loop import context as ctx


class HistoryModuleTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self._history_dir = Path(self._tmpdir.name)
        os.environ["HISTORY_DIR"] = str(self._history_dir)
        os.environ["HISTORY_TURN_LIMIT"] = "3"

    def tearDown(self) -> None:
        self._tmpdir.cleanup()
        os.environ.pop("HISTORY_DIR", None)
        os.environ.pop("HISTORY_TURN_LIMIT", None)

    def test_filter_messages_strips_layer2_env(self) -> None:
        raw = [
            {"role": "system", "content": "core"},
            {"role": "user", "content": "Advisor request:\nHello"},
            {"role": "user", "content": "# SESSION CONTEXT\nAdvisor: foo"},
            {"role": "assistant", "content": "Hi there"},
        ]
        kept = filter_messages_for_history(raw)
        self.assertEqual(len(kept), 2)
        self.assertEqual(kept[0]["content"], "Advisor request:\nHello")
        self.assertEqual(kept[1]["content"], "Hi there")

    def test_save_and_load_recent_turn_pairs(self) -> None:
        save_run(
            session_id="sess_a",
            advisor_id="adv_001",
            client_id="cli_001",
            messages=[
                {"role": "user", "content": "Advisor request:\nFirst task"},
                {"role": "assistant", "content": "First answer"},
            ],
            metadata={"status": "answered"},
        )
        save_run(
            session_id="sess_b",
            advisor_id="adv_001",
            client_id="cli_001",
            messages=[
                {"role": "user", "content": "Advisor request:\nSecond task"},
                {"role": "assistant", "content": "Second answer"},
            ],
            metadata={"status": "answered"},
        )
        turns = load_recent_turn_pairs("adv_001", "cli_001")
        self.assertEqual(len(turns), 2)
        self.assertIn("Second task", turns[-1]["user"])
        self.assertEqual(short_term_turn_limit(), 3)

    def test_extract_dialogue_turns_aggregates_react(self) -> None:
        messages = filter_messages_for_history([
            {"role": "user", "content": "Advisor request:\nDo briefing"},
            {"role": "assistant", "content": "Checking…", "tool_calls": [{}]},
            {"role": "tool", "content": "{}"},
            {"role": "assistant", "content": "Briefing ready."},
        ])
        turns = extract_dialogue_turns(messages)
        self.assertEqual(len(turns), 3)
        self.assertEqual(turns[0].role, "user")
        self.assertEqual(turns[-1].content, "Briefing ready.")


class ContextCompositionTests(unittest.TestCase):
    def test_build_system_prompt_includes_memory_sections(self) -> None:
        store = get_store()
        deps = AgentDeps(store=store, advisor_id="adv_001", client_id="cli_001")
        prompt = ctx.build_system_prompt(
            deps,
            short_term_turns=[{"user": "Prior question", "assistant": "Prior answer"}],
        )
        self.assertIn("HARD RULES", prompt)
        self.assertIn("Long-term preferences", prompt)
        self.assertIn("Aisyah Rahman", prompt)
        self.assertIn("Prefer concise bullet summaries", prompt)
        self.assertIn("Recent conversation", prompt)
        self.assertIn("Prior question", prompt)

    def test_long_term_preferences_from_seed(self) -> None:
        store = get_store()
        deps = AgentDeps(store=store, advisor_id="adv_001", client_id="cli_001")
        prompt = ctx.build_system_prompt(deps, short_term_turns=[])
        self.assertIn("Mr Tan Wei Ming", prompt)
        self.assertIn("education planning", prompt.lower())


if __name__ == "__main__":
    unittest.main()
