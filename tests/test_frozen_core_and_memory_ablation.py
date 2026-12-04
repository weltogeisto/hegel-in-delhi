"""Two pieces of Gemini 4 Neon's dream branch (58b52d17, 4 December), taken without its dream engine: the trainer's frozen
core and the world's memory switches. Both change nothing when unset. Gemini's own tests for them, kept as written."""
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from pc import train_letters as tl  # noqa: E402
from world import memory  # noqa: E402
from world.config import Config  # noqa: E402
from world.memory import Memory  # noqa: E402


class FrozenCoreAndMemoryAblationTest(unittest.TestCase):
    def test_train_letters_accepts_core_adapter_flag_and_records_it(self):
        args = tl.parser().parse_args(["--train", "t.jsonl", "--heldout", "h.jsonl", "--core-adapter", "/path/to/core"])
        self.assertEqual(args.core_adapter, "/path/to/core")
        hp = tl.hyperparameters(args)
        self.assertEqual(hp["core_adapter"], "/path/to/core")
        args_plain = tl.parser().parse_args(["--train", "t.jsonl", "--heldout", "h.jsonl"])
        self.assertNotIn("core_adapter", tl.hyperparameters(args_plain))

    def test_config_and_memory_ablation_switches(self):
        cfg_default = Config({"HEGEL_ENV": "/nonexistent"})
        self.assertEqual(cfg_default.memory_ablate, set())
        self.assertEqual(cfg_default.memory_lookback, 14)
        self.assertEqual(cfg_default.memory_max_total, 850)

        cfg_ablate = Config({"HEGEL_ENV": "/nonexistent", "HEGEL_MEMORY_ABLATE": "people,nights",
                             "HEGEL_MEMORY_LOOKBACK": "60", "HEGEL_MEMORY_MAX_TOTAL": "2400"})
        self.assertEqual(cfg_ablate.memory_ablate, {"people", "nights"})
        self.assertEqual(cfg_ablate.memory_lookback, 60)
        self.assertEqual(cfg_ablate.memory_max_total, 2400)

        with self.assertRaisesRegex(ValueError, "HEGEL_MEMORY_ABLATE"):
            Config({"HEGEL_ENV": "/nonexistent", "HEGEL_MEMORY_ABLATE": "bogus"})

        # Memory(ablate={'all'}).recall returns [] without touching day files
        mem = Memory(days=None, world=None, ablate={"all"})
        self.assertEqual(mem.recall({"place": "home"}, {"present": []}, {"date": "2026-10-05"}), [])

    def test_unset_switches_are_the_world_as_it_was(self):
        """The defaults are the module's own constants, so a world with no switch set remembers as before (the first
        dream's lives are lived with none set, on the world named at 3da21572)."""
        cfg = Config({"HEGEL_ENV": "/nonexistent"})
        self.assertEqual((cfg.memory_lookback, cfg.memory_max_total), (memory.LOOKBACK, memory.MAX_TOTAL))
        m = Memory(days=None, world=None)
        self.assertEqual((m.lookback, m.max_total, m.ablate), (memory.LOOKBACK, memory.MAX_TOTAL, set()))


if __name__ == "__main__":
    unittest.main()
