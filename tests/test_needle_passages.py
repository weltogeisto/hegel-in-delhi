import json
import tempfile
import unittest
from pathlib import Path

from tools import needle_passages as np

REPO = Path(__file__).resolve().parents[1]


def para(n, word="thought"):
    return " ".join([word] * n) + "."


class CutTest(unittest.TestCase):
    def test_whole_paragraphs_between_the_bounds(self):
        paras = [(para(100), False), (para(100), False), (para(150), False), (para(60), False)]
        out = np.cut(paras)
        self.assertEqual([np.words(t) for t, _ in out], [200, 210])
        for t, _ in out:
            self.assertTrue(t.endswith("."))

    def test_a_short_run_is_dropped(self):
        self.assertEqual(np.cut([(para(120), False)]), [])

    def test_a_long_paragraph_is_cut_at_sentence_ends(self):
        sentence = "The spirit returns into itself and knows what it is in its other. "
        long = (sentence * 60).strip()                  # 12 words a sentence, 720 words
        out = np.cut([(long, False)])
        self.assertTrue(out)
        for t, _ in out:
            self.assertTrue(np.LO <= np.words(t) <= np.HI)
            self.assertTrue(t.endswith("other."))

    def test_dyde_closes_a_passage_where_the_pen_changes(self):
        paras = [(para(190), False), (para(100, "note"), True), (para(100, "note"), True)]
        out = np.cut(paras, dyde=True)
        self.assertEqual([(np.words(t), s) for t, s in out], [(190, 0.0), (200, 1.0)])

    def test_segments_follow_headings_and_dydes_notes(self):
        text = ("# Morality\n\n## Purpose\n\n§ 105. The moral standpoint.\n\nNote. — A remark.\n\nIt goes on.\n\n"
                "Addition. — Spoken.\n\n§ 106. Again the text.")
        segs = np.segments(text, dyde=True)
        self.assertEqual([h for h, _ in segs], ["Morality, Purpose"])
        self.assertEqual([o for _, o in segs[0][1]], [False, True, True, True, False])

    def test_front_matter_is_refused(self):
        with self.assertRaises(ValueError):
            np.segments("# Translator's Preface\n\nSome words.")


class ParticularsTest(unittest.TestCase):
    known = {"spirit", "the", "state", "it", "this"}

    def test_concepts_are_not_names_and_a_first_word_can_be(self):
        p = np.particulars("Spirit knows itself. Plato said it. The State is.", self.known)
        self.assertEqual(p["names"], ["Plato"])

    def test_figures_years_and_titles(self):
        p = np.particulars('In 1806 he wrote "Phenomenology" in 3 parts.', self.known)
        self.assertIn("1806", p["years"])
        self.assertIn("3", p["numbers"])
        self.assertTrue(p["titles"])

    def test_debris(self):
        self.assertEqual(np.debris("A clean line — with “quotes”, §5 and 3/4."), [])
        self.assertEqual(np.debris("A ■ spoiled { line"), ["{", "■"])


