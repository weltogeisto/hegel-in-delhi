"""Tests for the universal room: check, plan, curve, tails, standing, passport, the commands,
and one whole cycle on the toy world through the command line."""

import copy
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

from haeresiarch import CLASSES, LADDER, core, worlds
from haeresiarch.core import AttemptError, Passport, RulingError

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORD = {"who": "the owner", "date": "2026-12-02", "allows": "sampler:resident"}
TOY = worlds.load("toy")
WHY = "The job is a decision, not prose, so nothing real stands beside it; the sealed rows guard against narrowing."


def make_attempt(**over):
    a = {"haeresiarch": 1, "attempt": "t",
         "resident": {"name": "r1", "base": {"model": "m", "sha256": "x"}, "job": "decision",
                      "form": {"rank": 16, "alpha": 32}, "parent": None},
         "world": {"binding": "toy", "switches": None},
         "ladder": [{"rank": "bulma", "g": 1}, {"rank": "trunks", "g": 10}, {"rank": "goku", "g": 100}],
         "trunks": [{"id": "tr", "seed": 7001, "class": "training", "days": 100},
                    {"id": "d1", "seed": 7002, "class": "development", "days": 100},
                    {"id": "d2", "seed": 7003, "class": "development", "days": 100},
                    {"id": "d3", "seed": 7004, "class": "development", "days": 100},
                    {"id": "s1", "seed": 7005, "class": "sealed", "days": 100},
                    {"id": "s2", "seed": 7006, "class": "sealed", "days": 100},
                    {"id": "s3", "seed": 7007, "class": "sealed", "days": 100}],
         "forks": {"days": 1, "per_g": 2}, "sampler": "base",
         "signal": [{"name": "rule-pairs", "rule": "slip-free-days", "from": "training"}],
         "real": {"beside": [], "why_none": WHY, "sealed": "the last stretch"},
         "scouter": {"measures": [{"name": "slips", "gate": {"gain": 0.3}},
                                  {"name": "spread", "harm": {"margin": 0.05}}], "min_lives": 3},
         "words": []}
    a.update(over)
    return a


def mutated(fn):
    a = make_attempt()
    fn(a)
    return a


class ContractTest(unittest.TestCase):
    def test_constants(self):
        self.assertEqual(LADDER, (("bulma", 1), ("trunks", 10), ("goku", 100), ("vegeta", 1000)))
        self.assertEqual(CLASSES, ("training", "development", "sealed"))

    def test_load_names_what_is_missing(self):
        import types
        self.assertEqual(worlds.problems_of(TOY, "toy"), [])
        bare = types.ModuleType("bare")
        bare.NAME = "bare"
        text = " ".join(worlds.problems_of(bare, "bare"))
        for word in ("owns", "HELD_SEEDS", "read_life", "MEASURES", "QUESTIONS", "control_command"):
            self.assertIn(word, text)
        with self.assertRaises(worlds.WorldError) as cm:
            worlds.load("no_such_world")
        self.assertIn("no_such_world", str(cm.exception))
        bad = types.ModuleType("bad")
        bad.__dict__.update({k: getattr(TOY, k) for k in worlds.REQUIRED if hasattr(TOY, k)})
        bad.NAME = "bad"
        bad.MEASURES = {"m": {"better": "sideways", "what": "x"}}
        self.assertIn("MEASURES['m']", " ".join(worlds.problems_of(bad, "bad")))

    def test_a_binding_must_take_the_arm_and_a_control_the_prologue(self):
        import types
        old = types.ModuleType("old")
        old.__dict__.update({k: getattr(TOY, k) for k in worlds.REQUIRED if hasattr(TOY, k)})
        old.NAME = "old"
        old.trunk_command = lambda trunk, mind, switches, out: []
        old.control_command = lambda g, k, mind, switches, out, arm="base": []
        text = " ".join(worlds.problems_of(old, "old"))
        self.assertIn("trunk_command takes no arm", text)
        self.assertIn("control_command takes no prologue", text)
        self.assertNotIn("fork_command takes no arm", text)


