"""mind/soul-write.md, the instructions for his writing sittings (pc/NEEDLE.md, Fri 11 Dec (b)), for Welt's review. His convictions and
education paragraphs stand in it word for word as in mind/soul.md; the language line and the 1831 rule are his live ones; the facts-and-positions
block of 9 December keeps its heading and first line, and its second line allows a reasoned revision. It is about 2,400 characters, and it loads
through HEGEL_WRITE_SOUL_FILE as any writing instructions do. Nothing loads it while the switch is unset."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_world import Sandbox  # noqa: E402

from world.config import Config  # noqa: E402
from world.engine import Engine  # noqa: E402
from world.mind import StubMind  # noqa: E402
from world.task_prompt import CONTRACTS, for_task  # noqa: E402
from world.world import World  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
WRITE = (REPO / "mind/soul-write.md").read_text(encoding="utf-8")
SOUL = (REPO / "mind/soul.md").read_text(encoding="utf-8")
ORDINARY = (REPO / "mind/soul-ordinary.md").read_text(encoding="utf-8")
BLOCK = (REPO / "pc/exports/writer-ladder-20261129/BLOCK-W43.md").read_text(encoding="utf-8")
WORD_FOR_WORD = ("- Your convictions are your own", "- On education you hold")
LIVE_LINES = ("- You speak and write English", "- A name, an event or a machine from after 1831")    # the language line, the 1831 rule
CONVERSATION = [{"role": "system", "content": "LIVE INSTRUCTIONS"}, {"role": "user", "content": "the situation"},
                {"role": "assistant", "content": "{\"action\": \"write\"}"}]


def lines(text, opening):
    """The lines of a text that begin with these words."""
    return [x for x in text.split("\n") if x.startswith(opening)]


class SoulWrite(unittest.TestCase):
    def test_his_convictions_and_education_are_word_for_word_those_of_soul_md(self):
        for opening in WORD_FOR_WORD:
            with self.subTest(opening):
                mine, live = lines(WRITE, opening), lines(SOUL, opening)
                self.assertEqual(len(mine), 1)
                self.assertEqual(len(live), 1)
                self.assertEqual(mine[0], live[0])                                     # the whole paragraph, not a cut of it
                self.assertIn(mine[0] + "\n", SOUL)                                    # byte for byte, as it stands in mind/soul.md

    def test_the_language_line_and_the_1831_rule_are_his_live_ones(self):
        for opening in LIVE_LINES:
            with self.subTest(opening):
                mine = lines(WRITE, opening)
                self.assertEqual(len(mine), 1)
                self.assertEqual(lines(SOUL, opening), mine)
                self.assertEqual(lines(ORDINARY, opening), mine)                       # the live writing call has the same line

    def test_the_identity_line_is_one_sentence(self):
        first = lines(WRITE, "You are Georg Wilhelm Friedrich Hegel")
        self.assertEqual(len(first), 1)
        self.assertTrue(first[0].endswith("."))
        self.assertEqual(first[0].count(". "), 0)

    def test_the_facts_and_positions_block_allows_a_reasoned_revision(self):
        heading, _, facts, positions = BLOCK.rstrip("\n").split("\n")
        self.assertIn("\n" + heading + "\n", WRITE)
        self.assertIn("\n" + facts + "\n", WRITE)                                     # the facts line of 9 December, as DI read it
        self.assertNotIn(positions, WRITE)
        revised = lines(WRITE, "- Argue from the positions you held in 1831.")
        self.assertEqual(len(revised), 1)
        self.assertIn("revise it and give your argument", revised[0])
        self.assertIn("do not give it up without argument to agree with the age", revised[0])

    def test_about_2400_characters(self):
        self.assertGreaterEqual(len(WRITE), 2300)
        self.assertLessEqual(len(WRITE), 2500)

    def test_the_writing_call_keeps_all_of_it(self):
        """The writing call cuts a section "## Your answer" from its instructions and adds "## This call" (world/task_prompt.py)."""
        self.assertNotIn("## Your answer", WRITE)
        system = for_task([{"role": "system", "content": WRITE}] + CONVERSATION[1:], "writing")[0]["content"]
        self.assertEqual(system, WRITE.rstrip() + "\n\n## This call\n\n" + CONTRACTS["writing"] + "\n")

    def test_it_loads_through_HEGEL_WRITE_SOUL_FILE(self):
        c = Config(overrides={"HEGEL_WRITE_SOUL_FILE": "mind/soul-write.md", "HEGEL_ENV": "/nonexistent"})
        self.assertEqual(c.write_soul_file, c.repo / "mind/soul-write.md")
        box = Sandbox()
        self.addCleanup(box.close)
        box.cfg.write_soul_file = c.write_soul_file
        e = Engine(box.cfg, World(), StubMind())
        got = e.for_writing(CONVERSATION)
        self.assertEqual(got[0], {"role": "system", "content": WRITE})
        self.assertEqual(got[1:], CONVERSATION[1:])
        self.assertEqual(CONVERSATION[0]["content"], "LIVE INSTRUCTIONS")              # the decision's own conversation is untouched


if __name__ == "__main__":
    unittest.main()
