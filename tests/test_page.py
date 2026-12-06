"""The desk (world/page.py): a day's state as facts with ids, lines and needles. A synthetic state that holds every kind,
the real states of a few weeks lived with the stand-in, determinism, and that the engine does not know the module.

    python3 -m unittest tests/test_page.py"""
import copy
import json
import random
import re
import subprocess
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_world import REPO, Sandbox, state  # noqa: E402  (this also keeps the tests off the Pi's env file)

from world import page  # noqa: E402
from world.world import World, at_dt  # noqa: E402

TODAY = date(2026, 10, 10)         # a Saturday
WEEKS = 21
_RUN = []


def synthetic():
    """Day 1's state with every kind of the desk in it at least once (the letter in three states: see letters())."""
    st = World().ledger(state())
    st["costs"] = {"wage": "2026-10-01", "groceries": "2026-10-04", "dhobi": "2026-10-03", "electricity": "2026-09-10", "data": "2026-10-02"}
    st["owed"] = [
        {"to": "Ramesh", "amount": 4000, "why": "the wage for cooking", "since": "2026-10-01", "cost": "wage", "charge_id": "cost:wage:2026-10-01",
         "at": "home", "with": "ramesh"},
        {"to": "Ramesh", "amount": 1500, "why": "groceries", "since": "2026-10-04", "charge_id": "charge:7"},
        {"to": "the Directorate of Estates", "amount": 2160, "why": "queried vouchers", "since": "2026-10-06", "charge_id": "charge:9",
         "at": "estates", "with": "saxena", "after": "2026-10-07"},
    ]
    st["receipts"] = [
        {"from": "Mrs. Kapoor", "amount": 600, "item": "Tuition, September", "cheque": False, "after": "2026-10-12T10:00", "at": "khan",
         "charge_id": "charge:11"},
        {"from": "the editor of the Yamuna Review", "amount": 6000, "item": "Essay fee", "cheque": False, "after": "2026-10-10T10:00",
         "write": 300, "charge_id": "charge:12"},
    ]
    st["cheques"] = [{"from": "the Tribune", "amount": 1200, "since": "2026-10-08"}, {"from": "Dr. Rao", "amount": 800, "since": "2026-10-09"}]
    st["commissions"] = [
        {"id": "column", "every": 14, "pay": {"from": "the Yamuna Review", "amount": 4000, "item": "Column"}, "ask": "A column.", "next": "2026-10-20"},
        {"id": "review", "every": 30, "pay": {"from": "the Hindu", "amount": 2500, "item": "Book review"}, "ask": None, "next": None},
    ]
    st["appointments"] = [
        {"date": "2026-10-14", "t": "18:30", "what": "your talk at the IIC", "beat": "iic_talk_day"},
        {"date": "2026-10-20", "t": None, "what": "the file is due back from orders", "beat": "saxena_query"},
    ]
    st["engagements"] = [
        {"id": "tutoring_german", "days": "Tue,Fri", "t": "17:00", "minutes": 60, "place": "home", "with": "ananya", "what": "German lesson",
         "pay": 1000, "cancel_after": 2, "from": "2026-10-06", "checked": "2026-10-09", "missed": 0},
        {"id": "chess", "days": "Mon,Thu", "t": "16:00", "minutes": 60, "place": "home", "with": "nidhi", "what": "chess game",
         "pay": 500, "cancel_after": 2, "from": "2026-10-05", "checked": "2026-10-09", "missed": 0},
    ]
    st["post"] = letters("in")
    st["works"] = [
        {"id": "letter-to-berlin", "title": "Letter to a friend in Berlin", "kind": "letter", "to": "a friend", "started": "2026-10-05",
         "words": 1162, "sittings": 4, "last": "2026-10-09", "tail": ""},
        {"id": "on-the-papers", "title": "On the morning's papers", "kind": "essay", "to": None, "started": "2026-10-06",
         "words": 112, "sittings": 1, "last": "2026-10-07", "tail": ""},
    ]
    st["out"] = [{"id": "column-1", "date": "2026-10-09"}, {"id": "essay-fee", "date": "2026-10-07", "title": "Notes from the verandah"}]
    st["missed"] = ["tutoring_german@2026-10-06", "iic_talk_day"]
    st["refused"] = {"sell_frock": "2026-10-05", "loan_malhotra": "2026-10-03"}
    st["people"] = ["ramesh", "malhotra", "nidhi"]
    st["met_days"] = {"ramesh": ["2026-10-02", "2026-10-03"], "malhotra": ["2026-10-04"], "nidhi": ["2026-10-05"]}
    st["theses"] = [{"id": "india", "text": "India stands outside world history", "status": "unshaken"},
                    {"id": "state", "text": "The state is the actuality of the ethical idea", "status": "tested"}]
    st["imprest"] = 1200
    return st