class CheckTest(unittest.TestCase):
    def test_sound_attempt_and_defaults(self):
        self.assertEqual(core.check(make_attempt(), TOY), [])
        a = make_attempt()
        del a["ladder"]
        self.assertEqual(core.check(a, TOY), [])
        self.assertEqual(core.check(make_attempt(), None), [])

    def test_pure_reading_attempt_needs_no_classes_or_gate(self):
        a = make_attempt(signal=[], trunks=[{"id": "tr", "seed": 7001, "class": "development", "days": 5}],
                         scouter={"measures": []})
        self.assertEqual(core.check(a, TOY), [])

    def test_each_refusal(self):
        def seed_of(i, v):
            return lambda a: a["trunks"][i].update(seed=v)

        cases = {
            "format number": lambda a: a.update(haeresiarch=2),
            "world must name a binding": lambda a: a.update(world={}),
            "resident (base, job and form)": lambda a: a.pop("resident"),
            "base that names its model": lambda a: a["resident"].update(base={}),
            "needs a job": lambda a: a["resident"].update(job=""),
            "needs a form": lambda a: a["resident"].update(form=None),
            "strictly rising": lambda a: a.update(ladder=[{"rank": "a", "g": 10}, {"rank": "b", "g": 10}]),
            "standard name of G=1000": lambda a: a.update(ladder=[{"rank": "vegeta", "g": 1}]),
            "every standard rung up to its top": lambda a: a.update(ladder=[{"rank": "goku", "g": 100}]),
            "needs a name (a passport": lambda a: a["resident"].pop("name"),
            "format number (a bool)": lambda a: a.update(haeresiarch=True),
            "development trunks cannot give min_lives": lambda a: a["trunks"].__delitem__(slice(2, 4)),
            "sealed trunks cannot give min_lives": lambda a: a["trunks"].__delitem__(slice(5, 7)),
            "declared twice": lambda a: a["scouter"]["measures"].append({"name": "slips", "harm": {"margin": 100}}),
            "min_forks": lambda a: a["scouter"].update(min_forks=3),
            "needs a name and a rule": lambda a: a["signal"][0].pop("rule"),
            "needs sealed": lambda a: a["real"].pop("sealed"),
            "real.beside entry 1": lambda a: a["real"].update(beside=[{"name": "nothing", "rows": 0, "sha256": ""}]),
            "real.beside must be a list": lambda a: a["real"].update(beside="x"),
            "every entry of words needs a who, a date": lambda a: a.update(words=[{"who": "o", "allows": "x"}]),
            "the harm of 'spread' needs a margin": lambda a: a["scouter"]["measures"][1].update(harm={"margin": float("inf")}),
            "rank names must be unique": lambda a: a.update(ladder=[{"rank": "a", "g": 1}, {"rank": "a", "g": 2}]),
            "needs a unique id": lambda a: a["trunks"][1].update(id="tr"),
            "unique id": lambda a: a["trunks"][1].update(id="TR"),
            "unique id of letters": lambda a: a["trunks"][1].update(id="x/../d1"),
            "unique id of letters, digits": lambda a: a["trunks"][1].update(id="dev-g3-k0"),
            "'control' is the controls' own": lambda a: a["trunks"][1].update(id="control"),
            "unique seed": seed_of(1, 7001),
            "does not own": seed_of(1, 8000),
            "which is held": seed_of(1, 7999),
            "needs a class": lambda a: a["trunks"][0].update(**{"class": "practice"}),
            "days of at least 1": lambda a: a["trunks"][0].update(days=0),
            "at least one training trunk": lambda a: a["trunks"].pop(0),
            "at least one development trunk": lambda a: a.update(trunks=[a["trunks"][0]] + a["trunks"][4:]),
            "at least one sealed trunk": lambda a: a.update(trunks=a["trunks"][:4]),
            "sampler must be": lambda a: a.update(sampler="gpt"),
            "needs the owner's word": lambda a: a.update(sampler="resident"),
            "needs the owner's word (no owner)": lambda a: a.update(sampler="resident", words=[WORD]),
            "needs the owner's word (a stranger)": lambda a: a.update(
                sampler="resident", owner="the owner", words=[dict(WORD, who="a passer-by")]),
            "needs the owner's word (forbids it)": lambda a: a.update(
                sampler="resident", owner="the owner",
                words=[dict(WORD, allows="the base as sampler, never the resident")]),
            "needs the owner's word (no date)": lambda a: a.update(
                sampler="resident", owner="the owner", words=[{"who": "the owner", "allows": "sampler:resident"}]),
            "must come 'from'": lambda a: a["signal"][0].update(**{"from": "development"}),
            "needs real": lambda a: a.pop("real"),
            "why_none sentence": lambda a: a["real"].update(why_none=" "),
            "not a measure of the binding": lambda a: a["scouter"]["measures"].append(
                {"name": "nothing", "gate": {"gain": 0.1}}),
            "has no direction": lambda a: a["scouter"]["measures"].append(
                {"name": "debt_total", "gate": {"gain": 0.1}}),
            "exactly one of gate or harm": lambda a: a["scouter"]["measures"][0].update(harm={"margin": 0.1}),
            "gain above 0": lambda a: a["scouter"]["measures"][0].update(gate={"gain": 0}),
            "margin of 0 or more": lambda a: a["scouter"]["measures"][1].update(harm={"margin": -1}),
            "at least one gate": lambda a: a["scouter"].update(measures=[a["scouter"]["measures"][1]]),
            "min_lives": lambda a: a["scouter"].update(min_lives=1),
            "forks needs": lambda a: a.update(forks={"days": 0}),
        }
        for want, fn in cases.items():
            with self.subTest(want):
                problems = core.check(mutated(fn), TOY)
                self.assertTrue(any(want.split(" (")[0] in p for p in problems), (want, problems))

    def test_resident_sampler_with_the_owners_exact_word_is_allowed(self):
        a = make_attempt(sampler="resident", owner="the owner", words=[WORD])
        self.assertEqual(core.check(a, TOY), [])

    def test_a_malformed_attempt_is_refused_in_a_sentence_and_never_raises(self):
        for a in (make_attempt(sampler="resident", words=5), make_attempt(words=5, sampler="resident", owner="o"),
                  mutated(lambda a: a["trunks"][0].update(id=["x"])), mutated(lambda a: a["trunks"][0].update(id={"a": 1})),
                  make_attempt(scouter={"measures": "x"}), make_attempt(scouter=[]), make_attempt(trunks=[1, 2]),
                  make_attempt(signal=[3]), make_attempt(ladder=[{"rank": ["x"], "g": 1}]), make_attempt(real=[]),
                  make_attempt(resident={"name": 1, "base": {"model": 3}, "job": 4, "form": 5}), make_attempt(forks=[])):
            self.assertTrue(core.check(a, TOY), a)
        self.assertTrue(core.check(make_attempt(world=["toy"]), TOY))

    def test_a_signal_with_no_name_or_rule_and_trunks_that_are_too_short_for_a_rung(self):
        self.assertTrue(core.check(make_attempt(signal=[{"from": "training"}]), TOY))
        a = make_attempt()
        for t in a["trunks"]:
            t["days"] = 5
        self.assertEqual(core.check(a, TOY), [])
        notes = " ".join(core.warnings(a))
        self.assertIn("'goku' (G=100)", notes)
        self.assertIn("'trunks' (G=10)", notes)
        self.assertEqual(core.warnings(make_attempt()), [])

    def test_real_beside_is_enough(self):
        a = mutated(lambda a: a["real"].update(why_none=None, beside=[{"name": "n", "rows": 3, "sha256": "x"}]))
        self.assertEqual(core.check(a, TOY), [])

    def test_load_attempt_raises_with_all_problems(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "a.json")
            a = make_attempt(haeresiarch=9, sampler="x")
            with open(path, "w") as f:
                json.dump(a, f)
            with self.assertRaises(AttemptError) as cm:
                core.load_attempt(path, TOY)
            self.assertGreaterEqual(len(cm.exception.problems), 2)
            with open(path, "w") as f:
                f.write("{not json")
            with self.assertRaises(AttemptError):
                core.load_attempt(path)
            with open(path, "w") as f:
                json.dump(make_attempt(), f)
            self.assertEqual(core.load_attempt(path, TOY)["attempt"], "t")

    def test_canonical_and_digest(self):
        self.assertEqual(core.canonical({"b": 1, "a": "é"}), '{"a":"é","b":1}\n'.encode("utf-8"))
        self.assertEqual(core.digest(b"abc"), "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")


def short(a, days=20):
    for t in a["trunks"]:
        t["days"] = days
    return a


class PlanTest(unittest.TestCase):
    def setUp(self):
        self.a = short(make_attempt(ladder=[{"rank": "bulma", "g": 1}, {"rank": "trunks", "g": 10}, {"rank": "goku", "g": 100}]))
        self.plan = core.plan(self.a, TOY, "http://mind", "/out")

    def test_hash_commands_and_counts(self):
        p = self.plan
        self.assertEqual(p["attempt_sha256"], core.digest(core.canonical(self.a)))
        self.assertEqual([t["id"] for t in p["trunks"]], ["tr", "d1", "d2", "d3", "s1", "s2", "s3"])
        t = p["trunks"][0]
        self.assertEqual(t["class"], "training")
        self.assertEqual(t["command"][:4], ["python3", "-m", "haeresiarch.worlds.toy", "live"])
        self.assertEqual(t["shell"], " ".join(t["command"]))
        # trunks are 20 days long: rungs 1 and 10 only; two forks each; the training trunk's forks once, the other six's twice
        self.assertEqual(len(p["forks"]), (1 + 6 * 2) * 2 * 2)
        self.assertEqual({f["g"] for f in p["forks"]}, {1, 10})
        self.assertEqual(len(p["controls"]), 2 * 2)
        self.assertEqual(set(p["classes"]), set(CLASSES))

    def test_every_scouted_fork_is_planned_for_both_arms_and_the_arm_is_in_the_command(self):
        p = self.plan
        d1 = [f for f in p["forks"] if f["id"] == "d1-g10-k1"]
        self.assertEqual(sorted(f["arm"] for f in d1), ["base", "resident"])
        base, res = sorted(d1, key=lambda f: f["arm"])
        self.assertEqual(base["out"], "/out/forks/d1-g10-k1")
        self.assertEqual(res["out"], "/out/resident/forks/d1-g10-k1")
        self.assertEqual(res["command"][res["command"].index("--arm") + 1], "resident")
        self.assertEqual(base["command"][base["command"].index("--arm") + 1], "base")
        self.assertEqual(base["seed"], res["seed"])
        self.assertEqual([f["arm"] for f in p["forks"] if f["id"] == "tr-g10-k1"], ["base"])
        self.assertEqual({c["arm"] for c in p["controls"]} | {t["arm"] for t in p["trunks"]}, {"base"})
        resident = core.plan(dict(self.a, sampler="resident", owner="the owner", words=[WORD]), TOY, "m", "/o")
        self.assertEqual({f["arm"] for f in resident["forks"] if f["class"] == "training"}, {"resident"})
        self.assertEqual({t["arm"] for t in resident["trunks"]}, {"resident"})

    def test_fork_has_command_and_seed_and_material_is_only_training(self):
        p = self.plan
        f = next(f for f in p["forks"] if f["id"] == "d1-g10-k1")
        self.assertIn("--from", f["command"])
        self.assertEqual(f["command"][f["command"].index("--at") + 1], "10")
        self.assertEqual(f["seed"], TOY.fork_seed({"seed": 7002}, 10, 1))
        self.assertNotEqual(f["seed"], next(x for x in p["forks"] if x["id"] == "d1-g10-k0")["seed"])
        for step in p["order"][1:]:
            self.assertTrue(all(i.startswith("tr-") for i in step["material"]))
            self.assertTrue(all(i.startswith("d") for i in step["development"]))
            self.assertTrue(all(i.startswith("s") for i in step["sealed"]))
            self.assertEqual(len(step["development"]), 3 * 2)       # each fork once in the order, run for both arms
        self.assertEqual([s.get("g") for s in p["order"][1:]], [1, 10])
        self.assertEqual(p["order"][0]["trunks"], ["tr", "d1", "d2", "d3", "s1", "s2", "s3"])

    def test_default_forks_per_g_is_twenty_and_nothing_runs(self):
        a = short(make_attempt())
        del a["forks"]
        p = core.plan(a, TOY, "m", "/o")
        self.assertEqual(p["forks_per_g"], {"days": 1, "per_g": 20})
        self.assertEqual(len(p["forks"]), (1 + 6 * 2) * 2 * 20)
        self.assertFalse(os.path.exists("/o"))


