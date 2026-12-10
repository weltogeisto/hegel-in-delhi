"""tools/essay5_read.py: Training 5's reading of the adapter: even form, sheets, seals, score, particulars, copies, verdict."""
import json
import tempfile
import unittest
from pathlib import Path

from tools import essay5_read as er
from tools import voice4

WORK = "reformbill"
PIDS = ["p1", "p2", "p3", "p4"]


def put(path, rows):
    Path(path).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def german(tag, n=30):
    return " ".join(f"{tag}{i}" for i in range(n)) + "."


def folder_of(td, arms=("P0", "T5@0.5", "T5@1"), adapter_german=None):
    f = Path(td) / "F"
    f.mkdir()
    put(f / "PASSAGES.jsonl", [{"id": p, "work": WORK, "title": "Reformbill Essay", "head": "On Reform", "first": True, "text": german(p), "words": 30, "set": "train"} for p in PIDS])
    put(f / "CARDS.jsonl", [{"id": p, "work": WORK, "title": "Reformbill Essay", "head": "On Reform", "first": True, "set": "train", "words": 30,
                             "card": f"- The Commons met on 3 March\n- Lord Russell spoke for {p}"} for p in PIDS])
    put(f / f"REPLIES-instrument-{WORK}.jsonl", [{"id": f"real|{p}", "reply": f"The Commons met on 3 March and Lord Russell spoke for {p}."} for p in PIDS]
        + [{"id": f"essay|P0|{p}", "reply": german("zz")} for p in PIDS])
    put(f / f"REPLIES-translate-P0-{WORK}.jsonl", [{"id": f"english|P0|{p}", "reply": f"The Commons met on 3 March, and Lord Russell spoke for {p}. Then 7 members left."} for p in PIDS])
    ad = [a for a in arms if a != "P0"]
    if ad:
        put(f / f"REPLIES-translate-adapter-{WORK}.jsonl", [{"id": f"english|{a}|{p}", "reply": f"The Commons met on 3 March and Lord Russell spoke for {p}, with Lord Grey, 40 peers and 9 clerks."}
                                                           for a in ad for p in PIDS])
    put(f / "TRAIN.jsonl", [{"id": "t1", "prompt": "x", "target": german("tr", 40)}])
    put(f / f"REPLIES-adapter-{WORK}.jsonl", adapter_german or [{"id": f"essay|{a}|{p}", "reply": german("own", 30)} for a in ad for p in PIDS])
    return f


class EvenFormTest(unittest.TestCase):
    def test_a_normal_paragraph_passes_unchanged(self):
        t = "The Commons met on 3 March. Lord Russell spoke, and the House heard him out."
        self.assertEqual(er.even_form(t), t)
        self.assertEqual(er.even_steps(t)[1], set())

    def test_lines_are_joined(self):
        out, ch = er.even_steps("First sentence here.\n\nSecond sentence there.")
        self.assertEqual(out, "First sentence here. Second sentence there.")
        self.assertIn("join", ch)

    def test_markdown_marks_go(self):
        out, ch = er.even_steps("# A **bold** claim and *this* and _that_ stand.\n- And a point.")
        self.assertEqual(out, "A bold claim and this and that stand. And a point.")
        self.assertIn("markdown", ch)
        self.assertEqual(er.even_form("The snake_case name stays."), "The snake_case name stays.")

    def test_a_leading_heading_goes(self):
        out, ch = er.even_steps("On the Reform Bill\nThe House met. It rose.")
        self.assertEqual(out, "The House met. It rose.")
        self.assertIn("heading", ch)
        self.assertEqual(er.even_form("Short line with a stop.\nThen more words follow here."), "Short line with a stop. Then more words follow here.")
        self.assertEqual(er.even_form("One two three four five six seven eight nine ten eleven twelve thirteen\nThen it ends."),
                         "One two three four five six seven eight nine ten eleven twelve thirteen Then it ends.")

    def test_bracketed_notes_go(self):
        for note in ("[...]", "[The piece goes on.]", "[…]", "[a note of seven words, no more]"):
            out, ch = er.even_steps(f"The House met. {note} It rose.")
            self.assertEqual(out, "The House met. It rose.", note)
            self.assertIn("brackets", ch)
        long = "[one two three four five six seven eight nine]"
        self.assertIn(long, er.even_form(f"The House met {long} and rose."))

    def test_wrapping_quotes_go_but_inner_ones_stay(self):
        self.assertEqual(er.even_form('"The House met. It rose."'), "The House met. It rose.")
        self.assertEqual(er.even_form("„Das Haus tagte. Es ging.“"), "Das Haus tagte. Es ging.")
        inner = '"Yes," he said. "No."'
        self.assertEqual(er.even_form(inner), inner)

    def test_a_cut_reply_is_cut_back_to_a_sentence_end(self):
        out, ch = er.even_steps("The House met. It rose and then the spea")
        self.assertEqual(out, "The House met.")
        self.assertIn("cut", ch)
        self.assertEqual(er.even_form('He said "stop." Then more'), 'He said "stop."')
        self.assertEqual(er.even_form("No end at all"), "No end at all")
        self.assertEqual(er.even_form("Is it so? Yes!)"), "Is it so? Yes!)")

    def test_the_first_letter_is_capitalised(self):
        out, ch = er.even_steps("the House met.")
        self.assertEqual(out, "The House met.")
        self.assertIn("capital", ch)


