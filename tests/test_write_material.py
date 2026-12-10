"""HEGEL_WRITE_MATERIAL (pc/NEEDLE.md, Fri 11 Dec (a)): when he sits down to write, the writing call shows what is before him.

Off, every prompt and every day is what main gives: tests/data/write_material_reference.json holds a hash of every call to the mind and of
every day in four fixtures (three stand-in days; a morning of the papers with two sittings; the same with HEGEL_WRITE_SOUL_FILE; a lecture
at the IIC), made by the code at main 8533c79a, before the switch was written."""
import copy
import hashlib
import json
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_papers import D, PIECES, run, setup  # noqa: E402
from test_talk_scene import DAY as TALK_DAY, HERE, Hall, hall  # noqa: E402
from test_economy import There  # noqa: E402
from test_world import REPO, Sandbox, answer  # noqa: E402  (this also keeps the tests off the Pi's env file)

from world import contract  # noqa: E402
from world.mind import StubMind  # noqa: E402
from world.world import at_dt  # noqa: E402

REFERENCE = REPO / "tests/data/write_material_reference.json"
START, DAYS = date(2026, 10, 3), 3
SOUL_TEXT = "FULLER INSTRUCTIONS FOR THE WRITING CALL\n\n## Your answer\n\nThe answer section, which the writing call replaces.\n"
SCRIPT = ["read", "write", "read", "rest", "write", "rest"]        # the papers' morning, a step each half hour from nine
THOUGHTS = ["The papers lie on the table, and the first of them is about the hills and the court that weighs them.",
            "The court weighs the hills against the quarries, and I must set down why that weighing is no mere sum.",
            "The second piece is about the air, and the air of this city is a thing one reads before one breathes it.",
            "Smoke over the city obeys no law that a court could give it, and yet the court is asked to give one.",
            "I will go on with what I began this morning, now that the second piece has given me its own question.",
            "Enough for the morning; the tea has gone cold beside the papers and the pages I have written."]


def calls_of(mind):
    """A hash of each call the mind was asked, in order: its kind, its messages and its schema."""
    return [hashlib.sha256(json.dumps(c, sort_keys=True, ensure_ascii=False).encode()).hexdigest() for c in mind.calls]