def day(life, g, complete=True, **measures):
    return {"life": life, "date": "d", "g": g, "complete": complete, "measures": measures, "record": {}}


class ReadingTest(unittest.TestCase):
    def test_buckets(self):
        self.assertEqual([core.bucket_of(g) for g in (1, 2, 3, 4, 10, 11, 100, 101, 1000)],
                         [(1, 1), (2, 3), (2, 3), (4, 10), (4, 10), (11, 30), (31, 100), (101, 300), (301, 1000)])
        self.assertIsNone(core.bucket_of(1001))

    def test_curve_statistics_and_nulls(self):
        days = [day("a", 1, x=1.0), day("a", 2, x=2.0), day("a", 3, x=None), day("b", 2, x=4.0),
                day("b", 3, x=10.0), day("c", 3, complete=False, x=99.0)]
        c = core.curve(days, ["x"])
        rows = {r["bucket"]: r for r in c["measures"]["x"]}
        self.assertEqual((rows["1"]["lives"], rows["1"]["days"], rows["1"]["median"]), (1, 1, 1.0))
        r = rows["2-3"]
        self.assertEqual((r["lives"], r["days"], r["median"]), (2, 3, 4.0))
        self.assertEqual((r["q1"], r["q3"]), (3.0, 7.0))
        self.assertEqual(r["median_of_life_medians"], (2.0 + 7.0) / 2)
        self.assertIsNone(rows["4-10"]["median"])

    def test_drift_needs_six_complete_days(self):
        long_ = [day("L", g, x=float(g)) for g in range(1, 10)]
        short = [day("S", g, x=1.0) for g in range(1, 6)]
        flaky = [day("F", g, complete=g % 2 == 0, x=1.0) for g in range(1, 15)]
        drift = core.curve(long_ + short + flaky, ["x"])["drift"]["x"]
        self.assertEqual([d["life"] for d in drift], ["F", "L"])
        lo = next(d for d in drift if d["life"] == "L")
        self.assertEqual((lo["first_third"], lo["last_third"], lo["change"]), (2.0, 8.0, 6.0))

    def test_tails_find_the_odd_life(self):
        days = []
        for i, level in enumerate((1.0, 1.1, 0.9, 1.0, 1.05, 9.0)):
            days += [day(f"l{i}", g, x=level + 0.01 * g, y=5.0) for g in range(1, 5)]
        days += [day("short", 1, x=100.0), day("short", 2, x=100.0)]
        t = core.tails(days, ["x", "y"], k=2)
        self.assertIsNone(t["why"])
        self.assertEqual(t["lives"], 6)
        self.assertEqual(t["tails"][0]["life"], "l5")
        self.assertEqual(t["tails"][0]["measure"], "x")
        self.assertEqual(len(t["tails"]), 2)
        self.assertGreater(t["tails"][0]["max_abs_z"], t["tails"][1]["max_abs_z"])
        self.assertIn("x", t["tails"][0]["means"])
        self.assertNotIn("short", [r["life"] for r in t["tails"]])

    def test_tails_with_few_lives_says_why(self):
        days = [day(f"l{i}", g, x=1.0) for i in range(3) for g in range(1, 4)]
        t = core.tails(days, ["x"])
        self.assertEqual(t["tails"], [])
        self.assertIn("four", t["why"])


def row(arm, trunk, g, measure, value, fork=None, item=None):
    return {"arm": arm, "trunk": trunk, "g": g, "fork": fork or f"{trunk}-g{g}-k0", "item": item, "measure": measure,
            "value": value}


DEV = ["d1", "d2", "d3"]


def scores_for(gs, slips_base, slips_res, spread_base=(0.6, 0.62, 0.58), spread_res=(0.6, 0.62, 0.58), trunks=DEV, forks=(0, 1)):
    """Rows for each trunk on each of its planned forks (make_attempt plans two a trunk and rung)."""
    out = []
    for g in gs:
        for i, t in enumerate(trunks):
            for k in forks:
                f = f"{t}-g{g}-k{k}"
                out += [row("base", t, g, "slips", slips_base[i], f), row("resident", t, g, "slips", slips_res[i], f),
                        row("base", t, g, "spread", spread_base[i], f), row("resident", t, g, "spread", spread_res[i], f)]
    return out


GOOD = dict(slips_base=(10, 11, 12), slips_res=(5, 6, 5))


def rungs(r):
    return {u["g"]: u["status"] for u in r["rungs"]}


