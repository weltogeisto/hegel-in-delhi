"""The hold of Saturday 5 December (pc/TASKS.md W38, DECISIONS.md 79) leaves the tick's lock and the timer to the launcher.

The launcher's Pi helper takes tick.lock for its own pause and restore, and refuses a timer that is not active and
enabled. A first draft of W38 held the lock, which would have stopped the run. The hold is a flag file that a drop-in
on the service reads instead; this keeps the order from touching either again. No model, no Pi."""
import re
import unittest
from pathlib import Path

from pc import run_training1

REPO = Path(__file__).resolve().parents[1]


class SaturdayHold(unittest.TestCase):
    def setUp(self):
        tasks = (REPO / "pc/TASKS.md").read_text(encoding="utf-8")
        self.w38 = tasks[tasks.index("### W38 "):tasks.index("### W29 ")]
        self.commands = re.findall(r"`([^`]+)`", self.w38) + [
            line.strip() for line in self.w38.splitlines() if line.startswith("       ")]

    def test_the_launcher_takes_the_lock_and_needs_the_timer_armed(self):
        self.assertIn('"tick.lock"', run_training1.PI_HELPER)
        self.assertIn("timer not in expected prior state", run_training1.PI_HELPER)

    def test_the_hold_takes_neither(self):
        for cmd in self.commands:
            self.assertNotIn("flock", cmd)
            self.assertNotRegex(cmd, r"systemctl .*\b(stop|disable|mask)\b.*hegel-world\.timer")

    def test_the_hold_is_a_condition_on_a_flag_and_is_undone(self):
        hold = [c for c in self.commands if "ConditionPathExists=!" in c]
        self.assertEqual(len(hold), 1)
        self.assertIn("/.config/hegel/HOLD", hold[0])
        self.assertIn("touch ~/.config/hegel/HOLD", self.commands)
        self.assertTrue(any(c.startswith("rm ~/.config/hegel/HOLD ") and "hold.conf" in c for c in self.commands))
        self.assertGreaterEqual(sum(c == "systemctl --user daemon-reload" for c in self.commands), 2)


if __name__ == "__main__":
    unittest.main()
