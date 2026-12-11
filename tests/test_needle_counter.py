"""tools/needle_counter.py: Spearman with ties, and the counter qualification end to end on a tiny made-up arm set. Nothing here
reads a real reply, calls a model or opens a port."""
import contextlib
import io
import json
import math
import random
import shutil
import tempfile
import unittest
from pathlib import Path

from tools import needle, needle_counter


def put(path, items):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("".join(json.dumps(r) + "\n" for r in items), encoding="utf-8")
    return Path(path)


def writing(text):
    return json.dumps({"title": "On the matter", "kind": "essay", "to": None, "continues": False, "text": text})


class SpearmanTest(unittest.TestCase):
    def test_tied_values_share_the_mean_of_their_ranks(self):
        self.assertEqual(needle_counter.ranks([10, 20, 20, 30]), [1, 2.5, 2.5, 4])
        self.assertEqual(needle_counter.ranks([3, 1, 3, 3]), [3, 1, 3, 3])
        self.assertEqual(needle_counter.ranks([]), [])

    def test_rho_with_ties_is_pearson_on_the_average_ranks(self):
        # ranks (1, 2.5, 2.5, 4) against (1, 3, 2, 4): 4.5 / sqrt(4.5 * 5) = 3 / sqrt(10)
        self.assertAlmostEqual(needle_counter.spearman([1, 2, 2, 3], [1, 3, 2, 4]), 3 / math.sqrt(10), places=12)
        # ties on both sides, in the same places: the ranks agree
        self.assertAlmostEqual(needle_counter.spearman([0, 0.5, 1, 1, 3], [0.05, 0.1, 0.2, 0.2, 0.4]), 1.0, places=12)
        # ties on one side only: ranks (1, 2, 3, 4, 5) against (1, 2, 3.5, 3.5, 5)
        self.assertAlmostEqual(needle_counter.spearman([0, 0.5, 1, 1.5, 3], [0.05, 0.1, 0.2, 0.2, 0.4]), 9.5 / math.sqrt(95), places=12)

    def test_without_ties_it_is_the_textbook_formula(self):
        rnd = random.Random(7)
        for _ in range(20):
            xs = rnd.sample(range(100), 12)
            ys = rnd.sample(range(100), 12)
            rx, ry = needle_counter.ranks(xs), needle_counter.ranks(ys)
            d2 = sum((a - b) ** 2 for a, b in zip(rx, ry))
            self.assertAlmostEqual(needle_counter.spearman(xs, ys), 1 - 6 * d2 / (12 * (12 ** 2 - 1)), places=12)

    def test_edges(self):
        self.assertEqual(needle_counter.spearman([1, 2, 3], [7, 8, 9]), 1.0)
        self.assertEqual(needle_counter.spearman([1, 2, 3], [9, 8, 7]), -1.0)
        self.assertIsNone(needle_counter.spearman([1, 1, 1], [1, 2, 3]))      # one side has a single value
        self.assertIsNone(needle_counter.spearman([5], [1]))
        with self.assertRaises(ValueError):
            needle_counter.spearman([1, 2], [1])