class ExcludeTest(unittest.TestCase):
    def test_the_manifest_records_its_files_and_refuses_a_change(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "held.txt"
            src.write_text("one two three four five six seven eight nine ten eleven twelve thirteen\n\nAnother block.\n", encoding="utf-8")
            out = Path(d) / "EXCLUDE.json"
            digest = np.build_exclude([{"what": "held", "path": str(src), "rule": "run12"}], out)
            self.assertEqual((Path(str(out) + ".sha256")).read_text().strip(), digest)
            entries, got = np.load_exclude(out)
            self.assertEqual(got, digest)
            src.write_text("changed", encoding="utf-8")
            with self.assertRaises(ValueError):
                np.load_exclude(out)

    def test_a_passage_quoted_in_an_earlier_test_is_marked(self):
        text = " ".join(f"word{i}" for i in range(200)) + "."
        other = " ".join(f"other{i}" for i in range(200)) + "."
        rows = [{"id": "a:0", "sha256": np.sha(text), "text": text, "excluded": []},
                {"id": "a:1", "sha256": np.sha(other), "text": other, "excluded": []}]
        with tempfile.TemporaryDirectory() as d:
            held = Path(d) / "sheet.jsonl"            # quoted inside JSON, with an escape, as the sheets of a test hold it
            held.write_text(json.dumps({"pair": ["“" + " ".join(f"word{i}" for i in range(50, 70)) + "”", "x"]}) + "\n",
                            encoding="utf-8")
            whole = Path(d) / "whole.txt"
            whole.write_text("intro\n\n" + other + "\n", encoding="utf-8")
            out = Path(d) / "EXCLUDE.json"
            np.build_exclude([{"what": "sheet", "path": str(held), "rule": "run12"},
                              {"what": "whole", "path": str(whole), "rule": "sha"}], out)
            entries, _ = np.load_exclude(out)
            np.apply_exclude(rows, entries)
        self.assertEqual(rows[0]["excluded"], ["sheet"])
        self.assertEqual(rows[1]["excluded"], ["whole"])

    def test_skip_leaves_the_models_inputs_out(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "contexts").mkdir()
            (Path(d) / "contexts" / "c.json").write_text("{}", encoding="utf-8")
            (Path(d) / "SHEET.jsonl").write_text("{}\n", encoding="utf-8")
            out = Path(d) / "out" / "EXCLUDE.json"
            out.parent.mkdir()
            np.build_exclude([{"what": "t", "path": d, "rule": "run12", "skip": ["/contexts/"]}], out)
            files = [f["path"] for f in json.loads(out.read_text(encoding="utf-8"))["entries"][0]["files"]]
        self.assertEqual([Path(f).name for f in files], ["SHEET.jsonl"])

    def test_the_repositorys_list_of_earlier_tests_holds(self):
        sources = json.loads((REPO / "tools/needle_exclude_sources.json").read_text(encoding="utf-8"))
        self.assertEqual(len({s["what"] for s in sources}), len(sources))
        for s in sources:
            self.assertIn(s["rule"], ("sha", "run12"))
            self.assertTrue((REPO / s["path"]).exists(), s["path"])

    def test_an_unknown_rule_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                np.build_exclude([{"what": "x", "path": d, "rule": "maybe"}], Path(d) / "E.json")


class ShelfTest(unittest.TestCase):
    """The real run over his English books."""

    @classmethod
    def setUpClass(cls):
        cls.rows, cls.summary = np.make()

    def test_only_the_english_books_and_not_the_waiting_volumes(self):
        self.assertEqual(set(r["source"] for r in self.rows), set(np.SOURCES))
        self.assertFalse(set(np.WAITING) & set(self.summary["sources"]))

    def test_bounds_ids_and_hashes(self):
        ids = [r["id"] for r in self.rows]
        self.assertEqual(len(ids), len(set(ids)))
        for r in self.rows:
            self.assertTrue(np.LO <= r["words"] <= np.HI, r["id"])
            self.assertEqual(r["sha256"], np.sha(r["text"]))
            self.assertEqual(r["words"], np.words(r["text"]))

    def test_the_pens(self):
        for r in self.rows:
            if r["source"] in np.OCCASIONAL:
                self.assertEqual(r["pen"], "occasional")
            elif r["source"] == "dyde-right":
                self.assertEqual(r["pen"], "occasional" if r["occasional_share"] >= 0.5 else "systematic")
            else:
                self.assertEqual(r["pen"], "systematic")
        self.assertTrue(any(r["pen"] == "occasional" for r in self.rows if r["source"] == "dyde-right"))

    def test_nothing_after_1831_and_bare_means_bare(self):
        from world.world import wordlist
        later = wordlist("after_1831.txt", "s?")
        for r in self.rows:
            self.assertIsNone(later.search(r["text"]), r["id"])
            if r["bare"]:
                self.assertFalse(any(r["particulars"].values()), r["id"])

    def test_the_summary_adds_up(self):
        t = self.summary["total"]
        self.assertEqual(t["passages"], len(self.rows))
        self.assertEqual(t["usable"], sum(not r["debris"] and not r["excluded"] for r in self.rows))

    def test_outputs_go_outside_the_repository(self):
        with self.assertRaises(SystemExit):
            np.cmd_passages(REPO / "tmp-passages")
        self.assertFalse((REPO / "tmp-passages").exists())


if __name__ == "__main__":
    unittest.main()
