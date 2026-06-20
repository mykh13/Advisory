"""Tests for JSON history storage and Layer 1 system prompt composition."""
from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from agent.data.seed import get_store
from agent.deps import AgentDeps
from agent.history.store import (
    DialogueTurn,
    extract_dialogue_turns,
    load_recent_turns,
    save_conversation,
    short_term_turn_limit,
)
from agent.loop.context import build_system_prompt


class HistoryStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.mkdtemp()
        self._root = Path(self._tmpdir)

    def tearDown(self) -> None:
        shutil.rmtree(self._tmpdir, ignore_errors=True)

    @mock.patch("agent.history.store._history_root")
    def test_save_and_load_recent_turns(self, root_mock: mock.Mock) -> None:
        root_mock.return_value = self._root
        messages = [
            {"role": "system", "content": "sys"},
            {"role": "user", "content": "Advisor request:\nMorning briefing please"},
            {"role": "assistant", "content": "Here is your briefing summary."},
        ]
        save_conversation(
            advisor_id="adv_001",
            client_id="cli_001",
            task="Morning briefing please",
            messages=messages,
            status="answered",
            run_id="run_001",
        )

        turns = load_recent_turns("adv_001", "cli_001")
        self.assertEqual(len(turns), 2)
        self.assertEqual(turns[0].role, "user")
        self.assertIn("Morning briefing", turns[0].content)
        self.assertEqual(turns[1].role, "assistant")

        path = self._root / "adv_001" / "run_001.json"
        self.assertTrue(path.is_file())
        record = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(record["advisor_id"], "adv_001")
        self.assertEqual(record["client_id"], "cli_001")
        self.assertEqual(record["task"], "Morning briefing please")
        self.assertEqual(record["status"], "answered")

    def test_extract_dialogue_turns_skips_session_context(self) -> None:
        messages = [
            {"role": "user", "content": "Advisor request:\nRoute unit trust need"},
            {"role": "user", "content": "# SESSION CONTEXT\nAdvisor: foo"},
            {"role": "assistant", "content": "Routing complete."},
        ]
        turns = extract_dialogue_turns(messages)
        self.assertEqual(len(turns), 2)
        self.assertFalse(any("# SESSION CONTEXT" in t.content for t in turns))


class Layer1ContextTests(unittest.TestCase):
    def test_build_system_prompt_includes_long_and_short_term(self) -> None:
        store = get_store()
        deps = AgentDeps(store=store, advisor_id="adv_001", client_id="cli_001")
        short_term = [
            DialogueTurn(role="user", content="Advisor request:\nPrior task"),
            DialogueTurn(role="assistant", content="Prior answer"),
        ]
        prompt = build_system_prompt(deps, short_term_turns=short_term)

        self.assertIn("HARD RULES", prompt)
        self.assertIn("## Long-term preferences", prompt)
        self.assertIn("Aisyah Rahman", prompt)
        self.assertIn("Prefer concise bullet summaries", prompt)
        self.assertIn("Communication style:", prompt)
        self.assertIn("## Recent conversation (short-term memory)", prompt)
        self.assertIn("Prior task", prompt)
        self.assertIn("Prior answer", prompt)

    def test_short_term_turn_limit_respects_env(self) -> None:
        with mock.patch.dict("os.environ", {"SHORT_TERM_TURN_LIMIT": "6", "HISTORY_TURN_LIMIT": ""}):
            self.assertEqual(short_term_turn_limit(), 6)
        with mock.patch.dict("os.environ", {"SHORT_TERM_TURN_LIMIT": "", "HISTORY_TURN_LIMIT": "10"}):
            self.assertEqual(short_term_turn_limit(), 10)


if __name__ == "__main__":
    unittest.main()
