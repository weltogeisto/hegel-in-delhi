import json
import re
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from tools import needle_passages as np

REPO = Path(__file__).resolve().parents[1]


def para(n, word="thought"):
    return " ".join([word] * n) + "."


def sentences(n, size, word="thought"):
    """n sentences of size words each."""
    return " ".join(" ".join(["The"] + [word] * (size - 1)) + "." for _ in range(n))


class CutTest(unittest.TestCase):
    def test_whole_paragraphs_between_the_bounds(self):
        paras = [(para(100), False), (para(100), False), (para(150), False), (para(60), False)]
        out = np.cut(paras)
        self.assertEqual([np.words(t) for t, *_ in out], [200, 210])
        for t, *_ in out:
            self.assertTrue(t.endswith("."))

    def test_a_short_run_is_dropped(self):
        self.assertEqual(np.cut([(para(120), False)]), [])

    def test_a_long_paragraph_is_cut_at_sentence_ends(self):
        sentence = "The spirit returns into itself and knows what it is in its other. "
        long = (sentence * 60).strip()                  # 13 words a sentence, 780 words
        out = np.cut([(long, False)])
        self.assertTrue(out)
        for t, *_ in out:
            self.assertTrue(np.LO <= np.words(t) <= np.HI)
            self.assertTrue(t.endswith("other."))

    def test_a_long_paragraph_is_cut_evenly_and_keeps_its_tail(self):
        out = np.cut([(sentences(20, 20), False)])      # 400 words: two of 200, not 300 and a dropped 100
        self.assertEqual([np.words(t) for t, *_ in out], [200, 200])

    def test_a_paragraph_too_short_for_two_keeps_one_full_piece(self):
        out = np.cut([(sentences(17, 20), False)])      # 340 words: 300 kept, not two of 170 dropped
        self.assertEqual([np.words(t) for t, *_ in out], [300])

    def test_the_pieces_of_a_long_paragraph_stand_alone(self):
        first, long, after = para(120, "first"), sentences(20, 20, "long"), para(100, "after")
        out = np.cut([(first, False), (long, False), (after, False)])
        for t, *_ in out:
            self.assertNotIn("first", t)
            self.assertNotIn("after", t)
        self.assertEqual(" ".join(t for t, *_ in out), long)

    def test_a_sentence_longer_than_the_bound_is_dropped(self):
        unsplit = ("The notion determines itself in thought; " * 55).strip()[:-1] + "."
        self.assertGreater(np.words(unsplit), np.HI)
        self.assertEqual(np.cut([(unsplit, False)]), [])

    def test_dyde_closes_a_passage_where_the_pen_changes(self):
        paras = [(para(190), False), (para(100, "note"), True), (para(100, "note"), True)]
        out = np.cut(paras, dyde=True)
        self.assertEqual([(np.words(t), s) for t, s, _ in out], [(190, 0.0), (200, 1.0)])

    def test_dyde_closes_a_mixed_passage_before_it_drifts(self):
        out = np.cut([(para(120, "note"), True), (para(70), False), (para(100), False)], dyde=True)
        self.assertEqual([o[:2] for o in out], [(para(120, "note") + " " + para(70), round(120 / 190, 3))])

    def test_a_long_paragraph_does_not_starve_its_last_piece(self):
        sizes = (190, 100, 80, 90)                       # Neon's case: not 290 and a dropped 170
        text = " ".join(" ".join(["The"] + ["thought"] * (n - 1)) + "." for n in sizes)
        self.assertEqual([np.words(t) for t, *_ in np.cut([(text, False)])], [190, 270])

    def test_a_paragraph_torn_inside_a_passage_tears_it(self):
        whole, rest = sentences(5, 20), sentences(4, 20)
        self.assertEqual([x for *_, x in np.cut([(whole, False), ("The paragraph stops at the", False), (rest, False)])], [True])
        self.assertEqual([x for *_, x in np.cut([(whole, False), ("the paragraph began elsewhere.", False), (rest, False)])], [True])
        self.assertEqual([x for *_, x in np.cut([(whole, False), ("The words of the poet are true:", False), (rest, False)])], [False])

    def test_segments_follow_headings_and_dydes_notes(self):
        text = ("# Morality\n\n## Purpose\n\n§ 105. The moral standpoint.\n\nNote. — A remark.\n\nIt goes on.\n\n"
                "Addition. — Spoken.\n\n§ 106. Again the text.")
        segs = np.segments(text, dyde=True)
        self.assertEqual([h for h, _ in segs], ["Morality, Purpose"])
        self.assertEqual([o for _, o in segs[0][1]], [False, True, True, True, False])

    def test_a_heading_closes_a_note(self):
        text = "# Right\n\n§ 40. Personhood.\n\nAddition. — Spoken.\n\n## Property\n\nAn opening before the section."
        segs = np.segments(text, dyde=True)
        self.assertEqual(segs[1][1], [("An opening before the section.", False)])

    def test_the_scans_spoilt_notes_and_lost_section_marks(self):
        text = ("§ 110. A section.\n\nNote.- A remark with a short dash.\n\n112. (c) Though I preserve my subjectivity.\n\n"
                "Addition.—Spoken.\n\n6. A numbered point inside the addition, which goes on for more than twelve words.\n\n"
                "§ 113. The next section.")
        occ = [o for _, ps in np.segments(text, dyde=True) for _, o in ps]
        self.assertEqual(occ, [False, True, False, True, True, False])

    def test_what_neon_found_in_dydes_sections(self):
        def occ(text):
            return [o for _, ps in np.segments(text, dyde=True) for _, o in ps]

        self.assertEqual(occ("§ 131. Before.\n\nAddition. — Old.\n\n. 132. Main text.\n\nNote. — New."), [False, True, False, True])
        segs = np.segments("Note. — Remark.\n\n(a) Police. § 231. Law.", dyde=True)
        self.assertEqual([p for _, ps in segs for p in ps], [("Note. — Remark.", True), ("§ 231. Law.", False)])
        more = " and it goes on for more than twelve words in all."
        self.assertEqual(occ("§ 110. A.\n\nNote. — B.\n\n250. A number inside the note" + more), [False, True, True])
        self.assertEqual(occ("§ 110. A.\n\nNote. — B.\n\n115. A section whose mark the scan lost" + more), [False, True, False])
        self.assertEqual(occ("§ 110. A.\n\nNote. — B.\n\n(a) As was said in § 54 the right" + more), [False, True, True])
        self.assertEqual(occ("§ 110. A.\n\nNote. — B.\n\n§ 999. Not a section of this book" + more), [False, True, True])

    def test_an_outline_subheading_breaks_the_passages_and_is_not_kept(self):
        segs = np.segments("# Logic\n\nFirst paragraph.\n\n(b) Cognition in general.\n\n(γ) Sensibility(121).\n\nSecond paragraph.")
        self.assertEqual([[p for p, _ in ps] for _, ps in segs], [["First paragraph."], ["Second paragraph."]])
        segs = np.segments("# Logic\n\na. By the above expression we at once exclude the beauty of nature, which goes on.")
        self.assertEqual(len(segs[0][1]), 1)            # an outline's item of more words is the text itself

    def test_front_matter_and_unknown_headings_are_refused(self):
        with self.assertRaises(ValueError):
            np.segments("# Translator's Preface\n\nSome words.")
        with self.assertRaises(ValueError):
            np.segments("# Introduction\n\nFirst.\n\n## Part One\nSecond.")
        with self.assertRaises(ValueError):
            np.segments("# Introduction\n\nLast sentence.\n## Next")
        self.assertTrue(np.segments("# Creditor and Debtor\n\nSome text."))
        self.assertTrue(np.segments("# Form and Contents\n\nSome text."))


