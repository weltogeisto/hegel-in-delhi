"""The hold of Saturday 5 December (pc/TASKS.md W38, DECISIONS.md 79): while another process holds the tick's own lock,
a tick ends at once and touches nothing of his world. The timer stays armed, so the launcher can pause and restore it
as it always does. No model."""
import fcntl
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from world.__main__ import cmd_tick


def held(lock):
    return subprocess.run(["flock", "-n", str(lock), "true"]).returncode == 1


class TickHold(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="hegel-tick-hold-")
        self.cfg = SimpleNamespace(state=Path(self.tmp.name) / "state", clock_shift_min=0, owl_url=None, mind_url=None)
        self.cfg.state.mkdir()
        self.lock = self.cfg.state / "tick.lock"
        self.args = SimpleNamespace(now="2026-12-05T10:00:00+05:30", mind=None, no_git=False)

    def tearDown(self):
        self.tmp.cleanup()

    def tick(self):
        """The tick's exit code, and whether it made a mind, a world, an engine or a publisher."""
        with patch("world.__main__.make_mind") as mind, patch("world.__main__.make_world") as world, \
                patch("world.__main__.Engine") as engine, patch("world.__main__.Git") as git, \
                patch("world.__main__.nightly_report.publish_yesterday") as report:
            code = cmd_tick(self.cfg, self.args)
        return code, any(m.called for m in (mind, world, engine, git, report))

    def test_without_the_hold_the_tick_runs(self):
        self.assertEqual(self.tick(), (0, True))

    def test_a_held_lock_holds_the_world(self):
        with open(self.lock, "w") as holder:
            fcntl.flock(holder, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertEqual(self.tick(), (0, False))
        self.assertEqual(self.tick(), (0, True))

    @unittest.skipUnless(shutil.which("flock"), "needs util-linux flock")
    def test_the_hold_as_the_pc_seat_runs_it(self):
        """flock -F holds the lock in the process that is stopped; without -F a forked child would keep it."""
        holder = subprocess.Popen(["flock", "-F", str(self.lock), "sleep", "60"])
        try:
            for _ in range(200):
                if held(self.lock):
                    break
                time.sleep(0.05)
            else:
                self.fail("the hold never took the lock")
            self.assertEqual(self.tick(), (0, False))
        finally:
            holder.terminate()
            holder.wait()
        self.assertFalse(held(self.lock))
        self.assertEqual(self.tick(), (0, True))


if __name__ == "__main__":
    unittest.main()