def letters(which):
    """The post in one of its three states: a letter of hers awaits his answer, a letter of his is on its way, a letter of his is in the outbox."""
    hers = {"by": "Dr. Clara Lindner", "date": "2026-10-09", "text": "Dear sir."}
    his = {"by": "Hegel", "date": "2026-10-03", "text": "Dear madam."}
    post = {"outbox": [], "sent": [], "letters": [], "deliver": None, "first_due": "2026-10-02"}
    if which == "in":
        post["letters"] = [hers]
    elif which == "sent":
        post["letters"] = [dict(hers, date="2026-10-01"), his]
        post["sent"] = [{"posted": "2026-10-04", "written": "2026-10-03", "text": "Dear madam.", "due": "2026-10-14"}]
    else:
        post["letters"] = [dict(hers, date="2026-10-01"), his]
        post["outbox"] = [{"written": "2026-10-09", "title": "A letter", "text": "Dear madam."}]
    return post


EXPECTED = {            # kind: ids, in the order the ledger gives them
    "owed": ["owed:cost:wage:2026-10-01", "owed:charge:7", "owed:charge:9"],
    "due": ["due:dhobi", "due:electricity", "due:groceries"],
    "receipt": ["receipt:essay-fee:the-editor-of-the-yamuna-review:6000", "receipt:tuition-september:mrs.-kapoor:600"],
    "cheque": ["cheque:the-tribune:2026-10-08:1200", "cheque:dr.-rao:2026-10-09:800"],
    "commission": ["commission:review", "commission:column"],
    "appt": ["appt:iic_talk_day", "appt:saxena_query"],
    "engage": ["engage:chess", "engage:tutoring_german"],
    "letter": ["letter:in:2026-10-09"],
    "work": ["work:on-the-papers", "work:letter-to-berlin"],
    "out": ["out:essay-fee:2026-10-07", "out:column-1:2026-10-09"],
    "missed": ["missed:iic_talk_day", "missed:tutoring_german@2026-10-06"],
    "refused": ["refused:loan_malhotra", "refused:sell_frock"],
    "met": ["met:ramesh", "met:malhotra", "met:nidhi"],
    "thesis": ["thesis:india", "thesis:state"],
    "cash": ["cash:purse"],
}
NAMES = {                # kind: for each id, words its line must hold
    "owed:cost:wage:2026-10-01": ["Ramesh", "₹4,000", "the wage for cooking", "Thu 1 Oct"],
    "owed:charge:9": ["the Directorate of Estates", "₹2,160", "queried vouchers"],
    "due:dhobi": ["Due within the fortnight", "the dhobi ₹300 on Saturday 10 October and Saturday 17 October"],
    "due:groceries": ["groceries ₹1,500 on Sunday 11 October and Sunday 18 October"],
    "receipt:tuition-september:mrs.-kapoor:600": ["Mrs. Kapoor", "₹600", "Tuition, September", "at Khan Market"],
    "cheque:dr.-rao:2026-10-09:800": ["Dr. Rao", "₹800", "Fri 9 Oct"],
    "commission:column": ["column", "₹4,000", "14 days"],
    "appt:iic_talk_day": ["Wednesday 14 October 18:30", "your talk at the IIC"],
    "engage:tutoring_german": ["German lesson", "Ananya", "₹1,000"],
    "work:letter-to-berlin": ["Letter to a friend in Berlin", "4 sittings", "1,162 words", "Fri 9 Oct"],
    "work:on-the-papers": ["On the morning's papers", "1 sitting)"],
    "out:column-1:2026-10-09": ["column-1", "Fri 9 Oct"],
    "out:essay-fee:2026-10-07": ["Notes from the verandah", "Wed 7 Oct"],
    "missed:tutoring_german@2026-10-06": ["German lesson", "Tue 6 Oct"],
    "missed:iic_talk_day": ["your talk at the IIC"],
    "refused:sell_frock": ["On Mon 5 Oct you declined: ", "Masterji says a dealer in Sunder Nagar"],
    "met:nidhi": ["Nidhi Rao", "Mon 5 Oct"],
    "thesis:india": ["India stands outside world history", "unshaken"],
    "cash:purse": ["Cash", "₹1,200"],
}


def shuffled(x, rng, keys=()):
    """The same data with its dicts in another key order and the lists named in `keys` (where order means nothing) in another order."""
    if isinstance(x, dict):
        items = [(k, shuffled(v, rng, keys)) for k, v in x.items()]
        rng.shuffle(items)
        out = dict(items)
        for k in keys:
            if isinstance(out.get(k), list):
                rng.shuffle(out[k])
        return out
    if isinstance(x, list):
        return [shuffled(v, rng, keys) for v in x]
    return x


FREE = ("owed", "cheques", "receipts", "commissions", "appointments", "engagements", "works", "out", "missed", "people", "theses",
        "wardrobe", "beats", "settled_charges")
dump = lambda facts: json.dumps(facts, ensure_ascii=False, sort_keys=False)


def run_days():
    """WEEKS days with the stand-in from Saturday 3 October, the owl writing each night: the closing state of each day, with its date."""
    if not _RUN:
        box = Sandbox()
        try:
            e, out = box.engine(), []
            for i in range(WEEKS):
                d = date(2026, 10, 3) + timedelta(days=i)
                box.run_day(d, e)
                e.run_owl(box.days.load(d), at_dt(d + timedelta(days=1), 90))
                out.append((d, copy.deepcopy(box.days.load(d)["state"])))
        finally:
            box.close()
        _RUN.append(out)
    return _RUN[0]


class KindsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.facts = page.ledger(synthetic(), TODAY)

    def of(self, kind):
        return [f for f in self.facts if f["kind"] == kind]

    def test_every_kind_is_there_with_its_ids_in_order(self):
        self.assertEqual(set(EXPECTED), set(page.ORDER))
        for kind, ids in EXPECTED.items():
            if kind != "letter":
                self.assertEqual([f["id"] for f in self.of(kind)], ids, kind)

    def test_the_ledger_is_in_the_order_of_kinds(self):
        rank = [page.ORDER.index(f["kind"]) for f in self.facts]
        self.assertEqual(rank, sorted(rank))
        self.assertEqual(set(f["kind"] for f in self.facts), set(page.ORDER))

    def test_a_fact_has_the_five_fields(self):
        for f in self.facts:
            self.assertEqual(set(f), {"id", "kind", "line", "needles", "sig"})
            self.assertTrue(f["id"].startswith(f["kind"] + ":"), f["id"])
            self.assertIsInstance(f["needles"], list)
            self.assertTrue(f["needles"] and all(isinstance(a, list) and a and all(isinstance(n, str) for n in a) for a in f["needles"]))

    def test_lines_name_what_they_should(self):
        by = {f["id"]: f for f in self.facts}
        for fid, words in NAMES.items():
            for w in words:
                self.assertIn(w, by[fid]["line"], fid)

    def test_needles_match_the_facts_own_line_and_no_other_of_its_kind(self):
        for f in self.facts:
            self.assertTrue(page.match(f["line"], f), f"{f['id']}: {f['line']}")
            for g in self.of(f["kind"]):
                if g is not f:
                    self.assertFalse(page.match(g["line"], f), f"{f['id']} matches the line of {g['id']}: {g['line']}")

    def test_the_letter_in_its_three_states(self):
        for which, fid, words in (("in", "letter:in:2026-10-09", ["Dr. Lindner", "Munich", "2026-10-09", "awaits your answer"]),
                                  ("sent", "letter:out:2026-10-04", ["Your letter to Dr. Lindner", "went to the post on 2026-10-04", "10 days"]),
                                  ("box", "letter:box:2026-10-09", ["Your letter to Dr. Lindner", "goes to the post tomorrow morning"])):
            st = synthetic()
            st["post"] = letters(which)
            mine = [f for f in page.ledger(st, TODAY) if f["kind"] == "letter"]
            self.assertEqual([f["id"] for f in mine], [fid], which)
            for w in words:
                self.assertIn(w, mine[0]["line"])
            self.assertTrue(page.match(mine[0]["line"], mine[0]))
            self.assertTrue(page.match("I owe Dr. Lindner a reply to her letter of 9 October.", mine[0]) if which == "in" else True)
        st = synthetic()
        del st["post"]
        self.assertEqual([f for f in page.ledger(st, TODAY) if f["kind"] == "letter"], [])

    def test_an_answered_letter_of_his_is_not_unanswered(self):
        st = synthetic()
        st["post"] = letters("sent")
        st["post"]["letters"].append({"by": "Dr. Clara Lindner", "date": "2026-10-09", "text": "Dear sir."})
        mine = [f["id"] for f in page.ledger(st, TODAY) if f["kind"] == "letter"]
        self.assertEqual(mine, ["letter:in:2026-10-09"])

    def test_the_engines_words_are_the_engines(self):
        w, st = World(), synthetic()
        mine = {f["id"]: f["line"] for f in self.facts}
        self.assertEqual([mine["engage:tutoring_german"]], [x for x in w.engagement_lines(at_dt(TODAY, 0), st) if x.startswith("Tuesday")])
        self.assertEqual(mine["thesis:india"], "Your theses: India stands outside world history (unshaken).")
        from world import works
        self.assertTrue(mine["work:letter-to-berlin"].startswith(works.manuscripts({"works": [st["works"][0]]})[len(" Your manuscripts so far: "):-1]))
        self.assertIn("Ramesh ₹1,500 (groceries)", mine["owed:charge:7"])           # the row words of the Money line

    def test_a_world_may_be_given(self):
        self.assertEqual(dump(page.ledger(synthetic(), TODAY, World())), dump(self.facts))
        self.assertEqual(dump(page.ledger(synthetic(), TODAY.isoformat())), dump(self.facts))

    def test_a_bare_day_one_state_gives_a_desk(self):
        facts = page.ledger(state(), date(2026, 10, 3))
        self.assertTrue(any(f["kind"] == "cash" for f in facts))


