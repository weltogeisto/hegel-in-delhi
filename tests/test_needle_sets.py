import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / "tools")]

import needle_sets as ns  # noqa: E402
from world import contract  # noqa: E402


def sit():
    return {"id": "2026-11-26T06:40", "day": "Thursday 26 November", "time": "06:40", "place": "home", "weather": "20 °C, clear",
            "aqi": "150", "outfit": "kurta", "imprest_left": 5000, "cash_label": "Cash", "present": [], "open_now": ["home"],
            "event": "You wake. Headlines: one; two."}


class Pairs(unittest.TestCase):
    def test_no_waking_meets_a_piece_twice(self):
        wakings = [f"w{i}" for i in range(10)]
        pieces = [{"date": "2026-12-10", "i": i} for i in range(20)]
        got = ns.pair(wakings, pieces, n=40, seed=1)
        self.assertEqual(len(got), 40)
        self.assertEqual({w for w, _ in got}, set(wakings))
        self.assertEqual(len({(w, p["i"]) for w, p in got}), 40)
        self.assertTrue(all(sum(p["i"] == k for _, p in got) == 2 for k in range(20)))

    def test_too_few_pieces_is_refused(self):
        with self.assertRaises(ValueError):
            ns.pair(["a", "b"], [{"date": "d", "i": 0}], n=4)

    def test_pieces_take_the_body_else_the_summary(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "feeds").mkdir()
            (Path(t) / "feeds" / "papers-2026-12-10.json").write_text(json.dumps([
                {"title": "A", "summary": "s", "body": "b", "source": "X"}, {"title": "B", "summary": "s2", "source": "Y"},
                {"title": "C", "summary": "", "source": "Z"}]), encoding="utf-8")
            got = ns.pieces_of(t, ("2026-12-10", "2026-12-11"))
        self.assertEqual([(p["title"], p["text"]) for p in got], [("A", "b"), ("B", "s2")])


class Moment(unittest.TestCase):
    def test_a_paper_piece_is_read_at_home_thirty_minutes_on(self):
        b = {"id": "p01", "how": "paper", "material": {"source": "The Paper", "title": "T", "text": "Body."}}
        s = ns.moment(sit(), b)
        self.assertEqual((s["time"], s["id"]), ("07:10", "2026-11-26T07:10"))
        self.assertEqual(s["event"], "At home you take up The Paper and read: T.")
        self.assertIn("\nThe piece, as the paper prints it: Body.", contract.render(s))

    def test_a_ceiling_object_is_a_piece_read_at_home(self):
        b = {"id": "c-b01", "how": "paper", "material": {"source": "Wikipedia", "title": "Art", "text": "Head\nIntro text."}}
        s = ns.moment(sit(), b)
        self.assertEqual(s["event"], "At home you take up Wikipedia and read: Art.")
        self.assertEqual(s["paper"], "Head\nIntro text.")
        with self.assertRaises(ValueError):
            ns.moment(sit(), dict(b, how="lookup"))      # no phone on these mornings, and a sitting shows only the papers

    def test_bare_is_the_waking_and_away_from_home_is_refused(self):
        self.assertEqual(ns.moment(sit(), {"id": "z01", "how": "bare", "material": None}), sit())
        with self.assertRaises(ValueError):
            ns.moment(dict(sit(), place="lodhi"), {"id": "p", "how": "paper", "material": {"source": "S", "title": "T", "text": "x"}})


