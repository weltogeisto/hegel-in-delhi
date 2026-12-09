import hashlib
import json
import random
import tempfile
import unittest
from pathlib import Path

from tools import essay5_train as e5
from tools import voice4
from world import works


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


def sha_of(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class EssayBuildTest(unittest.TestCase):
    """build, instrument and adapter-requests on synthetic passages and cards."""

    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.f = Path(self.td.name)
        self.rows = []
        for work, n in (("solger", 6), ("gita", 3), ("reformbill", 3), ("goerres", 2)):
            for i in range(n):
                text = " ".join(f"{work}{i}w{j}" for j in range(100)) + "."
                self.rows.append({"id": f"{work}{i}", "work": work, "title": f"Titel {work}", "head": f"Kopf {work}", "first": i % 2 == 0,
                                  "set": "held" if i == n - 1 else "train", "words": 100, "text": text})
        voice4.put(self.f / "PASSAGES.jsonl", self.rows)
        self.cards = [{"id": p["id"], "card": "\n".join(f"- line {k} of {p['id']}" for k in range(6))} for p in self.rows]

    def tearDown(self):
        self.td.cleanup()

    def put_cards(self):
        voice4.put(self.f / "CARDS.jsonl", self.cards)

    def read(self, name):
        return voice4.rows(self.f / name)

    def test_the_prompt_bytes(self):
        self.assertEqual(works.essay5_prompt("Über Solger", ["- a", "- b"]), "Über Solger\n\n[The material:\n- a\n- b]\n\n")
        self.assertEqual(works.essay5_prompt("Über Solger", ["- a"], goes_on=True), "Über Solger\n\n[The material:\n- a]\n[The piece goes on.]\n\n")

    def test_build_leaves_out_dev_sealed_and_copying_cards_and_makes_one_row_a_passage(self):
        self.cards[0]["card"] = "- " + " ".join(self.rows[0]["text"].split()[:e5.v4t.LEAK_RUN + 1])        # copies his words
        self.cards[1]["card"] = "\n".join(["- der", "- die", "- und", "- nicht", "- ich", "- das"])          # written in German
        self.cards.pop(2)                                                                                    # no card at all
        self.put_cards()
        res = e5.cmd_build(self.f)
        train, held = self.read("TRAIN.jsonl"), self.read("HELDOUT.jsonl")
        ids = [r["id"] for r in train + held]
        self.assertEqual(sorted(ids), ["gita0", "gita1", "gita2", "solger3", "solger4", "solger5"])
        self.assertEqual([r["id"] for r in held], ["solger5", "gita2"] if held[0]["id"] == "solger5" else ["gita2", "solger5"])
        self.assertEqual(res["copy_rule_drops"], 2)
        man = json.loads((self.f / "TRAIN-MANIFEST.json").read_text())
        self.assertEqual((man["passages"], man["rows"], man["held"]), (4, 4, 2))
        self.assertEqual(man["dropped"]["copied"], ["solger0", "solger1"])
        self.assertEqual(man["dev"]["reformbill"]["passages"], 3)
        self.assertEqual(man["sealed"]["goerres"], {"passages": 2, "after_copy_rule": 2, "ids": ["goerres0", "goerres1"]})
        self.assertEqual(man["sha256"]["TRAIN.jsonl"], sha_of(self.f / "TRAIN.jsonl"))
        by_id = {r["id"]: r for r in train + held}
        self.assertEqual(by_id["gita1"]["target"], next(p for p in self.rows if p["id"] == "gita1")["text"])
        self.assertTrue(by_id["gita1"]["prompt"].startswith("Kopf gita\n\n[The material:\n"))
        self.assertTrue(by_id["gita1"]["prompt"].endswith("]\n[The piece goes on.]\n\n"))
        self.assertFalse(by_id["gita0"]["prompt"].endswith("goes on.]\n\n"))

    def test_the_order_is_drawn_by_the_seed_and_is_stable(self):
        self.put_cards()
        e5.cmd_build(self.f)
        first = (self.f / "TRAIN.jsonl").read_bytes()
        e5.cmd_build(self.f)
        self.assertEqual(first, (self.f / "TRAIN.jsonl").read_bytes())
        lines = self.cards[3]["card"].split("\n")
        want = list(lines)
        random.Random(f"{e5.SEED}|order|solger3").shuffle(want)
        row = next(r for r in self.read("TRAIN.jsonl") if r["id"] == "solger3")
        self.assertEqual(row["prompt"], "Kopf solger\n\n[The material:\n" + "\n".join(want) + "]\n[The piece goes on.]\n\n")
        self.assertNotEqual(want, lines)

    def test_the_leak_check_raises(self):
        dev = next(p for p in self.rows if p["id"] == "reformbill0")
        self.rows[3]["text"] = " ".join(dev["text"].split()[10:30]) + " " + self.rows[3]["text"]            # solger3 holds reformbill words
        voice4.put(self.f / "PASSAGES.jsonl", self.rows)
        self.put_cards()
        with self.assertRaisesRegex(ValueError, "leak"):
            e5.cmd_build(self.f)

    def test_the_instrument_ids_and_params(self):
        self.cards[10]["card"] = "- " + " ".join(self.rows[10]["text"].split()[:13])                         # reformbill1 copies
        self.put_cards()
        e5.cmd_instrument(self.f, "reformbill", soul="SOUL")
        reqs = self.read("REQUESTS-instrument-reformbill.jsonl")
        self.assertEqual([r["id"] for r in reqs], ["essay|P0|reformbill0", "real|reformbill0", "essay|P0|reformbill2", "real|reformbill2"])
        self.assertEqual(reqs[0]["params"], {"seed": voice4.SEED, "temperature": 0.7, "max_tokens": 1100, "cache_prompt": False})
        self.assertEqual(reqs[0]["messages"][0], {"role": "system", "content": "SOUL"})
        self.assertEqual(reqs[0]["messages"][1]["content"],
                         "Titel reformbill.\n\nThe material:\n" + self.cards[9]["card"] + "\n\nWrite this passage of your piece in German, as you wrote in "
                         "1831: about 100 words. " + e5.ESSAY_FACTS + "Answer with the passage only.")
        self.assertEqual(reqs[1]["params"], dict(voice4.T0, max_tokens=1400))
        self.assertEqual(reqs[1]["messages"][1]["content"], self.rows[9]["text"])

    def test_the_words_are_rounded_with_the_floor_of_voice4(self):
        self.assertIn("about 80 words", e5.essay_messages("s", "T", "- a", 1831, 20)[1]["content"])
        self.assertIn("about 240 words", e5.essay_messages("s", "T", "- a", 1831, 238)[1]["content"])

    def test_the_year_and_the_soul(self):
        self.assertEqual(e5.year_of("reformbill"), 1831)
        names = ["soul-1822.md", "soul-1824.md", "soul-1827.md", "other.md"]
        self.assertEqual((e5.soul_year(1831, names), e5.soul_year(1826, names), e5.soul_year(1824, names)), (1827, 1824, 1824))

    def test_the_adapter_requests_and_the_translations(self):
        self.put_cards()
        e5.cmd_adapter_requests(self.f, "reformbill", [0.5, 1], tag="c40")
        reqs = self.read("REQUESTS-adapter-c40-reformbill.jsonl")
        self.assertEqual([r["id"] for r in reqs][:4], ["essay|T5c40@0.5|reformbill0", "essay|T5c40@1|reformbill0",
                                                       "essay|T5c40@0.5|reformbill1", "essay|T5c40@1|reformbill1"])
        self.assertEqual(reqs[1]["params"], {"seed": voice4.SEED, "temperature": 0.7, "n_predict": 700, "lora": [{"id": 0, "scale": 1.0}],
                                              "cache_prompt": False})
        self.assertEqual(reqs[0]["prompt"], "Kopf reformbill\n\n[The material:\n" + self.cards[9]["card"] + "]\n\n")
        self.assertTrue(reqs[2]["prompt"].endswith("]\n[The piece goes on.]\n\n"))
        e5.cmd_adapter_requests(self.f, "reformbill", [1])
        self.assertTrue((self.f / "REQUESTS-adapter-reformbill.jsonl").exists())
        voice4.put(self.f / "REPLIES-x.jsonl", [{"id": "essay|P0|reformbill0", "reply": "Text."}, {"id": "real|reformbill0", "reply": "No."}])
        e5.cmd_translate(self.f, "REPLIES-x.jsonl", "REQUESTS-t.jsonl")
        got = self.read("REQUESTS-t.jsonl")
        self.assertEqual([r["id"] for r in got], ["english|P0|reformbill0"])
        self.assertEqual(got[0]["messages"][1]["content"], "Text.")
