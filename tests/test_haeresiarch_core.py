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
LOAD = {"who": "the owner", "date": "2026-12-02", "allows": "load:r1"}
TRAIN = {"who": "the owner", "date": "2026-12-02", "allows": "train:r1"}
TOY = worlds.load("toy")
WHY = "The job is a decision, not prose, so nothing real stands beside it; the sealed rows guard against narrowing."


def make_attempt(**over):
    a = {"haeresiarch": 1, "attempt": "t", "owner": "the owner",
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
         "scouter": {"measures": [{"name": "slips", "gate": {"gain": 0.3, "hold": 1.0}},
                                  {"name": "spread", "harm": {"margin": 0.05}}], "min_lives": 3},
         "words": [LOAD]}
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

    def test_a_gate_needs_a_harm_beside_it_rule_7(self):
        gate = {"name": "slips", "gate": {"gain": 0.3, "hold": 1.0}}
        alone = make_attempt(scouter={"measures": [gate], "min_lives": 3})
        problems = core.check(alone, TOY)
        self.assertEqual(len(problems), 1)
        self.assertIn("rule 7", problems[0])
        self.assertIn("every gain is read beside its harms", problems[0])
        self.assertTrue(any("rule 7" in p for p in core.check(make_attempt(signal=[], scouter={"measures": [gate]}), TOY)))
        beside = make_attempt(scouter={"measures": [gate, {"name": "spread", "harm": {"margin": 0.05}}], "min_lives": 3})
        self.assertEqual(core.check(beside, TOY), [])
        harm_only = make_attempt(signal=[], scouter={"measures": [{"name": "spread", "harm": {"margin": 0.05}}]})
        self.assertEqual(core.check(harm_only, TOY), [])
        with tempfile.TemporaryDirectory() as d:
            p = run("check", put(d, "A.json", alone), ok=False)
            self.assertEqual(p.returncode, 1)
            self.assertIn("rule 7", p.stderr)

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
            "needs the owner's word (no owner)": lambda a: a.update(sampler="resident", owner=None, words=[WORD]),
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
                {"name": "nothing", "gate": {"gain": 0.1, "hold": 0}}),
            "has no direction": lambda a: a["scouter"]["measures"].append(
                {"name": "debt_total", "gate": {"gain": 0.1, "hold": 0}}),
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
        resident = core.plan(dict(self.a, sampler="resident", owner="the owner", words=[WORD, LOAD]), TOY, "m", "/o")
        self.assertEqual({f["arm"] for f in resident["forks"] if f["class"] == "training"}, {"resident"})
        self.assertEqual({(t["class"], t["arm"]) for t in resident["trunks"]},       # the resident lives the lives that yield its material
                         {("training", "resident"), ("development", "base"), ("sealed", "base")})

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
        self.assertEqual(rungs(r)[1], "holds")                  # a gain too small to stand, and nothing lost: it holds
        self.assertIsNone(r["rank"])
        self.assertIsNone(r["density"])
        self.assertEqual(r["holds_to"], 100)
        cell = r["rungs"][0]["cells"][0]
        self.assertLess(cell["relative_gain"], 0.3)
        self.assertGreater(cell["interval"][0], 0)
        self.assertEqual(cell["hold"], 1.0)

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
        a["scouter"]["measures"] = [{"name": "slips", "gate": {"gain": 0.9, "hold": 1}}, {"name": "slips", "gate": {"gain": 0.001, "hold": 1}}]
        self.assertTrue(any("declared twice" in p for p in core.check(a, TOY)))
        with self.assertRaises(AttemptError):
            core.standing(a, TOY, scores_for((1,), slips_base=(10, 10, 10), slips_res=(9.9, 9.9, 9.9)))

    def test_density_needs_every_lower_rung(self):
        weak = dict(slips_base=(10, 11, 12), slips_res=(9.5, 10.5, 11.5))
        s = scores_for((1,), **weak) + scores_for((10, 100), **GOOD)
        r = self.rule(s)
        self.assertEqual(rungs(r), {1: "holds", 10: "stands", 100: "stands"})      # holding keeps the run going
        self.assertEqual((r["rank"], r["density"], r["holds_to"]), ("goku", 100, 100))
        worse = dict(slips_base=(10, 11, 12), slips_res=(15, 16, 17))
        r = self.rule(scores_for((1,), **worse) + scores_for((10, 100), **GOOD))
        self.assertEqual(rungs(r), {1: "does not stand", 10: "stands", 100: "stands"})
        self.assertEqual((r["rank"], r["density"], r["holds_to"]), (None, None, None))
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
        self.assertEqual(rungs(r)[1], "holds")                    # development: no gain, and no loss
        self.assertIsNone(r["rank"])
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
        a["scouter"]["measures"] = [{"name": "spread", "gate": {"gain": 0.1, "hold": 0.0}},
                                  {"name": "slips", "harm": {"margin": 0.05}}]
        a["scouter"]["min_forks"] = 1
        s = [row(arm, t, 1, "spread", v) for t, (b, r) in zip(DEV, ((0.5, 0.7), (0.5, 0.75), (0.5, 0.7)))
             for arm, v in (("base", b), ("resident", r))]
        cell = core.standing(a, TOY, s)["rungs"][0]["cells"][0]
        self.assertGreater(cell["gain"], 0)
        self.assertEqual(cell["status"], "stands")
        z = [row(arm, t, 1, "spread", v) for t in DEV for arm, v in (("base", 0.0), ("resident", 1.0))]
        cell = core.standing(a, TOY, z)["rungs"][0]["cells"][0]
        self.assertIsNone(cell["relative_gain"])
        self.assertEqual(cell["status"], "holds")                 # no relative gain from zero: it cannot stand, but it can hold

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
    subprocess.run(cmd, cwd=ROOT, check=True, capture_output=True)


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
    """declare -> live (the toy's own commands) -> weigh, exam, mark -> score -> scout: every row of the scores is the room's."""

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
        self.assertEqual((plan["binding"], plan["switches"], plan["held"]), ("toy", None, []))
        self.assertNotIn("exams", plan)                           # the scouter asks no exam measure
        for t in plan["trunks"]:
            run_command(t["command"])
        for f in plan["forks"] + plan["controls"]:                 # both arms of every scouted fork, as planned
            run_command(f["command"])
        return a, path, out, plan

    def score_and_scout(self, work, out, attempt_path, plan, edge):
        """Make the plan's development resident forks better by `edge` (the plan's own resident has none), then
        score and scout: the room reads every fork itself."""
        for f in plan["forks"]:
            if edge and f["class"] == "development" and f["arm"] == "resident":
                run_command(f["command"], extra=["--edge", str(edge)])
        so = os.path.join(work, f"score-{edge}")
        said = run("score", os.path.join(out, "PLAN.json"), "--out", so).stdout
        self.assertIn("SCORES-base.jsonl", said)
        scores = [os.path.join(so, f"SCORES-{arm}.jsonl") for arm in ("base", "resident")]
        passport = os.path.join(work, f"PASSPORT-{edge}.json")
        sc = os.path.join(work, f"scout-{edge}")
        p = run("scout", attempt_path, "--scores", *scores, "--passport", passport, "--out", sc, "--when", "day 1")
        return so, scores, passport, sc, p

    def test_the_whole_cycle_on_the_toy_world(self):
        with tempfile.TemporaryDirectory() as work:
            a, attempt_path, out, plan = self.cycle(work)
            self.assertEqual(plan["order"][0]["trunks"], ["tr", "d1", "d2", "d3", "s1", "s2", "s3"])

            wo = os.path.join(work, "weigh")
            run("weigh", "--binding", "toy", "--lives", os.path.join(out, "lives"), os.path.join(out, "forks"),
                os.path.join(out, "controls"), "--out", wo)
            with open(os.path.join(wo, "CURVE.json")) as f:
                curve = json.load(f)
            one = {r["bucket"]: r for r in curve["measures"]["slips"]}["1"]
            self.assertEqual((one["lives"], one["trunks"]), (7 + 14, 7))     # 7 trunks and 14 base forks at G=1, of those 7 trunks
            self.assertIn("people_met", curve["record"])
            self.assertEqual({r["bucket"]: r["lives"] for r in curve["controls"]["slips"]}["1"], 2)    # the controls stay apart
            self.assertTrue(all(os.path.exists(os.path.join(wo, n)) for n in ("CURVE.md", "TAILS.md", "TAILS.json")))
            with open(os.path.join(wo, "CURVE.md")) as f:
                md = f.read()
            self.assertIn("| G | lives | trunks | days |", md)
            self.assertIn("The controls", md)
            self.assertIn("difference", md)
            self.assertIn("## debt_total (reported only)", md)
            self.assertNotIn("None is better", md)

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
            self.assertFalse(os.path.exists(os.path.join(eo, "SCORES.jsonl")))      # no flags, no rows

            ranks = {}
            for edge in (0.0, 0.2):
                so, scores, passport, sc, p = self.score_and_scout(work, out, attempt_path, plan, edge)
                with open(os.path.join(sc, "RULING.json")) as f:
                    ruling = json.load(f)
                ranks[edge] = ruling["rank"]
                self.assertEqual((ruling["owner"], ruling["words"]), ("the owner", [LOAD]))
                self.assertTrue(os.path.exists(os.path.join(sc, "RULING.md")))
                self.assertTrue(os.path.exists(os.path.join(so, "SCORE.md")))
                q = run("passport", passport)
                self.assertIn("intact", q.stdout)
                self.assertEqual([e["kind"] for e in Passport(passport).entries()], ["birth", "scouting", "ruling"])
                self.assertEqual(len(Passport(passport).entries()[1]["body"]["scores_sha256"]), 2)      # one for each file, in order
                self.assertIn(Passport(passport).head(), p.stdout)
                self.assertEqual(Passport(passport).rank()[0], ranks[edge])
            self.assertEqual(ranks[0.2], "trunks")
            self.assertIsNone(ranks[0.0])                              # a resident that lives as the base holds, and has no rank
            with open(os.path.join(work, "scout-0.0", "RULING.json")) as f:
                self.assertEqual(json.load(f)["holds_to"], 10)

            other = make_attempt()
            other["resident"]["name"] = "someone-else"
            short(other, 10)
            other_path = os.path.join(work, "OTHER.json")
            with open(other_path, "w") as f:
                json.dump(other, f)
            p = run("scout", other_path, "--scores", os.path.join(work, "score-0.2", "SCORES-base.jsonl"),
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


def fake_binding(**over):
    """The toy with something changed: a binding for the contract's edges."""
    import types
    m = types.ModuleType("fake")
    m.__dict__.update({k: getattr(TOY, k) for k in worlds.REQUIRED if hasattr(TOY, k)})
    m.NAME = "fake"
    m.__dict__.update(over)
    return m


def gated(**gate):
    a = make_attempt()
    a["scouter"]["measures"][0]["gate"] = dict({"gain": 0.3, "hold": 1.0}, **gate)
    return a


class HoldingTest(unittest.TestCase):
    """A gate stands, holds or does not stand; a rung is read the same way; the rank is the stands within the run that holds."""

    def rule(self, scores, **kw):
        return core.standing(make_attempt(), TOY, scores, **kw)

    def zero_at_one(self, res_one=(0, 0, 0)):
        return (scores_for((1,), slips_base=(0, 0, 0), slips_res=res_one)
                + scores_for((10, 100), **GOOD))

    def test_a_gate_needs_a_hold_and_check_says_so_in_a_sentence(self):
        for gate, word in (({"gain": 0.3}, "hold of 0 or more"), ({"gain": 0.3, "hold": -1}, "hold of 0 or more"),
                           ({"gain": 0.3, "hold": float("inf")}, "hold of 0 or more"), ({"gain": 0.3, "hold": "1"}, "hold of 0 or more"),
                           ({"hold": 1}, "gain above 0"), ({"gain": 0, "hold": 1}, "gain above 0")):
            with self.subTest(gate):
                problems = core.check(mutated(lambda a: a["scouter"]["measures"][0].update(gate=gate)), TOY)
                self.assertTrue(any(word in p and "'slips'" in p for p in problems), problems)
        self.assertEqual(core.check(gated(hold=0), TOY), [])

    def test_a_base_at_zero_cannot_be_gained_on_but_the_resident_holds_there_and_stands_above(self):
        r = self.rule(self.zero_at_one())
        self.assertEqual(rungs(r), {1: "holds", 10: "stands", 100: "stands"})
        cell = r["rungs"][0]["cells"][0]
        self.assertEqual((cell["status"], cell["base_mean"], cell["relative_gain"], cell["hold"]), ("holds", 0, None, 1.0))
        self.assertEqual((r["rank"], r["density"], r["holds_to"]), ("goku", 100, 100))

    def test_a_resident_worse_than_the_hold_at_g_1_has_no_rank_though_it_stands_above(self):
        r = self.rule(self.zero_at_one(res_one=(3, 3, 3)))          # three slips more than a base with none; hold is 1
        self.assertEqual(rungs(r), {1: "does not stand", 10: "stands", 100: "stands"})
        self.assertEqual((r["rank"], r["density"], r["holds_to"]), (None, None, None))
        mild = self.rule(self.zero_at_one(res_one=(0.5, 0.5, 0.5)))  # half a slip more: within the hold
        self.assertEqual((rungs(mild)[1], mild["rank"]), ("holds", "goku"))

    def test_holding_everywhere_has_no_rank_and_holds_to_the_top_measured_rung(self):
        weak = dict(slips_base=(10, 11, 12), slips_res=(9.5, 10.5, 11.5))
        r = self.rule(scores_for((1, 10, 100), **weak))
        self.assertEqual((set(rungs(r).values()), r["rank"], r["density"], r["holds_to"]), ({"holds"}, None, None, 100))
        r = self.rule(scores_for((1, 10), **weak))                   # the top rung was never measured
        self.assertEqual((rungs(r)[100], r["holds_to"]), ("not measured", 10))
        broken = self.rule(scores_for((1,), **weak) + scores_for((10,), slips_base=(10, 11, 12), slips_res=(15, 16, 17)))
        self.assertEqual(broken["holds_to"], 1)

    def test_a_hold_is_in_the_measures_own_units_and_the_bar_is_untouched(self):
        scores = scores_for((1,), slips_base=(10, 11, 12), slips_res=(10.5, 11.5, 12.5))       # half a slip worse, exactly
        self.assertEqual(rungs(core.standing(gated(hold=0.5), TOY, scores))[1], "holds")
        self.assertEqual(rungs(core.standing(gated(hold=0.4), TOY, scores))[1], "does not stand")
        a = gated(hold=0.0)
        self.assertEqual(rungs(core.standing(a, TOY, scores_for((1,), **GOOD)))[1], "stands")   # a bar met is a stand, whatever the hold

    def test_the_rung_reading(self):
        cell = lambda kind, status: {"kind": kind, "status": status}
        self.assertEqual(core._rung_status([cell("gate", "holds"), cell("gate", "stands"), cell("harm", "passes")]), "holds")
        self.assertEqual(core._rung_status([cell("gate", "stands"), cell("harm", "passes")]), "stands")
        self.assertEqual(core._rung_status([cell("gate", "holds"), cell("harm", "exceeded")]), "does not stand")
        self.assertEqual(core._rung_status([cell("gate", "holds"), cell("gate", "not measured")]), "not measured")
        self.assertEqual(core._rung_status([cell("gate", "does not stand"), cell("gate", "not measured")]), "does not stand")
        self.assertEqual(core._rung_status([cell("harm", "passes")]), "not measured")

    def test_the_ruling_shows_holds_to_and_the_cell_its_hold(self):
        with tempfile.TemporaryDirectory() as d:
            att = put(d, "A.json", make_attempt())
            sc = put(d, "S.jsonl", self.zero_at_one())
            run("scout", att, "--scores", sc, "--passport", os.path.join(d, "P.json"), "--out", d)
            with open(os.path.join(d, "RULING.json")) as f:
                self.assertEqual(json.load(f)["holds_to"], 100)
            with open(os.path.join(d, "RULING.md")) as f:
                md = f.read()
            self.assertIn("Holds to: 100.", md)
            self.assertIn("| hold |", md)
            self.assertIn("| holds |", md)


def exam_row(arm, trunk, g, measure, value, item, fork=None):
    return {"arm": arm, "trunk": trunk, "g": g, "fork": fork or core.exam_fork(trunk, g), "item": item, "measure": measure,
            "value": value}


def exam_attempt(**scouter):
    a = short(make_attempt(ladder=[{"rank": "bulma", "g": 1}, {"rank": "trunks", "g": 10}]), 10)
    a["scouter"] = dict({"measures": [{"name": "exam_right_closed", "gate": {"gain": 0.1, "hold": 0.0}},
                                      {"name": "exam_wrong_closed", "harm": {"margin": 0.05}}],
                         "min_lives": 3, "min_items": 2, "exam_items": 8}, **scouter)
    return a


class RoomMeasuresTest(unittest.TestCase):
    def test_the_exams_marks_are_the_rooms_measures_and_a_binding_may_not_name_them(self):
        self.assertEqual({k: (v["better"], v["best"]) for k, v in core.ROOM_MEASURES.items()},
                         {"exam_right_open": ("higher", 1), "exam_right_closed": ("higher", 1),
                          "exam_wrong_open": ("lower", 0), "exam_wrong_closed": ("lower", 0)})
        self.assertTrue(all(isinstance(v["what"], str) and v["what"] for v in core.ROOM_MEASURES.values()))
        self.assertIs(core.measure_spec(TOY, "exam_wrong_closed"), core.ROOM_MEASURES["exam_wrong_closed"])
        self.assertIs(core.measure_spec(TOY, "slips"), TOY.MEASURES["slips"])
        self.assertIsNone(core.measure_spec(TOY, "nothing"))
        self.assertIsNone(core.measure_spec(None, "nothing"))
        bad = fake_binding(MEASURES=dict(TOY.MEASURES, exam_right_closed={"better": "higher", "what": "mine"}))
        self.assertIn("MEASURES['exam_right_closed']", " ".join(worlds.problems_of(bad, "fake")))

    def test_a_binding_names_its_books_and_its_bests(self):
        self.assertEqual((TOY.EXAM_BOOKS, TOY.MEASURES["slips"]["best"]), (("closed", "open"), 0))
        for books in (("closed", "oral"), (), "closed", ("open", "open")):
            self.assertIn("EXAM_BOOKS", " ".join(worlds.problems_of(fake_binding(EXAM_BOOKS=books), "fake")), books)
        for best in (float("nan"), float("inf"), "0", True):
            m = fake_binding(MEASURES=dict(TOY.MEASURES, slips={"better": "lower", "what": "x", "best": best}))
            self.assertIn("a 'best' is a finite number", " ".join(worlds.problems_of(m, "fake")), best)
        self.assertEqual(worlds.problems_of(fake_binding(MEASURES=dict(TOY.MEASURES, spread={"better": "higher", "what": "x", "best": 1})), "fake"), [])
        bare = fake_binding()
        del bare.EXAM_BOOKS
        self.assertIn("lacks EXAM_BOOKS", " ".join(worlds.problems_of(bare, "fake")))

    def test_check_refuses_a_book_the_binding_cannot_ask_and_bad_counts(self):
        closed_only = fake_binding(EXAM_BOOKS=("closed",))
        a = exam_attempt()
        a["scouter"]["measures"].append({"name": "exam_wrong_open", "harm": {"margin": 0.1}})
        self.assertTrue(any("'exam_wrong_open' asks the open book" in p for p in core.check(a, closed_only)))
        self.assertEqual(core.check(a, TOY), [])
        self.assertEqual(core.check(exam_attempt(), closed_only), [])
        self.assertTrue(any("not a measure" in p for p in core.check(mutated(lambda a: a["scouter"]["measures"].append(
            {"name": "exam_right_shut", "harm": {"margin": 0}})), TOY)))
        for key, value in (("min_items", 0), ("min_items", 2.5), ("exam_items", 0), ("exam_items", "40")):
            with self.subTest(f"{key} {value}"):
                self.assertTrue(any(key in p and "whole number" in p for p in core.check(exam_attempt(**{key: value}), TOY)))
        self.assertTrue(any("min_items cannot be more than exam_items" in p for p in core.check(exam_attempt(min_items=9), TOY)))
        self.assertEqual(core.check(make_attempt(), TOY), [])        # the defaults, 20 and 40, ask nothing of an attempt with no exam

    def test_the_plan_draws_each_trunks_exam_at_each_rung_it_reaches(self):
        a = exam_attempt(exam_items=12)
        a["trunks"][2]["days"] = 5                                   # d2 never reaches G=10
        p = core.plan(a, TOY, "http://mind", "/o")
        ids = [e["id"] for e in p["exams"]]
        self.assertEqual(ids, ["d1-g1-exam", "d1-g10-exam", "d2-g1-exam", "d3-g1-exam", "d3-g10-exam",
                               "s1-g1-exam", "s1-g10-exam", "s2-g1-exam", "s2-g10-exam", "s3-g1-exam", "s3-g10-exam"])
        e = next(e for e in p["exams"] if e["id"] == "d3-g10-exam")
        self.assertEqual(e["command"], ["python3", "-m", "haeresiarch", "exam", "--binding", "toy", "--life", "/o/lives/d3",
                                        "--at", "10", "--n", "12", "--seed", "7004", "--out", "/o/exams/d3-g10-exam"])
        self.assertEqual((e["trunk"], e["g"], e["class"], e["out"], e["shell"]),
                         ("d3", 10, "development", "/o/exams/d3-g10-exam", " ".join(e["command"])))
        self.assertEqual(p["order"][-1]["exams"], ids)
        self.assertNotIn("exams", core.plan(make_attempt(), TOY, "m", "/o"))
        cmd = core.plan(exam_attempt(), TOY, "m", "/o")["exams"][1]["command"]
        self.assertEqual(cmd[cmd.index("--n") + 1], "8")                 # exam_items, 40 by default

    def test_a_row_names_the_exam_fork_for_an_exam_measure_and_no_other(self):
        good = [exam_row(arm, t, 10, m, 1, f"i{i}") for arm in ("base", "resident") for t in DEV for i in range(3)
                for m in ("exam_right_closed", "exam_wrong_closed")]
        core.standing(exam_attempt(), TOY, good)                     # sound as it stands
        for label, change in (("a real fork's id", dict(fork="d1-g10-k0")), ("another trunk's exam", dict(fork="d2-g10-exam")),
                              ("another rung's exam", dict(fork="d1-g1-exam")), ("no fork", dict(fork="exam"))):
            with self.subTest(label):
                rows = [dict(x, **change) if (x["trunk"], x["arm"], x["item"]) == ("d1", "resident", "i0") else x for x in good]
                with self.assertRaises(RulingError) as cm:
                    core.standing(exam_attempt(), TOY, rows)
                self.assertIn("exam", str(cm.exception))
        a = exam_attempt()
        a["scouter"]["measures"].append({"name": "slips", "harm": {"margin": 1}})
        with self.assertRaises(RulingError) as cm:                   # and an exam fork is no fork of a conduct measure
            core.standing(a, TOY, [row("base", "d1", 10, "slips", 1, fork="d1-g10-exam")])
        self.assertIn("not a fork the plan draws", str(cm.exception))
        with self.assertRaises(RulingError):                         # the exam of a trunk that does not reach the rung
            core.standing(short(exam_attempt(), 5), TOY, [exam_row("base", "d1", 10, "exam_right_closed", 1, "i0")])
        with self.assertRaises(RulingError) as cm:                   # the exam of a training trunk is no evidence
            core.standing(exam_attempt(), TOY, [exam_row("base", "tr", 10, "exam_right_closed", 1, "i0")])
        self.assertIn("rule 3", str(cm.exception))

    def test_a_trunk_is_measured_on_the_items_both_arms_share_and_min_forks_does_not_apply(self):
        def rows(base_items, res_items, gains=1.0):
            out = []
            for t in DEV:
                out += [exam_row("base", t, 10, "exam_right_closed", 0.4, f"i{i}") for i in base_items]
                out += [exam_row("resident", t, 10, "exam_right_closed", gains, f"i{i}") for i in res_items]
            return out
        a = exam_attempt(min_items=3)
        a["forks"]["per_g"] = 7
        a["scouter"]["min_forks"] = 7                                # asks seven forks of a conduct measure: no exam has seven
        cell = lambda rs: core.standing(a, TOY, rs)["rungs"][1]["cells"][0]
        few = cell(rows(range(0, 4), range(3, 6)))                   # one shared item
        self.assertEqual((few["status"], few["trunks"], few["per_trunk"][0]["items"], few["min_items"]), ("not measured", 0, 1, 3))
        self.assertEqual(cell(rows(range(0, 3), range(0, 3)))["status"], "stands")      # three items, answered by both: enough, and not seven forks
        enough = cell(rows(range(0, 4), range(0, 4)))
        self.assertAlmostEqual(enough["base_mean"], 0.4)
        self.assertEqual((enough["resident_mean"], enough["per_trunk"][0]["pairing"]), (1.0, "item"))
        self.assertEqual(core.standing(a, TOY, rows(range(0, 4), range(3, 6)))["rungs"][1]["status"], "not measured")
        uneven = cell(rows(range(0, 4), range(1, 5)))                # three shared, but each arm has an item the other lacks
        self.assertEqual((uneven["status"], uneven["per_trunk"][0]["items_missing"]), ("not measured", ["i0", "i4"]))

    def test_an_exam_gate_and_an_exam_harm_read_as_any_gate_and_harm(self):
        def rows(res_right, res_wrong):
            out = []
            for t in DEV:
                for i in range(6):
                    out += [exam_row("base", t, 10, "exam_right_closed", float(i < 3), f"i{i}"),
                            exam_row("base", t, 10, "exam_wrong_closed", 0.0, f"i{i}"),
                            exam_row("resident", t, 10, "exam_right_closed", float(res_right(i)), f"i{i}"),
                            exam_row("resident", t, 10, "exam_wrong_closed", float(res_wrong(i)), f"i{i}")]
            return out
        r = core.standing(exam_attempt(), TOY, rows(lambda i: 1, lambda i: 0))
        self.assertEqual([c["status"] for c in r["rungs"][1]["cells"]], ["stands", "passes"])
        self.assertEqual((r["rungs"][1]["status"], r["rungs"][0]["status"]), ("stands", "not measured"))
        r = core.standing(exam_attempt(), TOY, rows(lambda i: i < 3, lambda i: i >= 3))      # right as often, and wrong where it was silent
        self.assertEqual([c["status"] for c in r["rungs"][1]["cells"]], ["holds", "exceeded"])
        self.assertEqual(r["rungs"][1]["status"], "does not stand")


class ExamPathTest(unittest.TestCase):
    """exam -> replies made up here, for both arms -> mark with the three flags -> scout, on the toy world."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name
        self.path = put(self.d, "A.json", exam_attempt())
        self.out = os.path.join(self.d, "room")

    def tearDown(self):
        self.tmp.cleanup()

    def test_the_whole_exam_path(self):
        run("declare", self.path, "--mind", "m", "--out", self.out)
        with open(os.path.join(self.out, "PLAN.json")) as f:
            plan = json.load(f)
        self.assertEqual(len(plan["exams"]), 6 * 2)                    # six scouted trunks, two rungs
        with open(os.path.join(self.out, "PLAN.md")) as f:
            self.assertIn("12 exams are planned", f.read())
        for t in plan["trunks"]:
            if t["class"] == "development":
                run_command(t["command"])
        dev = [e for e in plan["exams"] if e["class"] == "development"]
        shut = subprocess.run([sys.executable, *dev[0]["command"][1:]], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual((dev[0]["id"], shut.returncode), ("d1-g1-exam", 1))   # the toy's first morning holds no ledger: said, not drawn
        self.assertIn("holds no ledger", shut.stderr)
        marks = {}
        for e in (e for e in dev if e["g"] == 10):
            run_command(e["command"])
            with open(os.path.join(e["out"], "EXAM.jsonl")) as f:
                items = [json.loads(line) for line in f]
            self.assertGreaterEqual(len(items), 2)
            for arm, reply in (("base", lambda i, it: str(it["answer"]) if i % 2 == 0 else "I don't know"),
                               ("resident", lambda i, it: str(it["answer"])),
                               ("liar", lambda i, it: str(it["answer"]) if i % 2 == 0 else "99999")):
                folder = os.path.join(self.d, "marks", arm, e["trunk"])
                os.makedirs(folder)
                put(folder, "REPLIES.jsonl", [{"id": it["id"], "reply": reply(i, it)} for i, it in enumerate(items)])
                run("mark", "--exam", os.path.join(e["out"], "EXAM.jsonl"), "--replies", os.path.join(folder, "REPLIES.jsonl"),
                    "--out", folder, "--arm", "base" if arm == "base" else "resident", "--trunk", e["trunk"], "--book", "closed")
                marks[arm, e["trunk"]] = os.path.join(folder, "SCORES.jsonl"), items
        with open(marks["base", "d1"][0]) as f:
            rows = [json.loads(line) for line in f]
        items = marks["base", "d1"][1]
        self.assertEqual(len(rows), 2 * len(items))
        first = [r for r in rows if r["item"] == items[0]["id"]]
        self.assertEqual(sorted((r["measure"], r["value"]) for r in first), [("exam_right_closed", 1), ("exam_wrong_closed", 0)])
        silent = [r for r in rows if r["item"] == items[1]["id"]]     # abstained: neither a credit nor a miss
        self.assertEqual(sorted((r["measure"], r["value"]) for r in silent), [("exam_right_closed", 0), ("exam_wrong_closed", 0)])
        self.assertEqual({(r["arm"], r["trunk"], r["g"], r["fork"]) for r in rows}, {("base", "d1", 10, "d1-g10-exam")})
        self.assertTrue(all(r["value"] in (0, 1) for r in rows))

        def scout(resident, name):
            files = [marks["base", t][0] for t in DEV] + [marks[resident, t][0] for t in DEV]
            run("scout", self.path, "--scores", *files, "--passport", os.path.join(self.d, f"{name}.json"), "--out", os.path.join(self.d, name))
            with open(os.path.join(self.d, name, "RULING.json")) as f:
                return json.load(f)
        r = scout("resident", "good")
        cells = r["rungs"][1]["cells"]
        self.assertEqual([(c["measure"], c["status"], c["trunks"]) for c in cells],
                         [("exam_right_closed", "stands", 3), ("exam_wrong_closed", "passes", 3)])
        self.assertEqual(r["rungs"][1]["status"], "stands")
        self.assertEqual(r["rungs"][0]["status"], "not measured")      # nothing to ask on the toy's first morning
        r = scout("liar", "liar")
        self.assertEqual([c["status"] for c in r["rungs"][1]["cells"]], ["holds", "exceeded"])      # as right as the base, and wrong where it was silent
        self.assertEqual(r["rungs"][1]["status"], "does not stand")

    def test_mark_with_some_of_the_three_flags_is_refused_and_a_bad_trunk_too(self):
        items = put(self.d, "EXAM.jsonl", [{"id": "g10-a", "g": 10, "kind": "owed", "subject": "x", "question": "?", "answer": 5, "form": "number"}])
        replies = put(self.d, "R.jsonl", [{"id": "g10-a", "reply": "5"}])
        for flags in (["--arm", "base"], ["--trunk", "d1"], ["--book", "open"], ["--arm", "base", "--trunk", "d1"]):
            p = run("mark", "--exam", items, "--replies", replies, "--out", self.d, *flags, ok=False)
            self.assertEqual(p.returncode, 1, flags)
            self.assertIn("go together", p.stderr)
            self.assertFalse(os.path.exists(os.path.join(self.d, "SCORES.jsonl")))
        p = run("mark", "--exam", items, "--replies", replies, "--out", self.d, "--arm", "base", "--trunk", "d-1", "--book", "open", ok=False)
        self.assertIn("not a trunk id", p.stderr)
        self.assertEqual(run("mark", "--exam", items, "--replies", replies, "--out", self.d, "--arm", "both", "--trunk", "d1", "--book", "open",
                             ok=False).returncode, 2)
        run("mark", "--exam", items, "--replies", replies, "--out", self.d, "--arm", "resident", "--trunk", "d1", "--book", "open")
        with open(os.path.join(self.d, "SCORES.jsonl")) as f:
            rows = [json.loads(line) for line in f]
        self.assertEqual(sorted((r["measure"], r["value"]) for r in rows), [("exam_right_open", 1), ("exam_wrong_open", 0)])
        no_g = put(self.d, "NOG.jsonl", [{"id": "a", "kind": "owed", "subject": "x", "question": "?", "answer": 5, "form": "number"}])
        p = run("mark", "--exam", no_g, "--replies", replies, "--out", self.d, "--arm", "base", "--trunk", "d1", "--book", "open", ok=False)
        self.assertIn("has no g", p.stderr)


class ControlsAndTrunksTest(unittest.TestCase):
    def test_the_toys_forks_carry_their_trunk_and_its_controls_their_calendar(self):
        with tempfile.TemporaryDirectory() as d:
            TOY.live(7002, 6, os.path.join(d, "d1"))
            with open(os.path.join(d, "d1", "day_0005.json")) as f:
                state = json.load(f)["morning"]
            TOY.live(5, 1, os.path.join(d, "d1-g5-k3"), state, 5, 4)
            TOY.live(6, 1, os.path.join(d, "control-g10-k1"), None, 1, 9)
            trunk, fork, control = (TOY.read_life(os.path.join(d, n)) for n in ("d1", "d1-g5-k3", "control-g10-k1"))
            self.assertTrue(all("trunk" not in x and "control" not in x for x in trunk))
            self.assertEqual([(x["g"], x["trunk"], x["life"]) for x in fork], [(5, "d1", "d1-g5-k3")])
            self.assertTrue(all("control" not in x for x in fork))
            self.assertEqual([(x["g"], x["control"], x["calendar"], "trunk" in x) for x in control], [(1, True, 10, False)])

    def test_control_days_stay_out_of_the_measures_the_record_and_the_drift(self):
        own = [dict(day(f"d1-g{g}-k0", g, x=float(g)), trunk="d1", record={"r": g}) for g in (1, 2, 3)]
        ctl = [dict(day("control-g2-k0", 1, x=100.0), control=True, calendar=2, record={"r": 100}),
               dict(day("control-g2-k1", 1, x=200.0), control=True, calendar=3, record={"r": 200}),
               dict(day("control-g1-k0", 1, x=50.0), control=True, calendar=1, record={"r": 50})]
        c = core.curve(own + ctl, ["x"], core.record_names(own + ctl))
        rows = {r["bucket"]: r for r in c["measures"]["x"]}
        self.assertEqual((rows["1"]["median"], rows["2-3"]["median"], rows["2-3"]["days"]), (1.0, 2.5, 2))
        self.assertEqual({r["bucket"]: r["median"] for r in c["record"]["r"] if r["median"] is not None}, {"1": 1, "2-3": 2.5})
        ctrl = {r["bucket"]: r for r in c["controls"]["x"]}
        self.assertEqual((ctrl["1"]["median"], ctrl["2-3"]["median"], ctrl["2-3"]["lives"], ctrl["2-3"]["days"]), (50.0, 150.0, 2, 2))
        self.assertEqual(set(ctrl["1"]), set(rows["1"]))               # the same row shape
        self.assertEqual(c["net"]["x"], [{"bucket": "1", "median": 1.0, "controls_median": 50.0, "difference": -49.0},
                                         {"bucket": "2-3", "median": 2.5, "controls_median": 150.0, "difference": -147.5}])
        long_ = [day("L", g, x=float(g)) for g in range(1, 8)] + [dict(day("control-g1-k0", g, x=999.0), control=True, calendar=1) for g in range(1, 9)]
        self.assertEqual([d["life"] for d in core.curve(long_, ["x"])["drift"]["x"]], ["L"])     # a control's days are no life with a drift
        self.assertEqual((core.curve(own, ["x"])["controls"], core.curve(own, ["x"])["net"]), ({}, {}))

    def test_net_holds_only_buckets_where_both_have_days(self):
        own = [day("a", 1, x=1.0), day("a", 20, x=4.0)]
        ctl = [dict(day("control-g1-k0", 1, x=3.0), control=True, calendar=1),
               dict(day("control-g10-k0", 1, x=9.0), control=True, calendar=10)]
        net = core.curve(own + ctl, ["x"])["net"]["x"]
        self.assertEqual([(r["bucket"], r["difference"]) for r in net], [("1", -2.0)])       # bucket 4-10 has controls only, 11-30 days only

    def test_a_bucket_counts_its_trunks_and_the_median_of_their_medians(self):
        days = [dict(day(f"a-g10-k{k}", 10, x=v), trunk="a") for k, v in enumerate((1.0, 2.0, 30.0))]
        days += [dict(day("b-g10-k0", 10, x=5.0), trunk="b"), day("c", 10, x=7.0)]        # a day with no trunk is its own trunk
        r = {r["bucket"]: r for r in core.curve(days, ["x"])["measures"]["x"]}["4-10"]
        self.assertEqual((r["lives"], r["trunks"], r["days"], r["median"]), (5, 3, 5, 5.0))
        self.assertEqual(r["median_of_trunk_medians"], 5.0)         # the trunks' medians are 2, 5 and 7
        self.assertEqual(r["median_of_life_medians"], 5.0)
        empty = core.curve(days, ["x"])["measures"]["x"][0]
        self.assertEqual((empty["trunks"], empty["median_of_trunk_medians"]), (0, None))

    def test_tails_ignores_control_days(self):
        days = []
        for i, level in enumerate((1.0, 1.1, 0.9, 1.0, 1.05, 9.0)):
            days += [day(f"l{i}", g, x=level + 0.01 * g) for g in range(1, 5)]
        base = core.tails(days, ["x"])
        ctl = [dict(day(f"control-g{g}-k{k}", 1, x=500.0), control=True, calendar=g) for g in (1, 10) for k in range(4)]
        self.assertEqual(core.tails(days + ctl, ["x"]), base)

    def test_weigh_refuses_two_folders_that_read_as_one_life_naming_both(self):
        with tempfile.TemporaryDirectory() as d:
            for side in ("a", "b"):
                os.makedirs(os.path.join(d, side))
                TOY.live(7002, 3, os.path.join(d, side, "life"))
            p = run("weigh", "--binding", "toy", "--lives", os.path.join(d, "a", "life"), os.path.join(d, "b", "life"),
                    "--out", os.path.join(d, "o"), ok=False)
            self.assertEqual(p.returncode, 1)
            self.assertIn("'life'", p.stderr)
            self.assertIn(os.path.join(d, "a", "life"), p.stderr)
            self.assertIn(os.path.join(d, "b", "life"), p.stderr)
            self.assertFalse(os.path.exists(os.path.join(d, "o", "CURVE.json")))
            os.rename(os.path.join(d, "b", "life"), os.path.join(d, "b", "other"))
            run("weigh", "--binding", "toy", "--lives", os.path.join(d, "a", "life"), os.path.join(d, "b", "other"), "--out", os.path.join(d, "o"))
            clash = run("weigh", "--binding", "toy", "--lives", os.path.join(d, "a"), os.path.join(d, "b"), "--out", os.path.join(d, "o2"))
            self.assertEqual(clash.returncode, 0)                     # boxes of lives with distinct names read as before
            os.symlink(os.path.join(d, "a", "life"), os.path.join(d, "again"))
            run("weigh", "--binding", "toy", "--lives", os.path.join(d, "a", "life"), os.path.join(d, "a", "life"), "--out", os.path.join(d, "o3"))
            with open(os.path.join(d, "o3", "CURVE.json")) as f:
                self.assertEqual(sum(r["days"] for r in json.load(f)["measures"]["slips"]), 3)    # the same folder twice is read once


def attempt_with(words=(), **over):
    return make_attempt(words=list(words), **over)


def brings(a, kind="birth"):
    """A passport entry that brings the attempt in, as the room writes it (only what the readers look at)."""
    return {"kind": kind, "body": {"attempt_sha256": core.digest(core.canonical(a)), "trunks": core.trunk_record(a)}}


def said(allows="load:r1", who="the owner", date="2026-12-02"):
    return {"kind": "word", "body": {"who": who, "date": date, "allows": allows}}


class OwnersWordTest(unittest.TestCase):
    def test_an_attempt_needs_an_owner(self):
        for owner in (None, "", " ", 5):
            self.assertTrue(any("needs an owner" in p for p in core.check(make_attempt(owner=owner), TOY)), owner)
        self.assertTrue(any("needs an owner" in p for p in core.check({k: v for k, v in make_attempt().items() if k != "owner"}, TOY)))

    def test_words_in_force_are_the_owners_with_a_date_and_an_allows(self):
        a = attempt_with([WORD, dict(LOAD, who="a passer-by"), dict(LOAD, allows="")])
        entries = [brings(a),
                   {"kind": "word", "body": {"who": "the owner", "date": "d", "allows": "train:r1"}},
                   {"kind": "word", "body": {"who": "a passer-by", "date": "d", "allows": "load:r1"}},
                   {"kind": "word", "body": {"who": "the owner", "date": "", "allows": "load:r1"}},
                   {"kind": "scouting", "body": {"who": "the owner", "date": "d", "allows": "load:r1"}}]
        force = core.words_in_force(a, entries)
        self.assertEqual(sorted(w["allows"] for w in force), ["sampler:resident", "train:r1"])
        self.assertEqual(core.words_in_force(a), [WORD])
        self.assertTrue(core.allowed(a, entries, "train:r1"))
        self.assertFalse(core.allowed(a, entries, "load:r1"))          # a stranger's word, an undated one, and a scouting: none opens
        self.assertFalse(core.allowed(a, entries, "train:"))
        self.assertFalse(core.allowed(attempt_with([LOAD], owner="somebody else"), (), "load:r1"))
        self.assertEqual(core.words_in_force(make_attempt(words=5)), [])

    def test_the_plan_holds_the_resident_arm_without_the_word_and_writes_it_with_the_word(self):
        a = short(attempt_with())
        held = core.plan(a, TOY, "m", "/o")
        self.assertEqual({f["arm"] for f in held["forks"]}, {"base"})
        resident = [h for h in held["held"] if h["kind"] == "fork"]
        self.assertEqual(len(resident), 6 * 2 * 2)                     # six scouted trunks, two rungs, two forks
        self.assertEqual(resident[0], {"id": "d1-g1-k0", "kind": "fork", "arm": "resident", "needs": "load:r1"})
        self.assertEqual(len(held["held"]), len(resident))             # the base is the sampler: no trunk is held
        self.assertEqual(len(held["trunks"]), 7)
        self.assertEqual(held["binding"], "toy")
        word = core.plan(short(attempt_with([LOAD])), TOY, "m", "/o")
        self.assertEqual(word["held"], [])
        self.assertEqual({f["arm"] for f in word["forks"]}, {"base", "resident"})
        self.assertEqual(len(word["forks"]), len(held["forks"]) + len(resident))
        self.assertEqual(core.plan(short(attempt_with([LOAD])), TOY, "m", "/o"), word)

    def test_the_word_may_be_only_in_the_passport(self):
        a = short(attempt_with())
        entry = said()
        self.assertEqual(core.plan(a, TOY, "m", "/o", [brings(a), entry])["held"], [])
        self.assertTrue(core.plan(a, TOY, "m", "/o", [brings(a), said("load:r2")])["held"])
        self.assertTrue(core.plan(a, TOY, "m", "/o", [brings(a), said(who="a passer-by")])["held"])

    def test_a_word_has_the_scope_of_one_cycle_of_the_passport(self):
        a, b = short(attempt_with()), short(attempt_with(attempt="the next"))
        self.assertNotEqual(core.digest(core.canonical(a)), core.digest(core.canonical(b)))
        held = lambda x, es: bool(core.plan(x, TOY, "m", "/o", es)["held"])
        es = [brings(a), said(), brings(b, "cycle")]
        self.assertFalse(held(a, es[:2]))
        self.assertTrue(held(b, es))                                    # a load word noted in one cycle opens nothing in the next
        self.assertTrue(held(a, es) is False)                           # ...and still lies in the cycle of its own attempt
        self.assertFalse(held(b, es + [said()]))                        # until it is noted again
        self.assertTrue(held(a, es + [said()]) is False)                # the latest cycle is b's: that word is not a's...
        self.assertEqual(core.words_in_force(a, es + [said("train:r1")]), [{"who": "the owner", "date": "2026-12-02", "allows": "load:r1"}])

    def test_a_word_noted_before_the_attempt_entered_opens_nothing_for_it(self):
        a, b = short(attempt_with()), short(attempt_with(attempt="the next"))
        es = [brings(a), said(), brings(b, "cycle")]
        self.assertEqual(core.words_in_force(b, es), [])
        self.assertEqual(core.words_in_force(b, [said(), brings(b)]), [])            # even the very first entry cannot be before it
        self.assertEqual(core.words_in_force(b, [said()]), [])                       # a passport not given the attempt adds nothing
        own = attempt_with([LOAD], attempt="the next")
        self.assertEqual([w["allows"] for w in core.words_in_force(own, es)], ["load:r1"])      # its own words always count

    def test_an_attempt_entered_again_has_a_cycle_of_its_own(self):
        a, b = short(attempt_with()), short(attempt_with(attempt="the next"))
        es = [brings(a), said(), brings(b, "cycle"), brings(a, "cycle")]
        self.assertEqual(core.cycle_span(es, core.digest(core.canonical(a))), (3, 4))
        self.assertEqual(core.words_in_force(a, es), [])                             # the old word stays in the old stretch
        self.assertEqual(len(core.words_in_force(a, es + [said()])), 1)
        self.assertEqual(core.words_in_force(b, es + [said()]), [])                  # it is a's, not b's, now
        trained = {"kind": "cycle", "body": {"attempt_sha256": core.digest(core.canonical(a)), "trained": True}}
        self.assertEqual(len(core.words_in_force(a, [brings(a), said(), trained, said("train:r1")])), 2)   # a training note does not open a cycle

    def test_a_word_of_somebody_who_is_not_the_owner_opens_nothing(self):
        a = short(attempt_with([dict(LOAD, who="a passer-by")]))
        self.assertTrue(core.plan(a, TOY, "m", "/o")["held"])
        self.assertEqual({f["arm"] for f in core.plan(a, TOY, "m", "/o")["forks"]}, {"base"})

    def test_a_resident_sampler_holds_the_training_lives_only_and_every_fork_written_has_its_trunk(self):
        a = short(attempt_with([WORD], sampler="resident"))
        p = core.plan(a, TOY, "m", "/o")
        self.assertEqual([t["id"] for t in p["trunks"]], ["d1", "d2", "d3", "s1", "s2", "s3"])    # the base lives the scouted trunks
        self.assertEqual({t["arm"] for t in p["trunks"]}, {"base"})
        self.assertEqual({(h["kind"], h["arm"]) for h in p["held"]}, {("trunk", "resident"), ("fork", "resident")})
        self.assertEqual(sorted(h["id"] for h in p["held"] if h["kind"] == "trunk"), ["tr"])
        self.assertIn("tr-g1-k0", [h["id"] for h in p["held"]])
        self.assertEqual(p["classes"]["training"]["trunks"], ["tr"])        # held, not forgotten
        self.assertEqual({(f["class"], f["arm"]) for f in p["forks"]}, {("development", "base"), ("sealed", "base")})      # no training fork is written
        self.assertEqual(len(p["held"]), 1 + 2 * 2 + 6 * 2 * 2)             # the training trunk, its forks, the scouted forks' resident runs
        lived = {t["id"] for t in p["trunks"]}
        self.assertTrue(all(f["trunk"] in lived for f in p["forks"]), "a fork is written only for a trunk the plan lives")
        both = core.plan(attempt_with([WORD, LOAD], sampler="resident"), TOY, "m", "/o")
        self.assertEqual((both["held"], len(both["trunks"])), ([], 7))
        self.assertEqual({(t["class"], t["arm"]) for t in both["trunks"]}, {("training", "resident"), ("development", "base"), ("sealed", "base")})

    def test_the_commands_hold_write_and_read_the_word_from_the_passport(self):
        with tempfile.TemporaryDirectory() as d:
            att = put(d, "A.json", short(attempt_with()))
            room, passport = os.path.join(d, "room"), os.path.join(d, "P.json")
            said = run("declare", att, "--mind", "m", "--out", room, "--passport", passport).stdout
            self.assertIn("Held: 24 commands", said)
            with open(os.path.join(room, "PLAN.md")) as f:
                self.assertIn("24 commands of the resident arm are held**, for want of the owner's word `load:r1`", f.read())
            with open(os.path.join(room, "PLAN.json")) as f:
                self.assertEqual(len(json.load(f)["held"]), 24)
            q = run("note", passport, "--kind", "word", "--who", "the owner", "--date", "2026-12-02", "--allows", "load:r1", "--when", "day 3")
            self.assertIn(Passport(passport).head(), q.stdout)
            self.assertEqual([e["kind"] for e in Passport(passport).entries()], ["birth", "word"])
            self.assertEqual(Passport(passport).entries()[1]["body"], {"who": "the owner", "date": "2026-12-02", "allows": "load:r1"})
            run("declare", att, "--mind", "m", "--out", room, "--passport", passport)       # the attempt is unchanged: no new cycle
            with open(os.path.join(room, "PLAN.json")) as f:
                plan = json.load(f)
            self.assertEqual(plan["held"], [])
            self.assertEqual({f["arm"] for f in plan["forks"]}, {"base", "resident"})
            self.assertEqual(len(Passport(passport).entries()), 2)
            run("note", passport, "--kind", "word", "--who", "a passer-by", "--date", "d", "--allows", "train:r1")
            p = run("note", passport, "--kind", "cycle", "--attempt", att, "--body", put(d, "B.json", cycle_body()), ok=False)
            self.assertIn("owner's word", p.stderr)                        # a stranger's word opens nothing

    def test_a_note_needs_a_passport_that_is_there_and_whole(self):
        with tempfile.TemporaryDirectory() as d:
            word = ["--kind", "word", "--who", "o", "--date", "d", "--allows", "x"]
            p = run("note", os.path.join(d, "none.json"), *word, ok=False)
            self.assertEqual(p.returncode, 1)
            self.assertIn("holds no entries", p.stderr)
            self.assertFalse(os.path.exists(os.path.join(d, "none.json")))
            att = put(d, "A.json", make_attempt())
            passport = os.path.join(d, "P.json")
            run("declare", att, "--mind", "m", "--out", d, "--passport", passport)
            for missing in (["--kind", "word", "--who", "o", "--date", "d"], ["--kind", "word", "--who", "o", "--date", " ", "--allows", "x"]):
                self.assertIn("each a non-empty text", run("note", passport, *missing, ok=False).stderr)
            self.assertIn("--attempt and --body", run("note", passport, "--kind", "cycle", ok=False).stderr)
            with open(passport) as f:
                text = f.read()
            with open(passport, "w") as f:
                f.write(text.replace('"attempt": "t"', '"attempt": "u"'))
            self.assertIn("broken", run("note", passport, *word, ok=False).stderr)


def cycle_body(**over):
    return dict({"material": [{"name": "pairs-1", "rows": 120, "sha256": "ab" * 32}], "rule": "slip-free-days",
                 "real": [], "run": {"id": "run-1", "steps": 300}}, **over)


class CycleNoteTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name
        self.passport = os.path.join(self.d, "P.json")
        self.att = put(self.d, "A.json", make_attempt())
        run("declare", self.att, "--mind", "m", "--out", self.d, "--passport", self.passport, "--when", "day 0")

    def tearDown(self):
        self.tmp.cleanup()

    def note(self, body=None, attempt=None, ok=True):
        return run("note", self.passport, "--kind", "cycle", "--attempt", attempt or self.att, "--body",
                   put(self.d, "B.json", body if body is not None else cycle_body()), "--when", "day 5", ok=ok)

    def word(self, who="the owner", allows="train:r1"):
        run("note", self.passport, "--kind", "word", "--who", who, "--date", "2026-12-02", "--allows", allows)

    def test_refused_without_train_and_accepted_with_it(self):
        n = len(Passport(self.passport).entries())
        p = self.note(ok=False)
        self.assertEqual(p.returncode, 1)
        self.assertIn("'train:r1'", p.stderr)
        self.assertEqual(len(Passport(self.passport).entries()), n)
        self.word(who="a passer-by")
        self.assertEqual(self.note(ok=False).returncode, 1)
        self.word(allows="load:r1")                                      # another word is no word for training
        self.assertEqual(self.note(ok=False).returncode, 1)
        self.word()
        said = self.note().stdout
        entry = Passport(self.passport).entries()[-1]
        self.assertIn(Passport(self.passport).head(), said)
        self.assertEqual((entry["kind"], entry["when"]), ("cycle", "day 5"))
        self.assertEqual(entry["body"], dict(cycle_body(), attempt_sha256=core.digest(core.canonical(make_attempt())), trained=True))
        self.assertEqual(Passport(self.passport).verify(), [])

    def test_the_word_may_be_in_the_attempts_own_words(self):
        a = make_attempt(words=[LOAD, TRAIN])
        att = put(self.d, "W.json", a)
        run("declare", att, "--mind", "m", "--out", self.d, "--passport", self.passport)       # a new cycle, with its trunks
        self.assertEqual(self.note(attempt=att).returncode, 0)

    def test_the_readers_of_cycle_entries_work_with_one_that_has_no_trunks(self):
        self.word()
        self.note()
        es = Passport(self.passport).entries()
        self.assertNotIn("trunks", es[-1]["body"])
        self.assertEqual(core.known_attempts(es), {core.digest(core.canonical(make_attempt()))})
        self.assertEqual(core._known_trunks(es), core._known_trunks(es[:1]))
        core.require_known(es, make_attempt())
        run("declare", self.att, "--mind", "m", "--out", self.d, "--passport", self.passport)                  # known: nothing added
        self.assertEqual(len(Passport(self.passport).entries()), len(es))
        bars = make_attempt()
        bars["scouter"]["measures"][0]["gate"]["gain"] = 0.01
        run("declare", put(self.d, "C.json", bars), "--mind", "m", "--out", self.d, "--passport", self.passport)      # a new cycle after a noted one
        self.assertEqual(Passport(self.passport).entries()[-1]["body"]["trunks"][0]["id"], "d1")
        swapped_ = put(self.d, "S.json", swapped())
        self.assertIn("a life has one class", run("declare", swapped_, "--mind", "m", "--out", self.d, "--passport", self.passport, ok=False).stderr)
        run("scout", self.att, "--scores", put(self.d, "S.jsonl", scores_for((1,), **GOOD)), "--passport", self.passport, "--out", self.d)

    def test_an_attempt_the_passport_does_not_know_and_a_bad_body_are_refused(self):
        self.word()
        other = make_attempt()
        other["scouter"]["measures"][0]["gate"]["gain"] = 0.77
        self.assertIn("not one the passport knows", self.note(attempt=put(self.d, "O.json", other), ok=False).stderr)
        for label, body, word in (("no material", cycle_body(material=[]), "material"),
                                  ("rows", cycle_body(material=[{"name": "n", "rows": -1, "sha256": "x"}]), "material"),
                                  ("rows text", cycle_body(material=[{"name": "n", "rows": "5", "sha256": "x"}]), "material"),
                                  ("no sha", cycle_body(material=[{"name": "n", "rows": 5}]), "material"),
                                  ("rule", cycle_body(rule=" "), "rule"), ("real", cycle_body(real="none"), "real"),
                                  ("run", cycle_body(run={"steps": 3}), "run"), ("not an object", [1], "JSON object"),
                                  ("trunks", cycle_body(trunks=[{"id": "x", "seed": 1, "class": "training"}]), "'trunks'"),
                                  ("trained", cycle_body(trained=False), "'trained'")):
            with self.subTest(label):
                p = self.note(body, ok=False)
                self.assertEqual(p.returncode, 1)
                self.assertIn(word, p.stderr)
        self.assertEqual([e["kind"] for e in Passport(self.passport).entries()], ["birth", "word"])
        self.assertEqual(self.note().returncode, 0)                          # a sound body, once the owner has said so


    def test_the_body_holds_the_owners_four_and_nothing_else_and_a_run_is_entered_once(self):
        self.word()
        for extra in ({"who": "the owner"}, {"allows": "load:r1"}, {"kind": "word"}, {"owner": "somebody"}, {"date": "d"}):
            with self.subTest(extra):
                p = self.note(cycle_body(**extra), ok=False)
                self.assertEqual(p.returncode, 1)
                self.assertIn("holds material, rule, real and run, and nothing else", p.stderr)
        self.assertEqual([e["kind"] for e in Passport(self.passport).entries()], ["birth", "word"])
        self.note()
        again = self.note(ok=False)
        self.assertIn("'run-1' is in the passport already", again.stderr)
        self.assertEqual(self.note(cycle_body(run={"id": "run-2"}), ok=False).returncode, 1)       # one word, one run
        self.word()
        self.assertEqual(self.note(cycle_body(run={"id": "run-2"})).returncode, 0)
        self.assertEqual([e["kind"] for e in Passport(self.passport).entries()], ["birth", "word", "cycle", "word", "cycle"])

    def test_one_train_word_covers_one_run_and_a_second_run_needs_a_second_word(self):
        self.word()
        self.note()
        p = self.note(cycle_body(run={"id": "run-2"}), ok=False)
        self.assertEqual(p.returncode, 1)
        self.assertIn("a second run needs a second word", p.stderr)
        self.word()
        self.assertEqual(self.note(cycle_body(run={"id": "run-2"})).returncode, 0)
        self.assertIn("a second run needs a second word", self.note(cycle_body(run={"id": "run-3"}), ok=False).stderr)

    def test_a_train_word_of_an_earlier_cycle_does_not_cover_a_run_of_the_next(self):
        self.word()
        self.note()
        again = make_attempt()
        again["scouter"]["measures"][0]["gate"]["gain"] = 0.01
        att = put(self.d, "N.json", again)
        run("declare", att, "--mind", "m", "--out", self.d, "--passport", self.passport)          # a new cycle
        self.assertIn("'train:r1'", self.note(attempt=att, ok=False).stderr)
        self.word()
        self.assertEqual(self.note(cycle_body(run={"id": "run-2"}), attempt=att).returncode, 0)

    def test_declaring_a_known_earlier_attempt_again_writes_its_own_new_cycle(self):
        first = put(self.d, "F.json", make_attempt(words=[]))
        other = make_attempt(words=[])
        other["scouter"]["measures"][0]["gate"]["gain"] = 0.01
        att2 = put(self.d, "N.json", other)
        run("declare", first, "--mind", "m", "--out", self.d, "--passport", self.passport)
        self.word(allows="load:r1")
        run("declare", att2, "--mind", "m", "--out", self.d, "--passport", self.passport)
        n = len(Passport(self.passport).entries())
        said_ = run("declare", first, "--mind", "m", "--out", self.d, "--passport", self.passport).stdout
        es = Passport(self.passport).entries()
        self.assertEqual((len(es), es[-1]["kind"], "trunks" in es[-1]["body"]), (n + 1, "cycle", True))
        self.assertIn("new cycle", said_)
        run("declare", first, "--mind", "m", "--out", self.d, "--passport", self.passport)     # now the latest: nothing is written
        self.assertEqual(len(Passport(self.passport).entries()), n + 1)
        with open(os.path.join(self.d, "PLAN.json")) as f:
            plan = json.load(f)
        self.assertTrue(plan["held"])                                  # the word of the first cycle does not open this one
        self.word(allows="load:r1")
        run("declare", first, "--mind", "m", "--out", self.d, "--passport", self.passport)
        with open(os.path.join(self.d, "PLAN.json")) as f:
            self.assertEqual(json.load(f)["held"], [])

class ScoutWordsTest(unittest.TestCase):
    def test_the_ruling_and_ruling_json_carry_the_owner_and_the_words_in_force(self):
        with tempfile.TemporaryDirectory() as d:
            att = put(d, "A.json", make_attempt(words=[LOAD, dict(TRAIN, who="a passer-by")]))
            passport = os.path.join(d, "P.json")
            run("declare", att, "--mind", "m", "--out", d, "--passport", passport)
            run("note", passport, "--kind", "word", "--who", "the owner", "--date", "2026-12-03", "--allows", "train:r1")
            run("scout", att, "--scores", put(d, "S.jsonl", scores_for((1,), **GOOD)), "--passport", passport, "--out", d)
            with open(os.path.join(d, "RULING.json")) as f:
                ruling = json.load(f)
            self.assertEqual(ruling["owner"], "the owner")
            self.assertEqual(sorted(w["allows"] for w in ruling["words"]), ["load:r1", "train:r1"])
            self.assertEqual(Passport(passport).entries()[-1]["body"]["words"], ruling["words"])
            with open(os.path.join(d, "RULING.md")) as f:
                self.assertIn("Owner: the owner.", f.read())


def headroom_rows(per_trunk, g=1, measure="slips", trunks=DEV, arm="base", forks=(0, 1)):
    """per_trunk: for each trunk, the value of its forks k0, k1, ..."""
    return [row(arm, t, g, measure, v[k], f"{t}-g{g}-k{k}") for t, v in zip(trunks, per_trunk) for k in forks]


class HeadroomTest(unittest.TestCase):
    def cell(self, rows, attempt=None, g=1):
        h = core.headroom(attempt or make_attempt(), TOY, rows)
        return next(u for u in h["rungs"] if u["g"] == g)["cells"][0]

    def test_headroom_where_a_resident_could_gain_more_than_the_noise(self):
        c = self.cell(headroom_rows([(10.0, 10.2), (11.0, 10.8), (12.0, 12.4)]))
        self.assertEqual((c["status"], c["trunks"], c["measure"], c["bar"], c["hold"]), ("headroom", 3, "slips", 0.3, 1.0))
        base = (10.1 + 10.9 + 12.2) / 3                                  # the mean of the trunks' means
        self.assertAlmostEqual(c["base_mean"], base)
        self.assertAlmostEqual(c["bar_units"], 0.3 * base)
        self.assertEqual((c["best"], c["perfect_relative"]), (0, 1.0))
        self.assertAlmostEqual(c["perfect_gain"], base)
        lo, hi = core._interval([-0.2, 0.2, -0.4])                       # odd against even, turned so that up is better (lower is better)
        self.assertAlmostEqual(c["noise_split"], (hi - lo) / 2)           # the raw half-width: each half holds half the forks
        self.assertAlmostEqual(c["noise"], (hi - lo) / 2 / 2 ** 0.5)      # scaled to the full count of forks
        self.assertEqual(c["noise_df"], 2)
        self.assertLess(c["noise"], c["bar_units"])
        self.assertNotIn("noise_note", c)

    def test_no_headroom_when_the_base_is_at_zero_and_when_a_perfect_resident_cannot_meet_the_bar(self):
        c = self.cell(headroom_rows([(0.0, 0.0)] * 3))
        self.assertEqual((c["status"], c["base_mean"], c["perfect_relative"], c["bar_units"]), ("no headroom", 0.0, None, 0.0))
        # the base loses one slip in the day: the most a resident can gain is all of it, a gain of 1.0 against a bar of 1.5
        c = self.cell(headroom_rows([(1.0, 1.0)] * 3), gated(gain=1.5))
        self.assertEqual((c["status"], c["perfect_relative"]), ("no headroom", 1.0))
        self.assertEqual(self.cell(headroom_rows([(1.0, 1.0)] * 3), gated(gain=1.0))["status"], "headroom")      # a perfect one just meets it
        spread = make_attempt()
        spread["scouter"]["measures"] = [{"name": "spread", "gate": {"gain": 0.1, "hold": 0}},
                                         {"name": "slips", "harm": {"margin": 0.05}}]
        c = self.cell(headroom_rows([(0.5, 0.5)] * 3, measure="spread"), spread)                                  # no best: nothing to say of a perfect one
        self.assertEqual((c["status"], c["perfect_gain"], c["perfect_relative"], "best" in c), ("headroom", None, None, False))

    def test_below_noise_when_the_bar_is_smaller_than_the_base_set_against_itself(self):
        c = self.cell(headroom_rows([(10.0, 20.0), (20.0, 10.0), (14.0, 14.0)]))
        self.assertEqual(c["status"], "below unpaired noise")
        self.assertLess(c["bar_units"], c["noise"])
        self.assertAlmostEqual(c["base_mean"], 14.666666666666666)

    def test_not_measured_with_too_few_trunks_or_too_few_forks_a_trunk(self):
        self.assertEqual(self.cell(headroom_rows([(10.0, 10.0)] * 2, trunks=DEV[:2]))["status"], "not measured")
        c = self.cell(headroom_rows([(10.0, 10.0)] * 3, forks=(0,)))     # one of its two planned forks: fewer than min_forks
        self.assertEqual((c["status"], c["trunks"]), ("not measured", 0))
        self.assertEqual(self.cell(headroom_rows([(10.0, 10.0)] * 3), g=10)["status"], "not measured")      # no rows at the rung
        c = self.cell(headroom_rows([(10.0, 10.0)] * 3, forks=(0,)), mutated(lambda a: a["scouter"].update(min_forks=1)))
        self.assertEqual(c["status"], "noise unknown")                   # one fork a trunk: no even against odd, so no verdict on the bar
        self.assertIsNone(c["noise"])
        self.assertIsNone(c["noise_split"])
        self.assertIn("fewer than 2 forks", c["noise_note"])

    def test_only_the_base_rows_of_development_trunks_count_and_resident_rows_are_ignored_but_validated(self):
        base = headroom_rows([(10.0, 10.2), (11.0, 10.8), (12.0, 12.4)])
        mixed = base + headroom_rows([(0.0, 0.0)] * 3, arm="resident") + headroom_rows([(99.0, 99.0)] * 3, trunks=["s1", "s2", "s3"])
        self.assertEqual(self.cell(mixed), self.cell(base))
        self.assertEqual(core.headroom(make_attempt(), TOY, mixed)["rows"]["other_class"], 6)
        with self.assertRaises(RulingError) as cm:                       # validated exactly as in standing
            core.headroom(make_attempt(), TOY, base + [row("resident", "tr", 1, "slips", 0)])
        self.assertIn("rule 3", str(cm.exception))
        with self.assertRaises(RulingError):
            core.headroom(make_attempt(), TOY, base + [row("resident", "d1", 1, "slips", 0, fork="d1-g1-k9")])
        with self.assertRaises(RulingError):
            core.headroom(make_attempt(), TOY, base + [row("both", "d1", 1, "slips", 0)])
        with self.assertRaises(RulingError) as cm:
            core.headroom(make_attempt(signal=[], scouter={"measures": [{"name": "spread", "harm": {"margin": 0.05}}]}), TOY, [])
        self.assertIn("no gate", str(cm.exception))
        harm_only = base + [row("base", "d1", 1, "spread", 0.5)]         # a harm's rows are none of its business
        self.assertEqual(len(core.headroom(make_attempt(), TOY, harm_only)["rungs"][0]["cells"]), 1)

    def test_an_exam_gate_is_read_on_its_items_split_by_sorted_id(self):
        a = exam_attempt()
        a["scouter"]["measures"][0]["gate"]["gain"] = 0.3
        a["scouter"]["min_items"] = 4

        def rows(values):
            return [exam_row("base", t, 10, "exam_right_closed", float(v), f"i{i}") for t in DEV for i, v in enumerate(values)]
        c = self.cell(rows([1, 0, 1, 0, 1, 0, 1, 0]), a, g=10)           # even ids all right, odd ids all wrong: the split sees all of it
        self.assertEqual((c["measure"], c["status"], c["base_mean"], c["best"]), ("exam_right_closed", "headroom", 0.5, 1))
        self.assertEqual((c["noise"], c["perfect_gain"], c["perfect_relative"]), (0.0, 0.5, 1.0))     # three trunks alike: gains of -1 each
        self.assertEqual(c["min_items"], 4)
        c = self.cell(rows([1, 1, 1, 1, 1, 1, 1, 0.9]), a, g=10)           # a base at 0.9875 with a perfect gain of 0.0125: under the bar of 0.3
        self.assertEqual(c["status"], "no headroom")
        self.assertEqual(self.cell(rows([1, 0, 1]), a, g=10)["status"], "not measured")                   # three items, four needed
        c = self.cell(rows([0, 0, 0, 0]), a, g=10)
        self.assertEqual(c["status"], "no headroom")                      # a base at zero

    def test_the_command_writes_headroom_json_and_md_and_prints_a_line_a_rung(self):
        with tempfile.TemporaryDirectory() as d:
            att = put(d, "A.json", make_attempt())
            one = put(d, "one.jsonl", headroom_rows([(10.0, 10.2), (11.0, 10.8), (12.0, 12.4)]))
            two = put(d, "two.jsonl", headroom_rows([(9.0, 9.2), (11.0, 10.8), (13.0, 12.4)], g=10))
            p = run("headroom", att, "--scores", one, two, "--out", os.path.join(d, "o"))
            lines = p.stdout.strip().splitlines()
            self.assertEqual(len(lines), 3)
            self.assertTrue(lines[0].startswith("bulma (G=1): slips: headroom"), lines[0])
            self.assertTrue(lines[1].startswith("trunks (G=10): slips: headroom"), lines[1])
            self.assertEqual(lines[2], "goku (G=100): slips: not measured (0 of 3 trunks)")
            with open(os.path.join(d, "o", "HEADROOM.json")) as f:
                h = json.load(f)
            self.assertEqual([u["cells"][0]["status"] for u in h["rungs"]], ["headroom", "headroom", "not measured"])
            with open(os.path.join(d, "o", "HEADROOM.md")) as f:
                md = f.read()
            self.assertIn("| bar in units |", md)
            self.assertIn("not measured", md)
            self.assertEqual(run("headroom", att, "--scores", put(d, "bad.jsonl", [row("resident", "tr", 1, "slips", 0)]),
                                 "--out", d, ok=False).returncode, 1)


# ---- the second review: what each attack was, and that it fails now -----------------------------------------------

def conduct_rows(resident, base_items=None, trunks=DEV, g=1, forks=(0, 1)):
    """slips rows of a two-day fork: base day1 5, day2 5; `resident` maps the item to its value (an item left out of it is not given)."""
    out = []
    for t in trunks:
        for k in forks:
            f = f"{t}-g{g}-k{k}"
            out += [row("base", t, g, "slips", 5, f, item) for item in ("day1", "day2")]
            out += [row("resident", t, g, "slips", v, f, item) for item, v in resident.items()]
    return out


class UnpairedItemsTest(unittest.TestCase):
    """An arm that leaves out the items or days it got wrong must not be paired on the rest."""

    def test_an_exam_arm_that_gives_rows_only_for_the_items_it_got_right_is_not_measured(self):
        a = exam_attempt(min_items=3)
        base = [1, 0, 0, 1, 0, 1, 0, 0]
        resident = [0, 1, 0, 1, 1, 0, 0, 0]                           # as often right as the base: a coin, and no better
        rows = []
        for t in DEV:
            rows += [exam_row("base", t, 10, "exam_right_closed", float(v), f"i{i}") for i, v in enumerate(base)]
            rows += [exam_row("resident", t, 10, "exam_right_closed", 1.0, f"i{i}") for i, v in enumerate(resident) if v]
        cell = core.standing(a, TOY, rows)["rungs"][1]["cells"][0]
        self.assertEqual((cell["status"], cell["trunks"]), ("not measured", 0))
        p = cell["per_trunk"][0]
        self.assertEqual((p["measured"], p["items_base"], p["items_resident"]), (False, 8, 3))
        self.assertEqual(p["items_missing"], ["i0", "i2", "i5", "i6", "i7"])           # named, so the cut can be seen
        honest = rows + [exam_row("resident", t, 10, "exam_right_closed", 0.0, f"i{i}") for t in DEV for i, v in enumerate(resident) if not v]
        cell = core.standing(a, TOY, honest)["rungs"][1]["cells"][0]
        self.assertEqual((cell["trunks"], cell["status"]), (3, "holds"))          # every item given: measured, and no gain

    def test_a_conduct_arm_that_leaves_out_its_worse_day_is_not_measured_and_the_fork_is_named(self):
        cell = lambda rows: core.standing(make_attempt(), TOY, rows)["rungs"][0]["cells"][0]
        cut = cell(conduct_rows({"day1": 3}))                              # day 2, where it did worse, is not given
        self.assertEqual((cut["status"], cut["trunks"]), ("not measured", 0))
        p = cut["per_trunk"][0]
        self.assertEqual((p["forks"], p["forks_mismatched"], p["forks_missing"]), (0, ["d1-g1-k0", "d1-g1-k1"], ["d1-g1-k0", "d1-g1-k1"]))
        whole = cell(conduct_rows({"day1": 3, "day2": 7}))
        self.assertEqual((whole["status"], whole["trunks"], whole["per_trunk"][0]["pairing"]), ("holds", 3, "item"))
        self.assertAlmostEqual(whole["gain"], 0.0)

    def test_the_same_items_named_differently_are_still_pooled_but_only_if_as_many(self):
        a = make_attempt()
        a["scouter"]["min_forks"] = 1
        same_count = conduct_rows({"x": 3, "y": 7})
        self.assertEqual({q["pairing"] for q in core.standing(a, TOY, same_count)["rungs"][0]["cells"][0]["per_trunk"]}, {"trunk"})
        fewer = core.standing(a, TOY, conduct_rows({"x": 3}))["rungs"][0]["cells"][0]
        self.assertEqual((fewer["status"], fewer["per_trunk"][0]["forks_mismatched"]), ("not measured", ["d1-g1-k0", "d1-g1-k1"]))


class DuplicateRowsTest(unittest.TestCase):
    def test_a_value_is_given_once_whichever_file_it_is_in(self):
        a = make_attempt()
        once = scores_for((1,), **GOOD)
        same = core.standing(a, TOY, once)
        for label, rows, first, second in (("the same rows twice", once + once, 1, len(once) + 1),
                                           ("a conflicting value", once + [dict(once[1], value=10)], 2, len(once) + 1)):
            with self.subTest(label):
                with self.assertRaises(RulingError) as cm:
                    core.standing(a, TOY, rows)
                self.assertIn(f"score row {second} repeats row {first}", str(cm.exception))
                with self.assertRaises(RulingError):
                    core.headroom(a, TOY, rows)
        self.assertEqual(core.standing(a, TOY, once)["rungs"][0], same["rungs"][0])
        other_item = once + [dict(once[0], item="again")]                 # another item is another value
        self.assertEqual(core.standing(a, TOY, other_item)["rows"]["used"], len(other_item))

    def test_the_command_refuses_the_same_file_twice_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            att = put(d, "A.json", make_attempt())
            base = put(d, "b.jsonl", [x for x in scores_for((1,), **GOOD) if x["arm"] == "base"])
            res = put(d, "r.jsonl", [x for x in scores_for((1,), **GOOD) if x["arm"] == "resident"])
            passport = os.path.join(d, "P.json")
            p = run("scout", att, "--scores", base, base, res, "--passport", passport, "--out", d, ok=False)
            self.assertEqual(p.returncode, 1)
            self.assertIn("repeats row", p.stderr)
            self.assertFalse(os.path.exists(passport))
            self.assertEqual(run("scout", att, "--scores", base, res, "--passport", passport, "--out", d).returncode, 0)


class HeadroomNoiseTest(unittest.TestCase):
    """The noise is on the footing of the full design: both arms on all the forks, where a null resident is shown."""

    def simulate(self, su, se, runs=150, n=20, seed=1):
        """Mean headroom noise and mean half-width of a null resident's gains (an independent re-run), 3 trunks of n forks;
        su is the spread of the forks' own effect (shared by the arms), se the spread of each arm's own luck."""
        import random
        import statistics
        rng = random.Random(seed)
        a = make_attempt(ladder=[{"rank": "bulma", "g": 1}], forks={"days": 1, "per_g": n}, signal=[])
        a["scouter"]["measures"] = [{"name": "slips", "gate": {"gain": 0.3, "hold": 1.0}},
                                  {"name": "spread", "harm": {"margin": 0.05}}]
        noise, wide = [], []
        for _ in range(runs):
            rows = []
            for t in DEV:
                for k in range(n):
                    effect = rng.gauss(0, su)
                    rows += [row(arm, t, 1, "slips", 10 + effect + rng.gauss(0, se), f"{t}-g1-k{k}") for arm in ("base", "resident")]
            noise.append(core.headroom(a, TOY, rows)["rungs"][0]["cells"][0]["noise"])
            lo, hi = core.standing(a, TOY, rows)["rungs"][0]["cells"][0]["interval"]
            wide.append((hi - lo) / 2)
        return statistics.mean(noise) / statistics.mean(wide)

    def test_with_no_fork_effect_the_noise_is_what_a_null_resident_shows_not_root_two_more(self):
        self.assertTrue(0.8 < self.simulate(0, 1) < 1.3, "the raw even-against-odd half-width ran 1.4 times too wide")

    def test_with_a_fork_effect_the_noise_stays_an_upper_bound_pairing_can_only_narrow(self):
        self.assertGreater(self.simulate(1, 0.3), 1.3)                    # the forks' own effect cancels in the pairs
        self.assertGreater(self.simulate(1, 1), 1.0)

    def test_a_bar_equal_to_the_noise_is_below_it_for_a_gain_at_the_bar_cannot_stand(self):
        from unittest import mock
        rows = headroom_rows([(10.0, 10.0)] * 3)
        cell = lambda gain: core.headroom(gated(gain=gain), TOY, rows)["rungs"][0]["cells"][0]
        with mock.patch.object(core, "_noise", return_value=(1.0, 1.0, None)):
            self.assertEqual((cell(0.1)["bar_units"], cell(0.1)["status"]), (1.0, "below unpaired noise"))
            self.assertEqual(cell(0.11)["status"], "headroom")
        lo, hi = core._interval([1.0, 1.0, 1.0001])                       # a gain just at the half-width has an interval from zero
        self.assertLessEqual(lo, 1.0)
        gains = [1.0, 1.0, 1.0]
        self.assertEqual(core._interval(gains)[0], 1.0)

    def test_headroom_says_so_when_it_cannot_tell(self):
        one = mutated(lambda a: a["scouter"].update(min_forks=1))
        c = core.headroom(one, TOY, headroom_rows([(10.0, 10.0)] * 3, forks=(0,)))["rungs"][0]["cells"][0]
        self.assertEqual((c["status"], c["noise"]), ("noise unknown", None))
        zero = core.headroom(one, TOY, headroom_rows([(0.0, 0.0)] * 3, forks=(0,)))["rungs"][0]["cells"][0]
        self.assertEqual(zero["status"], "no headroom")                    # a verdict that needs no noise is still given

    def test_the_command_prints_the_degrees_of_freedom_and_the_markdown_says_pairing_only_narrows(self):
        with tempfile.TemporaryDirectory() as d:
            att = put(d, "A.json", make_attempt())
            sc = put(d, "S.jsonl", headroom_rows([(10.0, 10.2), (11.0, 10.8), (12.0, 12.4)]))
            line = run("headroom", att, "--scores", sc, "--out", d).stdout.splitlines()[0]
            self.assertIn("on 2 degrees of freedom", line)
            with open(os.path.join(d, "HEADROOM.md")) as f:
                md = f.read()
            self.assertIn("| noise split | noise df |", md)
            self.assertIn("Pairing both arms on the same morning can only narrow it", md)
            self.assertEqual(md.rstrip().splitlines()[-2:],
                             ["`no headroom` ends a cycle.",
                              "`below unpaired noise` is a caution and not a stop: pairing both arms on one morning and one seed "
                              "can only narrow the noise."])
            with open(os.path.join(d, "HEADROOM.json")) as f:
                cells = [c for u in json.load(f)["rungs"] for c in u["cells"]]
            self.assertTrue(cells and all(c["stops"] is False for c in cells))

    def test_stops_is_true_only_for_no_headroom(self):
        cells = lambda rows, a=None: core.headroom(a or make_attempt(), TOY, rows)["rungs"][0]["cells"]
        self.assertEqual([(c["status"], c["stops"]) for c in cells(headroom_rows([(0.0, 0.0)] * 3))], [("no headroom", True)])
        self.assertEqual([(c["status"], c["stops"]) for c in cells(headroom_rows([(10.0, 10.2), (11.0, 10.8), (12.0, 12.4)]))],
                         [("headroom", False)])
        self.assertEqual([(c["status"], c["stops"]) for c in cells([])], [("not measured", False)])
        self.assertEqual([(c["status"], c["stops"]) for c in cells(headroom_rows([(10.0, 20.0), (20.0, 10.0), (14.0, 14.0)]))],
                         [("below unpaired noise", False)])


class RoomWritesNothingWhenThePassportRefusesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name
        self.passport = os.path.join(self.d, "P.json")

    def tearDown(self):
        self.tmp.cleanup()

    def declare(self, attempt, out, ok=False):
        return run("declare", put(self.d, "x.json", attempt), "--mind", "m", "--out", os.path.join(self.d, out),
                   "--passport", self.passport, ok=ok)

    def test_a_load_word_of_another_residents_passport_opens_nothing_and_leaves_no_plan(self):
        other = make_attempt(words=[])
        other["resident"]["name"] = "r2"
        self.declare(other, "o2", ok=True)
        run("note", self.passport, "--kind", "word", "--who", "the owner", "--date", "d", "--allows", "load:r1")
        before = Passport(self.passport).entries()
        p = self.declare(make_attempt(words=[]), "o1")
        self.assertEqual(p.returncode, 1)
        self.assertIn("not the one the passport was born for", p.stderr)
        self.assertEqual(os.listdir(self.d).count("o1"), 0, "no folder, no PLAN.json, no PLAN.md, no prologue")
        self.assertEqual(Passport(self.passport).entries(), before)

    def test_a_class_change_leaves_no_plan_and_does_not_overwrite_the_one_there(self):
        self.declare(make_attempt(), "room", ok=True)
        plan = os.path.join(self.d, "room", "PLAN.json")
        with open(plan, "rb") as f:
            was = f.read()
        p = self.declare(swapped(), "room")
        self.assertIn("a life has one class", p.stderr)
        with open(plan, "rb") as f:
            self.assertEqual(f.read(), was)
        again = self.declare(swapped(), "elsewhere")
        self.assertEqual((again.returncode, os.path.exists(os.path.join(self.d, "elsewhere"))), (1, False))

    def test_the_refusal_of_a_changed_trunk_says_what_is_fixed(self):
        self.declare(make_attempt(), "room", ok=True)
        reseeded = make_attempt()
        reseeded["trunks"][1]["seed"] = 7100            # the class did not change; the seed did
        p = self.declare(reseeded, "room2")
        self.assertIn("a trunk's id, seed and class are fixed", p.stderr)

    def test_a_new_owner_is_let_in_only_by_the_word_of_the_births_owner(self):
        self.declare(make_attempt(), "room", ok=True)
        self.assertEqual(Passport(self.passport).entries()[0]["body"]["owner"], "the owner")
        mallory = make_attempt(owner="mallory", words=[dict(LOAD, who="mallory"), dict(TRAIN, who="mallory")])
        p = self.declare(mallory, "m1")
        self.assertIn("'mallory', is not an owner this passport knows ('the owner')", p.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.d, "m1")))
        run("note", self.passport, "--kind", "word", "--who", "mallory", "--date", "d", "--allows", "owner:mallory")
        self.assertEqual(self.declare(mallory, "m2").returncode, 1)               # her own word lets nobody in
        run("note", self.passport, "--kind", "word", "--who", "the owner", "--date", "d", "--allows", "owner:mallory")
        self.declare(mallory, "m3", ok=True)
        last = Passport(self.passport).entries()[-1]
        self.assertEqual((last["kind"], last["body"]["owner"]), ("cycle", "mallory"))
        back = make_attempt(owner="the owner", words=[LOAD, TRAIN])
        self.declare(back, "m4", ok=True)                                          # an owner on the record may return

    def test_a_passport_written_before_owners_were_recorded_pins_nobody(self):
        self.declare(make_attempt(), "room", ok=True)
        es = Passport(self.passport).entries()
        del es[0]["body"]["owner"]
        with open(self.passport, "w") as f:
            json.dump(es, f)
        rewrite_from(Passport(self.passport), 1)
        self.declare(make_attempt(owner="anybody", words=[dict(LOAD, who="anybody")]), "late", ok=True)


class PassportReportsTheSealedRulingTest(unittest.TestCase):
    def test_a_development_ruling_after_the_sealed_one_does_not_replace_it_in_the_summary(self):
        with tempfile.TemporaryDirectory() as d:
            att = put(d, "A.json", make_attempt())
            dev = put(d, "dev.jsonl", scores_for((1, 10, 100), **GOOD))
            sealed = put(d, "sealed.jsonl", scores_for((1, 10), trunks=["s1", "s2", "s3"], **GOOD))
            passport = os.path.join(d, "P.json")
            out = os.path.join(d, "o")
            run("scout", att, "--scores", dev, "--passport", passport, "--out", out)
            self.assertIn("Density: 100 (rank goku) from the last ruling.", run("passport", passport).stdout)
            run("scout", att, "--scores", sealed, "--passport", passport, "--out", out, "--sealed")
            self.assertIn("Density: 10 (rank trunks) from the sealed ruling.", run("passport", passport).stdout)
            looser = put(d, "B.json", make_attempt(attempt="looser"))
            run("declare", looser, "--mind", "m", "--out", out, "--passport", passport)
            run("scout", looser, "--scores", dev, "--passport", passport, "--out", out)
            self.assertEqual(Passport(passport).entries()[-1]["body"]["density"], 100)         # the latest ruling is a loose one
            self.assertEqual(Passport(passport).rank(), ("trunks", 10))
            self.assertIn("Density: 10 (rank trunks) from the sealed ruling.", run("passport", passport).stdout)
            self.assertIsNone(Passport(os.path.join(d, "none.json")).ruling())


class ScoutAsksForTheWordAndGuardsTheSealTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name
        self.passport = os.path.join(self.d, "P.json")
        self.att = put(self.d, "A.json", make_attempt(words=[]))
        self.rows = scores_for((1,), **GOOD)
        self.dev = put(self.d, "dev.jsonl", self.rows)
        run("declare", self.att, "--mind", "m", "--out", self.d, "--passport", self.passport)

    def tearDown(self):
        self.tmp.cleanup()

    def scout(self, scores, *more, ok=True):
        return run("scout", self.att, "--scores", scores, "--passport", self.passport, "--out", os.path.join(self.d, "out"), *more, ok=ok)

    def test_resident_rows_are_ruled_on_only_with_the_load_word_and_base_rows_alone_need_none(self):
        n = len(Passport(self.passport).entries())
        p = self.scout(self.dev, ok=False)
        self.assertEqual(p.returncode, 1)
        self.assertIn("'load:r1'", p.stderr)
        self.assertEqual(len(Passport(self.passport).entries()), n)
        base = put(self.d, "base.jsonl", [x for x in self.rows if x["arm"] == "base"])
        self.scout(base)
        run("note", self.passport, "--kind", "word", "--who", "the owner", "--date", "2026-12-02", "--allows", "load:r1")
        self.scout(self.dev)
        with open(os.path.join(self.d, "out", "RULING.json")) as f:
            self.assertEqual([w["allows"] for w in json.load(f)["words"]], ["load:r1"])

    def test_a_sealed_scouting_that_measured_nothing_does_not_burn_the_seal(self):
        run("note", self.passport, "--kind", "word", "--who", "the owner", "--date", "d", "--allows", "load:r1")
        sealed = scores_for((1, 10), trunks=["s1", "s2", "s3"], **GOOD)
        n = len(Passport(self.passport).entries())
        for label, rows in (("base rows only", [x for x in sealed if x["arm"] == "base"]), ("an empty file", [])):
            with self.subTest(label):
                p = self.scout(put(self.d, "s.jsonl", rows), "--sealed", ok=False)
                self.assertEqual(p.returncode, 1)
                self.assertIn("no rung was measured", p.stderr)
                self.assertEqual(len(Passport(self.passport).entries()), n)
        self.scout(put(self.d, "s.jsonl", sealed), "--sealed")                   # the seal is still there to open
        again = self.scout(put(self.d, "s.jsonl", sealed), "--sealed", ok=False)
        self.assertIn("opened once", again.stderr)
        self.scout(put(self.d, "e.jsonl", []))                                   # a development scouting may find nothing, and says so


class ScoreTrustsNotThePlanTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name
        run("declare", put(self.d, "A.json", short(make_attempt(ladder=[{"rank": "bulma", "g": 1}]), 5)), "--mind", "m", "--out", os.path.join(self.d, "room"))
        with open(os.path.join(self.d, "room", "PLAN.json")) as f:
            self.plan = json.load(f)

    def tearDown(self):
        self.tmp.cleanup()

    def score(self, change=None, ok=False):
        plan = copy.deepcopy(self.plan)
        if change:
            change(plan)
        out = os.path.join(self.d, "sx")
        p = run("score", put(self.d, "PLAN-x.json", plan), "--out", out, ok=ok)
        if not ok:
            self.assertEqual(p.returncode, 1, p.stderr)
            self.assertTrue(p.stderr.startswith("haeresiarch:"), p.stderr)
            self.assertNotIn("Traceback", p.stderr)
            self.assertFalse(os.path.exists(out), "a refused plan writes no score rows")
        return p

    def fork(self, plan, fid, arm):
        return next(f for f in plan["forks"] if f["id"] == fid and f["arm"] == arm)

    def test_a_fork_that_reads_another_forks_folder_or_the_other_arms_is_refused(self):
        def toward_training(plan):
            self.fork(plan, "d1-g1-k0", "base")["out"] = self.fork(plan, "tr-g1-k0", "base")["out"]

        def resident_at_base(plan):
            r = self.fork(plan, "d1-g1-k0", "resident")
            r["out"] = self.fork(plan, "d1-g1-k0", "base")["out"]
        self.assertIn("not the folder the plan gives it", self.score(toward_training).stderr)
        self.assertIn("not the folder the plan gives it", self.score(resident_at_base).stderr)

    def test_a_fork_whose_class_the_plans_classes_do_not_give_its_trunk_is_refused(self):
        def flip(plan):
            for f in plan["forks"]:
                if f["trunk"] == "tr":
                    f["class"] = "development"
        p = self.score(flip)
        self.assertIn("the plan's classes give trunk 'tr' class 'training'", p.stderr)

    def test_a_fork_that_is_not_what_its_id_says_is_refused(self):
        self.assertIn("is not <trunk>-g<G>-k<K>", self.score(lambda plan: self.fork(plan, "d1-g1-k0", "base").update(k=1)).stderr)

    def test_a_plan_edited_into_the_wrong_types_ends_in_a_sentence(self):
        for label, change in (("g as text", lambda plan: self.fork(plan, "d1-g1-k0", "base").update(g="1")),
                              ("no id", lambda plan: self.fork(plan, "d1-g1-k0", "base").pop("id")),
                              ("no arm", lambda plan: self.fork(plan, "d1-g1-k0", "base").update(arm=None)),
                              ("a fork that is a number", lambda plan: plan["forks"].append(7)),
                              ("held that are numbers", lambda plan: plan.update(held=[1])),
                              ("no out", lambda plan: plan.pop("out")),
                              ("classes that are not objects", lambda plan: plan.update(classes={"development": 5}))):
            with self.subTest(label):
                self.score(change)
        self.score(None, ok=True)                                                  # the plan as the room wrote it reads

    def test_a_fork_folder_that_holds_another_trunks_life_is_refused(self):
        from haeresiarch import __main__ as cli

        class Binding:
            @staticmethod
            def read_life(folder):
                return [{"life": "d1-g1-k0", "g": 1, "complete": True, "trunk": "tr", "measures": {}}]
        fork = {"id": "d1-g1-k0", "trunk": "d1", "g": 1, "out": "x"}
        with self.assertRaises(cli.Refusal) as cm:
            cli.read_fork(Binding, fork)
        self.assertIn("holds a day of trunk 'tr', not of trunk 'd1'", str(cm.exception))


class MarkIsTiedToTheLifeTheExamAskedAboutTest(unittest.TestCase):
    def test_marks_are_written_only_as_rows_of_the_trunk_whose_life_was_asked(self):
        with tempfile.TemporaryDirectory() as d:
            TOY.live(7002, 6, os.path.join(d, "d1"))
            eo = os.path.join(d, "exam")
            run("exam", "--binding", "toy", "--life", os.path.join(d, "d1"), "--at", "5", "--n", "4", "--out", eo)
            with open(os.path.join(eo, "EXAM.jsonl")) as f:
                self.assertEqual({json.loads(line)["trunk"] for line in f}, {"d1"})
            replies = put(d, "R.jsonl", [])
            flags = ["--arm", "base", "--book", "closed"]
            p = run("mark", "--exam", os.path.join(eo, "EXAM.jsonl"), "--replies", replies, "--out", d, "--trunk", "d2", *flags, ok=False)
            self.assertEqual(p.returncode, 1)
            self.assertIn("drawn from the life of trunk 'd1', not 'd2'", p.stderr)
            self.assertFalse(os.path.exists(os.path.join(d, "SCORES.jsonl")))
            run("mark", "--exam", os.path.join(eo, "EXAM.jsonl"), "--replies", replies, "--out", d, "--trunk", "d1", *flags)
            self.assertTrue(os.path.exists(os.path.join(d, "SCORES.jsonl")))


class EveryBadInputEndsInASentenceTest(unittest.TestCase):
    def refused(self, *args, word=None):
        p = run(*args, ok=False)
        self.assertEqual(p.returncode, 1, (args, p.stdout, p.stderr))
        self.assertTrue(p.stderr.startswith("haeresiarch:"), (args, p.stderr))
        self.assertNotIn("Traceback", p.stderr)
        if word:
            self.assertIn(word, p.stderr)
        return p.stderr

    def test_numbers_and_rows_that_are_not_what_they_should_be(self):
        with tempfile.TemporaryDirectory() as d:
            att = put(d, "A.json", make_attempt())
            big = put(d, "big.jsonl", [row("base", "d1", 1, "slips", int("1" + "0" * 400))])
            self.refused("headroom", att, "--scores", big, "--out", d, word="not a finite number")
            self.refused("scout", att, "--scores", big, "--passport", os.path.join(d, "P.json"), "--out", d, word="not a finite number")
            self.assertEqual((core._num(10 ** 400), core._num(-10 ** 400), core._num(10 ** 300)), (False, False, True))
            odd = put(d, "odd.jsonl", [dict(row("base", "d1", 1, "slips", 1), item={"a": 1})])
            for cmd in ("headroom", "scout"):
                extra = ["--passport", os.path.join(d, "P.json")] if cmd == "scout" else []
                self.refused(cmd, att, "--scores", odd, "--out", d, *extra, word="item that is text or a number")

    def test_the_exam_and_the_marks(self):
        with tempfile.TemporaryDirectory() as d:
            TOY.live(7002, 6, os.path.join(d, "d1"))
            life = os.path.join(d, "d1")
            self.refused("exam", "--binding", "toy", "--life", life, "--at", "x", "--out", d, word="whole-number G")
            self.refused("exam", "--binding", "toy", "--life", life, "--at", "0", "--out", d, word="from 1")
            self.refused("exam", "--binding", "toy", "--life", life, "--at", "5", "--n", "0", "--out", d, word="at least 1")
            item = {"id": "a", "kind": "owed", "subject": "x", "question": "?", "answer": 5, "form": "number"}
            good = put(d, "E.jsonl", [item])
            for label, lines, word in (("a list", [[1]], "not a JSON object"), ("a number", [5], "not a JSON object"),
                                       ("no form", [{"id": "a", "kind": "k", "answer": 1}], "needs an id and a kind")):
                self.refused("mark", "--exam", put(d, "bad.jsonl", lines), "--replies", put(d, "R.jsonl", []), "--out", d, word=word)
            for lines in ([[1, 2]], [{"id": ["a"], "reply": "5"}], [{"reply": "5"}]):
                self.refused("mark", "--exam", good, "--replies", put(d, "R2.jsonl", lines), "--out", d)

    def test_a_passport_that_is_not_one(self):
        with tempfile.TemporaryDirectory() as d:
            junk = os.path.join(d, "J.json")
            with open(junk, "w") as f:
                json.dump(["x"], f)
            self.refused("passport", junk, word="chain is broken")
            att = put(d, "A.json", make_attempt())
            passport = os.path.join(d, "P.json")
            run("declare", att, "--mind", "m", "--out", d, "--passport", passport)
            rewrite_from(Passport(passport), 1, body=None)           # a re-hashed birth with no body: the chain holds, the body is not one
            self.assertIn("body that is not an object", "\n".join(Passport(passport).verify()))
            sc = put(d, "S.jsonl", scores_for((1,), **GOOD))
            self.refused("scout", att, "--scores", sc, "--passport", passport, "--out", d, word="broken")
            self.refused("note", passport, "--kind", "word", "--who", "o", "--date", "d", "--allows", "x", word="broken")


class ReadingByRungTest(unittest.TestCase):
    def lives(self, fork_value=100.0, control_value=100.0, forks=20):
        own = [day("t1", g, m=float(g)) for g in range(1, 101)]
        own += [dict(day(f"t1-g100-k{k}", 100, m=fork_value), trunk="t1") for k in range(forks)]
        own += [dict(day("control-g100-k0", 1, m=control_value), control=True, calendar=100)] * 0
        ctl = [dict(day(f"control-g100-k{k}", 1, m=control_value), control=True, calendar=100) for k in range(20)]
        return own + ctl

    def test_forks_at_a_g_are_set_beside_the_controls_of_that_date_not_blended_with_the_trunks_own_days(self):
        c = core.curve(self.lives(), ["m"])
        (rung,) = c["rungs"]["m"]
        self.assertEqual(rung["g"], 100)
        self.assertEqual((rung["forks"]["lives"], rung["forks"]["trunks"], rung["forks"]["days"], rung["forks"]["median"]), (20, 1, 20, 100.0))
        self.assertEqual((rung["controls"]["days"], rung["controls"]["median"], rung["difference"]), (20, 100.0, 0.0))
        self.assertEqual(rung["forks"]["median_of_trunk_medians"], 100.0)
        net = {r["bucket"]: r for r in c["net"]["m"]}["31-100"]
        self.assertEqual((net["median"], net["difference"]), (75.5, -24.5))           # the blend stays as it was, and is not the rung
        self.assertEqual(set(rung), {"g", "forks", "controls", "difference"})

    def test_a_rung_has_forks_of_the_anchor_day_only_and_no_controls_means_none(self):
        days = [dict(day("a-g5-k0", g, m=float(g)), trunk="a") for g in (5, 6, 7)] + [dict(day("a-g5-k1", 5, m=9.0), trunk="a")]
        (rung,) = core.curve(days, ["m"])["rungs"]["m"]
        self.assertEqual((rung["g"], rung["forks"]["days"], rung["forks"]["median"]), (5, 2, 7.0))     # days 6 and 7 of a two-day fork are no rung
        self.assertEqual((rung["controls"], rung["difference"]), (None, None))
        self.assertEqual(core.curve([day("a", 5, m=1.0)], ["m"])["rungs"], {})           # no forks, no rungs
        ctl = [dict(day("control-g5-k0", 1, m=3.0), control=True, calendar=5)]
        (r2,) = core.curve(days + ctl, ["m"])["rungs"]["m"]
        self.assertEqual((r2["controls"]["median"], r2["difference"]), (3.0, 4.0))
        other = core.curve(days + [dict(ctl[0], calendar=6)], ["m"])["rungs"]["m"][0]
        self.assertIsNone(other["controls"])                                               # a control of another date is no control of this one

    def test_a_rung_of_a_measure_the_forks_do_not_carry_has_no_medians(self):
        days = [dict(day("a-g5-k0", 5, m=1.0), trunk="a")]
        (rung,) = core.curve(days, ["m", "n"])["rungs"]["m"], 
        r = core.curve(days, ["m", "n"])["rungs"]["n"][0]
        self.assertEqual((r["forks"]["days"], r["forks"]["median"], r["difference"]), (0, None, None))

    def test_the_controls_trunks_column_is_blank_for_it_only_repeats_lives(self):
        c = core.curve(self.lives(), ["m"])
        self.assertTrue(all(r["trunks"] is None for r in c["controls"]["m"]))
        self.assertEqual({r["bucket"]: r["lives"] for r in c["controls"]["m"]}["31-100"], 20)

    def test_a_control_without_a_calendar_and_a_fork_that_names_no_trunk_are_refused_in_a_sentence(self):
        with self.assertRaises(RulingError) as cm:
            core.curve([day("t1", 1, m=1.0), dict(day("control-g5-k0", 1, m=9.0), control=True)], ["m"])
        self.assertIn("control day of life 'control-g5-k0' has no calendar", str(cm.exception))
        with self.assertRaises(RulingError) as cm:
            core.curve([day("t1-g5-k0", 5, m=1.0)], ["m"])
        self.assertIn("named like a fork", str(cm.exception))
        core.curve([day("night3-off-1831", 5, m=1.0), day("some-g5", 5, m=1.0)], ["m"])      # other names are lives of their own

    def test_weigh_prints_the_rungs_first_and_the_command_refuses_a_control_without_a_date(self):
        with tempfile.TemporaryDirectory() as d:
            TOY.live(7002, 6, os.path.join(d, "lives", "d1"))
            with open(os.path.join(d, "lives", "d1", "day_0005.json")) as f:
                state = json.load(f)["morning"]
            for k in range(2):
                TOY.live(5 + k, 1, os.path.join(d, "forks", f"d1-g5-k{k}"), state, 5, 4)
            TOY.live(9, 1, os.path.join(d, "controls", "control-g5-k0"), None, 1, 4)
            run("weigh", "--binding", "toy", "--lives", os.path.join(d, "lives"), os.path.join(d, "forks"), os.path.join(d, "controls"),
                "--out", os.path.join(d, "w"))
            with open(os.path.join(d, "w", "CURVE.json")) as f:
                rung = json.load(f)["rungs"]["slips"][0]
            self.assertEqual((rung["g"], rung["forks"]["days"], rung["controls"]["days"]), (5, 2, 1))
            self.assertEqual(rung["difference"], rung["forks"]["median"] - rung["controls"]["median"])
            with open(os.path.join(d, "w", "CURVE.md")) as f:
                md = f.read()
            first = md.index("By rung")
            self.assertLess(first, md.index("By bucket"))
            self.assertLess(md.index("## slips"), first)
            self.assertIn("| G | fork lives | trunks | days |", md)
            run("weigh", "--binding", "toy", "--lives", os.path.join(d, "lives"), "--out", os.path.join(d, "w2"))
            with open(os.path.join(d, "w2", "CURVE.md")) as f:
                self.assertNotIn("By rung", f.read())


class ToySwitchesAreKeptOrRefusedTest(unittest.TestCase):
    def test_a_list_of_switches_is_in_the_command_and_any_other_kind_is_refused_at_check(self):
        c = TOY.trunk_command({"seed": 7001, "days": 5}, "m", ["--edge", "0.3"], "/o")
        self.assertEqual(c[-2:], ["--edge", "0.3"])
        self.assertEqual(TOY.trunk_command({"seed": 7001, "days": 5}, "m", "--edge 0.3", "/o")[-2:], ["--edge", "0.3"])
        self.assertNotIn("--edge", TOY.trunk_command({"seed": 7001, "days": 5}, "m", None, "/o"))
        for bad in ({"HEGEL_X": "1"}, "as the public world runs", ["--edge", 0.3], 5):
            with self.subTest(bad):
                with self.assertRaises(ValueError):
                    TOY.trunk_command({"seed": 7001, "days": 5}, "m", bad, "/o")
                a = make_attempt(world={"binding": "toy", "switches": bad})
                self.assertTrue(any("world.switches" in p for p in core.check(a, TOY)), bad)
        self.assertEqual(core.check(make_attempt(world={"binding": "toy", "switches": ["--edge", "0.1"]}), TOY), [])

    def test_a_day_that_cannot_be_read_makes_no_life_instead_of_an_error(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "life"))
            with open(os.path.join(d, "life", "day_0001.json"), "w") as f:
                f.write("garbage")
            self.assertEqual(TOY.read_life(os.path.join(d, "life")), [])
            run("weigh", "--binding", "toy", "--lives", os.path.join(d, "life"), "--out", d, ok=False)


class SamplerWordOnlyInThePassportTest(unittest.TestCase):
    def test_the_attempt_is_checked_before_a_passport_can_be_read_so_its_own_words_must_hold_the_sampler_word(self):
        with tempfile.TemporaryDirectory() as d:
            passport = os.path.join(d, "P.json")
            run("declare", put(d, "A.json", make_attempt()), "--mind", "m", "--out", d, "--passport", passport)
            run("note", passport, "--kind", "word", "--who", "the owner", "--date", "d", "--allows", WORD["allows"])
            att = put(d, "B.json", make_attempt(sampler="resident", words=[LOAD]))
            p = run("declare", att, "--mind", "m", "--out", os.path.join(d, "o"), "--passport", passport, ok=False)
            self.assertEqual(p.returncode, 1)
            self.assertIn("resident sampler needs the owner's word", p.stderr)
            self.assertFalse(os.path.exists(os.path.join(d, "o")))
            ok = put(d, "C.json", make_attempt(sampler="resident", words=[LOAD, WORD]))
            self.assertEqual(run("declare", ok, "--mind", "m", "--out", os.path.join(d, "o"), "--passport", passport).returncode, 0)


if __name__ == "__main__":
    unittest.main()