class WordsTest(unittest.TestCase):
    def check(self, facts):
        for f in facts:
            self.assertNotRegex(f["id"], r"[,\s]")
            self.assertTrue(f["id"].isascii(), f["id"])
            self.assertNotIn("\n", f["line"])
            self.assertNotIn("\r", f["line"])
            self.assertNotRegex(f["line"], r"(?i)\b(must|should)\b|remember to")
            self.assertEqual(f["line"], f["line"].strip())

    def test_synthetic(self):
        for which in ("in", "sent", "box"):
            st = synthetic()
            st["post"] = letters(which)
            self.check(page.ledger(st, TODAY))

    def test_new_forms_are_listed_and_plain(self):
        self.assertTrue(page.NEW_FORMS)
        for kind, form in page.NEW_FORMS.items():
            self.assertIsInstance(form, str)
            self.assertNotRegex(form, r"(?i)\b(must|should)\b|remember to")
        self.assertEqual(page.DESK_HEAD, "On your desk:")

    def test_duplicates_are_numbered_and_ids_stay_unique(self):
        st = synthetic()
        st["receipts"] = [dict(st["receipts"][0]), dict(st["receipts"][0], after="2026-10-13T10:00")]
        ids = [f["id"] for f in page.ledger(st, TODAY) if f["kind"] == "receipt"]
        self.assertEqual(len(ids), 2)
        self.assertEqual(ids[1], ids[0] + "#2")


class MatchTest(unittest.TestCase):
    def owed(self, amount=1200, to="Ramesh"):
        st = synthetic()
        st["owed"] = [{"to": to, "amount": amount, "why": "groceries", "since": "2026-10-04", "charge_id": "charge:1"}]
        return next(f for f in page.ledger(st, TODAY) if f["kind"] == "owed")

    def test_amounts_as_printed_and_bare(self):
        f = self.owed()
        for text in ("I owe Ramesh ₹1,200.", "Ramesh is owed 1,200 rupees", "Ramesh: 1200", "ramesh Rs.1200", "RAMESH ₹ 1200"):
            self.assertTrue(page.match(text, f), text)

    def test_amounts_are_whole_numbers(self):
        f = self.owed()
        for text in ("Ramesh 11,200", "Ramesh 12,000", "Ramesh 1,2000", "Ramesh 21200", "Ramesh 1200.50", "Ramesh 1,200,000", "Ramesh 1,500", "1200"):
            self.assertFalse(page.match(text, f), text)

    def test_names_on_word_boundaries(self):
        f = self.owed()
        self.assertFalse(page.match("Rameshwar 1200", f))
        self.assertFalse(page.match("Ramesh", f))
        self.assertTrue(page.match("Ramesh's 1,200", f))
        g = self.owed(to="the Directorate of Estates", amount=2160)
        self.assertTrue(page.match("the directorate, 2,160", g))

    def test_titles_with_curly_quotes_and_the_parenthesis_left_off(self):
        st = synthetic()
        st["works"] = [dict(st["works"][1], title="(rehearsal) On the morning's papers")]
        f = next(f for f in page.ledger(st, TODAY) if f["kind"] == "work")
        self.assertTrue(page.match("I am writing “On the morning’s papers”.", f))
        self.assertTrue(page.match("(Rehearsal) on the morning's papers", f))
        self.assertFalse(page.match("On the evening's papers", f))

    def test_what_it_cannot_see(self):
        f = self.owed()
        self.assertFalse(page.match("I owe Ramesh twelve hundred rupees.", f))
        self.assertFalse(page.match("I owe Ramesh 1.2k.", f))
        self.assertIn("amount written out in words", page.match.__doc__)
        self.assertIn("paraphrase", page.match.__doc__)

    def test_a_name_and_an_amount_from_two_lines_are_no_fact(self):
        f = self.owed()
        self.assertTrue(page.match("Nothing today.\nI owe Ramesh ₹1,200.", f))
        self.assertFalse(page.match("Ramesh\n₹1,200", f))
        bag = "Ramesh, Malhotra, Nidhi\n" + " ".join(str(n) for n in range(100, 1300, 100)) + " 1200 cash purse"
        self.assertFalse(page.match(bag, f))

    def test_a_date_is_no_amount(self):
        f = self.owed(amount=20, to="the Directorate of Estates")
        self.assertTrue(page.match("The Directorate of Estates: ₹20", f))
        self.assertTrue(page.match("the Directorate, 20 rupees", f))
        for text in ("The Directorate of Estates wrote on 20 October.", "Directorate 20", "the Directorate, October 20th",
                     "the Directorate, 2026-10-20", "the Directorate, at 20:00"):
            self.assertFalse(page.match(text, f), text)
        st = synthetic()
        st["imprest"] = 26
        c = next(x for x in page.ledger(st, TODAY) if x["id"] == "cash:purse")
        self.assertTrue(page.match("Cash: ₹26.", c))
        self.assertFalse(page.match("His desk, Saturday 26 December 2026. Cash in the purse, 26 Dec", c))

    def test_the_indian_grouping_is_an_amount(self):
        f = self.owed(amount=100000)
        self.assertTrue(page.match("Ramesh ₹1,00,000", f))
        self.assertTrue(page.match("Ramesh 100000", f))
        self.assertFalse(page.match("Ramesh 1,00,0000", f))
        self.assertFalse(page.match("Ramesh 5,00,000", f))
        self.assertEqual(page._indian(1234567), "12,34,567")

    def test_a_met_fact_needs_the_word_or_the_day(self):
        f = next(x for x in page.ledger(synthetic(), TODAY) if x["id"] == "met:ramesh")
        self.assertTrue(page.match("You have met Ramesh", f))
        self.assertTrue(page.match("Ramesh, first on 2 October", f))
        self.assertFalse(page.match("You owe Ramesh ₹1,500 (groceries)", f))
        self.assertFalse(page.match("Ramesh", f))

    def test_a_letter_in_is_not_a_letter_out(self):
        st = synthetic()
        st["post"] = letters("in")
        into = next(x for x in page.ledger(st, TODAY) if x["kind"] == "letter")
        st["post"] = letters("sent")
        out = next(x for x in page.ledger(st, TODAY) if x["kind"] == "letter")
        self.assertTrue(page.match(into["line"], into))
        self.assertTrue(page.match(out["line"], out))
        self.assertFalse(page.match("Your letter to Dr. Lindner went to the post on 2026-10-09", into))
        self.assertFalse(page.match("Dr. Lindner's letter from Munich of 2026-10-04 awaits your answer.", out))

    def test_due_names_its_day(self):
        f = next(x for x in page.ledger(synthetic(), TODAY) if x["id"] == "due:groceries")
        self.assertTrue(page.match(f["line"], f))
        self.assertFalse(page.match("groceries ₹1,500 on Sunday 25 October", f))

    def test_a_work_is_its_title_and_states_its_count(self):
        st = synthetic()
        old = next(x for x in page.ledger(st, TODAY) if x["id"] == "work:letter-to-berlin")
        st["works"][0].update(sittings=5, words=1400)
        new = next(x for x in page.ledger(st, TODAY) if x["id"] == "work:letter-to-berlin")
        self.assertNotEqual(old["sig"], new["sig"])
        self.assertEqual(new["needles"], [["Letter to a friend in Berlin"]])
        line = "“Letter to a friend in Berlin” (letter, 4 sittings), 1,162 words, last sat Fri 9 Oct."
        self.assertTrue(page.match(line, new))
        self.assertTrue(page.states(line, old))
        self.assertFalse(page.states(line, new))
        self.assertFalse(page.states("Letter to a friend in Berlin", old))
        self.assertTrue(page.states("Letter to a friend in Berlin, 5 sittings", new))


    def test_a_day_of_an_appointment_in_any_form(self):
        f = next(f for f in page.ledger(synthetic(), TODAY) if f["id"] == "appt:iic_talk_day")
        for text in ("My talk at the IIC is on 14 October.", "the talk at the IIC, Wednesday", "talk at the IIC on October 14th", "your talk at the IIC, 14 Oct"):
            self.assertTrue(page.match(text, f), text)
        self.assertFalse(page.match("My talk at the IIC is on 15 October.", f))
        self.assertFalse(page.match("14 October", f))

    def test_engage_with_next_session_requires_its_date(self):
        f = next(f for f in page.ledger(synthetic(), TODAY) if f["id"] == "engage:tutoring_german")
        self.assertTrue(page.match(f["line"], f))
        self.assertTrue(page.match("German lesson for Ananya on 13 October", f))
        self.assertFalse(page.match("Wednesday 14 October 17:00: German lesson for Ananya, at home, ₹1,000 in cash.", f))
        self.assertFalse(page.match("Tuesday 6 October 17:00: German lesson for Ananya, at home, ₹1,000 in cash.", f))
        self.assertFalse(page.match("German lesson for Ananya", f))

    def test_desk_tail_is_optional_and_honours_char_budget(self):
        facts = page.ledger(synthetic(), TODAY)
        plain = page.desk(facts)
        tailed = page.desk(facts, tail=True)
        self.assertFalse(plain.endswith(page.DESK_TAIL))
        self.assertTrue(tailed.endswith("\n" + page.DESK_TAIL))
        tight = page.desk(facts, chars=len(page.DESK_HEAD) + len(page.DESK_TAIL) + 120, tail=True)
        self.assertLessEqual(len(tight), len(page.DESK_HEAD) + len(page.DESK_TAIL) + 120)
        self.assertTrue(tight.endswith("\n" + page.DESK_TAIL))