class EndToEndTest(unittest.TestCase):
    """Five made-up arms on two briefs. P's call holds only the headline, as A's did, but its readers saw the text; Q and R hold the
    text; F answers Q's messages; X has a reply that is no piece. T is listed and has no replies."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        d = self.dir / "arms"
        self.corpus = put(self.dir / "corpus.jsonl", [{"text": "I went with Schelling to Jena, and later to Berlin."}])
        briefs = [{"id": "b1", "headline": "Tariffs rise in Delhi"}, {"id": "b2", "headline": "Rain floods the Yamuna"}]
        texts = {"b1": {"title": "Tariff", "text": "A tariff is a tax on imports. In 1930 the senators Smoot and Hawley raised them."},
                 "b2": {"title": "Yamuna", "text": "The river rises in the mountains and passes the city."}}
        (d).mkdir(parents=True)
        (d / "BRIEFS.json").write_text(json.dumps(briefs), encoding="utf-8")
        (d / "TEXTS.json").write_text(json.dumps(texts), encoding="utf-8")

        def request(arm, b, with_text):
            user = briefs[int(b[1]) - 1]["headline"] + ("\n" + texts[b]["text"] if with_text else "")
            return {"id": f"{arm}|{b}", "messages": [{"role": "system", "content": "You are Hegel, and you write."},
                                                     {"role": "user", "content": user}]}

        put(d / "REQUESTS-x.jsonl", [request(a, b, a != "P") for a in ("P", "Q", "R", "X") for b in ("b1", "b2")])
        replies = {
            "P|b1": "I read that in 1930 the senators Smoot and Hawley raised the tariff, as my friend Schelling foresaw.",  # 0 (3 on the call alone)
            "P|b2": "The river rises and the city waits for it.",                                                   # 0
            "Q|b1": "I read of the tariff and thought of my old friend Fichte and the year 1848.",                  # fichte, 1848
            "Q|b2": "The river, as old Herodotus says, floods.",                                                     # herodotus
            "R|b1": "Then came Napoleon and Fichte in 1806 and 1848.",                                              # napoleon, fichte, 1806, 1848
            "R|b2": "My friend Goethe wrote 12 letters about it.",                                                   # goethe, 12
            "F|b1": "The tariff is the confession of the state, as my friend Schelling knew.",                       # 0: Schelling is his
            "F|b2": "The river floods, and so said Herodotus.",                                                      # herodotus
            "X|b2": "I counted 7 boats on the river.",                                                               # 7
        }
        rows = [{"id": k, "reply": writing(v)} for k, v in replies.items()] + [{"id": "X|b1", "reply": "not a writing object at all"}]
        put(d / "REPLIES-x.jsonl", rows)
        put(d / "SHEET-1.jsonl", [{"pair": "p1", "headline": "Rain floods the Yamuna", "about": "Yamuna", "text": "...",
                                   "his_books": [{"from": "Philosophy of History", "text": "Herodotus tells of the Nile."}], "X": "", "Y": ""}])

        def arm(name, invented, shown, **kw):
            e = {"arm": name, "comparable": True, "core": name != "X", "invented": invented, "shown": shown, "doc_share": round(invented / shown, 2),
                 "source": f"made up for {name}", "replies": [str(d / "REPLIES-x.jsonl")], "requests": [str(d / "REQUESTS-x.jsonl")],
                 "briefs": str(d / "BRIEFS.json"), "texts": str(d / "TEXTS.json"), "sheets": [str(d / "SHEET-1.jsonl")], "expected_pieces": 2}
            e.update(kw)
            return e

        self.arms = {"corpus": [str(self.corpus)], "arms": [
            arm("P", 1, 20, call_holds_text=False), arm("F", 2, 20, request_arm="Q"), arm("X", 4, 20, expected_pieces=1),
            arm("Q", 4, 20), arm("R", 8, 20), arm("P again", 3, 20, reply_arm="P", comparable=False, why_excluded="a re-read"),
            {"arm": "T", "comparable": False, "recorded_value": 0.9, "why_excluded": "a different measure"}]}
        self.arms_path = self.dir / "ARMS-in.json"
        self.arms_path.write_text(json.dumps(self.arms), encoding="utf-8")
        self.out = self.dir / "out"

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_the_counter_ranks_the_made_up_arms_and_records_what_it_read(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(needle_counter.main(["--arms", str(self.arms_path), "--out", str(self.out)]), 0)
        res = json.loads((self.out / "COUNTER.json").read_text(encoding="utf-8"))
        by = {r["arm"]: r for r in res["table"]}
        # call + material: P 0, F 0.5, X 1 (one piece), Q 1.5, R 3; shares 0.05, 0.10, 0.20, 0.20, 0.40 (X and Q tie)
        self.assertEqual({a: by[a]["counter_per_piece"] for a in "PFXQR"}, {"P": 0.0, "F": 0.5, "X": 1.0, "Q": 1.5, "R": 3.0})
        # the declared test is the plan's own arms; X is comparable but not one of them
        self.assertEqual(res["n"], 4)
        self.assertEqual(res["rho"], 1.0)
        self.assertEqual(res["bar"], 0.7)
        self.assertTrue(res["passed"])
        self.assertEqual(res["result"], "pass")
        self.assertEqual(sorted(res["arms_ranked"]), ["F", "P", "Q", "R"])
        self.assertEqual(res["sensitivity"]["all_comparable_arms"]["n"], 5)
        self.assertAlmostEqual(res["sensitivity"]["all_comparable_arms"]["rho"], round(9.5 / math.sqrt(95), 4))
        self.assertTrue(res["caveats"])
        # the call alone lets P's material particulars through (1930, smoot, hawley); his books let Herodotus off on b2
        self.assertEqual(by["P"]["counter"]["call"]["per_piece"], 1.5)
        self.assertEqual(by["Q"]["counter"]["call+material+books"]["per_piece"], 1.0)
        self.assertEqual(by["P"]["share_with_any"], 0.0)
        self.assertEqual(by["R"]["share_with_any"], 1.0)
        # X: one reply is no piece; F was joined to Q's requests; the re-read and T are shown and not ranked
        self.assertEqual(by["X"]["not_pieces"], ["X|b1"])
        self.assertEqual(by["X"]["pieces"], 1)
        self.assertTrue(by["X"]["pieces_as_expected"])
        self.assertEqual(by["F"]["request_arm"], "Q")
        self.assertFalse(by["P again"]["included"])
        self.assertEqual(by["P again"]["counter_per_piece"], 0.0)
        self.assertFalse(by["T"]["included"])
        self.assertEqual(by["T"]["why_excluded"], "a different measure")
        # the name list is his corpus's, made by needle's own helpers, and every input is hashed
        names = needle.read_names(self.out / "NAMES.txt")
        self.assertEqual(names, needle.corpus_names(needle.corpus_texts([self.corpus])))
        self.assertEqual(names, ["berlin", "jena", "schelling"])
        self.assertEqual(res["names"]["sha256"], needle.sha(self.out / "NAMES.txt"))
        self.assertEqual(res["names"]["corpus"], [{"path": str(self.corpus), "sha256": needle.sha(self.corpus)}])
        self.assertNotIn(b"\r\n", (self.out / "NAMES.txt").read_bytes())
        for f in ("REPLIES-x.jsonl", "REQUESTS-x.jsonl", "BRIEFS.json", "TEXTS.json", "SHEET-1.jsonl"):
            self.assertEqual(res["inputs"][str(self.dir / "arms" / f)], needle.sha(self.dir / "arms" / f))
        self.assertEqual(res["arms_file"]["sha256"], needle.sha(self.arms_path))
        self.assertEqual((self.out / "ARMS.json").read_bytes(), self.arms_path.read_bytes())
        self.assertEqual(res["command"]["args"], ["--arms", str(self.arms_path), "--out", str(self.out)])
        self.assertIn("tools/needle_counter.py", res["code"])
        pieces = needle.rows(self.out / "PIECES.jsonl")
        self.assertEqual(len(pieces), 9)                                          # the ranked arms' pieces only
        self.assertEqual(res["outputs"]["PIECES.jsonl"], needle.sha(self.out / "PIECES.jsonl"))
        r1 = next(p for p in pieces if p["id"] == "R|b1")
        self.assertEqual(r1["particulars"]["numbers"], ["1806", "1848"])
        self.assertEqual(r1["particulars"]["names"], ["fichte", "napoleon"])
        self.assertEqual(by["R"]["by_kind"], {"numbers": 1.5, "names": 1.5, "dates": 0.0, "titles": 0.0})
        self.assertEqual(res["post_hoc_by_kind"]["names_only"]["n"], 5)
        self.assertIsNone(res["post_hoc_by_kind"]["dates_only"]["rho"])          # no arm has a date: one value, no rho

    def test_a_counter_that_ranks_against_the_shares_fails(self):
        for e in self.arms["arms"]:
            if e.get("shown"):
                e["invented"] = {"P": 8, "F": 4, "X": 3, "Q": 2, "R": 1}.get(e["arm"], e["invented"])
        self.arms_path.write_text(json.dumps(self.arms), encoding="utf-8")
        res = needle_counter.run(self.arms_path, self.out)
        self.assertLess(res["rho"], 0)
        self.assertFalse(res["passed"])
        self.assertEqual(res["result"], "fail")

    def test_a_given_name_list_is_used_instead_of_the_corpus(self):
        names = self.dir / "names.txt"
        names.write_text("fichte\nherodotus\n", encoding="utf-8")
        res = needle_counter.run(self.arms_path, self.out, names_path=names)
        by = {r["arm"]: r for r in res["table"]}
        self.assertEqual(by["Q"]["counter_per_piece"], 0.5)                     # only 1848 is left
        self.assertEqual(by["P"]["counter_per_piece"], 0.5)                     # schelling is no longer on the list
        self.assertEqual(res["names"]["sha256"], needle.sha(names))


if __name__ == "__main__":
    unittest.main()