class Arms(unittest.TestCase):
    def test_arm_names(self):
        self.assertEqual(ns.parse_arm("L2"), ("L2", "L", None, 0.0, True))
        self.assertEqual(ns.parse_arm("Wn"), ("Wn", "W", None, 0.0, False))
        self.assertEqual(ns.parse_arm("X:1:0.75:n"), ("X1-075n", "X", 1, 0.75, False))
        for bad in ("X:1:0:t", "X:a:1:t", "X:1:1.0:x", "M"):
            with self.assertRaises(ValueError):
                ns.parse_arm(bad)

    def test_an_adapter_the_server_lacks_is_refused(self):
        with self.assertRaises(ValueError):
            ns.arm_requests("X:2:1.0:t", {"id": "p01"}, None, None, 2)

    def test_every_adapter_is_named_with_its_scale(self):
        self.assertEqual(ns.lora(2), [{"id": 0, "scale": 0.0}, {"id": 1, "scale": 0.0}])
        self.assertEqual(ns.lora(2, 1, 1.5), [{"id": 0, "scale": 0.0}, {"id": 1, "scale": 1.5}])

    def test_thinking_keeps_the_answers_room(self):
        self.assertEqual(ns.params(5, True), {"seed": 5, "temperature": 0.7, "max_tokens": 3148, "reasoning_budget_tokens": 2048,
                                              "template_kwargs": {"enable_thinking": True}})
        self.assertEqual(ns.params(5, False), {"seed": 5, "temperature": 0.7, "max_tokens": 1100,
                                               "template_kwargs": {"enable_thinking": False}})

    def test_the_decision_is_held_to_writing_here_and_nothing_else_changes(self):
        s = ns.write_only(contract.SCHEMA, "home")
        self.assertEqual(s["properties"]["action"]["enum"], ["write"])
        self.assertEqual(s["properties"]["place"]["enum"], ["home"])
        self.assertEqual(contract.SCHEMA["properties"]["action"]["enum"], contract.ACTIONS)
        self.assertEqual({k: v for k, v in s["properties"].items() if k not in ("action", "place")},
                         {k: v for k, v in contract.SCHEMA["properties"].items() if k not in ("action", "place")})
        with self.assertRaises(ValueError):
            ns.write_only(contract.SCHEMA, "the moon")

    def test_shards_keep_a_brief_whole(self):
        items = [{"id": f"{a}|b{i}"} for i in range(5) for a in ("L", "W")]
        parts = ns.shard(items, lambda r: r["id"].split("|")[1])
        self.assertEqual(sum(map(len, parts)), 10)
        for p in parts:
            briefs = {r["id"].split("|")[1] for r in p}
            self.assertEqual(len(p), 2 * len(briefs))

    def test_only_a_write_decision_with_a_thought_is_kept(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "R.jsonl"
            p.write_text("".join(json.dumps(x) + "\n" for x in [
                {"id": "D|a", "reply": json.dumps({"action": "write", "thought": "I will write."}), "finish_reason": "stop"},
                {"id": "D|b", "reply": json.dumps({"action": "write", "thought": " "}), "finish_reason": "stop"},
                {"id": "D|c", "reply": "{\"action\": \"wri", "finish_reason": "length"}]), encoding="utf-8")
            got, bad = ns.decided([p])
        self.assertEqual(list(got), ["a"])
        self.assertEqual(got["a"][0], got["a"][0].strip())
        self.assertEqual(sorted(bad), ["b", "c"])

    def test_sealed_seed_must_name_exactly_the_papers_it_was_drawn_from(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "feeds").mkdir()
            f = Path(t) / "feeds" / "papers-2026-12-13.json"
            f.write_text(json.dumps([{"title": "A", "summary": "s"}]), encoding="utf-8")
            rec = {"set": "SEALED", "seed": 7, "papers-2026-12-13.json": ns.sha(f)}
            self.assertEqual(ns.seed_checked(rec, t), 7)
            for bad in (dict(rec, set="DEV"), dict(rec, seed="7"), dict(rec, **{"papers-2026-12-12.json": "x"}),
                        {"set": "SEALED", "seed": 7}):
                with self.assertRaises(ValueError):
                    ns.seed_checked(bad, t)
            f.write_text(json.dumps([{"title": "B", "summary": "s"}]), encoding="utf-8")     # a piece changed after the draw
            with self.assertRaises(ValueError):
                ns.seed_checked(rec, t)

    def test_sealed_leaves_out_what_dev_showed_and_pairs_as_dev_p(self):
        free = [f"2026-11-{d:02d}" for d in range(1, 11)]
        pieces = [{"date": "2026-12-13", "i": i, "source": "P", "title": f"Title {i}", "text": "t", "link": f"u{i}"} for i in range(13)]
        seen = {"title  0".casefold(), "u1"}                    # a title (case and spacing ignored) and a link DEV already showed
        briefs, wakings, fresh, dropped = ns.sealed_briefs(free, pieces, 1676554357, {" ".join(k.split()) for k in seen})
        self.assertEqual(dropped, 2)
        self.assertEqual([b["id"] for b in briefs], [f"s{k:02d}" for k in range(1, 41)])
        self.assertTrue(all(b["set"] == "SEALED" and b["how"] == "paper" for b in briefs))
        self.assertFalse({b["piece"][1] for b in briefs} & {0, 1})
        self.assertEqual(sorted(wakings), sorted(free))
        self.assertEqual(len({(b["morning"], b["piece"][1]) for b in briefs}), 40)          # no waking meets a piece twice
        self.assertEqual(briefs, ns.sealed_briefs(free, pieces, 1676554357, {" ".join(k.split()) for k in seen})[0])
        self.assertNotEqual(briefs, ns.sealed_briefs(free, pieces, 1, set())[0])
        with self.assertRaises(ValueError):
            ns.sealed_briefs(free[:9], pieces, 1)

    def test_frozen_mornings(self):
        self.assertEqual(ns.day_n(12), "2026-10-13")
        self.assertIn("2026-12-10", ns.FROZEN)
        self.assertIn("2026-11-14", ns.FROZEN)


if __name__ == "__main__":
    unittest.main()
