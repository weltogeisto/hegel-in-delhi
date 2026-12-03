import json
import tempfile
import unittest
from pathlib import Path

from tools import essay5_train as e5
from tools import voice4


def para(word, n=120):
    return " ".join([word] * n) + "."


class EssayPassagesTest(unittest.TestCase):
    TEXTS = {"solger": "# Über Solger\n\n" + "\n\n".join(para(f"Wort{i % 3}") for i in range(30)),
             "reden": "# Am 29. September 1809\n\n" + para("Bildung") + "\n\n# Am 14. September 1810\n\n" + para("Zucht")}

    def test_sections_split_at_headings_and_every_tenth_passage_is_held(self):
        got = e5.passages(self.TEXTS)
        self.assertEqual({p["work"] for p in got}, {"solger", "reden"})
        sol = [p for p in got if p["work"] == "solger"]
        self.assertEqual([p["set"] for p in sol].count("held"), len(sol) // e5.HELD_EVERY)
        self.assertTrue(all(voice4.LO <= p["words"] <= voice4.HI for p in got))
        reden = [p for p in got if p["work"] == "reden"]
        self.assertEqual([p["head"] for p in reden], ["Am 29. September 1809", "Am 14. September 1810"])
        self.assertTrue(all(p["first"] for p in reden))
        self.assertEqual(got, e5.passages(self.TEXTS))                     # the same input, the same passages

    def test_the_cards_ask_for_his_material_not_his_judgment(self):
        with tempfile.TemporaryDirectory() as td:
            res = e5.cmd_passages(td, self.TEXTS)
            self.assertEqual(res["dropped_ocr"], 0)
            e5.cmd_cards(td)
            reqs = [json.loads(l) for l in (Path(td) / "REQUESTS-cards.jsonl").read_text().splitlines()]
            self.assertEqual(len(reqs), res["passages"]["rows"])
            self.assertEqual(reqs[0]["messages"][0]["content"], e5.ESSAY_CARD)
            self.assertEqual(reqs[0]["params"]["temperature"], 0)
            self.assertIn("Do not list the writer's own judgments", e5.ESSAY_CARD)

    def test_only_the_held_essays_and_the_two_shelf_pieces_are_sources(self):
        import corpus
        ids = {w["id"] for w in corpus.WORKS if w.get("held") or w["id"] in e5.SHELF_PIECES}
        self.assertIn("reformbill", ids)
        self.assertIn("gita", ids)
        self.assertNotIn("briefe-1", ids)
        self.assertNotIn("phaen", ids)