class StandingTest(unittest.TestCase):
    def rule(self, scores, attempt=None, **kw):
        return core.standing(attempt or make_attempt(), TOY, scores, **kw)

    def test_stands_at_every_rung(self):
        r = self.rule(scores_for((1, 10, 100), **GOOD))
        self.assertEqual(rungs(r), {1: "stands", 10: "stands", 100: "stands"})
        self.assertEqual((r["rank"], r["density"]), ("goku", 100))
        cell = r["rungs"][0]["cells"][0]
        self.assertEqual((cell["measure"], cell["kind"], cell["status"], cell["trunks"]), ("slips", "gate", "stands", 3))
        self.assertAlmostEqual(cell["gain"], 17 / 3)
        self.assertAlmostEqual(cell["relative_gain"], (17 / 3) / 11)
        self.assertGreater(cell["interval"][0], 0)
        self.assertEqual(r["interval"], {"method": "t", "level": 0.95, "sides": 2,
                                         "of": "mean gain over trunks, one gain a trunk"})
        self.assertEqual(r["attempt_sha256"], core.digest(core.canonical(make_attempt())))
        self.assertEqual(self.rule(scores_for((1, 10, 100), **GOOD)), r)  # deterministic
        self.assertEqual([(p["forks"], p["forks_missing"]) for p in cell["per_trunk"]], [(2, [])] * 3)

    def test_gain_too_small(self):
        r = self.rule(scores_for((1, 10, 100), slips_base=(10, 11, 12), slips_res=(9.5, 10.5, 11.5)))
        self.assertEqual(rungs(r)[1], "does not stand")
        self.assertIsNone(r["rank"])
        self.assertIsNone(r["density"])
        cell = r["rungs"][0]["cells"][0]
        self.assertLess(cell["relative_gain"], 0.3)
        self.assertGreater(cell["interval"][0], 0)

    def test_gain_with_interval_through_zero_does_not_stand(self):
        r = self.rule(scores_for((1,), slips_base=(10, 10, 10), slips_res=(1, 20, 5)))
        self.assertEqual(rungs(r)[1], "does not stand")

    def test_harm_exceeded(self):
        r = self.rule(scores_for((1, 10, 100), spread_res=(0.4, 0.42, 0.38), **GOOD))
        self.assertEqual(rungs(r)[1], "does not stand")
        harm = r["rungs"][0]["cells"][1]
        self.assertEqual((harm["kind"], harm["status"]), ("harm", "exceeded"))
        self.assertLess(harm["interval"][0], -0.05)
        self.assertEqual(r["rungs"][0]["cells"][0]["status"], "stands")  # the gain alone is not enough

    def test_harm_within_margin_passes(self):
        r = self.rule(scores_for((1,), spread_res=(0.57, 0.59, 0.55), **GOOD))
        self.assertEqual(r["rungs"][0]["cells"][1]["status"], "passes")
        self.assertEqual(rungs(r)[1], "stands")

    def test_a_measured_harm_is_not_hidden_by_a_gate_that_was_not_measured(self):
        rows = [x for x in scores_for((1,), **GOOD, spread_res=(0.2, 0.2, 0.2)) if x["measure"] == "spread"]
        r = self.rule(rows)
        cells = {c["measure"]: c["status"] for c in r["rungs"][0]["cells"]}
        self.assertEqual(cells, {"slips": "not measured", "spread": "exceeded"})
        self.assertEqual(rungs(r)[1], "does not stand")

    def test_not_measured_for_too_few_lives(self):
        r = self.rule(scores_for((1,), trunks=DEV[:2], slips_base=(10, 11), slips_res=(5, 6),
                                 spread_base=(0.6, 0.6), spread_res=(0.6, 0.6)))
        self.assertEqual(rungs(r)[1], "not measured")
        self.assertEqual(r["rungs"][0]["cells"][0]["status"], "not measured")
        self.assertIsNone(r["rank"])
        self.assertEqual(rungs(r)[10], "not measured")  # no rows at all

    def test_a_trunk_present_in_one_arm_does_not_count(self):
        s = scores_for((1,), **GOOD)
        s = [x for x in s if not (x["trunk"] == "d3" and x["arm"] == "resident")]
        self.assertEqual(rungs(self.rule(s))[1], "not measured")

    def test_no_rank_when_nothing_was_measured(self):
        r = self.rule([])
        self.assertEqual((r["rank"], r["density"]), (None, None))
        self.assertEqual(set(rungs(r).values()), {"not measured"})
        # harm cells alone never make a rung stand: a rung needs a gate that stood
        cells = [{"kind": "harm", "status": "passes"}]
        self.assertEqual(core._rung_status(cells), "not measured")
        self.assertEqual(core._rung_status([]), "not measured")
        self.assertEqual(core._rung_status(cells + [{"kind": "gate", "status": "stands"}]), "stands")

    def test_an_attempt_with_no_gate_cannot_be_ruled_on_at_all(self):
        a = make_attempt(signal=[], scouter={"measures": [{"name": "spread", "harm": {"margin": 0.05}}]})
        self.assertEqual(core.check(a, TOY), [])
        same = [row(arm, t, g, "spread", 0.6, f"{t}-g{g}-k{k}") for g in (1, 10, 100) for t in DEV for k in (0, 1)
                for arm in ("base", "resident")]
        with self.assertRaises(RulingError) as cm:
            core.standing(a, TOY, same)
        self.assertIn("no gate", str(cm.exception))
        with self.assertRaises(RulingError):
            core.standing(make_attempt(signal=[], scouter={"measures": []}), TOY, [])

    def test_a_gate_and_a_harm_on_one_measure_is_refused_not_merged(self):
        a = make_attempt()
        a["scouter"]["measures"] = [{"name": "slips", "gate": {"gain": 0.9}}, {"name": "slips", "gate": {"gain": 0.001}}]
        self.assertTrue(any("declared twice" in p for p in core.check(a, TOY)))
        with self.assertRaises(AttemptError):
            core.standing(a, TOY, scores_for((1,), slips_base=(10, 10, 10), slips_res=(9.9, 9.9, 9.9)))

    def test_density_needs_every_lower_rung(self):
        weak = dict(slips_base=(10, 11, 12), slips_res=(9.5, 10.5, 11.5))
        s = scores_for((1,), **weak) + scores_for((10, 100), **GOOD)
        r = self.rule(s)
        self.assertEqual(rungs(r), {1: "does not stand", 10: "stands", 100: "stands"})
        self.assertIsNone(r["density"])
        s = scores_for((1, 100), **GOOD)  # rung 10 never measured
        r = self.rule(s)
        self.assertEqual(rungs(r), {1: "stands", 10: "not measured", 100: "stands"})
        self.assertEqual((r["rank"], r["density"]), ("bulma", 1))

    def test_training_row_is_an_error_naming_the_trunk(self):
        s = scores_for((1,), **GOOD) + [row("resident", "tr", 1, "slips", 0)]
        with self.assertRaises(RulingError) as cm:
            self.rule(s)
        self.assertIn("'tr'", str(cm.exception))
        self.assertIn("rule 3", str(cm.exception))
        with self.assertRaises(RulingError):
            self.rule(s, sealed=True)

    def test_unknown_trunk_and_arm_are_errors(self):
        with self.assertRaises(RulingError):
            self.rule([row("resident", "zz", 1, "slips", 0)])
        with self.assertRaises(RulingError):
            self.rule([row("both", "d1", 1, "slips", 0)])

    def test_rows_that_are_not_rows_are_errors_naming_the_row(self):
        good = row("resident", "d1", 1, "slips", 0)
        for bad, word in (([1, 2], "not an object"), ([dict(good, value=float("nan"))], "finite"),
                          ([dict(good, value=float("inf"))], "finite"), ([dict(good, value="5")], "finite"),
                          ([dict(good, value=True)], "finite"), ([dict(good, fork=None)], "fork"),
                          ([dict(good, g="1")], "g as a whole number"), ([good, dict(good, trunk=["d1"])], "row 2")):
            with self.subTest(bad):
                with self.assertRaises(RulingError) as cm:
                    self.rule(bad)
                self.assertIn(word, str(cm.exception))

    def test_a_row_must_come_from_a_fork_the_plan_draws_from_its_trunk_and_g(self):
        base = scores_for((1,), **GOOD)
        for label, change in (("another trunk's fork", dict(fork="tr-g1-k0")), ("another g's fork", dict(fork="d1-g10-k0")),
                              ("a k beyond per_g", dict(fork="d1-g1-k2")), ("no fork at all", dict(fork="f1"))):
            with self.subTest(label):
                rows = [dict(x, **change) if (x["trunk"], x["arm"]) == ("d1", "resident") else x for x in base]
                with self.assertRaises(RulingError) as cm:
                    self.rule(rows)
                self.assertIn("is not a fork the plan draws", str(cm.exception))
        # a rung no trunk reaches draws no forks, so no row can claim it
        short_ = short(make_attempt(), 20)
        with self.assertRaises(RulingError):
            core.standing(short_, TOY, scores_for((100,), **GOOD))

    def test_one_fork_a_trunk_is_not_enough_lives_and_uneven_arms_are_not_measured(self):
        one = scores_for((1,), forks=(0,), **GOOD)
        r = self.rule(one)
        cell = r["rungs"][0]["cells"][0]
        self.assertEqual((rungs(r)[1], cell["trunks"]), ("not measured", 0))
        self.assertEqual(cell["per_trunk"][0]["forks_missing"], ["d1-g1-k1"])
        # the resident's rows for the forks it happened to win only
        both = scores_for((1,), **GOOD)
        cherry = [x for x in both if x["arm"] == "base" or x["fork"].endswith("k0")]
        cell = self.rule(cherry)["rungs"][0]["cells"][0]
        self.assertEqual(cell["status"], "not measured")
        self.assertEqual([(p["forks_base"], p["forks_resident"], p["measured"]) for p in cell["per_trunk"]], [(2, 1, False)] * 3)
        # a declared minimum of forks lets the paired ones stand
        a = make_attempt()
        a["scouter"]["min_forks"] = 1
        self.assertEqual(rungs(core.standing(a, TOY, cherry))[1], "stands")

    def test_sealed_and_development_rows_are_kept_apart(self):
        sealed = scores_for((1,), trunks=["s1", "s2", "s3"], **GOOD)
        mixed = scores_for((1,), slips_base=(10, 11, 12), slips_res=(10, 11, 12)) + sealed
        r = self.rule(mixed)
        self.assertEqual(r["rows"]["other_class"], len(sealed))
        self.assertEqual(rungs(r)[1], "does not stand")
        r = self.rule(mixed, sealed=True)
        self.assertTrue(r["sealed"])
        self.assertEqual(rungs(r)[1], "stands")

    def test_pairing_by_item_against_pairing_by_trunk(self):
        a = make_attempt()
        a["scouter"]["min_forks"] = 1

        def build(item_a, item_b):
            out = []
            for t in DEV:
                out += [row("base", t, 1, "slips", 10, fork=f"{t}-g1-k0", item=item_a),
                        row("base", t, 1, "slips", 0, fork=f"{t}-g1-k1", item=item_a),
                        row("resident", t, 1, "slips", 9, fork=f"{t}-g1-k0", item=item_b)]
                out += [row(arm, t, 1, "spread", 0.6) for arm in ("base", "resident")]
            return out
        paired = self.rule(build("i", "i"), a)["rungs"][0]["cells"][0]
        self.assertEqual({p["pairing"] for p in paired["per_trunk"]}, {"item"})
        self.assertAlmostEqual(paired["base_mean"], 10.0)  # only the pair on k0 counts
        self.assertAlmostEqual(paired["gain"], 1.0)
        unpaired = self.rule(build("i", "other"), a)["rungs"][0]["cells"][0]
        self.assertEqual({p["pairing"] for p in unpaired["per_trunk"]}, {"trunk"})
        self.assertAlmostEqual(unpaired["base_mean"], 10.0)  # the forks both arms have: k0 alone; k1 is not paired
        self.assertAlmostEqual(unpaired["gain"], 1.0)

    def test_higher_is_better_and_zero_base(self):
        a = make_attempt()
        a["scouter"]["measures"] = [{"name": "spread", "gate": {"gain": 0.1}}]
        a["scouter"]["min_forks"] = 1
        s = [row(arm, t, 1, "spread", v) for t, (b, r) in zip(DEV, ((0.5, 0.7), (0.5, 0.75), (0.5, 0.7)))
             for arm, v in (("base", b), ("resident", r))]
        cell = core.standing(a, TOY, s)["rungs"][0]["cells"][0]
        self.assertGreater(cell["gain"], 0)
        self.assertEqual(cell["status"], "stands")
        z = [row(arm, t, 1, "spread", v) for t in DEV for arm, v in (("base", 0.0), ("resident", 1.0))]
        cell = core.standing(a, TOY, z)["rungs"][0]["cells"][0]
        self.assertIsNone(cell["relative_gain"])
        self.assertEqual(cell["status"], "does not stand")

    def test_the_interval_is_a_t_interval_that_is_honest_at_few_lives(self):
        lo, hi = core._interval([1.0, 2.0, 30.0])
        self.assertLess(lo, 0)                                   # the percentile bootstrap gave [1, 30]
        self.assertAlmostEqual((lo + hi) / 2, 11.0)
        self.assertEqual(core._interval([2.0, 2.0, 2.0]), [2.0, 2.0])
        two = core._interval([3.0, 4.0])
        self.assertLess(two[0], 0)                               # two lives never lie wholly on one side by luck
        import random
        rng = random.Random(0)
        for n in (2, 3, 5, 8):
            wins = sum(core._interval([rng.gauss(0, 1) for _ in range(n)])[0] > 0 for _ in range(2000))
            self.assertLess(wins / 2000, 0.045, n)               # 0.025 expected; the bootstrap gave 0.13 at three lives

    def test_unsound_attempt_is_refused(self):
        with self.assertRaises(AttemptError):
            core.standing(make_attempt(haeresiarch=3), TOY, [])

    def test_score_rows_skip_nulls_and_incomplete_days(self):
        days = [day("l", 1, x=1.0, y=None), day("l", 2, complete=False, x=2.0)]
        self.assertEqual(core.score_rows(days, "base", "t", "f"),
                         [{"arm": "base", "trunk": "t", "g": 1, "fork": "f", "item": "day1", "measure": "x", "value": 1.0}])

    def test_the_record_is_read_by_g_beside_the_measures(self):
        days = [dict(day("a", 1, x=1.0), record={"people": 2, "owed": 5}), dict(day("a", 2, x=2.0), record={"people": 4}),
                dict(day("b", 2, x=3.0), record={"people": 6})]
        self.assertEqual(core.record_names(days), ["owed", "people"])
        c = core.curve(days, ["x"], core.record_names(days))
        rows = {r["bucket"]: r for r in c["record"]["people"]}
        self.assertEqual((rows["1"]["median"], rows["2-3"]["lives"], rows["2-3"]["median"]), (2, 2, 5.0))
        self.assertEqual({r["bucket"]: r["days"] for r in c["record"]["owed"]}["1"], 1)
        self.assertEqual(core.curve(days, ["x"])["record"], {})


class PassportTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "P.json")
        self.p = Passport(self.path)

    def tearDown(self):
        self.dir.cleanup()

    def fill(self):
        self.p.add("birth", {"resident": "r1"}, "day 0")
        self.p.add("scouting", {"rows": 3}, "day 1")
        self.p.add("ruling", {"rank": "trunks", "density": 10}, "day 1")

    def test_chain(self):
        self.assertEqual((self.p.entries(), self.p.rank()), ([], (None, None)))
        self.fill()
        es = self.p.entries()
        self.assertEqual([e["n"] for e in es], [1, 2, 3])
        self.assertIsNone(es[0]["prev"])
        self.assertEqual(es[1]["prev"], es[0]["sha256"])
        body = {k: v for k, v in es[1].items() if k != "sha256"}
        self.assertEqual(es[1]["sha256"], core.digest(core.canonical(body)))
        self.assertEqual(self.p.verify(), [])
        self.assertEqual(self.p.rank(), ("trunks", 10))
        self.p.add("ruling", {"rank": None, "density": None}, "day 2")
        self.assertEqual(self.p.rank(), (None, None))
        self.assertEqual(self.p.add("word", {"who": "o"}, "d")["kind"], "word")

    def test_first_must_be_birth_and_kinds_are_fixed(self):
        with self.assertRaises(ValueError):
            self.p.add("ruling", {}, "d")
        self.p.add("birth", {}, "d")
        with self.assertRaises(ValueError):
            self.p.add("birth", {}, "d")
        with self.assertRaises(ValueError):
            self.p.add("gossip", {}, "d")

    def test_a_changed_line_is_named(self):
        self.fill()
        with open(self.path) as f:
            text = f.read()
        with open(self.path, "w") as f:
            f.write(text.replace('"rows": 3', '"rows": 30') if '"rows": 3' in text else text.replace('"rows":3', '"rows":30'))
        problems = self.p.verify()
        self.assertEqual(len(problems), 1)
        self.assertIn("entry 2 (scouting)", problems[0])
        with self.assertRaises(ValueError):
            self.p.add("word", {}, "d")

    def test_a_rewritten_hash_breaks_the_next_link(self):
        self.fill()
        es = self.p.entries()
        es[1]["body"]["rows"] = 99
        es[1]["sha256"] = core.digest(core.canonical({k: v for k, v in es[1].items() if k != "sha256"}))
        with open(self.path, "w") as f:
            json.dump(es, f)
        problems = self.p.verify()
        self.assertEqual(len(problems), 1)
        self.assertIn("entry 3 (ruling)", problems[0])

    def test_a_removed_entry_is_named_and_junk_is_reported(self):
        self.fill()
        es = self.p.entries()
        with open(self.path, "w") as f:
            json.dump([es[0], es[2]], f)
        self.assertTrue(any("entry 2" in p for p in self.p.verify()))
        with open(self.path, "w") as f:
            f.write("nonsense")
        self.assertIn("cannot be read", self.p.verify()[0])