class NoIdsTest(unittest.TestCase):
    """He cannot recall what he was never shown: no line of the desk holds an id, and what has no plain words is left out."""
    IDLIKE = re.compile(r"[a-z]+_[a-z0-9_]+|@20")

    def odd(self):
        st = synthetic()
        st["missed"] = list(st["missed"]) + ["nonesuch_beat", "nonesuch_session@2026-10-08"]
        st["refused"] = dict(st["refused"], nonesuch_offer="2026-10-04", ramesh_parttime="2026-10-02")
        st["commissions"] = list(st["commissions"]) + [
            {"id": "saxena_proofs", "every": 7, "pay": {"from": "Mr. Saxena", "amount": 400, "item": "Proofs"}, "ask": None, "next": None},
            {"id": "bare_work", "every": 7, "pay": {"amount": 400}, "ask": None, "next": None}]
        st["out"] = list(st["out"]) + [{"id": "essay_2", "date": "2026-10-04"}, {"id": "iic_talk_day", "date": "2026-10-05"}]
        return st

    def test_no_line_holds_an_id_and_the_left_out_are_listed(self):
        st = self.odd()
        facts, left = page.ledger(st, TODAY), page.left_out(st, TODAY)
        for f in facts:
            self.assertNotRegex(f["line"], self.IDLIKE, f["id"])
        ids = {x["id"] for x in left}
        self.assertEqual(ids, {"commission:bare_work", "out:essay_2:2026-10-04", "missed:nonesuch_beat", "missed:nonesuch_session@2026-10-08",
                               "refused:nonesuch_offer"})
        self.assertTrue(all(set(x) == {"id", "kind", "why"} and x["kind"] == x["id"].split(":")[0] for x in left))
        self.assertFalse(ids & {f["id"] for f in facts})
        by = {f["id"]: f["line"] for f in facts}
        self.assertEqual(by["commission:saxena_proofs"], "Recurring work, Proofs: ₹400 a piece, one every 7 days.")
        self.assertEqual(by["out:iic_talk_day:2026-10-05"], "Sent out: your talk at the IIC, Mon 5 Oct.")
        self.assertTrue(by["refused:ramesh_parttime"].startswith("On Fri 2 Oct you declined: "))
        self.assertEqual(left, page.left_out(st, TODAY))                       # same bytes twice
        self.assertEqual(page.left_out(synthetic(), TODAY), [])

    def test_the_real_days_show_no_id(self):
        for d, st in run_days():
            for f in page.ledger(st, d + timedelta(days=1)):
                self.assertNotRegex(f["line"], self.IDLIKE, f"{d}: {f['id']}")
            self.assertIsInstance(page.left_out(st, d + timedelta(days=1)), list)

    def test_the_state_is_not_changed_by_left_out(self):
        st = self.odd()
        before = copy.deepcopy(st)
        page.left_out(st, TODAY)
        self.assertEqual(st, before)


