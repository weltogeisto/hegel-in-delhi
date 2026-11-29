"""HEGEL_WRITE_SOUL_FILE: his writing calls are given other instructions (the fuller ones of the ceiling test's arm C), and his decisions keep
his live ones. Unset, nothing changes."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_world import Sandbox  # noqa: E402

from world.config import Config  # noqa: E402
from world.engine import Engine  # noqa: E402
from world.mind import StubMind  # noqa: E402
from world.world import World  # noqa: E402

CONVERSATION = [{"role": "system", "content": "LIVE INSTRUCTIONS"}, {"role": "user", "content": "the situation"},
                {"role": "assistant", "content": "{\"action\": \"write\"}"}]


class WriteSoul(unittest.TestCase):
    def test_the_writing_call_gets_the_other_instructions_and_nothing_else_changes(self):
        box = Sandbox()
        other = Path(box.td.name) / "fuller.md" if hasattr(box, "td") else box.cfg.repo / "fuller.md"
        other.write_text("FULLER INSTRUCTIONS", encoding="utf-8")
        box.cfg.write_soul_file = other
        e = Engine(box.cfg, World(), StubMind())
        got = e.for_writing(CONVERSATION)
        self.assertEqual(got[0], {"role": "system", "content": "FULLER INSTRUCTIONS"})
        self.assertEqual(got[1:], CONVERSATION[1:])
        self.assertEqual(CONVERSATION[0]["content"], "LIVE INSTRUCTIONS")              # the decision's own conversation is untouched

    def test_unset_the_messages_pass_as_they_are(self):
        box = Sandbox()
        box.cfg.write_soul_file = None
        e = Engine(box.cfg, World(), StubMind())
        self.assertIs(e.for_writing(CONVERSATION), CONVERSATION)

    def test_the_config_reads_a_path_relative_to_the_repository(self):
        c = Config(overrides={"HEGEL_WRITE_SOUL_FILE": "mind/soul.md", "HEGEL_ENV": "/nonexistent"})
        self.assertEqual(c.write_soul_file, c.repo / "mind/soul.md")
        self.assertIsNone(Config(overrides={"HEGEL_ENV": "/nonexistent"}).write_soul_file)


if __name__ == "__main__":
    unittest.main()