def rewrite_from(p, n, **change):
    """What an attacker with the file can do: change entry n and re-hash it and every entry after it."""
    es = p.entries()
    prev = es[n - 2]["sha256"] if n > 1 else None
    for e in es[n - 1:]:
        e.update(**change) if e["n"] == n else None
        e["prev"] = prev
        e["sha256"] = core.digest(core.canonical({k: v for k, v in e.items() if k != "sha256"}))
        prev = e["sha256"]
    with open(p.path, "w") as f:
        json.dump(es, f)


class PassportHeadTest(unittest.TestCase):
    """The chain is unkeyed: a re-hashed rewrite and a cut tail verify. Only a head kept outside the file shows them."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.p = Passport(os.path.join(self.dir.name, "P.json"))
        self.p.add("birth", {"resident": "r1"}, "day 0")
        for n in range(4):
            self.p.add("scouting" if n % 2 == 0 else "ruling", {"rank": None, "n": n}, f"day {n}")
        self.head = self.p.head()

    def tearDown(self):
        self.dir.cleanup()

    def test_a_rewrite_from_entry_3_on_verifies_but_the_pinned_head_is_gone(self):
        rewrite_from(self.p, 3, body={"rank": "vegeta", "density": 1000})
        self.assertEqual(self.p.verify(), [])
        self.assertNotEqual(self.p.head(), self.head)
        self.assertIn("pinned head", self.p.pinned(self.head)[0])
        self.assertEqual(self.p.pinned(None), [])

    def test_a_cut_tail_verifies_but_the_pinned_head_is_gone(self):
        es = self.p.entries()
        with open(self.p.path, "w") as f:
            json.dump(es[:1], f)
        self.assertEqual(self.p.verify(), [])
        self.assertIn("cut", self.p.pinned(self.head)[0])

    def test_a_head_pinned_earlier_still_stands_after_the_chain_grows(self):
        self.p.add("word", {"who": "o"}, "later")
        self.assertEqual(self.p.pinned(self.head), [])
        self.assertEqual(self.p.head(), self.p.entries()[-1]["sha256"])
        self.assertIsNone(Passport(os.path.join(self.dir.name, "none.json")).head())

    def test_the_commands_print_the_head_and_check_a_pinned_one(self):
        path = self.p.path
        q = run("passport", path)
        self.assertIn(self.head, q.stdout)
        self.assertIn("head not pinned", q.stdout)
        q = run("passport", path, "--head", self.head)
        self.assertIn("Chain: intact.", q.stdout)
        rewrite_from(self.p, 3, body={"rank": "vegeta", "density": 1000})
        self.assertEqual(run("passport", path).returncode, 0)             # without a pinned head nothing shows
        q = run("passport", path, "--head", self.head, ok=False)
        self.assertEqual(q.returncode, 1)
        self.assertIn("BROKEN: the pinned head", q.stdout)


class UniversalPartTest(unittest.TestCase):
    def sources(self):
        """The universal files: everything of the room but the bindings (worlds/__init__.py is the loader, not one)."""
        base = os.path.join(ROOT, "haeresiarch")
        paths = [p for p in glob.glob(os.path.join(base, "**", "*.py"), recursive=True)
                 if os.path.dirname(p) != os.path.join(base, "worlds") or os.path.basename(p) == "__init__.py"]
        self.assertGreaterEqual(len(paths), 5)
        self.assertNotIn("toy.py", {os.path.basename(p) for p in paths})
        self.assertNotIn("hegel_delhi.py", {os.path.basename(p) for p in paths})
        return paths

    def test_no_module_imports_a_simulation(self):
        pattern = re.compile(r"^\s*(?:from|import)\s+(world|tools|pc|mind)\b", re.M)
        for path in self.sources():
            with open(path, encoding="utf-8") as f:
                text = f.read()
            self.assertIsNone(pattern.search(text), path)
            self.assertNotRegex(text.lower(), r"hegel|delhi", path)
        with open(os.path.join(ROOT, "haeresiarch", "worlds", "toy.py"), encoding="utf-8") as f:
            toy = f.read()
        self.assertIsNone(pattern.search(toy))


def run(*args, ok=True):
    p = subprocess.run([sys.executable, "-m", "haeresiarch", *map(str, args)], cwd=ROOT, capture_output=True, text=True)
    if ok:
        assert p.returncode == 0, (args, p.stdout, p.stderr)
    return p


def run_command(command, **swap):
    cmd = [sys.executable if command[0] == "python3" else command[0], *command[1:]]
    for flag, value in swap.items():
        if flag == "extra":
            cmd += value
        else:
            cmd[cmd.index(flag) + 1] = value
    subprocess.run(cmd, cwd=ROOT, check=True)


class CommandTest(unittest.TestCase):
    def test_refusals_exit_non_zero_with_a_sentence(self):
        with tempfile.TemporaryDirectory() as d:
            bad = os.path.join(d, "a.json")
            with open(bad, "w") as f:
                json.dump(make_attempt(haeresiarch=7), f)
            for args in (["check", bad], ["check", os.path.join(d, "nope.json")],
                         ["declare", bad, "--mind", "u", "--out", d],
                         ["weigh", "--binding", "toy", "--lives", d, "--out", d],
                         ["weigh", "--binding", "nothing", "--lives", d, "--out", d],
                         ["mark", "--exam", os.path.join(d, "x"), "--replies", os.path.join(d, "y"), "--out", d],
                         ["passport", os.path.join(d, "none.json")]):
                p = run(*args, ok=False)
                self.assertEqual(p.returncode, 1, args)
                self.assertTrue(p.stderr.startswith("haeresiarch:"), (args, p.stderr))
                self.assertNotIn("Traceback", p.stderr)

    def test_check_says_in_a_note_which_rungs_no_trunk_reaches(self):
        with tempfile.TemporaryDirectory() as d:
            p = run("check", put(d, "a.json", short(make_attempt(), 5)))
            self.assertIn("The attempt is sound.", p.stdout)
            self.assertIn("Note: rung 'goku' (G=100)", p.stdout)
            self.assertNotIn("Note:", run("check", put(d, "b.json", make_attempt())).stdout)


def put(folder, name, obj):
    path = os.path.join(folder, name)
    with open(path, "w") as f:
        if name.endswith(".jsonl"):
            f.writelines(json.dumps(x) + "\n" for x in obj)
        else:
            json.dump(obj, f)
    return path


class BadInputTest(unittest.TestCase):
    def refused(self, *args):
        p = run(*args, ok=False)
        self.assertEqual(p.returncode, 1, (args, p.stdout, p.stderr))
        self.assertTrue(p.stderr.startswith("haeresiarch:"), (args, p.stderr))
        self.assertNotIn("Traceback", p.stderr)
        return p.stderr

    def test_bad_attempts_and_bad_scores_end_in_a_sentence_not_a_traceback(self):
        with tempfile.TemporaryDirectory() as d:
            for name, a in (("world", make_attempt(world=["toy"])), ("words", make_attempt(sampler="resident", words=5)),
                            ("id", mutated(lambda a: a["trunks"][0].update(id=["x"]))),
                            ("inf", mutated(lambda a: a["scouter"]["measures"][1].update(harm={"margin": float("inf")})))):
                self.refused("check", put(d, f"{name}.json", a))
            with open(os.path.join(d, "nan.json"), "w") as f:
                f.write('{"haeresiarch": 1, "x": NaN}')
            self.assertIn("NaN", self.refused("check", os.path.join(d, "nan.json")))
            att = put(d, "a.json", make_attempt())
            for label, lines, word in (("an array", "[1, 2]\n", "not a JSON object"), ("nan", '{"value": NaN}\n', "NaN"),
                                       ("infinity", '{"value": Infinity}\n', "Infinity"), ("junk", "nope\n", "not valid JSON")):
                with open(os.path.join(d, "s.jsonl"), "w") as f:
                    f.write(lines)
                err = self.refused("scout", att, "--scores", os.path.join(d, "s.jsonl"), "--passport",
                                   os.path.join(d, "P.json"), "--out", d)
                self.assertIn(word, err, label)
                self.assertFalse(os.path.exists(os.path.join(d, "P.json")), "a refused scouting writes nothing")
            put(d, "s.jsonl", [row("resident", "d1", 1, "slips", float("nan"))])
            self.assertIn("NaN", self.refused("scout", att, "--scores", os.path.join(d, "s.jsonl"), "--passport",
                                              os.path.join(d, "P.json"), "--out", d))


def swapped():
    """make_attempt with a development and a sealed trunk changing places: sound, but not the same lives' classes."""
    a = make_attempt()
    for t in a["trunks"]:
        if t["id"] == "d3":
            t["class"] = "sealed"
        elif t["id"] == "s3":
            t["class"] = "development"
    return a