def day_hashes(days):
    """A hash of each day, with the wall time masked."""
    out = {}
    for day in days:
        day = json.loads(json.dumps(day))
        for s in day["steps"]:
            s.get("mind", {}).pop("latency_s", None)
        out[day["date"]] = hashlib.sha256(json.dumps(day, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return out


class Recording(StubMind):
    """The stand-in, keeping every call it is asked (kind, messages, schema) in order."""

    def __init__(self):
        self.calls = []

    def decide(self, messages, sit):
        self.calls.append(["decide", copy.deepcopy(messages), None])
        return super().decide(messages, sit)

    def chat(self, messages, schema=None, max_tokens=700, temperature=None):
        self.calls.append(["chat", copy.deepcopy(messages), schema])
        return super().chat(messages, schema, max_tokens, temperature)

    def writings(self):
        """The messages of each writing call, in order."""
        return [m for kind, m, schema in self.calls if schema is contract.WRITE_SCHEMA]


class Script(Recording):
    """A morning at home with the papers: read, write, read, rest, write, rest, each with its own thought."""
    source = "stub"

    def __init__(self):
        super().__init__()
        self.n = 0

    def decide(self, messages, sit):
        self.calls.append(["decide", copy.deepcopy(messages), None])
        i, self.n = self.n, self.n + 1
        return json.dumps(answer(action=SCRIPT[i % len(SCRIPT)], place="home", minutes=30, thought=THOUGHTS[i % len(THOUGHTS)]))


class Lectern(Hall):
    """The hall's mind, keeping every call it is asked."""

    def __init__(self):
        super().__init__()
        self.calls = []

    def decide(self, messages, sit):
        self.calls.append(["decide", copy.deepcopy(messages), None])
        return super().decide(messages, sit)

    def chat(self, messages, schema=None, max_tokens=700, temperature=None):
        self.calls.append(["chat", copy.deepcopy(messages), schema])
        return super().chat(messages, schema, max_tokens, temperature)


def stand_in_days(**sets):
    """Three days with the stand-in from Saturday 3 October, the owl included: (the mind, the days)."""
    box, mind = Sandbox(), Recording()
    try:
        for k, v in sets.items():
            setattr(box.cfg, k, v)
        e, days = box.engine(mind), []
        for i in range(DAYS):
            d = START + timedelta(days=i)
            box.run_day(d, e)
            e.run_owl(box.days.load(d), at_dt(d + timedelta(days=1), 90))
            days.append(box.days.load(d))
    finally:
        box.close()
    return mind, days


def papers_morning(soul=False, pieces=PIECES, **sets):
    """The papers' morning (SCRIPT) on 24 November with an earlier manuscript on the shelf: (the mind, the day, the engine)."""
    box, e, mind, day = setup(mind=Script(), pieces=pieces)
    try:
        if soul:
            other = box.tmp / "fuller.md"
            other.write_text(SOUL_TEXT, encoding="utf-8")
            e.write_soul = other.read_text(encoding="utf-8")
        for k, v in sets.items():
            setattr(e.cfg, k, v)
        day["state"]["works"] = [{"id": "on-the-quarry", "title": "On the Quarry", "kind": "essay", "to": None, "started": "2026-11-20",
                                  "words": 160, "sittings": 2, "last": "2026-11-22",
                                  "tail": "The quarry is not yet a property, and the hill is not yet a landscape. Both wait on a law."}]
        run(e, day, len(SCRIPT))
    finally:
        box.close()
    return mind, day, e


def lecture(**sets):
    """The talk at the IIC on Guru Nanak Jayanti, with the scene on: (the mind, the day)."""
    box, e, mind, day = hall(True, Lectern())
    try:
        for k, v in sets.items():
            setattr(e.cfg, k, v)
        with There(iic=HERE):
            e.step(day, at_dt(TALK_DAY, 18 * 60 + 30))
    finally:
        box.close()
    return mind, day


def record():
    """Every fixture's calls and days, as this code makes them with the switch off."""
    out = {}
    mind, days = stand_in_days()
    out["stand_in_days"] = {"calls": calls_of(mind), "days": day_hashes(days)}
    for name, soul in (("papers_morning", False), ("papers_morning_soul", True)):
        mind, day, _ = papers_morning(soul)
        out[name] = {"calls": calls_of(mind), "days": day_hashes([day])}
    mind, day = lecture()
    out["lecture"] = {"calls": calls_of(mind), "days": day_hashes([day])}
    return out


class Off(unittest.TestCase):
    def test_off_every_prompt_and_every_day_is_what_main_gives(self):
        """With the switch off, each fixture asks the mind exactly what the code at main 8533c79a asked, call for call, and writes the same
        days. When it fails, the code under test changes a prompt or a day with the switch off: put the change behind the switch. Never
        record the reference again to make a failure go away."""
        want = json.loads(REFERENCE.read_text(encoding="utf-8"))
        got = record()
        for name in want:
            self.assertEqual(len(got[name]["calls"]), len(want[name]["calls"]), name)
            for i, (g, w) in enumerate(zip(got[name]["calls"], want[name]["calls"])):
                self.assertEqual(g, w, f"{name}: call {i} differs from main's")
            self.assertEqual(got[name]["days"], want[name]["days"], name)

    def test_the_fixtures_have_writing_calls_in_them(self):
        mind, days = stand_in_days()
        self.assertGreaterEqual(len(mind.writings()), 1)
        mind, day, _ = papers_morning()
        self.assertEqual(len(mind.writings()), 2)
        mind, day = lecture()
        self.assertEqual(sum(1 for x in day["entries"] if x["k"] == "writing"), 1)


if __name__ == "__main__":
    if "--record" in sys.argv:          # on purpose only: see test_off_every_prompt_and_every_day_is_what_main_gives
        REFERENCE.write_text(json.dumps(record(), indent=1) + "\n", encoding="utf-8")
        print(f"recorded {REFERENCE}")
    else:
        unittest.main()
