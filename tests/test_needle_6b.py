"""NEEDLE Training 6b (tools/needle_6b.py): the news items, the objects kept apart from the ceiling, Qwen4's requests with his
shelf, the code's choice of a draft, and rows in the served sitting form without the shelf."""
import json
import sys
import unittest
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))
import needle_6b as nb  # noqa: E402
from world import contract  # noqa: E402

PAGE = """{{Current events|year=2026|month=11|day=14|top=yes}}
<!-- All news items below this line -->
'''Armed conflicts and attacks'''
*[[2026 Iran war]]
**[[Bahrain in the 2026 Iran war]]
***The [[Iran]]ian [[Islamic Revolutionary Guard Corps|military]] attacks an [[United States Armed Forces|American]] facility in [[Bahrain]] with drones and missiles. [https://example.org/a (''The National News'')]

'''Business and economy'''
*[[2026 Bangladesh garment workers protests]]
**The [[Bangladesh Garment Manufacturers and Exporters Association]] threatens to close factories without pay, after wage protests shut 55 units.<ref>x</ref> [https://example.org/b (AFP)]
*A short line without a full stop
"""


class FakeServer:
    def prompt(self, messages):
        return "".join(f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n" for m in messages) + "<|im_start|>assistant\n"

    def tokens(self, text):
        return len(text.split())


def item(i=1, text=None, links=("Bahrain",), topic_links=("Bahrain in the 2026 Iran war",), d="2026-11-14", category="Armed conflicts and attacks"):
    return {"id": f"ce|{d}|{i}", "date": d, "category": category, "topics": ["2026 Iran war"], "topic_links": list(topic_links),
            "text": text or (f"Item {i}: the council of the city votes to rebuild the old market hall after the long dispute over its cost "
                             "and use, and the traders who left it return to their stalls."),
            "links": list(links)}


def obj(i=1, **more):
    o = item(i, **more)
    o.update(article="Bahrain", url="https://en.wikipedia.org/wiki/Bahrain", licence="CC BY-SA 4.0",
             material={"source": nb.SOURCE, "title": "Bahrain", "text": o["text"] + "\nBahrain is an island country in the Persian Gulf."})
    return o


class Books:
    """A shelf that returns fixed passages."""
    def __init__(self, items=None):
        self.items = items if items is not None else [{"id": "w:1", "label": "Philosophy of Right §258", "text": "The state is the actuality of the ethical idea."}]

    def pick(self, parts, k=2):
        return [dict(x) for x in self.items][:k]


class NoCopies:
    def runs(self, text, obj_text):
        return []


class Events(unittest.TestCase):
    def test_items_under_their_category_and_topics(self):
        got = nb.parse_day(PAGE, date(2026, 11, 14))
        self.assertEqual(len(got), 2)
        a, b = got
        self.assertEqual(a["category"], "Armed conflicts and attacks")
        self.assertEqual(a["topics"], ["2026 Iran war", "Bahrain in the 2026 Iran war"])
        self.assertEqual(a["topic_links"][-1], "Bahrain in the 2026 Iran war")
        self.assertTrue(a["text"].startswith("The Iranian military attacks an American facility in Bahrain"))
        self.assertNotIn("http", a["text"])
        self.assertNotIn("National News", a["text"])
        self.assertIn("Islamic Revolutionary Guard Corps", a["links"])
        self.assertEqual(b["category"], "Business and economy")
        self.assertNotIn("<ref>", b["text"])
        self.assertTrue(b["text"].endswith("shut 55 units."))

    def test_page_title(self):
        self.assertEqual(nb.page_title(date(2026, 10, 3)), "Portal:Current_events/2026_October_3")


class Objects(unittest.TestCase):
    def test_ceiling_topics_are_left_out(self):
        guard = nb.ceiling_guard([{"wiki": "Bahrain in the 2026 Iran war", "alt": None, "headline": "x", "object": "y"},
                                  {"wiki": "Rail", "headline": "Council votes to rebuild market hall", "object": "the market hall dispute cost"}])
        self.assertEqual(nb.touches(item(), guard), "links a ceiling brief's article")
        self.assertEqual(nb.touches(item(topic_links=()), guard), "shares words with a ceiling brief")
        far = item(text="A new bridge opens over the river after twelve years of building and many delays in the courts, and the "
                        "ferrymen protest against it.", topic_links=())
        self.assertIsNone(nb.touches(far, guard))

    def test_choice_keeps_to_the_days_and_spreads(self):
        items = [item(i, topic_links=(f"T{i}",), category=c) for i, c in enumerate(["A"] * 30 + ["B"] * 3, 1)]
        items.append(item(99, d="2026-12-11", topic_links=("T99",)))
        items.append(item(100, text="Too short.", topic_links=("T100",)))
        chosen, report = nb.choose(items, nb.ceiling_guard([]), n=20)
        self.assertEqual(len(chosen), nb.DAY_CAP)                # all on one day
        self.assertEqual(report["dropped"]["outside the days"], 1)
        self.assertEqual(report["dropped"]["item too short"], 1)
        self.assertEqual(sum(c["category"] == "B" for c in chosen), 3)

    def test_introductions_follow_redirects_in_one_request(self):
        asked = []
        def fetch(url):
            asked.append(url)
            return {"query": {"normalized": [{"from": "bank of England", "to": "Bank of England"}],
                              "redirects": [{"from": "BoE", "to": "Bank of England"}],
                              "pages": [{"title": "Bank of England", "extract": "The Bank of England is the central bank."},
                                        {"title": "Nowhere", "missing": True}]}}
        got = nb.introductions(["bank of England", "BoE", "Nowhere"], fetch)
        self.assertEqual(len(asked), 1)
        self.assertEqual(got["bank of England"]["title"], "Bank of England")
        self.assertEqual(got["BoE"]["text"], "The Bank of England is the central bank.")
        self.assertIsNone(got["Nowhere"])

    def test_article_is_the_most_specific_topic(self):
        self.assertEqual(nb.article_of(item()), "Bahrain in the 2026 Iran war")
        self.assertEqual(nb.article_of(item(topic_links=(), links=("UK", "Bank of England"))), "Bank of England")


class Requests(unittest.TestCase):
    def test_shelf_stands_before_the_request_and_three_drafts(self):
        reqs, meta = nb.build_requests([obj()], Books(), "SYSTEM")
        self.assertEqual(len(reqs), nb.DRAFTS)
        self.assertEqual(len({r["params"]["seed"] for r in reqs}), nb.DRAFTS)
        user = reqs[0]["messages"][1]["content"]
        self.assertIn("From your shelf:\n- Philosophy of Right §258: “The state is the actuality of the ethical idea.”", user)
        self.assertLess(user.index("From your shelf"), user.index(contract.SITTING_REQUEST[:24]))
        self.assertLess(user.index("Before you:"), user.index("From your shelf"))
        self.assertEqual(reqs[0]["params"]["template_kwargs"], {"enable_thinking": True, "reasoning_effort": "low"})
        self.assertEqual(reqs[0]["schema"], contract.WRITE_SCHEMA)
        self.assertEqual(user.replace("\n\n" + "From your shelf:\n- Philosophy of Right §258: “The state is the actuality of the ethical idea.”", ""),
                         nb.user_of(obj(), words=nb.REQUEST_WORDS))
        self.assertIn("Up to about 200 words", user)
        self.assertIn("Up to about 300 words", nb.user_of(obj()))
        self.assertEqual(meta[0]["shelf"][0]["id"], "w:1")

    def test_object_without_shelf_is_not_asked(self):
        reqs, meta = nb.build_requests([obj()], Books([]), "SYSTEM")
        self.assertEqual((reqs, meta), ([], []))

    def test_sitting_is_fixed_by_the_object(self):
        a, b = nb.sitting_of(obj()), nb.sitting_of(obj())
        self.assertEqual(a, b)
        self.assertEqual(a[0].date(), date(2026, 11, 14))
        self.assertTrue(7 <= a[0].hour <= 21)


def draft(text_words=200, **more):
    w = {"title": "On the market hall", "kind": "essay", "to": None, "continues": False,
         "text": " ".join(["The city rebuilds what it once let fall, and in that it knows itself."] * (text_words // 14 + 1))}
    w.update(more)
    return json.dumps(w)


class Select(unittest.TestCase):
    def setUp(self):
        self.reqs, _ = nb.build_requests([obj()], Books(), "SYSTEM")

    def run_select(self, replies):
        reps = [{"id": r["id"], "reply": x} for r, x in zip(self.reqs, replies)]
        return nb.select(self.reqs, reps, [obj()], [], NoCopies())

    def test_fewest_particulars_wins(self):
        chosen, report = self.run_select([draft(text=draft_text("In 1848 Mr Lindqvist said so.")), draft(), draft(text=draft_text("Mr Okonkwo agreed."))])
        self.assertEqual(len(chosen), 1)
        self.assertEqual(chosen[0]["draft"], self.reqs[1]["id"])
        self.assertEqual(chosen[0]["particulars"], 0)
        self.assertEqual(report["replied"], 3)

    def test_bad_drafts_are_refused(self):
        chosen, report = self.run_select(["not json", draft(text_words=40), draft(continues=True)])
        self.assertEqual(chosen, [])
        self.assertEqual(report["reasons"], {"invalid": 1, "words": 1, "continues": 1})

    def test_letters_cut_offs_and_titles_are_judged(self):
        reps = [{"id": self.reqs[0]["id"], "reply": draft(kind="letter", to="Karl Marx")},
                {"id": self.reqs[1]["id"], "reply": draft(), "finish_reason": "length"},
                {"id": self.reqs[2]["id"], "reply": draft(title="On the Market Hall and the Verdict")}]
        chosen, report = nb.select(self.reqs, reps, [obj()], [], NoCopies())
        self.assertEqual([c["draft"] for c in chosen], [self.reqs[2]["id"]])     # a title in title case is no name
        self.assertEqual(report["reasons"], {"addressed": 1, "cut": 1})

    def test_target_is_tidied(self):
        reps = [{"id": self.reqs[0]["id"], "reply": "<think>x</think>" + draft(title="  On the\nmarket hall ", to="", text="\n" + draft_text("") + "\n")}]
        chosen, _ = nb.select(self.reqs, reps, [obj()], [], NoCopies())
        w = chosen[0]["writing"]
        self.assertEqual((w["title"], w["to"]), ("On the market hall", None))
        self.assertEqual(w["text"], w["text"].strip())

    def test_receipts_stand_in_for_a_missing_stream(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            rec = Path(d) / "needle-6b" / "job-needle-6b-2" / "receipts"
            rec.mkdir(parents=True)
            def receipt(stem, rid, content, status=200, error=None):
                (rec / f"{stem}.begin.json").write_text(json.dumps({"request_id": rid}))
                (rec / f"{stem}.done.json").write_text(json.dumps({"error": error, "http_status": status}))
                (rec / f"{stem}.response.bin").write_bytes(json.dumps({"choices": [{"message": {"content": content}, "finish_reason": "stop"}]}).encode())
            receipt("a", "6b|x|d1", "one")
            receipt("b", "6b|y|d1", "two", status=500, error="boom")
            (rec / "c.begin.json").write_text(json.dumps({"request_id": "6b|z|d1"}))          # begun, never done
            whole = Path(d) / "REPLIES-needle-6b-1.jsonl"
            whole.write_text(json.dumps({"id": "6b|x|d0", "reply": "zero"}) + "\n")
            reps, sources = nb.read_replies([whole, Path(d) / "REPLIES-needle-6b-2.jsonl", Path(d) / "REPLIES-needle-6b-3.jsonl"], box_out=d)
        self.assertEqual([r["id"] for r in reps], ["6b|x|d0", "6b|x|d1"])
        self.assertEqual(reps[1]["finish_reason"], "stop")
        self.assertEqual([v["replies"] for v in sources.values()], [1, 1, 0])

    def test_copies_refuse(self):
        class Copied:
            def runs(self, text, obj_text):
                return ["a twelve word run"]
        reps = [{"id": r["id"], "reply": draft()} for r in self.reqs]
        chosen, report = nb.select(self.reqs, reps, [obj()], [], Copied())
        self.assertEqual(chosen, [])
        self.assertEqual(report["reasons"], {"copies": 3})


def draft_text(extra):
    return " ".join(["The city rebuilds what it once let fall, and in that it knows itself."] * 15) + " " + extra


class Rows(unittest.TestCase):
    def test_rows_leave_the_shelf_out(self):
        chosen = [{"id": f"ce|2026-11-14|{i}", "draft": f"6b|ce|2026-11-14|{i}|d0", "particulars": 0,
                   "writing": json.loads(draft())} for i in range(1, 41)]
        objects = [obj(i) for i in range(1, 41)]
        train, held, report = nb.build_rows(chosen, objects, FakeServer(), "SYSTEM")
        self.assertEqual(len(held), nb.HELD_MIN)
        self.assertEqual(len(train) + len(held), 40)
        r = train[0]
        self.assertNotIn("From your shelf", r["prompt"])
        self.assertIn("Before you:", r["prompt"])
        self.assertEqual(json.loads(r["target"])["continues"], False)
        self.assertEqual(list(json.loads(r["target"])), ["title", "kind", "to", "continues", "text"])
        self.assertEqual(r["messages"][1]["content"], nb.user_of(objects[int(r["id"].rsplit("|", 1)[1]) - 1]))

    def test_long_rows_are_dropped(self):
        chosen = [{"id": "ce|2026-11-14|1", "draft": "x", "particulars": 0, "writing": json.loads(draft(text_words=1500))}]
        train, held, report = nb.build_rows(chosen, [obj()], FakeServer(), "SYSTEM")
        self.assertEqual(train + held, [])
        self.assertEqual(report["dropped"], {"over the proven length": 1})


if __name__ == "__main__":
    unittest.main()