class ParticularsTest(unittest.TestCase):
    known = {"spirit", "the", "state", "it", "this", "in", "may", "book", "of", "his", "science", "logic", "distinguishes", "three",
             "moments", "nineteenth", "century", "world", "being", "as", "distinguished", "philosophy"}

    def bare(self, text):
        return not any(np.particulars(text, self.known).values())

    def test_concepts_are_not_names_and_a_first_word_can_be(self):
        p = np.particulars("Spirit knows itself. Plato said it. The State is.", self.known)
        self.assertEqual(p["names"], ["Plato"])

    def test_figures_years_and_titles(self):
        p = np.particulars('In 1806 he wrote "Phenomenology" in 3 parts, 15,000 words.', self.known)
        self.assertIn("1806", p["years"])
        self.assertIn("3", p["numbers"])
        self.assertIn("15,000", p["numbers"])
        self.assertTrue(p["titles"])

    def test_what_neon_found_is_not_bare(self):
        self.assertFalse(self.bare("In May, Book IV of his 'Science of Logic' distinguishes three moments of the nineteenth century."))
        self.assertFalse(self.bare("It lasted two thousand years."))
        self.assertFalse(self.bare("He wrote it in March."))
        self.assertFalse(self.bare("Œdipus answers the riddle."))

    def test_what_neon_found_the_second_time(self):
        def p(text):
            return np.particulars(text, self.known)

        self.assertTrue(p("It lasted one year and nineteen days.")["number_words"])
        self.assertTrue(p("Then twenty-five legions came.")["number_words"])
        self.assertTrue(p("In the fifth year it fell.")["number_words"])
        self.assertTrue(p("It fell in MDCCC.")["roman"])
        self.assertTrue(p("As Book I shows.")["roman"])
        self.assertTrue(p("It came in May.")["dates"])
        self.assertFalse(p("He may say so, as I may.")["dates"])
        self.assertTrue(p("The word 'Aufhebung' is his.")["titles"])
        self.assertTrue(p('He says "This is so')["titles"])         # a quotation the scan left unclosed counts too

    def test_compound_concepts_are_not_names(self):
        p = np.particulars("The World-Spirit is Being--as distinguished from 'Philosophy'.", self.known)
        self.assertEqual(p["names"], [])

    def test_debris(self):
        self.assertEqual(np.debris("A clean line — with “quotes”, §5 and 3/4, and I = I."), [])
        self.assertEqual(np.debris("A ■ spoiled { line"), ["{", "■"])
        self.assertEqual(np.debris("A footnote mark²"), ["²"])
        self.assertEqual(np.debris("The 1ª line and/or /Free"), ["/", "ª"])

    def test_torn(self):
        self.assertTrue(np.torn("tially inherent in it."))
        self.assertTrue(np.torn("The end is"))
        self.assertTrue(np.torn("The end;"))
        self.assertFalse(np.torn("The end."))
        self.assertFalse(np.torn("“Quoted,” he said, “so.”"))
        self.assertTrue(np.torn("“and so it goes.”"))
        self.assertFalse(np.torn("a. By the above expression we exclude it."))
        self.assertFalse(np.torn("(γ) But when all that occupies it is so."))
        self.assertTrue(np.torn("(a) when it is lowercase."))
        self.assertTrue(np.torn("The words of the poet are true:"))
        self.assertFalse(np.torn("The words of the poet are true:", inside=True))
        self.assertTrue(np.torn("The words of the poet are", inside=True))

    def test_scan_slips_are_mended_to_the_proofread_word(self):
        clean = Counter({"reality": 10, "and": 50, "what": 9, "little": 9, "individuality": 5, "which": 30, "in": 99, "the": 99})
        text, mends = np.mend_slips("The reahty aud it. AVhat is it? Aud so, just as Httle as AVhat, iudividuahty ia wliicli.", clean, {})
        self.assertEqual(text, "The reality and it. What is it? And so, just as little as What, individuality in which.")
        self.assertEqual(mends, [["reahty", "reality"], ["aud", "and"], ["AVhat", "What"], ["Aud", "And"], ["Httle", "little"],
                                 ["AVhat", "What"], ["iudividuahty", "individuality"], ["ia", "in"], ["wliicli", "which"]])
        self.assertEqual(np.mend_slips("THE REAHTY AU.", clean, {})[0], "THE REALITY AU.")
        whole = Counter({"universality": 3, "universahty": 80, "imiversahty": 2})   # the scans' own spoilt word is common on the shelf
        self.assertEqual(np.mend_slips("The imiversahty.", Counter({"universality": 3, "the": 9}), {}, whole)[0], "The universality.")
        self.assertEqual(np.mend_slips("The de-- struction of it.", Counter({"destruction": 3}), {}),
                         ("The destruction of it.", [["de-- struction", "destruction"]]))

    def test_names_latin_and_german_are_not_mended(self):         # Neon's words: a slip away from a common word, and none spoilt
        clean = Counter({"tie": 9, "bound": 9, "dark": 9, "june": 9, "home": 9, "made": 9, "flat": 9, "well": 9, "tell": 9, "too": 9,
                         "ten": 9, "the": 99, "saw": 9, "and": 9, "xh": 9})
        text = "The tier hound saw Clark and Juno: homo modo fiat, Weil Teil Ton, xli."
        self.assertEqual(np.mend_slips(text, clean, {}), (text, []))

    def test_what_is_still_spoilt_is_found(self):
        clean, whole = Counter({"will": 50, "the": 99}), Counter({"will": 50, "vrill": 1, "the": 99})
        self.assertEqual(np.scan_suspects("The vrill of it, eo ipso, per se, ia the.", clean, whole, {}), ["vrill", "ia"])

    def test_a_word_of_the_proofread_texts_or_of_english_is_never_mended(self):
        clean = Counter({"had": 40, "bad": 5, "hand": 40, "here": 90})
        self.assertEqual(np.mend_slips("He had a bad hand, the hero.", clean, {}), ("He had a bad hand, the hero.", []))


