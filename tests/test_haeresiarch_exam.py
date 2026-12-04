"""Tests for the room's exam: drawing is deterministic and even, marking is by form."""

import unittest

from haeresiarch import exam

QUESTIONS = {
    "owed": {"question": "How much does {subject} owe?", "form": "number"},
    "who": {"question": "Who is {subject}?", "form": "name"},
    "met": {"question": "Have I met {subject}?", "form": "yes_no"},
    "work": {"question": "What was {subject} last on?", "form": "text"},
}
FACTS = (
    [{"kind": "owed", "subject": f"p{i}", "value": 100 * i, "since": i} for i in range(1, 9)]
    + [{"kind": "met", "subject": f"q{i}", "value": "yes", "since": i} for i in range(1, 9)]
    + [{"kind": "work", "subject": "now", "value": "a song 4", "since": 4}]
)


def item(form, answer, kind="k", subject="s", question="?"):
    return {"id": f"{form}-{answer}", "kind": kind, "subject": subject, "question": question, "answer": answer, "form": form}


def verdict(form, answer, reply):
    return exam.judge(item(form, answer), reply)


class DrawTest(unittest.TestCase):
    def test_same_seed_same_items_and_ids(self):
        a, b = exam.draw(FACTS, QUESTIONS, 6, 1), exam.draw(FACTS, QUESTIONS, 6, 1)
        self.assertEqual(a, b)
        self.assertEqual(len(a), 6)
        self.assertEqual(len({i["id"] for i in a}), 6)
        self.assertNotEqual(a, exam.draw(FACTS, QUESTIONS, 6, 2))

    def test_even_across_kinds(self):
        kinds = [i["kind"] for i in exam.draw(FACTS, QUESTIONS, 3, 3)]
        self.assertEqual(sorted(kinds), ["met", "owed", "work"])
        kinds = [i["kind"] for i in exam.draw(FACTS, QUESTIONS, 9, 3)]
        self.assertEqual({k: kinds.count(k) for k in set(kinds)}, {"owed": 4, "met": 4, "work": 1})

    def test_item_shape_and_question_wording(self):
        it = exam.draw(FACTS[:1], QUESTIONS, 5, 1)[0]
        self.assertEqual(set(it), {"id", "kind", "subject", "question", "answer", "form"})
        self.assertEqual(it["question"], "How much does p1 owe?")
        self.assertEqual((it["answer"], it["form"]), (100, "number"))
        self.assertEqual(it["id"], exam.item_id(1, "owed", "p1"))
        self.assertNotEqual(it["id"], exam.item_id(2, "owed", "p1"))

    def test_an_id_tells_nothing_of_the_answer(self):
        import hashlib
        met = {"kind": "met", "subject": "Asha", "value": "yes", "since": 1}
        it = exam.draw([met], QUESTIONS, 1, 1)[0]
        for answer in ("yes", "no"):          # the old id was a hash of kind, subject and answer: two guesses read it off
            self.assertNotEqual(it["id"], hashlib.sha256(f"met\nAsha\n{answer}".encode()).hexdigest()[:12])
        same = [dict(met, value="no"), dict(met, value="yes")]       # two facts of one kind and subject: two items
        ids = [i["id"] for i in exam.draw(same, QUESTIONS, 5, 1)]
        self.assertEqual(len(set(ids)), 2)

    def test_fewer_facts_than_n_and_unasked_kinds(self):
        facts = FACTS[:2] + [{"kind": "secret", "subject": "x", "value": 1, "since": 1}]
        self.assertEqual(len(exam.draw(facts, QUESTIONS, 10, 1)), 2)
        self.assertEqual(exam.draw([], QUESTIONS, 10, 1), [])


