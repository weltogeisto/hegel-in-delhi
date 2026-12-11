"""NEEDLE Training 6a rows (tools/needle_rows.py): the brief's checks, the passage as his piece, and rows in the served sitting form."""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))
import needle_rows as nr  # noqa: E402
from world import contract  # noqa: E402

HEAD = "<|im_start|>system\n"


class FakeServer:
    """The chat template as the served one ends (thinking off); a token a word."""

    def prompt(self, messages):
        return "".join(f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n" for m in messages) + "<|im_start|>assistant\n<think>\n\n</think>\n\n"

    def tokens(self, text):
        return len(text.split())


def passage(pid, words=60, heading="Perception", bare=False, text=None, **more):
    body = text or ("The thing is one and many. " * (words // 6 + 1)).strip()
    p = {"id": pid, "source": pid.split(":")[0], "heading": heading, "words": len(body.split()), "excluded": False, "debris": False,
         "torn": False, "scan_suspects": [], "unknown": [], "bare": bare,
         "particulars": {} if bare else {"names": ["Kant"], "numbers": ["3", "1807"]}, "text": body}
    p.update(more)
    return p


def reply(**more):
    d = {"subject": "the thing and its properties", "others": ["Kant held that the thing in itself is unknown."], "facts": ["A book of 1807."],
         "question": "How can a thing be one and many at once?", "why": "I want to settle what perception gives.",
         "reader_question": "Is a thing more than its properties?"}
    d.update(more)
    return json.dumps(d)


class BriefTest(unittest.TestCase):
    def test_the_brief_is_composed_by_code_and_ends_with_the_question(self):
        rec, problems = nr.check_reply(passage("b:1"), reply())
        self.assertEqual(problems, [])
        self.assertTrue(rec["brief"].startswith("The thing and its properties.") or rec["brief"].startswith("the thing and its properties."))
        self.assertTrue(rec["brief"].endswith("The question: How can a thing be one and many at once?"))
        self.assertEqual(rec["missing"], [])          # Kant and 1807 are in the brief; 3 is a small figure

    def test_a_line_copying_eight_words_goes_and_a_cited_quotation_may_stay(self):
        p = passage("b:1", text="He said that the whole is the true and nothing else is, and so on for many more words in this passage here today.")
        rec, problems = nr.check_reply(p, reply(facts=["The whole is the true and nothing else is, and so on.", "\"the whole is the true and nothing else is, and so on\" is cited."]))
        self.assertEqual(rec["dropped_lines"], ["The whole is the true and nothing else is, and so on."])
        self.assertEqual(problems, [])

    def test_a_reply_without_its_fields_is_refused(self):
        self.assertEqual(nr.check_reply(passage("b:1"), "not json")[1], ["not json"])
        self.assertEqual(nr.check_reply(passage("b:1"), json.dumps({"subject": "x"}))[1], ["fields"])

    def test_a_thought_that_states_the_answer_gives_way_by_the_rows_kind(self):
        rec, _ = nr.check_reply(passage("b:1"), reply(why="I need to explain how the thing becomes a mere bundle.",
                                                      reader_question="Why is the thing only a bundle?"))
        self.assertTrue(rec["why_states"] and rec["question_leads"])
        self.assertEqual(nr.question_of(rec), "How can a thing be one and many at once?")
        self.assertIn(nr.thought_of(rec, "question", "b:1"), nr.ASKED)
        self.assertIn(nr.thought_of(rec, "notes", "b:1"), nr.NOTES_Q)
        self.assertTrue(nr.thought_of(rec, "nothing", "b:1").endswith(": How can a thing be one and many at once?"))
        rec, _ = nr.check_reply(passage("b:1"), reply(why="I want to show that the thing is a bundle."))
        self.assertTrue(nr.thought_of(rec, "notes", "b:1").endswith(": Is a thing more than its properties?"))
        rec, _ = nr.check_reply(passage("b:1"), reply(why="I need to reconsider estimates of thought that exist only in name."))
        self.assertFalse(rec["why_states"] or rec["question_leads"])                 # a later relative "that" is no answer
        self.assertEqual(nr.thought_of(rec, "notes", "b:1"), rec["why"])
        self.assertEqual(nr.question_of(rec), "Is a thing more than its properties?")
        rec, _ = nr.check_reply(passage("b:1"), reply(question="Why is the thing only a bundle?", why="I want to show that it is."))
        self.assertTrue(rec["brief"].endswith("The question: Is a thing more than its properties?"))
        self.assertIn(nr.thought_of(rec, "notes", "b:1"), nr.NOTES_Q)              # never the notes' own question twice

    def test_long_notes_lose_facts_then_others_never_the_question(self):
        p = passage("b:1", text="In 1807 the thing was one and many, and so it is. " * 6)
        long_facts = [f"Fact number {w} about the thing and its many properties is set down here at some length." for w in
                      ("one", "two", "three", "four", "five", "six", "seven", "eight", "nine")] + ["A book of 1807 holds it."]
        rec, _ = nr.check_reply(p, reply(facts=long_facts, others=["Kant held that the thing in itself is unknown.", "Others said more."]))
        self.assertGreater(len(nr.notes_of(rec, p["text"])), nr.NOTES_CHARS)
        notes, cut = nr.fitted_notes(p, rec, p["text"], frozenset())
        self.assertLessEqual(len(notes), nr.NOTES_CHARS)
        self.assertGreater(cut, 0)
        self.assertIn("Kant held", notes)
        self.assertIn("The question: How can a thing be one and many at once?", notes)
        self.assertNotIn("A book of 1807", notes)
        self.assertTrue(notes.endswith("Also in the material: 1807. The question: How can a thing be one and many at once?"))
        rec, _ = nr.check_reply(p, reply(others=["x " * 500], facts=[]))
        self.assertEqual(nr.fitted_notes(p, rec, p["text"], frozenset()), (None, 0))

    def test_a_name_the_dictionary_holds_joins_unless_it_only_opens_sentences(self):
        text = "Meanwhile it rains. As Kant says, the thing is one. Rome fell; in Rome it fell. And then it ended here."
        b = {"brief": "B. The question: Q?", "missing": ["names:Meanwhile", "names:Kant", "names:Rome", "titles:'Ego,'", "titles:\"Gott ist tot\""]}
        notes = nr.notes_of(b, text + " The 'Ego,' and the \"Gott ist tot\" line.", frozenset({"meanwhile", "kant", "rome", "ego"}))
        self.assertEqual(notes, "B. Also in the material: Kant; Rome; \"Gott ist tot\". The question: Q?")

    def test_the_editors_labels_and_marks_leave_the_piece_and_book_references_drop_it(self):
        t = nr.piece_text("It is so. Addition. — Since it is, the Mind(134) holds. Note. — Thus it ends.")
        self.assertEqual(t, "It is so. Since it is, the Mind holds. Thus it ends.")
        long = " It holds of the thing and of all its properties, as much as it holds of anything we know." * 2
        self.assertEqual(nr.piece_text("(α) The Thing is the totality." + long), "The Thing is the totality." + long)
        for bad in ("As we saw before (p. 370) it is.", "Sub-Section C. The Moral Life", "CHAPTER III. (Continued).", "as in § 3"):
            self.assertTrue(nr.EDITORIAL.search(nr.piece_text("It is so. " + bad)), bad)
        self.assertFalse(nr.EDITORIAL.search("Kant, in 1781, wrote: (a) the thing; the PRINCIPLE holds."))

    def test_only_real_particulars_join_the_notes(self):
        text = "Meanwhile Kant said so (see § 34) in 1807. § 35. The \"Gott ist tot\" line and Gott again. Here it ends with words."
        b = {"brief": "B.", "missing": ["names:Meanwhile", "names:Kant", "numbers:1807", "numbers:34", "names:Schelling",
                                        "titles:\"Gott ist tot\"", "number_words:sixteenth century", "number_words:two ways"]}
        cleaned = nr.piece_text(text)
        self.assertNotIn("§", cleaned)
        notes = nr.notes_of(b, cleaned, frozenset({"meanwhile"}))
        self.assertEqual(notes, "B. Also in the material: Kant; 1807; \"Gott ist tot\".")

    def test_number_words_of_a_date_are_particulars_and_counting_is_not(self):
        p = passage("b:1", particulars={"number_words": ["sixteenth century", "two ways"]})
        rec, _ = nr.check_reply(p, reply(others=[], facts=[]))
        self.assertIn("number_words:sixteenth century", rec["missing"])
        self.assertNotIn("number_words:two ways", rec["missing"])

    def test_what_the_passage_names_and_the_brief_does_not_is_missing(self):
        rec, _ = nr.check_reply(passage("b:1"), reply(others=[], facts=[]))
        self.assertEqual(sorted(rec["missing"]), ["names:Kant", "numbers:1807"])


class OpeningTest(unittest.TestCase):
    TAIL = " one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen."

    def test_the_editors_marks_go_and_the_printers_capitals_too(self):
        for given, want in (("§ 1. PHILOSOPHY misses", "Philosophy misses"), ("§ 53. (b) The Practical", "The Practical"),
                            ("Addition.- — Man does", "Man does"), ("Note. — Philosophy at", "Philosophy at"), ("(3.) The third", "The third"),
                            ("The neglect of", "The neglect of")):
            self.assertTrue(nr.opening_cleaned(given + self.TAIL).startswith(want), given)

    def test_a_short_passage_keeps_its_head(self):
        self.assertEqual(nr.opening_cleaned("§ 1. Short."), "§ 1. Short.")


class RowsTest(unittest.TestCase):
    def setUp(self):
        self.ps = [passage(f"bk:{i}", bare=i % 3 == 0) for i in range(1, 41)]
        self.briefs = []
        for p in self.ps:
            rec, problems = nr.check_reply(p, reply())
            self.briefs.append(dict(rec, problems=problems))
        patcher = mock.patch.object(nr, "dictionary_words", return_value=frozenset({"perception"}))
        patcher.start()
        self.addCleanup(patcher.stop)

    def build(self, **kw):
        return nr.build_rows(self.ps, self.briefs, FakeServer(), 2, held=5, served_system="SYSTEM", **kw)

    def test_rows_are_the_served_sitting_and_the_writing_json(self):
        train, held, report = self.build()
        self.assertEqual((len(train), len(held)), (35, 5))
        for r in train + held:
            sys_msg, user = r["messages"]
            self.assertEqual(sys_msg, {"role": "system", "content": "SYSTEM"})
            self.assertEqual(r["prompt"], FakeServer().prompt(r["messages"]))
            self.assertTrue(r["prompt"].endswith("\n\n"))
            t = json.loads(r["target"])
            self.assertEqual(list(t), ["title", "kind", "to", "continues", "text"])
            self.assertEqual((t["kind"], t["to"]), ("essay", None))
            self.assertLessEqual(len(t["title"]), 100)
            self.assertEqual(t["continues"], "manuscript" in r["kind"])
            if t["continues"]:
                self.assertIn(f"The end of your manuscript “{t['title']}”", user["content"])
            if r["kind"].startswith("nothing"):
                self.assertIn("Before you: nothing but your own drafts.", user["content"])
        self.assertEqual(len({r["id"] for r in train} & {r["id"] for r in held}), 0)

    def test_question_and_empty_desk_rows_come_only_from_bare_passages(self):
        train, held, _ = self.build()
        bare = {p["id"] for p in self.ps if p["bare"]}
        for r in train + held:
            if r["kind"].split("+")[0] in ("question", "nothing"):
                self.assertIn(r["id"].split("|", 1)[1], bare)

    def test_a_row_over_the_sequence_is_dropped_never_cut(self):
        train, held, report = self.build(seq=50)
        self.assertEqual(train + held, [])
        self.assertEqual(report["dropped"]["over the sequence"], 40)

    def test_a_passage_changed_since_its_brief_is_dropped(self):
        texts = {p["id"]: p["text"] for p in self.ps}
        texts["bk:1"] = "another text"
        train, held, report = self.build(briefed_texts=texts)
        self.assertEqual(report["dropped"]["passage changed since its brief"], 1)

    def test_a_manuscript_tail_comes_only_from_a_passage_that_is_a_row(self):
        for p in self.ps:
            if p["id"] in ("bk:4", "bk:7", "bk:10"):
                p["excluded"] = ["hegeltest"]
        train, held, _ = self.build()
        for r in train + held:
            if "manuscript" in r["kind"]:
                src, n = r["id"].split("|", 1)[1].rsplit(":", 1)
                self.assertNotIn(f"{src}:{int(n) - 1}", ("bk:4", "bk:7", "bk:10"))
                self.assertNotIn(f"t6a|{src}:{int(n) - 1}", {h["id"] for h in held})

    def test_a_passage_that_starts_torn_is_dropped(self):
        self.ps[0]["text"] = "the rest of a sentence. " + self.ps[0]["text"]
        self.ps[1]["text"] = "§ 54) treats this point. " + self.ps[1]["text"]
        train, held, report = self.build()
        self.assertEqual(report["dropped"]["passage starts torn"], 2)

    def test_a_passage_that_refers_to_a_section_is_dropped(self):
        self.ps[2]["text"] += " As was stated in § 3, it ends."
        train, held, report = self.build()
        self.assertEqual(report["dropped"]["passage refers to a section"], 1)

    def test_a_row_longer_than_the_proven_length_is_dropped(self):
        n = max(r["tokens"] for r in sum(self.build()[:2], []))
        with mock.patch.object(nr, "PROVEN_TOKENS", n - 1):
            train, held, report = self.build()
        self.assertGreaterEqual(report["dropped"]["over the proven length"], 1)
        self.assertTrue(all(r["tokens"] <= n - 1 for r in train + held))

    def test_a_heading_that_does_not_read_gives_way_to_the_subject(self):
        p = passage("bk:1", heading="Ahsolvte Freedom")
        b = dict(nr.check_reply(p, reply())[0], problems=[])
        self.assertEqual(nr.title_of(p, b, {"freedom"}), "The thing and its properties")
        self.assertEqual(nr.title_of(passage("bk:1", heading="Absolute Freedom"), b, {"absolute", "freedom"}), "Absolute Freedom")

    def test_the_sitting_is_render_sitting_itself(self):
        train, held, _ = self.build()
        r = next(x for x in train if x["kind"] == "notes")
        user = r["messages"][1]["content"]
        self.assertTrue(user.endswith(contract.WRITE_FORMAT))
        self.assertIn("What you were thinking as you sat down: I want to settle what perception gives.", user)
        self.assertIn("Before you: Your notes.\n> ", user)


if __name__ == "__main__":
    unittest.main()