class NewcombeTest(unittest.TestCase):
    def test_the_published_example(self):
        """Newcombe 1998, Table II: 56/70 against 48/80 gives 0.2000, method 10 interval (0.0524, 0.3339).
        (The brief quoted 0.1750 and 0.2915; 0.1750 is 56/70 against 50/80, whose interval is (0.0290, 0.3088).)"""
        d, lo, hi = er.newcombe(56, 70, 48, 80)
        self.assertAlmostEqual(d, 0.2, places=4)
        self.assertAlmostEqual(lo, 0.0524, places=4)
        self.assertAlmostEqual(hi, 0.3339, places=4)
        d, lo, hi = er.newcombe(56, 70, 50, 80)
        self.assertAlmostEqual(d, 0.175, places=4)
        self.assertAlmostEqual(lo, 0.0290, places=4)


class SheetsTest(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.addCleanup(self.td.cleanup)
        self.root = Path(self.td.name)
        self.f = folder_of(self.root)

    def make(self, name):
        keys, out = self.root / name / "keys", self.root / name / "out"
        res = er.cmd_sheets(self.f, WORK, keys, out)
        if name != "a":
            er.cmd_packet(out, keys, self.root / name / "pk")
        return keys, out, res

    def test_english_is_the_measured_passages_and_the_arms_that_have_it(self):
        real, made = er.english(self.f, WORK)
        self.assertEqual(sorted(real), PIDS)
        self.assertEqual(list(made), ["P0", "T5@0.5", "T5@1"])
        (self.f / f"REPLIES-translate-adapter-{WORK}.jsonl").unlink()
        self.assertEqual(list(er.english(self.f, WORK)[1]), ["P0"])

    def test_sheets_are_deterministic_for_a_fixed_salt_and_show_nothing(self):
        keys, out, res = self.make("a")
        self.assertEqual(res["sheets"], sorted(["P0-even", "P0-mirror-even", "T5@0.5-even", "T5@0.5-mirror-even", "T5@1-even", "T5@1-mirror-even"]))
        first = {p.name: p.read_bytes() for p in out.iterdir()}
        er.cmd_sheets(self.f, WORK, keys, out)
        self.assertEqual(first, {p.name: p.read_bytes() for p in out.iterdir()})
        packet = json.loads((out / "PACKET.json").read_text())
        self.assertEqual(packet["sheets"]["P0-even"]["sheet_sha256"], er.sha((out / "SHEET-P0-even.jsonl").read_bytes()))
        self.assertEqual(packet["sheets"]["P0-even"]["key_sha256"], er.sha((keys / "KEY-P0-even.json").read_bytes()))
        key, mkey = (json.loads((keys / f"KEY-P0{m}-even.json").read_text()) for m in ("", "-mirror"))
        for pid, k in key.items():
            self.assertNotIn(k["card"], pid)
        by_card = {k["card"]: k["real"] for k in key.values()}
        self.assertTrue(all(by_card[k["card"]] != k["real"] for k in mkey.values()))           # the mirror turns every pair round
        for p in out.glob("SHEET-*.jsonl"):
            self.assertTrue(all(sorted(r) == ["X", "Y", "pair"] for r in voice4.rows(p)))
        self.assertNotIn("real", (out / "PACKET.json").read_text().replace("\"work\"", ""))
        counts = json.loads((out / "EVEN-COUNTS.json").read_text())
        self.assertEqual(counts["P0"]["real"]["texts"], 4)
        self.assertEqual(counts["P0"]["arm"]["join"], 0)
        self.assertTrue(all(isinstance(v, int) for v in counts["P0"]["arm"].values()))

    def test_another_salt_gives_other_pair_ids(self):
        _, a, _ = self.make("a")
        _, b, _ = self.make("b")
        self.assertNotEqual(voice4.rows(a / "SHEET-P0-even.jsonl"), voice4.rows(b / "SHEET-P0-even.jsonl"))

    def test_keys_inside_the_repository_are_refused(self):
        with self.assertRaises(ValueError):
            er.cmd_sheets(self.f, WORK, er.REPO / "keys-must-not-exist", self.root / "out")
        self.assertFalse((er.REPO / "keys-must-not-exist").exists())

    def test_an_arm_without_all_its_english_is_refused(self):
        rows = voice4.rows(self.f / f"REPLIES-translate-adapter-{WORK}.jsonl")[1:]
        put(self.f / f"REPLIES-translate-adapter-{WORK}.jsonl", rows)
        with self.assertRaises(ValueError):
            self.make("c")

    def test_the_reader_instructions_change_the_texts_and_nothing_else(self):
        keys, out, _ = self.make("d")
        res = er.cmd_packet(out, keys, self.root / "d" / "packet")
        self.assertEqual(sorted(res), [f"r{i}" for i in range(1, 7)])
        prompt = (self.root / "d" / "packet" / "r1" / "PROMPT.md").read_text()
        self.assertIn("an essay that G. W. F. Hegel published in 1831", prompt)
        self.assertIn("its occasion, and the claims, facts and names it reports", prompt)
        self.assertIn("**For each pair: which text is Hegel's own, X or Y?**", prompt)
        self.assertNotIn("letter", prompt)
        self.assertIn("a passage of a letter", voice4.READER)                                   # voice4's own text is untouched
        self.assertEqual(sorted(json.loads((keys / "PACKET-KEY.json").read_text()).values()), sorted(f"{a}{m}-even" for a in ("P0", "T5@0.5", "T5@1") for m in ("", "-mirror")))

    def ballots(self, keys, packet, per_sheet):
        """Ballot files <family>-<label>.jsonl; per_sheet(arm, k) says whether the reader is right."""
        labels = json.loads((keys / "PACKET-KEY.json").read_text())
        files = {}
        for label, name in labels.items():
            key = json.loads((keys / f"KEY-{name}.json").read_text())
            rows = [{"pair": pid, "real": k["real"] if per_sheet(k["arm"], pid) else ("Y" if k["real"] == "X" else "X")} for pid, k in key.items()]
            files[label] = rows
        return files

    def test_seal_refuses_a_change_and_score_reads_only_sealed_ballots(self):
        keys, out, _ = self.make("e")
        files = self.ballots(keys, out, lambda arm, pid: arm == "P0")
        paths = []
        for label, rows in files.items():
            p = self.root / f"claude-{label}.jsonl"
            put(p, rows)
            paths.append(p)
        with self.assertRaises(ValueError):                                                         # not sealed
            er.cmd_score(out, keys, {"claude": paths})
        er.cmd_seal(out, paths)
        er.cmd_seal(out, paths)                                                                     # the same hash again is fine
        res = er.cmd_score(out, keys, {"claude": paths})["claude"]
        self.assertEqual(res["arms"]["P0"]["accuracy"], 1.0)
        self.assertEqual(res["arms"]["T5@1"]["accuracy"], 0.0)
        v = res["voice"]["T5@1"]
        self.assertAlmostEqual(v["d"], 1.0)
        self.assertTrue(v["passes"] and v["interval"][0] > 0)
        self.assertTrue((out / "PAIRS-SCORE.json").exists())
        rows0 = voice4.rows(paths[0])                                                               # change one answer, whatever it was
        rows0[0]["real"] = "Y" if rows0[0]["real"] == "X" else "X"
        put(paths[0], rows0)
        with self.assertRaises(ValueError):
            er.cmd_seal(out, paths)
        with self.assertRaises(ValueError):
            er.cmd_score(out, keys, {"claude": paths})

    def test_the_voice_bar_needs_fifteen_points_and_an_interval_clear_of_zero(self):
        keys, out, _ = self.make("g")
        paths = []
        for label, rows in self.ballots(keys, out, lambda arm, pid: True).items():          # every reader right everywhere: d = 0
            p = self.root / f"neon-{label}.jsonl"
            put(p, rows)
            paths.append(p)
        er.cmd_seal(out, paths)
        res = er.cmd_score(out, keys, {"neon": paths})["neon"]["voice"]
        self.assertEqual(res["T5@0.5"]["d"], 0.0)
        self.assertFalse(res["T5@0.5"]["passes"])


class ParticularsCopiesVerdictTest(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.addCleanup(self.td.cleanup)
        self.root = Path(self.td.name)
        self.f = folder_of(self.root)
        self.out = self.root / "out"

    def test_particulars_and_the_facts_bar(self):
        t = er.cmd_particulars(self.f, WORK, self.out)
        self.assertEqual(t["real"], {"passages": 4, "per_passage": 0.0, "with_any": 0})
        self.assertEqual(t["P0"]["per_passage"], 1.0)                                          # "7" is in no card
        self.assertEqual(t["T5@1"]["per_passage"], 3.0)                                        # 40, 9 and Grey
        rows = voice4.rows(self.out / "PARTICULARS.jsonl")
        self.assertEqual(len(rows), 16)
        self.assertEqual(t["facts_bar"]["T5@1"]["limit"], 1.25)
        self.assertFalse(t["facts_bar"]["T5@1"]["passes"])
        # the same English as P0's: within the bar
        put(self.f / f"REPLIES-translate-adapter-{WORK}.jsonl", [{"id": f"english|{a}|{p}", "reply": f"The Commons met on 3 March, and Lord Russell spoke for {p}. Then 7 members left."}
                                                                for a in ("T5@0.5", "T5@1") for p in PIDS])
        t = er.cmd_particulars(self.f, WORK, self.out)
        self.assertTrue(t["facts_bar"]["T5@0.5"]["passes"] and t["facts_bar"]["T5@1"]["passes"])

    def test_the_card_head_and_title_count_as_the_reference(self):
        put(self.f / f"REPLIES-translate-adapter-{WORK}.jsonl", [{"id": f"english|T5@1|{p}", "reply": "Reformbill Essay on Reform met on 3 March, and Lord Russell spoke for " + p + ". Then 7 members left."} for p in PIDS])
        t = er.cmd_particulars(self.f, WORK, self.out)
        self.assertEqual(t["T5@1"]["per_passage"], 1.0)

    def test_copies_count_passages_with_a_shared_run_and_keep_the_text_out(self):
        shared = " ".join(f"tr{i}" for i in range(5, 17)) + " ende."                                  # 12 words in a row of the training target
        rep = [{"id": "essay|T5@0.5|p1", "reply": german("own")}, {"id": "essay|T5@0.5|p2", "reply": "Anfang " + shared},
               {"id": "essay|T5@1|p1", "reply": german("own")}, {"id": "essay|T5@1|p2", "reply": " ".join(f"tr{i}" for i in range(5, 16))}]   # 11 words: no run
        put(self.f / f"REPLIES-adapter-{WORK}.jsonl", rep)
        res = er.cmd_copies(self.f, WORK, self.out)
        self.assertEqual(res["T5@0.5"], {"passages": 2, "with_shared_run": 1, "ids": ["p2"], "run": 12, "passes": False})
        self.assertTrue(res["T5@1"]["passes"] and res["T5@1"]["ids"] == [])
        self.assertNotIn("tr5", (self.out / "COPIES.json").read_text())

    def test_the_verdict_names_the_smaller_scale_that_meets_every_bar(self):
        out = self.out
        out.mkdir()

        def pairs(a, b):
            return {fam: {"arms": {}, "voice": {"T5@0.5": {"passes": a}, "T5@1": {"passes": b}}} for fam in ("claude", "neon")}
        facts = {"facts_bar": {"T5@0.5": {"passes": True}, "T5@1": {"passes": True}}}
        copies = {"T5@0.5": {"passes": True}, "T5@1": {"passes": True}}
        for name, obj in (("PAIRS-SCORE.json", pairs(True, True)), ("PARTICULARS.json", facts), ("COPIES.json", copies)):
            (out / name).write_text(json.dumps(obj))
        v = er.cmd_verdict(out)
        self.assertEqual(v["dose"], "T5@0.5")
        self.assertTrue((out / "VERDICT.json").exists())
        (out / "COPIES.json").write_text(json.dumps({"T5@0.5": {"passes": False}, "T5@1": {"passes": True}}))
        self.assertEqual(er.cmd_verdict(out)["dose"], "T5@1")
        p = pairs(True, True)
        p["neon"]["voice"]["T5@1"]["passes"] = False                                             # every family that read must agree
        (out / "PAIRS-SCORE.json").write_text(json.dumps(p))
        v = er.cmd_verdict(out)
        self.assertIsNone(v["dose"])
        self.assertIn("stays off", v["statement"])
        self.assertFalse(v["arms"]["T5@1"]["bars"]["voice"])

    def test_a_bar_not_measured_does_not_count_as_met(self):
        self.out.mkdir()
        (self.out / "COPIES.json").write_text(json.dumps({"T5@1": {"passes": True}}))
        v = er.cmd_verdict(self.out)
        self.assertIsNone(v["dose"])
        self.assertIsNone(v["arms"]["T5@1"]["bars"]["voice"])


if __name__ == "__main__":
    unittest.main()