class ShapesTest(unittest.TestCase):
    """Every line is the engine's own words or a form listed in NEW_FORMS."""
    SHAPES = {          # kind: a pattern of the line, and whether the shape is the engine's own (None) or a key of NEW_FORMS
        "owed": (r"You owe .+ ₹[\d,]+ \(.+\)(, since \w{3} \d+ \w{3})?\.", "owed"),
        "due": (r"Due within the fortnight: .+ ₹[\d,]+ on \w+ \d+ \w+( and \w+ \d+ \w+)*\.", "due"),
        "receipt": (r".+ owes you ₹[\d,]+ \(.+\)(, .+)?\.", "receipt"),
        "cheque": (r"Cheque from .+, ₹[\d,]+, uncashed since .+\.", "cheque"),
        "commission": (r"Recurring work, .+: (₹[\d,]+ a piece, )?one every \d+ days\.", "commission"),
        "appt": (r"\w+ \d+ \w+( \d\d:\d\d)?: .+\.", None),
        "engage": (r".+ for .+\.", None),
        "letter": (r".+(goes to the post tomorrow morning|went to the post on .+|awaits your answer)\.|.+; an answer may come in about \d+ days\.", None),
        "work": (r"“.+” \(\w+, \d+ sittings?\), [\d,]+ words, last sat .+\.", "work"),
        "out": (r"Sent out: .+, .+\.", "out"),
        "missed": (r"Not kept: .+\.", "missed"),
        "refused": (r"On \w{3} \d+ \w{3} you declined: .+", "refused"),
        "met": (r"You have met .+, first on .+\.", "met"),
        "thesis": (r"Your theses: .+ \(.+\)\.", "thesis"),
        "cash": (r"Cash: ₹[\d,]+\.", "cash"),
    }

    def test_every_line_has_its_shape_and_every_new_shape_is_listed(self):
        self.assertEqual(set(self.SHAPES), set(page.ORDER))
        facts = []
        for which in ("in", "sent", "box"):
            st = synthetic()
            st["post"] = letters(which)
            facts += page.ledger(st, TODAY)
        st = synthetic()
        st["owed"] = st["owed"] + [{"to": "Ramesh", "amount": 90, "why": "soap", "charge_id": "charge:3"}]
        facts += page.ledger(st, TODAY)
        for _, s in run_days():
            facts += page.ledger(s, TODAY)
        for f in facts:
            self.assertRegex(f["line"], "^(?:" + self.SHAPES[f["kind"]][0] + ")$", f["id"])
        for kind, (_, key) in self.SHAPES.items():
            if key:
                self.assertTrue(any(k.split(" ")[0] == key for k in page.NEW_FORMS), f"{kind} has a form of its own and is not in NEW_FORMS")
        self.assertIn("owed (no since)", page.NEW_FORMS)


class DeskTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.facts = page.ledger(synthetic(), TODAY)

    def test_the_head_and_a_line_to_each_fact_in_order(self):
        text = page.desk(self.facts)
        self.assertEqual(text.split("\n"), [page.DESK_HEAD] + [f["line"] for f in self.facts])
        self.assertEqual(list(text.cut), [])
        shuffled_in = list(self.facts)
        random.Random(3).shuffle(shuffled_in)
        by_kind = lambda fs: [f["kind"] for f in fs]
        got = page.desk(shuffled_in).split("\n")[1:]
        self.assertEqual([x for x in got], [f["line"] for f in sorted(shuffled_in, key=lambda f: page.ORDER.index(f["kind"]))])
        self.assertEqual(by_kind(self.facts), sorted(by_kind(self.facts), key=page.ORDER.index))

    def test_a_budget_drops_whole_lines_from_the_end_of_the_order(self):
        full = page.desk(self.facts)
        for chars in (len(full) - 1, len(full) - 40, 700, 300, 100):
            text = page.desk(self.facts, chars)
            self.assertLessEqual(len(text), chars)
            n = len(self.facts) - len(text.cut)
            self.assertEqual(text.split("\n")[1:], [f["line"] for f in self.facts[:n]])
            self.assertEqual(list(text.cut), [f["id"] for f in self.facts[n:]])
            self.assertTrue(text.startswith(page.DESK_HEAD))
        self.assertEqual(page.desk(self.facts, len(full)), full)
        self.assertEqual(list(page.desk(self.facts, len(full) - 1).cut), [self.facts[-1]["id"]])      # cash goes first
        self.assertEqual(page.desk(self.facts, 3), page.DESK_HEAD)
        self.assertEqual(list(page.desk(self.facts, 3).cut), [f["id"] for f in self.facts])

    def test_a_line_is_cut_whole_never_in_part(self):
        for chars in range(len(page.DESK_HEAD), len(page.desk(self.facts)), 37):
            text = page.desk(self.facts, chars)
            lines = {f["line"] for f in self.facts}
            for row in text.split("\n")[1:]:
                self.assertIn(row, lines)


class DiffersTest(unittest.TestCase):
    def test_what_changed_between_two_mornings(self):
        a = page.ledger(synthetic(), TODAY)
        st = synthetic()
        st["owed"][1]["amount"] = 1700                                       # same id, another amount
        st["works"][0]["sittings"] = 5                                       # same id, another number of sittings
        st["refused"].pop("sell_frock")
        st["theses"].append({"id": "art", "text": "Art is past", "status": "unshaken"})
        b = page.ledger(st, TODAY)
        self.assertEqual([f["id"] for f in page.differs(b, a)], ["owed:charge:7", "work:letter-to-berlin", "thesis:art"])
        self.assertEqual([f["id"] for f in page.differs(a, b)], ["owed:charge:7", "work:letter-to-berlin", "refused:sell_frock"])
        self.assertEqual(page.differs(a, a), [])
        self.assertEqual(page.differs(a, []), a)
        old = next(f for f in a if f["id"] == "owed:charge:7")
        new = next(f for f in b if f["id"] == "owed:charge:7")
        self.assertNotEqual(old["sig"], new["sig"])

    def test_the_next_morning_has_the_same_ids(self):
        a = page.ledger(synthetic(), TODAY)
        b = page.ledger(synthetic(), TODAY)
        self.assertEqual(page.differs(a, b), [])
        self.assertEqual([f["sig"] for f in a], [f["sig"] for f in b])


class DeterminismTest(unittest.TestCase):
    def test_the_order_of_dicts_and_of_lists_that_mean_nothing(self):
        base = page.ledger(synthetic(), TODAY)
        for seed in range(12):
            st = shuffled(synthetic(), random.Random(seed), FREE)
            self.assertEqual(dump(page.ledger(st, TODAY)), dump(base), seed)

    def test_the_order_of_the_sittings_post_and_dicts_of_real_states(self):
        for i, (d, st) in enumerate(run_days()):
            if i % 4:
                continue
            base = dump(page.ledger(st, d + timedelta(days=1)))
            self.assertEqual(dump(page.ledger(shuffled(st, random.Random(i), FREE), d + timedelta(days=1))), base, d)

    def test_the_state_is_not_changed(self):
        st = synthetic()
        before = copy.deepcopy(st)
        page.ledger(st, TODAY)
        page.ledger(st, TODAY, World())
        self.assertEqual(st, before)
        page.desk(page.ledger(st, TODAY), 500)
        self.assertEqual(st, before)