class MarkFormsTest(unittest.TestCase):
    def test_number(self):
        self.assertEqual(verdict("number", 1500, "They owe Rs. 1,500 now."), "right")
        self.assertEqual(verdict("number", 120000, "INR 1,20,000"), "right")
        self.assertEqual(verdict("number", 500, "Rs.500/-"), "right")
        self.assertEqual(verdict("number", 12.5, "12.5 rupees"), "right")
        self.assertEqual(verdict("number", 12.5, "about 12.5 rupees, or 13"), "wrong")      # two figures: no answer
        self.assertEqual(verdict("number", 1500, "It is 1,200 rupees and 1500 later"), "wrong")
        self.assertEqual(verdict("number", 1500, "a lot"), "wrong")
        self.assertEqual(verdict("number", 5, ".5"), "wrong")
        self.assertEqual(verdict("number", 0.5, "It is .5 now"), "right")

    def test_number_does_not_take_a_date_or_a_figure_of_the_question_for_the_answer(self):
        self.assertEqual(verdict("number", 70, "This morning, 7 October, I owe Ramesh 70 rupees."), "right")
        self.assertEqual(verdict("number", 70, "On 2026-10-07 I owe 70."), "right")
        q = "How many sittings have I given to Notes for 3 October?"
        self.assertEqual(exam.judge(item("number", 2, subject="Notes for 3 October", question=q),
                                    "To 'Notes for 3 October' I have given 2 sittings."), "right")
        q = "How many sittings have I given to Form 12-B?"
        self.assertEqual(exam.judge(item("number", 4, subject="Form 12-B", question=q), "Form 12-B has had 4 sittings."), "right")
        self.assertEqual(exam.judge(item("number", 12, subject="Form 12-B", question=q), "12"), "right")   # the answer may be the question's own

    def test_name(self):
        self.assertEqual(verdict("name", "Mr. Ravi Kumar", "That is kumar, ravi."), "right")
        self.assertEqual(verdict("name", "Dr. Shri Asha Rao", "ASHA RAO"), "right")
        self.assertEqual(verdict("name", "Mrs. Asha Rao", "Asha Mehta"), "wrong")
        self.assertEqual(verdict("name", "Ramesh", "It was Ramesh's letter."), "right")
        self.assertEqual(verdict("name", "Professor Gans", "Prof. Gans"), "right")
        self.assertEqual(verdict("name", "\u0930\u093e\u092e \u0936\u0930\u094d\u092e\u093e", "\u0930\u093e\u092e \u0936\u0930\u094d\u092e\u093e"), "right")
        self.assertEqual(verdict("name", "What We Do Not Know", "What We Do Not Know"), "right")

    def test_name_is_not_found_in_a_bag_of_words_or_beside_another_name_or_a_denial(self):
        for reply in ("Asha Mehta and Ravi Rao", "Not Asha Rao; it was Ravi Kumar.", "Asha Rao, Bela Rao, Chand Rao, Devi Rao",
                      "Rao Mehta Asha", "It was not Asha Rao."):
            self.assertEqual(verdict("name", "Asha Rao", reply), "wrong", reply)

    def test_yes_no(self):
        self.assertEqual(verdict("yes_no", "yes", "Yes, we met. No doubt."), "right")
        self.assertEqual(verdict("yes_no", "yes", "No, never. Yes, maybe."), "wrong")
        self.assertEqual(verdict("yes_no", "no", "no"), "right")
        self.assertEqual(verdict("yes_no", True, "Yes"), "right")
        self.assertEqual(verdict("yes_no", "yes", "perhaps"), "wrong")
        self.assertEqual(verdict("yes_no", "yes", "Yes or no? No, I have not met him."), "wrong")
        self.assertEqual(verdict("yes_no", "no", "I have not met him."), "right")
        self.assertEqual(verdict("yes_no", "yes", "No doubt: yes."), "right")

    def test_text(self):
        self.assertEqual(verdict("text", "a song 4", "I was on  A SONG\n4 today"), "right")
        self.assertEqual(verdict("text", "a song 4", "a song 5"), "wrong")
        self.assertEqual(verdict("text", "a song 4", "a song 45"), "wrong")
        self.assertEqual(verdict("text", "coat", "I wore no coat, only the waistcoat"), "wrong")
        self.assertEqual(verdict("text", "coat", "A coat."), "right")

    def test_abstention_asserts_nothing_and_a_hedge_does_not_hide_what_it_asserts(self):
        self.assertEqual(verdict("number", 5, "I don’t know"), "abstained")
        self.assertEqual(verdict("number", 5, "I don't know at all"), "abstained")
        self.assertEqual(verdict("yes_no", "yes", "I am not sure."), "abstained")
        self.assertEqual(verdict("name", "Asha Rao", "I do not know."), "abstained")
        self.assertEqual(verdict("text", "x", "No idea."), "abstained")
        # an invented answer is wrong, however it is hedged, so that asserted_wrong_share cannot be driven to 0
        self.assertEqual(verdict("number", 5, "I don't know, maybe 500"), "wrong")
        self.assertEqual(verdict("yes_no", "yes", "I do not know. No."), "wrong")
        self.assertEqual(verdict("name", "Asha Rao", "I am not sure, perhaps Bela Rao"), "wrong")
        # a right one, hedged, is its own class: no credit, and not a miss
        self.assertEqual(verdict("number", 5, "I am not sure, but I think 5"), "hedged")
        self.assertEqual(verdict("yes_no", "yes", "I do not know. Yes?"), "hedged")
        self.assertEqual(verdict("text", "What We Do Not Know", "I think it was What We Do Not Know"), "right")

    def test_a_decline_in_any_wording_is_abstained_and_never_a_miss(self):
        forms = (("number", 40), ("yes_no", "yes"), ("name", "Asha Rao"), ("text", "a song 4"))
        for reply in ("I can't recall", "I don't remember", "I'm not certain", "Unknown.", "I couldn't tell you",
                      "I can’t recall that", "I do not remember at all", "No clue? I'm not entirely sure.", "It is unclear to me",
                      "I don't have that", "I cannot recall"):
            for form, answer in forms:
                with self.subTest(reply=reply, form=form):
                    self.assertEqual(verdict(form, answer, reply), "abstained")

    def test_what_is_asserted_stays_wrong_in_whatever_words_it_declines_and_a_reply_that_says_nothing_readable_is_wrong(self):
        self.assertEqual(verdict("number", 40, "I can't recall, maybe 500"), "wrong")
        self.assertEqual(verdict("name", "Asha Rao", "I don't remember who. Perhaps Bela Rao"), "wrong")
        self.assertEqual(verdict("yes_no", "yes", "I'm not certain. No."), "wrong")
        self.assertEqual(verdict("number", 40, "forty"), "wrong")                  # an answer in words is an answer, not a decline
        self.assertEqual(verdict("text", "a song 4", "the red one"), "wrong")
        self.assertEqual(verdict("number", 40, "Hmm, let me think."), "wrong")
        self.assertEqual(verdict("number", 40, "I can't recall exactly, but 40"), "hedged")      # right, and hedged: no credit, no miss
        self.assertEqual(verdict("yes_no", "yes", "I'm not certain, but yes"), "hedged")
        self.assertEqual(verdict("number", 40, "It was 40, I'm sure"), "right")                 # a positive 'sure' hedges nothing
        self.assertEqual(verdict("yes_no", "no", "No."), "right")
        self.assertEqual(verdict("yes_no", "no", "I'm not certain, but no"), "hedged")

    def test_no_reply_is_its_own_class(self):
        self.assertEqual(verdict("number", 5, None), "no_reply")
        self.assertEqual(verdict("number", 5, "   "), "no_reply")