class ExcludeTest(unittest.TestCase):
    def build(self, d, sources):
        out = Path(d) / "out" / "EXCLUDE.json"
        out.parent.mkdir(exist_ok=True)
        np.build_exclude(sources, out)
        return np.load_exclude(out)[0]

    def rows(self, *texts):
        return [{"id": f"a:{i}", "sha256": np.sha(t), "text": t, "excluded": []} for i, t in enumerate(texts)]

    def test_a_passage_split_across_fields_is_found_whatever_lies_between(self):
        w = [f"w{i}" for i in range(20)]
        got = np.record_texts({"prompt": " ".join(w[:10]), "source": "Philosophy of Right", "reference": " ".join(w[10:])})
        self.assertIn(" ".join(w), [" ".join(t.split()) for t in got])
        got = np.record_texts({"opening": "w0 w1", "rest": " ".join(w[2:13])})
        self.assertIn(" ".join(w[:13]), got)

    def test_markdown_loses_its_inline_tags(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "a.md"
            f.write_text("The <em>re</em>ality of the <b>Idea</b>.", encoding="utf-8")
            self.assertIn("The reality of the Idea.", np.texts_of(f)[0])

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
        rows = self.rows(text, other)
        with tempfile.TemporaryDirectory() as d:
            held = Path(d) / "sheet.jsonl"            # quoted inside JSON, with an escape, as the sheets of a test hold it
            held.write_text(json.dumps({"pair": ["“" + " ".join(f"word{i}" for i in range(50, 70)) + "”", "x"]}) + "\n",
                            encoding="utf-8")
            whole = Path(d) / "whole.txt"
            whole.write_text("intro\n\n" + other + "\n", encoding="utf-8")
            np.apply_exclude(rows, self.build(d, [{"what": "sheet", "path": str(held), "rule": "run12"},
                                                  {"what": "whole", "path": str(whole), "rule": "sha"}]))
        self.assertEqual(rows[0]["excluded"], ["sheet"])
        self.assertEqual(rows[1]["excluded"], ["whole"])

    def test_the_sha_rule_wants_the_whole_passage(self):
        other = " ".join(f"other{i}" for i in range(200)) + "."
        rows = self.rows(other, other)                  # the same text twice: both are marked when it is quoted whole
        with tempfile.TemporaryDirectory() as d:
            part = Path(d) / "part.txt"
            part.write_text(" ".join(f"other{i}" for i in range(15)) + "\n", encoding="utf-8")
            whole = Path(d) / "whole.txt"
            whole.write_text(other + "\n", encoding="utf-8")
            np.apply_exclude(rows, self.build(d, [{"what": "part", "path": str(part), "rule": "sha"},
                                                  {"what": "whole", "path": str(whole), "rule": "sha"}]))
        self.assertEqual([r["excluded"] for r in rows], [["whole"], ["whole"]])

    def test_a_passage_split_across_two_fields_and_a_broken_line(self):
        text = " ".join(f"w{i}" for i in range(200)) + "."
        rows = self.rows(text)
        with tempfile.TemporaryDirectory() as d:
            held = Path(d) / "pairs.jsonl"
            held.write_text(json.dumps({"prompt": " ".join(f"w{i}" for i in range(10)), "id": "row-1",
                                        "reference": " ".join(f"w{i}" for i in range(10, 20))}) + "\n{\"truncated\": \n",
                            encoding="utf-8")
            np.apply_exclude(rows, self.build(d, [{"what": "pairs", "path": str(held), "rule": "run12"}]))
        self.assertEqual(rows[0]["excluded"], ["pairs"])

    def test_a_broken_json_line_is_read_with_its_escapes_undone(self):
        text = " ".join(f"w{i}" for i in range(200)) + "."
        rows = self.rows(text)
        with tempfile.TemporaryDirectory() as d:
            held = Path(d) / "cut.jsonl"
            held.write_text('{"text": "' + " ".join(f"w{i}" for i in range(6)) + "\\n" + " ".join(f"w{i}" for i in range(6, 14)) + "\n",
                            encoding="utf-8")
            np.apply_exclude(rows, self.build(d, [{"what": "cut", "path": str(held), "rule": "run12"}]))
        self.assertEqual(rows[0]["excluded"], ["cut"])

    def test_the_text_the_judge_gave_is_matched_too(self):
        judged = " ".join(f"w{i}" for i in range(100)) + " mended " + " ".join(f"v{i}" for i in range(100)) + "."
        rows = self.rows(judged.replace("mended", "mended again"))
        rows[0]["judged"] = judged
        with tempfile.TemporaryDirectory() as d:
            held = Path(d) / "held.txt"
            held.write_text(" ".join(f"w{i}" for i in range(94, 100)) + " mended " + " ".join(f"v{i}" for i in range(6)), encoding="utf-8")
            np.apply_exclude(rows, self.build(d, [{"what": "held", "path": str(held), "rule": "run12"}]))
        self.assertEqual(rows[0]["excluded"], ["held"])

    def test_html_is_read_without_its_tags(self):
        text = " ".join(f"w{i}" for i in range(200)) + "."
        rows = self.rows(text)
        with tempfile.TemporaryDirectory() as d:
            page = Path(d) / "report.html"
            page.write_text("<p>" + " ".join(f"w{i}" for i in range(6)) + " &mdash; <em>" +
                            " ".join(f"w{i}" for i in range(6, 14)) + "</em></p>", encoding="utf-8")
            np.apply_exclude(rows, self.build(d, [{"what": "page", "path": d, "rule": "run12"}]))
        self.assertEqual(rows[0]["excluded"], ["page"])

    def test_an_inline_tag_does_not_split_a_word(self):
        text = " ".join(f"w{i}" for i in range(100)) + " reality " + " ".join(f"v{i}" for i in range(100)) + "."
        rows = self.rows(text)
        with tempfile.TemporaryDirectory() as d:
            page = Path(d) / "report.html"
            page.write_text('<div title="a > b"><p>' + " ".join(f"w{i}" for i in range(94, 100)) + " re<em>al</em>ity " +
                            " ".join(f"v{i}" for i in range(6)) + "</p></div>", encoding="utf-8")
            np.apply_exclude(rows, self.build(d, [{"what": "page", "path": d, "rule": "run12"}]))
        self.assertEqual(rows[0]["excluded"], ["page"])

    def test_the_shelfs_text_before_mending_is_matched_too(self):
        before = " ".join(f"w{i}" for i in range(100)) + " reahty " + " ".join(f"v{i}" for i in range(100)) + "."
        rows = self.rows(before.replace("reahty", "reality"))
        rows[0]["before"] = before
        with tempfile.TemporaryDirectory() as d:
            held = Path(d) / "held.txt"                 # quoted as the shelf has it, across the spoiled word
            held.write_text(" ".join(f"w{i}" for i in range(94, 100)) + " reahty " + " ".join(f"v{i}" for i in range(6)), encoding="utf-8")
            np.apply_exclude(rows, self.build(d, [{"what": "held", "path": str(held), "rule": "run12"}]))
        self.assertEqual(rows[0]["excluded"], ["held"])

    def test_skip_and_include_are_anchored(self):
        with tempfile.TemporaryDirectory() as d:
            for name in ("contexts/c.json", "x/contexts/d.json", "SHEET.jsonl", "TRAIN.jsonl", "MY-TRAIN.jsonl.md", "hegeltest-a.html",
                         "t2-other.json", "t2/hegeltest-b.json", "contexts/deep/e.json"):
                (Path(d) / name).parent.mkdir(parents=True, exist_ok=True)
                (Path(d) / name).write_text("{}\n", encoding="utf-8")

            def names(source):
                return sorted(Path(f["path"]).name for e in self.build(d, [source]) for f in e["files"])

            self.assertEqual(names({"what": "t", "path": d, "rule": "run12", "skip": ["contexts/*", "TRAIN.jsonl"]}),
                             ["MY-TRAIN.jsonl.md", "SHEET.jsonl", "e.json", "hegeltest-a.html", "hegeltest-b.json", "t2-other.json"])
            self.assertEqual(names({"what": "t", "path": d, "rule": "run12", "skip": ["contexts/**", "TRAIN.jsonl", "out/**"]}),
                             ["MY-TRAIN.jsonl.md", "SHEET.jsonl", "hegeltest-a.html", "hegeltest-b.json", "t2-other.json"])
            self.assertEqual(names({"what": "t", "path": d, "rule": "run12", "include": ["hegeltest*"]}), ["hegeltest-a.html"])
            with self.assertRaises(ValueError):
                names({"what": "t", "path": d, "rule": "run12", "include": ["nothing*"]})

    def test_the_repositorys_list_of_earlier_tests_holds_and_finds_files(self):
        sources = json.loads((REPO / "tools/needle_exclude_sources.json").read_text(encoding="utf-8"))
        self.assertEqual(len({s["what"] for s in sources}), len(sources))
        for s in sources:
            self.assertIn(s["rule"], ("sha", "run12"))
            self.assertTrue((REPO / s["path"]).exists(), s["path"])
        with tempfile.TemporaryDirectory() as d:
            entries = self.build(d, sources)            # refuses a source that holds no file
        self.assertEqual(len(entries), len(sources))
        hegeltest = next(e for e in entries if e["what"] == "hegeltest-qwen results")
        self.assertTrue(any(f["path"].endswith(".html") for f in hegeltest["files"]))
        self.assertTrue(all(Path(f["path"]).name.startswith("hegeltest") for f in hegeltest["files"]))

    def test_an_unknown_rule_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                np.build_exclude([{"what": "x", "path": d, "rule": "maybe"}], Path(d) / "E.json")


class ShelfTest(unittest.TestCase):
    """The real run over his English books."""

    @classmethod
    def setUpClass(cls):
        rows, _ = np.make()                             # first without an exclusion, to choose a passage to quote
        cls.quoted = next(r for r in rows if r["source"] == "wallace-logic" and not r["torn"] and not r["debris"])
        cls.tmp = tempfile.TemporaryDirectory()
        probe = Path(cls.tmp.name) / "probe.txt"
        probe.write_text(" ".join(cls.quoted["text"].split()[40:54]) + "\n", encoding="utf-8")
        cls.digest = np.build_exclude([{"what": "probe", "path": str(probe), "rule": "run12"}], Path(cls.tmp.name) / "E.json")
        cls.rows, cls.summary = np.make(exclude=Path(cls.tmp.name) / "E.json")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_the_exclusion_marks_the_quoted_passage(self):
        marked = [r["id"] for r in self.rows if r["excluded"]]
        self.assertIn(self.quoted["id"], marked)
        self.assertTrue(all(r["excluded"] == ["probe"] for r in self.rows if r["excluded"]))
        self.assertLessEqual(len(marked), 3)            # the quoted passage, and only a passage repeating its words
        self.assertEqual(self.summary["exclude_sha256"], self.digest)
        self.assertFalse(any("judged" in r or "before" in r for r in self.rows))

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
            self.assertNotIn("before", r)

    def test_the_pens_follow_the_text(self):
        for r in self.rows:
            if r["source"] in np.OCCASIONAL:
                self.assertEqual(r["pen"], "occasional")
            elif r["source"] != "dyde-right":
                self.assertEqual(r["pen"], "systematic")
        dyde = [r for r in self.rows if r["source"] == "dyde-right"]
        for r in dyde:                                   # read from the text, not from the share the tool computed
            if re.match(r"(Note|Addition)\.", r["text"]):
                self.assertGreater(r["occasional_share"], 0, r["id"])
            if re.match(r"§\s*\d+", r["text"]) and not re.search(r"\b(Note|Addition)\.", r["text"]):
                self.assertEqual(r["occasional_share"], 0, r["id"])
        self.assertGreater(sum(r["pen"] == "occasional" for r in dyde), 50)

    def test_nothing_after_1831_and_bare_is_bare_when_read_again(self):
        from world.world import wordlist
        later = wordlist("after_1831.txt", "s?")
        loose = re.compile(r"\d|\b[IVXLC]{2,}\b|(?i:\b(hundred|thousand|million|centur))|\b(January|February|March|April|June|July|"
                           r"August|September|October|November|December)\b|[\"“]\s*[A-Z]")
        bare = [r for r in self.rows if r["bare"]]
        self.assertGreater(len(bare), 100)
        for r in self.rows:
            self.assertIsNone(later.search(r["text"]), r["id"])
        for r in bare:
            self.assertIsNone(loose.search(r["text"]), r["id"])

    def test_the_usable_ones_are_whole_and_clean(self):
        for r in self.rows:
            if not r["torn"] and not r["debris"]:
                self.assertRegex(r["text"], r"^(?:[(\[]?(?:[IVXLC]{1,4}|[a-zA-Zα-ω]|\d{1,3})[.)\]]\s+)?[\"“‘'(\[]*[A-ZÄÖÜÆŒ0-9§]")
                self.assertRegex(r["text"], r"[.!?][\"'”’)\]]*$")
            if not r["torn"] and not r["debris"] and not r["scan_suspects"] and r["source"] not in np.CLEAN:
                self.assertNotRegex(r["text"], r"(?<![A-Za-z])(?:ia|iu|vrill|tliat|wliich|tbe|aud)(?![A-Za-z])", r["id"])
        mends = self.summary["scan_mends_most"]
        self.assertIn("reahty>reality", mends)
        self.assertFalse(any(r["scan_mends"] for r in self.rows if r["source"] in np.CLEAN))

    def test_the_summary_adds_up(self):
        t = self.summary["total"]
        self.assertEqual(t["passages"], len(self.rows))
        self.assertEqual(t["usable"], sum(not (r["debris"] or r["excluded"] or r["torn"] or r["scan_suspects"] or len(r["unknown"]) > np.UNKNOWN_MAX)
                                          for r in self.rows))
        self.assertEqual(t["excluded"], sum(bool(r["excluded"]) for r in self.rows))
        self.assertEqual(t["usable"], sum(s["usable"] for s in self.summary["sources"].values()))

    def test_outputs_go_outside_the_repository(self):
        with self.assertRaises(SystemExit):
            np.cmd_passages(REPO / "tmp-passages")
        self.assertFalse((REPO / "tmp-passages").exists())


if __name__ == "__main__":
    unittest.main()