class RealDaysTest(unittest.TestCase):
    def test_every_closing_state(self):
        seen, debts = set(), 0
        for d, st in run_days():
            morning = d + timedelta(days=1)
            before = copy.deepcopy(st)
            facts = page.ledger(st, morning)
            self.assertEqual(st, before, f"{d}: the state changed")
            ids = [f["id"] for f in facts]
            self.assertEqual(len(ids), len(set(ids)), f"{d}: {[i for i in ids if ids.count(i) > 1]}")
            self.assertEqual(dump(facts), dump(page.ledger(st, morning)), d)
            self.assertEqual(dump(facts), dump(page.ledger(copy.deepcopy(st), morning.isoformat(), World())), d)
            WordsTest("test_synthetic").check(facts)
            for f in facts:
                self.assertTrue(page.match(f["line"], f), f"{d}: {f['id']}: {f['line']}")
                seen.add(f["kind"])
            debts += sum(f["kind"] == "owed" for f in facts)
            text = page.desk(facts)
            self.assertEqual(len(text.split("\n")), len(facts) + 1)
        self.assertGreater(debts, 20)
        self.assertTrue({"owed", "due", "receipt", "cheque", "appt", "engage", "work", "missed", "met", "thesis", "cash"} <= seen, seen)
        print(f"\nkinds the stand-in days produced: {sorted(seen, key=page.ORDER.index)}; "
              f"never: {sorted(set(page.ORDER) - seen, key=page.ORDER.index)}", file=sys.stderr)

    def test_ids_of_a_morning_are_those_of_the_day_before_it_closed(self):
        days = run_days()
        for (d, st), (_, nxt) in zip(days, days[1:]):
            # the fork's first morning is the trunk's closing state of the day before: the same state, so the same ids
            self.assertEqual([f["id"] for f in page.ledger(copy.deepcopy(st), d + timedelta(days=1))],
                             [f["id"] for f in page.ledger(st, d + timedelta(days=1))])
        stable = [set(f["id"] for f in page.ledger(st, d + timedelta(days=1)) if f["kind"] in ("owed", "work", "met", "thesis")) for d, st in days]
        for a, b in zip(stable, stable[1:]):
            self.assertTrue(len(a & b) >= len(a) // 2)            # a debt stays one fact from day to day


class ModelWords(unittest.TestCase):
    """These tests hold the two places where a desk line quotes words the local model wrote: a work's title, and the name the
    model gave a thing bought off the catalogue on Sunil's slate. If a third appears, or one goes, the sentence DESK_MODEL_WORDS
    in haeresiarch/worlds/hegel_delhi.py must change with it."""
    TITLE = "Zorgblat on the Ethical Substance"

    def slate(self, item):
        """The engine's own route: a buy at Khan, Sunil there, cash short; returns the state and the desk's lines."""
        from test_exits import LATER, ON, There, act, fresh  # noqa: E402
        from test_exits import D  # noqa: E402
        from test_world import answer  # noqa: E402
        st = fresh(settled=LATER, imprest=5)
        with There(khan=["sunil"]):
            errors, _ = act(ON, at_dt(D(12), 14 * 60), st, "khan",
                            answer(action="buy", place="khan", minutes=10, buys=[{"item": item, "price_inr": 20}]))
        self.assertEqual(errors, [])
        return st, [f["line"] for f in page.ledger(st, D(12)) if f["kind"] == "owed"]

    def test_a_work_line_quotes_the_title_the_model_gave(self):
        st = synthetic()
        st["works"] = [{"id": "zorgblat", "title": self.TITLE, "kind": "essay", "to": None, "started": "2026-10-05",
                        "words": 1234, "sittings": 2, "last": "2026-10-09", "tail": ""}]
        st["out"] = [{"id": "zorgblat", "date": "2026-10-09", "title": self.TITLE}]
        facts = page.ledger(st, TODAY)
        (work,) = [f["line"] for f in facts if f["kind"] == "work"]
        self.assertIn(self.TITLE, work)
        (out,) = [f["line"] for f in facts if f["kind"] == "out"]
        self.assertTrue(out.startswith("Sent out: "), out)
        self.assertIn(self.TITLE, out)

    def test_a_slate_debt_quotes_the_models_name_for_the_thing(self):
        st, lines = self.slate("Zorgblat steaming tea")
        (o,) = st["owed"]
        self.assertIs(o["slate"], True)
        mine = [l for l in lines if l.startswith("You owe Sunil")]
        self.assertEqual(len(mine), 1, lines)
        self.assertIn("zorgblat steaming tea on the slate", mine[0])

    def test_a_catalogue_purchase_on_the_slate_uses_the_stalls_word(self):
        st, lines = self.slate("a cup of chai, hot")
        (o,) = st["owed"]
        self.assertIs(o["slate"], True)
        mine = [l for l in lines if l.startswith("You owe Sunil")]
        self.assertEqual(len(mine), 1, lines)
        self.assertNotIn("hot", mine[0])
        self.assertIn("chai, a cup on the slate", mine[0])


class ApartTest(unittest.TestCase):
    def test_nothing_in_world_imports_the_desk(self):
        for path in sorted((REPO / "world").glob("*.py")):
            if path.name == "page.py":
                continue
            text = path.read_text(encoding="utf-8")
            self.assertNotRegex(text, r"(?m)^\s*(from\s+(\.|world\.?)\s*import\s+[^\n]*\bpage\b|from\s+(\.|world\.)page\b|import\s+world\.page\b)", path.name)

    def test_the_engine_runs_a_day_without_it(self):
        code = (
            "import os, sys, json\n"
            f"sys.path.insert(0, {str(REPO)!r}); sys.path.insert(0, {str(REPO / 'tests')!r})\n"
            "os.environ['HEGEL_ENV'] = os.devnull\n"
            "import world.engine, world.world, world.contract, world.mind\n"
            "early = 'world.page' in sys.modules\n"
            "from datetime import date\n"
            "from test_world import Sandbox\n"
            "box = Sandbox()\n"
            "try:\n"
            "    box.run_day(date(2026, 10, 3))\n"
            "finally:\n"
            "    box.close()\n"
            "print(json.dumps([early, 'world.page' in sys.modules]))\n"
        )
        done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=str(REPO))
        self.assertEqual(done.returncode, 0, done.stderr[-2000:])
        self.assertEqual(json.loads(done.stdout.strip().splitlines()[-1]), [False, False])


if __name__ == "__main__":
    unittest.main()
