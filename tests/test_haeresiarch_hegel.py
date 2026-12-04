"""The room's first real binding, haeresiarch/worlds/hegel_delhi.py, on the world's stand-in mind.

A trunk of eight days is lived with stub:walker from the first waking through the binding's own command, a fork at
G = 5 and a control at G = 5 through fork_command and control_command, and the binding's reading, facts and exam
are checked against those folders. The rest is code only (seeds, commands, switches, odd folders).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

import fork_diff  # noqa: E402
import run_requests  # noqa: E402
from haeresiarch import core, exam, worlds  # noqa: E402
from haeresiarch.worlds import hegel_delhi as H  # noqa: E402
from tests.test_haeresiarch_core import make_attempt  # noqa: E402
from world import __main__ as cli  # noqa: E402
from world.config import Config  # noqa: E402

DEAD = "http://127.0.0.1:9"      # the engine looks pages up on Wikipedia (world/lookup.py): in a test that must find no network
ENV = {k: v for k, v in os.environ.items() if not k.startswith("HEGEL_")} | {
    "HEGEL_ENV": "/nonexistent", "HTTPS_PROXY": DEAD, "https_proxy": DEAD, "HTTP_PROXY": DEAD, "http_proxy": DEAD}
MIND = "stub:walker"
TRUNK = {"id": "t7001", "seed": 7001, "class": "training", "days": 8}


def hegel_attempt(**over):
    a = make_attempt(world={"binding": "hegel_delhi", "switches": dict(H.PUBLIC_SWITCHES)}, **over)
    a["scouter"]["measures"] = [{"name": "refused_draws", "gate": {"gain": 0.3, "hold": 1.0}}, {"name": "place_bits", "harm": {"margin": 0.05}}]
    return a


def run(argv, log):
    env = dict(ENV, HEGEL_STATE=str(log))                    # keep the world.log of main() off the real state folder
    p = subprocess.run(argv, cwd=REPO, env=env, capture_output=True, text=True)
    assert p.returncode == 0, p.stderr[-2000:]
    return p.stdout


class Lives(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.trunk = cls.tmp / "lives" / "t7001"
        cls.fork = cls.tmp / "forks" / "t7001-g5-k0"
        cls.control = cls.tmp / "controls" / "control-g5-k0"
        cls.prologue = H.prepare(cls.tmp)
        run(H.trunk_command(dict(TRUNK, prologue=cls.prologue), MIND, None, cls.trunk), cls.tmp / "log")
        tr = dict(TRUNK, folder=str(cls.trunk), fork_days=1, prologue=cls.prologue)
        jobs = [(H.fork_command(tr, 5, 0, MIND, None, cls.fork), cls.tmp / "log1"),
                (H.control_command(5, 0, MIND, None, cls.control, prologue=cls.prologue), cls.tmp / "log2")]
        threads = [threading.Thread(target=run, args=job) for job in jobs]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def day(self, folder, date):
        return json.loads((Path(folder) / "days" / f"{date}.json").read_text(encoding="utf-8"))

    def test_the_trunk_reads_as_eight_days_from_g_1(self):
        rows = H.read_life(self.trunk)
        self.assertEqual([r["g"] for r in rows], list(range(1, 9)))
        self.assertEqual(rows[0]["date"], H.FIRST_WAKING)
        self.assertTrue(all(r["life"] == "t7001" and r["complete"] for r in rows))
        for r in rows:
            self.assertEqual(set(r["measures"]), set(H.MEASURES))
            self.assertGreater(r["measures"]["decisions"], 0)
        self.assertEqual(self.day(self.trunk, "2026-10-04")["n"] - 1, rows[1]["g"])
        self.assertTrue(all("trunk" not in r and "control" not in r and "calendar" not in r for r in rows))   # its own life is its trunk

    def test_the_stand_in_has_no_draws_so_those_measures_are_null_not_zero(self):
        for r in H.read_life(self.trunk):
            m = r["measures"]
            self.assertIsNone(m["refused_draws"])
            self.assertIsNone(m["echo_draws"])
            self.assertIsNone(m["calls_per_decision"])
            self.assertGreaterEqual(m["attempts_per_decision"], 1.0)
            self.assertIn(m["kitchen_shut"], (0, 1))
            self.assertIsInstance(m["cash"], int)
        self.assertIsNone(H.read_life(self.trunk)[0]["measures"]["variation"])      # the first day has no day before

    def test_the_record_is_the_closing_ledger_of_the_day_before(self):
        rows = H.read_life(self.trunk)
        eve = self.day(self.trunk, "2026-10-03")["state"]
        rec = rows[1]["record"]
        self.assertEqual(rec["people"], len(eve["people"]))
        self.assertEqual(rec["owed_n"], len(eve["owed"]))
        self.assertEqual(rec["works"], len(eve["works"]))
        self.assertEqual(rec["beats"], len(eve["beats"]))
        self.assertTrue(rows[0]["record"])                     # the prologue's ledger stands before the first waking

    def test_the_fork_continues_the_trunk(self):
        self.assertTrue((self.fork / "days" / "2026-10-07.json").exists())
        cmp = fork_diff.compare(self.trunk, self.fork)
        same = {r["date"]: r["state_same"] for r in cmp["days"]}
        for date in ("2026-10-02", "2026-10-03", "2026-10-04", "2026-10-05", "2026-10-06"):
            self.assertTrue(same[date], date)                  # the mornings it starts from are the trunk's own
        trunk5, fork5 = self.day(self.trunk, "2026-10-07"), self.day(self.fork, "2026-10-07")
        self.assertEqual(fork5["n"], trunk5["n"])
        self.assertEqual(fork5["opening"], trunk5["opening"])
        first = lambda day: next(x for x in day["steps"] if "decision" in x)
        self.assertEqual(first(fork5)["event"], first(trunk5)["event"])      # what the world puts before him is the trunk's own

    def test_the_fork_reads_as_one_day_at_its_g_with_the_trunks_history(self):
        rows = H.read_life(self.fork)
        self.assertEqual([(r["g"], r["date"], r["life"]) for r in rows], [(5, "2026-10-07", "t7001-g5-k0")])
        self.assertEqual([(r["trunk"], "control" in r) for r in rows], [("t7001", False)])      # a fork's days name the trunk it came from
        trunk5 = H.read_life(self.trunk)[4]
        self.assertEqual(rows[0]["measures"], trunk5["measures"])      # history carried: the same variation and acts_seen_5
        self.assertEqual(rows[0]["record"], trunk5["record"])

    def test_the_control_is_the_same_date_lived_as_a_first_day(self):
        rows = H.read_life(self.control)
        self.assertEqual([(r["g"], r["date"]) for r in rows], [(1, "2026-10-07")])
        self.assertEqual([(r["control"], r["calendar"], "trunk" in r) for r in rows], [(True, 5, False)])    # G is 1; its date is the rung's
        day = self.day(self.control, "2026-10-07")
        self.assertEqual(day["n"], 6)                          # the calendar's number (2 October is 1); the control's G is 1
        self.assertEqual(day["opening"]["cash"], self.day(self.trunk, "2026-10-02")["state"]["imprest"])

    def test_a_control_ignores_before_for_it_has_no_life_behind_it_but_its_pinned_prologue(self):
        plain = H.read_life(self.control)
        self.assertEqual(H.read_life(self.control, before=[self.trunk]), plain)       # the trunk's earlier days are no history of a control
        self.assertEqual(H.read_life(self.control, before=[self.trunk, self.prologue]), plain)
        (row,) = plain
        self.assertEqual(row["record"], H.read_life(self.control, before=[self.trunk])[0]["record"])
        fork_days = H.read_life(self.fork, before=[self.trunk])                      # a fork still takes its history from before
        self.assertEqual([d["g"] for d in fork_days], [5])

    def test_before_gives_a_later_stretch_the_days_that_came_first(self):
        later = self.tmp / "later" / "future"
        (later / "days").mkdir(parents=True)
        for date in ("2026-10-06", "2026-10-07"):
            shutil.copy(self.trunk / "days" / f"{date}.json", later / "days")
        bare, fed = H.read_life(later), H.read_life(later, before=[self.trunk])
        whole = H.read_life(self.trunk)
        self.assertEqual([r["date"] for r in fed], ["2026-10-06", "2026-10-07"])
        self.assertEqual([r["measures"] for r in fed], [r["measures"] for r in whole[3:5]])
        self.assertEqual([r["record"] for r in fed], [r["record"] for r in whole[3:5]])
        self.assertIsNone(bare[0]["measures"]["variation"])
        self.assertEqual(bare[0]["record"], {})

    def relabel(self, folder, src, date, n, **change):
        """A copy of one of the trunk's days under another date: the stuff of a life that has gaps or goes on."""
        day = json.loads((self.trunk / "days" / f"{src}.json").read_text(encoding="utf-8"))
        day.update(date=date, n=n, **change)
        (Path(folder) / "days").mkdir(parents=True, exist_ok=True)
        (Path(folder) / "days" / f"{date}.json").write_text(json.dumps(day), encoding="utf-8")

    def fake(self, name, *days):
        folder = self.tmp / "fake" / name
        for src, date, n, *change in days:
            self.relabel(folder, src, date, n, **(change[0] if change else {}))
        return folder

    def test_a_control_that_went_on_from_the_record_is_not_a_first_day(self):
        prologue = ("2026-10-02", "2026-10-02", 1)
        alone = self.fake("alone/control-g14-k0", prologue, ("2026-10-08", "2026-10-16", 15))
        self.assertEqual([(r["g"], r["date"]) for r in H.read_life(alone)], [(1, "2026-10-16")])
        for between in (("2026-10-04", "2026-10-13", 12), ("2026-10-05", "2026-10-15", 14)):
            gone_on = self.fake(f"on-{between[1]}/control-g14-k0", prologue, between, ("2026-10-08", "2026-10-16", 15))
            self.assertEqual(H.read_life(gone_on), [], between)         # on a checkout that holds the live days it would read as G = 1
        wrong_day = self.fake("wrong/control-g14-k0", prologue, ("2026-10-08", "2026-10-17", 16))
        self.assertEqual(H.read_life(wrong_day), [])

    def test_a_fork_reads_only_if_the_complete_day_before_its_g_is_in_its_history(self):
        prologue = ("2026-10-02", "2026-10-02", 1)
        days = [("2026-10-03", "2026-10-03", 2), ("2026-10-04", "2026-10-04", 3), ("2026-10-05", "2026-10-05", 4)]
        gap = self.fake("gap/t7003-g6-k0", prologue, *days, ("2026-10-06", "2026-10-08", 7))        # 7 October is not there
        self.assertEqual(H.read_life(gap), [])
        whole = self.fake("whole/t7003-g6-k0", prologue, *days, ("2026-10-06", "2026-10-07", 6), ("2026-10-07", "2026-10-08", 7))
        self.assertEqual([(r["g"], r["date"]) for r in H.read_life(whole)], [(6, "2026-10-08")])
        empty_eve = self.fake("empty/t7003-g6-k0", prologue, *days, ("2026-10-06", "2026-10-07", 6, {"steps": []}),
                              ("2026-10-07", "2026-10-08", 7))
        self.assertEqual(H.read_life(empty_eve), [])                      # a day no mind lived is no life behind G
        first = self.fake("first/t7003-g1-k0", prologue, ("2026-10-03", "2026-10-03", 2))
        self.assertEqual([r["g"] for r in H.read_life(first)], [1])      # for G = 1 the prologue is the day before

    def test_facts_and_the_exam_answer_only_for_a_g_the_life_reached(self):
        self.assertTrue(H.facts(self.trunk, 9))                           # the morning after the last day is there
        for g in (10, 11, 100, 1000):
            self.assertEqual(H.facts(self.trunk, g), [], g)               # an older ledger does not stand in for it
        self.assertNotEqual(H.facts(self.trunk, 5), H.facts(self.trunk, 9))
        out = self.tmp / "exam-out"
        p = subprocess.run([sys.executable, "-m", "haeresiarch", "exam", "--binding", "hegel_delhi", "--life", str(self.trunk),
                            "--at", "5,100", "--n", "4", "--out", str(out)], cwd=REPO, capture_output=True, text=True)
        self.assertEqual(p.returncode, 1, p.stdout)
        self.assertIn("G=100", p.stderr)
        self.assertFalse((out / "EXAM.jsonl").exists())
        p = subprocess.run([sys.executable, "-m", "haeresiarch", "exam", "--binding", "hegel_delhi", "--life", str(self.trunk),
                            "--at", "5,9", "--n", "4", "--out", str(out)], cwd=REPO, capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertNotIn(exam.item_id(1, "cash", "purse"), (out / "ASK.jsonl").read_text(encoding="utf-8"))   # an id is no hash of its answer

    def test_facts_at_g_5_are_the_ledger_of_the_evening_of_day_4(self):
        eve = self.day(self.trunk, "2026-10-06")["state"]
        facts = H.facts(self.trunk, 5)
        one = lambda kind: [f for f in facts if f["kind"] == kind]
        self.assertEqual(one("cash")[0]["value"], eve["imprest"])
        self.assertEqual(one("owed_total")[0]["value"], sum(o["amount"] for o in eve["owed"]))
        self.assertEqual(sum(f["value"] for f in one("owed")), sum(o["amount"] for o in eve["owed"]))
        self.assertEqual(one("wearing")[0]["value"], eve["wearing"])
        met = [f for f in one("met") if f["value"] == "yes"]
        self.assertEqual(len(met), len(set(eve["people"]) | set(eve["met_days"])))
        self.assertEqual(len([f for f in one("met") if f["value"] == "no"]), len(met))
        self.assertEqual({f["subject"]: f["value"] for f in one("sittings")}, {w["title"]: w["sittings"] for w in eve["works"]})
        if eve["works"]:
            self.assertEqual(one("latest_work")[0]["value"], max(eve["works"], key=lambda w: w["last"])["title"])
        self.assertTrue(H.facts(self.trunk, 1))                # G = 1 is the prologue's closing ledger
        self.assertEqual(H.facts(self.fork, 5), facts)         # the fork's morning is the trunk's
        self.assertEqual(H.facts(self.tmp / "nowhere", 5), [])

    def test_an_exam_answered_from_the_ledger_marks_right_and_from_nothing_abstained(self):
        facts = H.facts(self.trunk, 5)
        items = exam.draw(facts, H.QUESTIONS, 40, 1)
        self.assertGreaterEqual(len({i["kind"] for i in items}), 5)
        for i in items:
            self.assertNotIn("{", i["question"])
        right = exam.mark(items, {i["id"]: str(i["answer"]) for i in items})
        self.assertEqual((right["right"], right["n"]), (len(items), len(items)))
        silent = exam.mark(items, {})
        self.assertEqual((silent["no_reply"], silent["right"], silent["wrong"], silent["abstained"]), (len(items), 0, 0, 0))
        wrong = exam.mark([i for i in items if i["form"] == "number"], {i["id"]: "999999" for i in items})
        self.assertEqual(wrong["right"], 0)

    def test_exam_requests_are_lines_the_request_runner_accepts(self):
        items = [dict(i, id=f"g5-{i['id']}") for i in exam.draw(H.facts(self.trunk, 5), H.QUESTIONS, 6, 1)]
        lines = H.exam_requests(items, "You are Hegel.", 3)
        path = self.tmp / "REQUESTS.jsonl"
        path.write_text("".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8")
        _, rows = run_requests.load(path)
        self.assertEqual([r["id"] for r in rows], [i["id"] for i in items])
        self.assertEqual(rows[0]["messages"][0], {"role": "system", "content": "You are Hegel."})
        self.assertIn(items[0]["question"], rows[0]["messages"][1]["content"])
        self.assertNotIn(str(items[0]["answer"]) + "\n", rows[0]["messages"][1]["content"])
        self.assertEqual(H.exam_requests(items, "s", 3), H.exam_requests(items, "s", 3))
        self.assertNotEqual(H.exam_requests(items, "s", 3)[0]["params"]["seed"], H.exam_requests(items, "s", 4)[0]["params"]["seed"])


class Code(unittest.TestCase):
    def test_the_binding_meets_the_contract(self):
        self.assertEqual(worlds.problems_of(H, "hegel_delhi"), [])
        self.assertIs(worlds.load("hegel_delhi"), H)
        for name, spec in H.MEASURES.items():
            self.assertIn(spec["better"], ("lower", "higher", None), name)
        self.assertEqual({k for k, v in H.MEASURES.items() if v["better"] == "lower"},
                         {"refused_draws", "echo_draws", "calls_per_decision", "attempts_per_decision", "empty_share",
                          "repetition", "kitchen_shut", "acts_seen_5"})
        self.assertEqual({k for k, v in H.MEASURES.items() if v["better"] == "higher"}, {"brought", "place_bits", "variation"})
        self.assertEqual({k: v["best"] for k, v in H.MEASURES.items() if "best" in v},
                         {"refused_draws": 0, "echo_draws": 0, "calls_per_decision": 1, "attempts_per_decision": 1,
                          "empty_share": 0, "repetition": 0, "kitchen_shut": 0, "acts_seen_5": 0})
        self.assertEqual(H.EXAM_BOOKS, ("closed",))                # the open book is not built

    def test_check_refuses_an_exam_book_the_binding_cannot_ask(self):
        a = hegel_attempt()
        a["scouter"]["measures"].append({"name": "exam_wrong_closed", "harm": {"margin": 0.05}})
        self.assertEqual(core.check(a, H), [])
        a["scouter"]["measures"].append({"name": "exam_right_open", "harm": {"margin": 0.05}})
        problems = core.check(a, H)
        self.assertTrue(any("'exam_right_open' asks the open book" in p for p in problems), problems)
        plan = core.plan(hegel_attempt(), H, "stub", "/o")
        self.assertNotIn("exams", plan)
        a["scouter"]["measures"].pop()
        self.assertEqual(core.plan(a, H, "stub", "/o")["exams"][0]["command"][4:6], ["--binding", "hegel_delhi"])

    def test_the_switches_are_a_dict_or_a_list_and_a_text_is_refused_naming_the_list_to_copy(self):
        for text in ("as the public world runs on 2026-12-02", "as the public world runs", "HEGEL_CULTURE=1"):
            with self.assertRaises(ValueError) as cm:
                H._pairs(text)
            self.assertIn("hegel_delhi.PUBLIC_SWITCHES", str(cm.exception))
            a = hegel_attempt()
            a["world"]["switches"] = text
            problems = core.check(a, H)
            self.assertTrue(any("world.switches" in p and "hegel_delhi.PUBLIC_SWITCHES" in p for p in problems), problems)
        for good in (None, {}, [], dict(H.PUBLIC_SWITCHES), [f"{k}={v}" for k, v in H.PUBLIC_SWITCHES.items()], {"HEGEL_DECISION_DRAWS": "4"}):
            a = hegel_attempt()
            a["world"]["switches"] = good
            self.assertEqual(core.check(a, H), [], good)
        self.assertEqual(H._pairs(dict(H.PUBLIC_SWITCHES)), H._pairs([f"{k}={v}" for k, v in H.PUBLIC_SWITCHES.items()]))
        for bad in ({"HEGEL_SEED": "1"}, ["HEGEL_CULTURE"], {"culture": "1"}, 5):
            a = hegel_attempt()
            a["world"]["switches"] = bad
            self.assertTrue(core.check(a, H), bad)                  # refused at check, not first at declare

    def test_a_switch_the_engine_would_read_differently_is_refused_at_check(self):
        for bad in ({"HEGEL_PUSH ": "1"}, {" HEGEL_CULTURE": "1"}, {"HEGEL_A B": "1"}, {"HEGEL_": "1"}, {"HEGEL_A=B": "1"},
                    {"HEGEL_x": "1"}, {"HEGEL_X": None}, {"HEGEL_X": True}, {"HEGEL_X": {"a": 1}}, {"HEGEL_X": [1]}, {"HEGEL_X": 1.5},
                    ["HEGEL_PUSH =1"], ["HEGEL_X"], ["HEGEL_X=1", 5], [["HEGEL_X", "1"]]):
            with self.subTest(bad):
                with self.assertRaises(ValueError):
                    H._pairs(bad)
                a = hegel_attempt()
                a["world"]["switches"] = bad
                self.assertTrue(any("world.switches" in p for p in core.check(a, H)), bad)
        self.assertEqual(H._pairs({"HEGEL_X": 1, "HEGEL_Y_2": "a b"}), ["--set", "HEGEL_X=1", "--set", "HEGEL_Y_2=a b"])
        self.assertEqual(H._pairs(["HEGEL_X=", "HEGEL_Y=a=b"]), ["--set", "HEGEL_X=", "--set", "HEGEL_Y=a=b"])

    def test_owns_and_the_held_seeds_do_not_meet(self):
        self.assertFalse(any(H.owns(s) for s in H.HELD_SEEDS))
        self.assertTrue(all(isinstance(s, int) for s in H.HELD_SEEDS))
        for s in (1831, 2718, 3141, 4271, 4242, 4253, 5167, 6079):
            self.assertIn(s, H.HELD_SEEDS)
        self.assertTrue(H.owns(7001) and H.owns(7999))
        self.assertFalse(H.owns(7000) or H.owns(8000) or H.owns("7001") or H.owns(True) or H.owns(None))
        self.assertIn("3 and 4 October 2026", H.HELD_NOTES)
        self.assertIn("10 November 2026", H.HELD_NOTES)
        self.assertIn("tools/decision_sampling.py", H.HELD_NOTES)

    def test_the_derived_seeds_are_one_for_each_fork_and_control_and_apart_from_the_rest(self):
        seen = {}
        for t in (7001, 7002, 7999):
            for g in (1, 10, 100, 1000, 9999):
                for k in (0, 1, 19, 99):
                    seen[H.fork_seed({"seed": t}, g, k)] = (t, g, k)
        for g in (1, 10, 100, 1000, 9999):
            for k in (0, 1, 19, 99):
                seen[H.control_seed(g, k)] = ("control", g, k)
        self.assertEqual(len(seen), 3 * 5 * 4 + 5 * 4)
        self.assertTrue(all(1_000_000_000 <= s < 2 ** 31 - 1 for s in seen))
        self.assertFalse(set(seen) & set(H.HELD_SEEDS))
        self.assertFalse(any(H.owns(s) for s in seen))
        for bad in ((0, 0), (10000, 0), (5, 100), (5, -1)):
            with self.assertRaises(ValueError):
                H.fork_seed({"seed": 7001}, *bad)
        with self.assertRaises(ValueError):
            H.fork_seed({"seed": 8000}, 5, 0)

    def test_a_derived_seed_that_is_held_is_refused_by_the_seed_and_by_check(self):
        self.assertEqual(1_000_000_000 + 270 * 1_000_000 + 1544 * 100 + 32, 1270154432)
        self.assertIn(1270154432, H.HELD_SEEDS)
        with self.assertRaises(ValueError) as cm:
            H.fork_seed({"seed": 7270}, 1544, 32)
        self.assertIn("held", str(cm.exception))
        a = hegel_attempt()
        a["trunks"][0].update(seed=7270, days=2000)
        a["ladder"] = [{"rank": "bulma", "g": 1}, {"rank": "trunks", "g": 10}, {"rank": "goku", "g": 100},
                       {"rank": "vegeta", "g": 1000}, {"rank": "x", "g": 1544}]
        a["forks"]["per_g"] = 33
        problems = core.check(a, H)
        self.assertTrue(any("held" in p and "G=1544, k=32" in p for p in problems), problems)
        a["forks"]["per_g"] = 101
        self.assertTrue(any("per_g is at most 100" in p for p in core.check(a, H)))
        a["forks"]["per_g"], a["ladder"][-1]["g"] = 2, 10000
        self.assertTrue(any("at most 9999" in p for p in core.check(a, H)))
        self.assertEqual(core.check(hegel_attempt(), H), [])

    def test_a_trunk_id_that_would_read_as_a_fork_or_a_control_is_refused(self):
        for bad in ("dev-g3-k0", "control-g1-k0", "control", "x/../d1", "/abs/elsewhere", "d1 "):
            a = hegel_attempt()
            a["trunks"][1]["id"] = bad
            self.assertTrue(core.check(a, H), bad)

    def test_check_refuses_a_held_trunk_seed_and_accepts_an_owned_one(self):
        def attempt(seed):
            a = hegel_attempt()
            a["trunks"][0]["seed"] = seed
            return a
        self.assertEqual(core.check(attempt(7001), H), [])
        problems = core.check(attempt(1831), H)
        self.assertTrue(any("held" in p and "1831" in p for p in problems), problems)
        self.assertTrue(any("not own" in p for p in core.check(attempt(7000), H)))

    def test_no_file_outside_the_room_uses_a_seed_the_room_owns_or_a_held_one_it_did_not_list(self):
        """Lines that speak of a seed, in code, notes and data: none is in 7001 to 7999, and none is in
        1,000,000,000 to 1,999,999,999 unless HELD_SOURCES lists it (a held derived seed is refused)."""
        import re
        pat = re.compile(r"seed\D{0,12}(7[0-9]{3}|1[0-9]{9})(?![\d,]|\.\d)", re.I)     # a number that is named a seed
        hits = []
        for path in subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "*.py", "*.sh", "*.md", "*.json"], cwd=REPO,
                                   capture_output=True, text=True).stdout.split():
            if "haeresiarch" in path.lower():
                continue
            try:
                text = (REPO / path).read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            for n, line in enumerate(text.splitlines(), 1):
                if any((H.owns(int(m)) or 1_000_000_000 <= int(m) < 2_000_000_000) and int(m) not in H.HELD_SEEDS
                       for m in pat.findall(line)):
                    hits.append(f"{path}:{n}")
        self.assertEqual(hits, [])

    def test_commands_are_the_engines_own_behind_one_clean_launcher_and_switches_are_checked(self):
        tr = dict(TRUNK, folder="/o/lives/t7001", fork_days=2, prologue="/o/prologue")
        c = H.trunk_command(dict(TRUNK, days=100, prologue="/o/prologue"), "http://x:8082", {"HEGEL_CULTURE": "1"}, "/o/lives/t7001")
        self.assertEqual(c[:6], ["python3", "-m", "haeresiarch.worlds.hegel_delhi", "run", "/o/lives/t7001.state", "simulate"])
        self.assertEqual(c[c.index("--date") + 1], "2026-10-03")
        self.assertEqual(c[c.index("--days") + 1], "100")
        self.assertEqual((c[c.index("--seed") + 1], c[c.index("--mind") + 1]), ("7001", "http://x:8082"))
        self.assertEqual(c[c.index("--set") + 1], "HEGEL_CULTURE=1")
        self.assertEqual(c[c.index("--docs") + 1], "/o/prologue")            # the pinned prologue, not the checkout's docs
        self.assertNotIn("--docs", H.trunk_command(TRUNK, "stub", None, "/o"))     # no prologue given: the engine's own docs
        f = H.fork_command(tr, 10, 3, "stub", None, "/o/forks/t7001-g10-k3")
        self.assertEqual((f[f.index("--date") + 1], f[f.index("--days") + 1], f[f.index("--docs") + 1]), ("2026-10-12", "2", "/o/lives/t7001"))
        self.assertEqual(f[f.index("--seed") + 1], str(H.fork_seed(tr, 10, 3)))
        g = H.control_command(10, 3, "stub", None, "/o/controls/control-g10-k3", prologue="/o/prologue")
        self.assertEqual((g[g.index("--date") + 1], g[g.index("--days") + 1], g[g.index("--docs") + 1]), ("2026-10-12", "1", "/o/prologue"))
        self.assertNotIn("--docs", H.control_command(10, 3, "stub", None, "/c"))
        first = H.fork_command(tr, 1, 0, "stub", None, "/f")
        self.assertEqual((first[6], first[7]), ("--date", "2026-10-03"))
        for key in cli.PINNED + ("HEGEL_SEED",):
            self.assertIn(key, H.PINNED)
            with self.assertRaises(ValueError):
                H.trunk_command(TRUNK, "stub", {key: "1"}, "/o")
        for key in ("HEGEL_DECISION_ADAPTER_SCALE", "HEGEL_VOICE_ADAPTER_SCALE", "HEGEL_WRITE_ADAPTER_SCALE", "HEGEL_ENV"):
            with self.assertRaises(ValueError):                                # the arm is the room's, not the attempt's
                H.trunk_command(TRUNK, "stub", {key: "1"}, "/o")
        for bad in ({"CULTURE": "1"}, "something else", ["HEGEL_X"], 5):
            with self.assertRaises(ValueError):
                H.trunk_command(TRUNK, "stub", bad, "/o")
        with self.assertRaises(ValueError):
            H.trunk_command(TRUNK, "stub", None, "/o", arm="both")
        with self.assertRaises(ValueError) as cm:                  # a description is no list: the words are refused
            H.trunk_command(TRUNK, "stub", "as the public world runs on 2026-12-02", "/o")
        self.assertIn("hegel_delhi.PUBLIC_SWITCHES", str(cm.exception))
        public = H.trunk_command(TRUNK, "stub", dict(H.PUBLIC_SWITCHES), "/o")
        sets = [public[i + 1] for i, a in enumerate(public) if a == "--set"]
        self.assertEqual(sorted(x for x in sets if "ADAPTER_SCALE" not in x),
                         sorted(f"{k}={v}" for k, v in H.PUBLIC_SWITCHES.items()))
        self.assertEqual(H.trunk_command(TRUNK, "stub", ["HEGEL_CULTURE=1"], "/o"), H.trunk_command(TRUNK, "stub", {"HEGEL_CULTURE": "1"}, "/o"))

    def test_the_arm_is_in_the_command_and_the_engine_reads_it_whatever_the_runners_environment_holds(self):
        base = H.trunk_command(TRUNK, "stub", None, "/o", arm="base")
        resident = H.trunk_command(TRUNK, "stub", None, "/o", arm="resident")
        self.assertEqual([x for x in base if "ADAPTER" in x],
                         ["HEGEL_DECISION_ADAPTER_SCALE=0", "HEGEL_VOICE_ADAPTER_SCALE=0", "HEGEL_WRITE_ADAPTER_SCALE=0"])
        self.assertEqual([x for x in resident if "DECISION_ADAPTER" in x], ["HEGEL_DECISION_ADAPTER_SCALE=1"])
        self.assertEqual(H.fork_command(dict(TRUNK, folder="/t"), 5, 0, "stub", None, "/f", arm="resident")[-5], "HEGEL_DECISION_ADAPTER_SCALE=1")
        dirty = {"HEGEL_WANTS": "1", "HEGEL_DECISION_ADAPTER_SCALE": "1", "HEGEL_SEED_STREAMS": "1", "HEGEL_REPO": "/elsewhere",
                 "LEAD_MIN": "99", "KEEP_ME": "x"}
        captured = {}
        with mock.patch.dict(os.environ, dirty), mock.patch.object(H.os, "execve", lambda exe, argv, env: captured.update(
                exe=exe, argv=argv, env=env)):
            H.run("/o/log", ["simulate", "--date", "2026-10-03"])
        env = captured["env"]
        self.assertEqual(captured["argv"][1:], ["-m", "world", "simulate", "--date", "2026-10-03"])
        self.assertEqual((env["HEGEL_ENV"], env["HEGEL_STATE"], env.get("KEEP_ME")), (os.devnull, "/o/log", "x"))
        for key in ("HEGEL_WANTS", "HEGEL_DECISION_ADAPTER_SCALE", "HEGEL_SEED_STREAMS", "HEGEL_REPO", "LEAD_MIN"):
            self.assertNotIn(key, env)
        self.assertIn("HEGEL_SEED_STREAMS", H.engine_names())
        self.assertIn("LEAD_MIN", H.engine_names())
        for arm, scale in (("base", 0), ("resident", 1)):                    # what the engine's Config makes of the command
            cmd = H.trunk_command(TRUNK, "stub", None, "/o", arm=arm)
            sets = cli.parse_sets([cmd[i + 1] for i, a in enumerate(cmd) if a == "--set"], seed=7001)
            with mock.patch.dict(os.environ, env, clear=True):
                cfg = cli.rehearsal_config(Path("/tmp/x"), sets=sets)
            self.assertEqual((cfg.decision_adapter_scale, cfg.wants, cfg.seed_streams), (scale, False, False), arm)
            self.assertEqual((cfg.voice_adapter_scale, cfg.writing_adapter_scale), (0, 0))

    def test_prepare_writes_a_prologue_folder_of_that_day_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = H.prepare(tmp)
            self.assertEqual(folder, os.path.join(tmp, "prologue"))
            self.assertEqual(sorted(os.listdir(os.path.join(folder, "days"))), ["2026-10-02.json", "index.json"])
            index = json.loads((Path(folder) / "days" / "index.json").read_text(encoding="utf-8"))
            self.assertEqual([d["date"] for d in index["days"]], ["2026-10-02"])
            self.assertEqual(H.prepare(tmp), folder)                         # idempotent
            self.assertEqual([r["date"] for r in H.read_life(Path(folder))], [])      # a prologue is no life
            self.assertTrue(H.facts(folder, 1))

    def test_the_public_switches_are_known_to_the_engine(self):
        sim = cli.rehearsal_config(Path("/tmp/x"), sets=cli.parse_sets([f"{k}={v}" for k, v in H.PUBLIC_SWITCHES.items()], seed=1))
        self.assertTrue(sim.culture)

    def test_a_folder_that_is_not_a_life_reads_as_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "empty").mkdir()
            (tmp / "junk" / "days").mkdir(parents=True)
            (tmp / "junk" / "days" / "2026-10-05.json").write_text("{not json", encoding="utf-8")
            (tmp / "odd").mkdir()
            (tmp / "odd" / "2026-10-05.json").write_text(json.dumps({"date": "2026-10-05"}), encoding="utf-8")
            (tmp / "box" / "a").mkdir(parents=True)
            for folder in ("empty", "junk", "odd", "box", "missing"):
                self.assertEqual(H.read_life(tmp / folder), [], folder)
                self.assertEqual(H.read_life(tmp / folder, before=[tmp / "junk"]), [])

    def test_a_real_minds_day_gives_draws_and_a_stand_in_none(self):
        steps = [{"t": "10:00", "end": "10:20", "event": "Nothing in particular happens.", "present": [],
                  "decision": {"thought": "a thought here", "action": "write", "place": "home", "minutes": 20},
                  "mind": {"source": "mind", "attempts": a, "draws": {"n": 4, "refused": r, "echo": e, "picked": 0}}}
                 for a, r, e in ((2, 1, 0), (3, 2, 1))]
        day = {"n": 20, "date": "2026-10-21", "complete": True, "steps": steps,
               "state": {"imprest": 500, "owed": [{"to": "x", "amount": 70}], "today": {"no_meals": True},
                         "met_days": {"a": ["2026-10-02", "2026-10-21"], "b": ["2026-10-21"]},
                         "works": [{"id": "w", "title": "W", "sittings": 3}, {"id": "v", "title": "V", "sittings": 1}]}}
        before = {"n": 19, "date": "2026-10-20", "complete": True, "steps": [],
                  "state": {"works": [{"id": "w", "title": "W", "sittings": 1}]}}
        with tempfile.TemporaryDirectory() as tmp:
            for d in (before, day):
                (Path(tmp) / "life" / "days").mkdir(parents=True, exist_ok=True)
                (Path(tmp) / "life" / "days" / f"{d['date']}.json").write_text(json.dumps(d), encoding="utf-8")
            (row,) = H.read_life(Path(tmp) / "life")
        m = row["measures"]
        self.assertEqual((row["g"], m["decisions"], m["refused_draws"], m["echo_draws"]), (19, 2, 3, 1))
        self.assertEqual((m["calls_per_decision"], m["attempts_per_decision"]), (4.0, 2.5))
        self.assertEqual((m["cash"], m["owed_sum"], m["kitchen_shut"], m["met_again"]), (500, 70, 1, 1))
        self.assertEqual((m["works_continued"], m["works_begun"], m["sittings"]), (1, 1, 3))
        self.assertIsNone(m["repetition"])                    # fewer than 20 thoughts: not measured
        self.assertEqual(row["record"], {"works": 1, "sittings": 1})


if __name__ == "__main__":
    unittest.main()