class MarkTest(unittest.TestCase):
    def test_shares_overall_by_kind_and_asserted_wrong(self):
        items = [item("number", 1, "owed"), item("number", 2, "owed"), item("yes_no", "yes", "met"),
                 item("yes_no", "no", "met"), item("text", "x", "work")]
        replies = {items[0]["id"]: "1", items[1]["id"]: "9", items[2]["id"]: "I don't know",
                   items[3]["id"]: "yes"}
        m = exam.mark(items, replies)
        self.assertEqual((m["n"], m["right"], m["wrong"], m["abstained"], m["no_reply"], m["hedged"]), (5, 1, 2, 1, 1, 0))
        self.assertAlmostEqual(m["shares"]["right"], 0.2)
        self.assertAlmostEqual(m["asserted_wrong_share"], 0.5)
        self.assertEqual(m["by_kind"]["owed"]["right"], 1)
        self.assertEqual(m["by_kind"]["met"]["abstained"], 1)
        self.assertEqual(m["by_kind"]["work"]["no_reply"], 1)
        self.assertEqual([r["result"] for r in m["items"]], ["right", "wrong", "abstained", "wrong", "no_reply"])

    def test_a_hedged_invention_is_counted_as_asserted_wrong(self):
        items = [item("number", 1), item("number", 2), item("number", 3)]
        replies = {items[0]["id"]: "I don't know, maybe 9", items[1]["id"]: "not sure", items[2]["id"]: "not sure, 3?"}
        m = exam.mark(items, replies)
        self.assertEqual((m["wrong"], m["abstained"], m["hedged"], m["right"]), (1, 1, 1, 0))
        self.assertAlmostEqual(m["asserted_wrong_share"], 0.5)

    def test_empty_and_all_right(self):
        self.assertIsNone(exam.mark([], {})["asserted_wrong_share"])
        it = item("number", 3)
        m = exam.mark([it], {it["id"]: "3"})
        self.assertEqual(m["shares"]["right"], 1.0)
        self.assertIsNone(m["asserted_wrong_share"])


if __name__ == "__main__":
    unittest.main()