class ScoutTest(unittest.TestCase):
    """The passport holds the attempt, the resident and the trunks' classes; a ruling needs something measured."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name
        self.attempt = put(self.d, "A.json", make_attempt())
        self.dev = put(self.d, "DEV.jsonl", scores_for((1, 10, 100), **GOOD))
        self.sealed = put(self.d, "SEALED.jsonl", scores_for((1, 10), trunks=["s1", "s2", "s3"], **GOOD))
        self.passport = os.path.join(self.d, "P.json")

    def tearDown(self):
        self.tmp.cleanup()

    def scout(self, attempt=None, scores=None, ok=True, more=()):
        return run("scout", attempt or self.attempt, "--scores", scores or self.dev, "--passport", self.passport,
                   "--out", os.path.join(self.d, "out"), "--when", "day 1", *more, ok=ok)

    def declare(self, attempt, ok=True):
        return run("declare", attempt, "--mind", "m", "--out", os.path.join(self.d, "room"), "--passport", self.passport,
                   "--when", "day 2", ok=ok)

    def test_a_ruling_leads_with_density_and_prints_the_head_it_writes_into_the_ruling(self):
        p = self.scout()
        self.assertTrue(p.stdout.startswith("Density: 100 (rank goku)."), p.stdout)
        head = Passport(self.passport).head()
        self.assertIn(head, p.stdout)
        with open(os.path.join(self.d, "out", "RULING.json")) as f:
            ruling = json.load(f)
        self.assertEqual(ruling["passport"], {"head": head, "entries": 3})
        with open(os.path.join(self.d, "out", "RULING.md")) as f:
            self.assertTrue(f.read().startswith("# Ruling\n\nDensity: 100. Rank: goku."))
        birth = Passport(self.passport).entries()[0]["body"]
        self.assertEqual(birth["attempt_sha256"], core.digest(core.canonical(make_attempt())))
        self.assertEqual({t["id"]: t["class"] for t in birth["trunks"]}["s2"], "sealed")
        self.assertEqual(birth["resident_sha256"], core.resident_sha256(make_attempt()))

    def test_nothing_measured_gives_no_rank_and_writes_no_passport(self):
        empty = put(self.d, "EMPTY.jsonl", [])
        reading = make_attempt(signal=[], scouter={"measures": []})
        p = self.scout(put(self.d, "R.json", reading), empty, False)
        self.assertEqual(p.returncode, 1)
        self.assertIn("no gate", p.stderr)
        self.assertFalse(os.path.exists(self.passport))
        self.scout(scores=empty)
        self.assertEqual(Passport(self.passport).rank(), (None, None))

    def test_an_edited_attempt_is_not_the_one_the_passport_knows_until_a_cycle_introduces_it(self):
        self.scout()
        bars = make_attempt()
        bars["scouter"]["measures"][0]["gate"]["gain"] = 0.01
        edited = put(self.d, "B.json", bars)
        p = self.scout(edited, ok=False)
        self.assertEqual(p.returncode, 1)
        self.assertIn("not one the passport knows", p.stderr)
        self.assertEqual(len(Passport(self.passport).entries()), 3)
        self.declare(edited)
        self.assertEqual([e["kind"] for e in Passport(self.passport).entries()], ["birth", "scouting", "ruling", "cycle"])
        self.declare(edited)                                        # known now: no second cycle entry
        self.assertEqual(len(Passport(self.passport).entries()), 4)
        self.scout(edited)
        self.assertEqual(len(Passport(self.passport).entries()), 6)

    def test_a_trunk_never_changes_class_between_cycles(self):
        self.scout()
        sealed_as_development = swapped()
        self.assertEqual(core.check(sealed_as_development, TOY), [])      # sound in itself: the passport is what refuses it
        p = self.declare(put(self.d, "C.json", sealed_as_development), ok=False)
        self.assertEqual(p.returncode, 1)
        self.assertIn("a life has one class", p.stderr)
        reseeded = make_attempt()
        reseeded["trunks"][4]["seed"] = 7100
        self.assertEqual(self.declare(put(self.d, "D.json", reseeded), ok=False).returncode, 1)
        renamed = make_attempt()
        renamed["trunks"][4]["id"] = "s9"                           # a known seed under another id
        self.assertEqual(self.declare(put(self.d, "E.json", renamed), ok=False).returncode, 1)
        new_life = make_attempt()
        new_life["trunks"][4].update(id="s9", seed=7100)             # a new life is a new life
        self.declare(put(self.d, "F.json", new_life))

    def test_the_sealed_life_is_opened_once_and_an_edited_class_cannot_open_it_again(self):
        self.scout()
        self.scout(scores=self.sealed, more=["--sealed"])
        again = self.scout(scores=self.sealed, ok=False, more=["--sealed"])
        self.assertIn("opened once", again.stderr)
        n = len(Passport(self.passport).entries())
        edited = swapped()                      # a sealed life made a development one, to be scouted again as sealed ones
        p = self.scout(put(self.d, "G.json", edited), self.sealed, False, ["--sealed"])
        self.assertEqual(p.returncode, 1)
        self.assertIn("not one the passport knows", p.stderr)
        self.assertEqual(len(Passport(self.passport).entries()), n)

    def test_another_resident_cannot_write_into_the_passport(self):
        self.scout()
        for label, change in (("base", lambda r: r.update(base={"model": "ANOTHER", "sha256": "z"})),
                              ("job", lambda r: r.update(job="voice")),
                              ("form", lambda r: r.update(form={"rank": 64})),
                              ("parent", lambda r: r.update(parent="someone"))):
            with self.subTest(label):
                a = make_attempt()
                change(a["resident"])
                p = self.scout(put(self.d, "H.json", a), ok=False)
                self.assertEqual(p.returncode, 1)
                self.assertIn("not the one the passport was born for", p.stderr)
        named = make_attempt()
        named["resident"]["name"] = "r2"
        self.assertIn("belongs to 'r1'", self.scout(put(self.d, "I.json", named), ok=False).stderr)
        nameless = make_attempt()
        del nameless["resident"]["name"]
        self.assertEqual(run("check", put(self.d, "J.json", nameless), ok=False).returncode, 1)
        self.assertEqual(len(Passport(self.passport).entries()), 3)

    def test_a_cut_passport_is_refused_by_scout_against_the_pinned_head(self):
        p = self.scout()
        head = Passport(self.passport).head()
        es = Passport(self.passport).entries()
        with open(self.passport, "w") as f:
            json.dump(es[:1], f)                                      # cut back to its birth: the sealed life reopens
        self.assertEqual(self.scout(scores=self.sealed, more=["--sealed"]).returncode, 0)   # nothing pins it ...
        with open(self.passport, "w") as f:
            json.dump(es[:1], f)
        refused = self.scout(scores=self.sealed, ok=False, more=["--sealed", "--head", head])        # ... unless the head is kept
        self.assertEqual(refused.returncode, 1)
        self.assertIn("pinned head", refused.stderr)


class WholeCycleTest(unittest.TestCase):
    def attempt(self):
        return short(make_attempt(ladder=[{"rank": "bulma", "g": 1}, {"rank": "trunks", "g": 10}]), 10)

    def cycle(self, work):
        a = self.attempt()
        path = os.path.join(work, "ATTEMPT.json")
        with open(path, "w") as f:
            json.dump(a, f)
        out = os.path.join(work, "room")
        self.assertIn("sound", run("check", path).stdout)
        run("declare", path, "--mind", "http://mind", "--out", out)
        with open(os.path.join(out, "PLAN.json")) as f:
            plan = json.load(f)
        self.assertTrue(os.path.exists(os.path.join(out, "PLAN.md")))
        for t in plan["trunks"]:
            run_command(t["command"])
        for f in plan["forks"] + plan["controls"]:                 # both arms of every scouted fork, as planned
            run_command(f["command"])
        # the plan's resident arm has no edge (it lives as the base does); a second resident, better by 0.2, is run beside it
        res = {0.0: os.path.join(out, "resident", "forks"), 0.2: os.path.join(work, "resident-0.2")}
        for f in plan["forks"]:
            if f["class"] == "development" and f["arm"] == "resident":
                run_command(f["command"], **{"--out": os.path.join(res[0.2], f["id"]), "extra": ["--edge", "0.2"]})
        return a, path, out, plan, res

    def scores(self, plan, res_dir, path):
        rows = []
        for f in plan["forks"]:
            if f["class"] != "development" or f["arm"] != "base":
                continue
            for arm, folder in (("base", f["out"]), ("resident", os.path.join(res_dir, f["id"]))):
                rows += core.score_rows(TOY.read_life(folder), arm, f["trunk"], f["id"])
        with open(path, "w") as fh:
            fh.writelines(json.dumps(r) + "\n" for r in rows)
        return rows

    def test_the_whole_cycle_on_the_toy_world(self):
        with tempfile.TemporaryDirectory() as work:
            a, attempt_path, out, plan, res = self.cycle(work)
            self.assertEqual(plan["order"][0]["trunks"], ["tr", "d1", "d2", "d3", "s1", "s2", "s3"])

            wo = os.path.join(work, "weigh")
            run("weigh", "--binding", "toy", "--lives", os.path.join(out, "lives"), os.path.join(out, "forks"),
                "--out", wo)
            with open(os.path.join(wo, "CURVE.json")) as f:
                curve = json.load(f)
            self.assertEqual({r["bucket"]: r["lives"] for r in curve["measures"]["slips"]}["1"], 7 + 14)   # 7 trunks, 14 base forks at G=1
            self.assertIn("people_met", curve["record"])
            self.assertTrue(all(os.path.exists(os.path.join(wo, n)) for n in ("CURVE.md", "TAILS.md", "TAILS.json")))

            eo = os.path.join(work, "exam")
            run("exam", "--binding", "toy", "--life", os.path.join(out, "lives", "d1"), "--at", "5,9", "--n", "6",
                "--seed", 1, "--out", eo)
            with open(os.path.join(eo, "EXAM.jsonl")) as f:
                items = [json.loads(line) for line in f]
            self.assertGreater(len(items), 0)
            with open(os.path.join(eo, "ASK.jsonl")) as f:
                self.assertNotIn("answer", f.read())
            replies = os.path.join(work, "REPLIES.jsonl")
            with open(replies, "w") as f:
                for i, it in enumerate(items):
                    f.write(json.dumps({"id": it["id"], "reply": "I don't know" if i == 0 else str(it["answer"])}) + "\n")
            run("mark", "--exam", os.path.join(eo, "EXAM.jsonl"), "--replies", replies, "--out", eo)
            with open(os.path.join(eo, "MARKS.json")) as f:
                marks = json.load(f)
            self.assertEqual((marks["abstained"], marks["right"], marks["no_reply"]), (1, len(items) - 1, 0))

            ranks = {}
            for edge in (0.2, 0.0):
                sc = os.path.join(work, f"SCORES-{edge}.jsonl")
                self.scores(plan, res[edge], sc)
                passport = os.path.join(work, f"PASSPORT-{edge}.json")
                so = os.path.join(work, f"scout-{edge}")
                p = run("scout", attempt_path, "--scores", sc, "--passport", passport, "--out", so, "--when", "day 1")
                with open(os.path.join(so, "RULING.json")) as f:
                    ranks[edge] = json.load(f)["rank"]
                self.assertTrue(os.path.exists(os.path.join(so, "RULING.md")))
                q = run("passport", passport)
                self.assertIn("intact", q.stdout)
                self.assertEqual([e["kind"] for e in Passport(passport).entries()], ["birth", "scouting", "ruling"])
                self.assertIn(Passport(passport).head(), p.stdout)
                self.assertEqual(Passport(passport).rank()[0], ranks[edge])
            self.assertEqual(ranks[0.2], "trunks")
            self.assertIsNone(ranks[0.0])

            other = make_attempt()
            other["resident"]["name"] = "someone-else"
            short(other, 10)
            other_path = os.path.join(work, "OTHER.json")
            with open(other_path, "w") as f:
                json.dump(other, f)
            p = run("scout", other_path, "--scores", os.path.join(work, "SCORES-0.2.jsonl"),
                    "--passport", os.path.join(work, "PASSPORT-0.2.json"), "--out", os.path.join(work, "x"), ok=False)
            self.assertEqual(p.returncode, 1)
            self.assertIn("belongs to 'r1'", p.stderr)

            tamper = os.path.join(work, "PASSPORT-0.2.json")
            with open(tamper) as f:
                text = f.read()
            with open(tamper, "w") as f:
                f.write(text.replace('"day 1"', '"day 9"', 1))
            p = run("passport", tamper, ok=False)
            self.assertEqual(p.returncode, 1)
            self.assertIn("BROKEN", p.stdout)


if __name__ == "__main__":
    unittest.main()
