"""Tests for the Häresiarch dream engine, Morning Desk ablation, density scoring, frozen-core LoRA flag,
and world memory ablation controls."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from haeresiarch import __main__ as hmain
from haeresiarch import dream
from haeresiarch.worlds import hegel_delhi
from pc import train_letters as tl
from world.config import Config
from world.memory import Memory


def _make_day(n, date_str, cash, owed_ramesh, work_title, sittings, reflection_text, owl_text=None):
    return {
        "format": 1,
        "n": n,
        "date": date_str,
        "complete": True,
        "steps": [
            {"t": "07:00", "decision": {"action": "stay", "place": "home", "thought": f"Morning thought on {date_str}."},
             "mind": {"source": "mind", "attempts": 1, "draws": {"n": 1, "refused": 0, "echo": 0}}}
        ],
        "entries": [
            {"t": "08:00", "k": "writing", "title": work_title, "text": reflection_text},
            {"t": "09:00", "k": "said", "by": "Ramesh", "text": "Tea is ready on the verandah."},
        ],
        "owl": {"diary": owl_text} if owl_text else {},
        "state": {
            "place": "home",
            "imprest": cash,
            "wearing": "kurta",
            "people": ["ramesh", "nidhi"],
            "met_days": {"ramesh": ["2026-10-02"], "nidhi": ["2026-10-03"]},
            "owed": [{"to": "Ramesh", "amount": owed_ramesh, "since": "2026-10-03"}],
            "works": [{"id": "notes-delhi", "title": work_title, "sittings": sittings, "started": "2026-10-03", "last": date_str}],
            "engagements": [{"what": "German lesson", "t": "17:00", "from": "2026-10-04"}],
            "theses": [{"id": "india", "text": "India stands outside world history", "status": "shaken"}],
            "refused": {},
        },
    }


def _make_life(root):
    days_dir = Path(root) / "days"
    days_dir.mkdir(parents=True, exist_ok=True)
    # Prologue (n=1, G=0) + 3 lived days (G=1,2,3)
    d0 = _make_day(1, "2026-10-02", 10501, 0, "Prologue", 1, "Prologue text.")
    d0["steps"] = []
    d1 = _make_day(
        2, "2026-10-03", 9700, 800, "Notes on Delhi", 1,
        "Ramesh brought tea on the verandah while I weighed my notes on Delhi and the thesis that India stands outside world history. "
        "The Directorate file, the morning traffic along Tughlak Road, and Nidhi's sharp questions pressed against the old lecture framing in concrete ways.",
        owl_text="Ramesh waited on the verandah while Hegel revised his Notes on Delhi and considered the 800 rupees owed for household expenses and the evening German lesson.",
    )
    d2 = _make_day(
        3, "2026-10-04", 9100, 1200, "Notes on Delhi", 2,
        # Deliberate echo of d1's opening 12 words (40+ words long) -> must be dropped by echo guard
        "Ramesh brought tea on the verandah while I weighed my notes on Delhi and repeated the same opening words without any real change "
        "in thought, adding filler sentences about the weather, the verandah table, the morning walk, and the quiet street outside the bungalow gate.",
    )
    d3 = _make_day(
        4, "2026-10-05", 8500, 1600, "Notes on Delhi", 3,
        # Deliberately ungrounded (40+ words, mentions zero ledger entity/work/thesis token) -> must be dropped
        "Cloud shapes drifted across the blue horizon while distant birds circled quietly above empty meadows far away "
        "from every brick house, every quiet corridor, every paved road, and every familiar obligation of daily routine "
        "as soft afternoon sunlight faded slowly behind tall trees.",
    )
    for d in (d0, d1, d2, d3):
        (days_dir / f"{d['date']}.json").write_text(json.dumps(d), encoding="utf-8")
    return Path(root)


def _write_real_corpus(root, n_train=20, n_held=4):
    train_p = Path(root) / "real_train.jsonl"
    held_p = Path(root) / "real_held.jsonl"
    train_rows = [
        {"id": f"real_t_{i}", "prompt": f"Hegel an Niethammer, {i}. Okt. 1824\n\n[The record:\n- Fact {i}]\n\n",
         "target": f"Real authentic Hegel training passage number {i} with distinct nineteenth-century phrasing."}
        for i in range(n_train)
    ]
    held_rows = [
        {"id": f"real_h_{i}", "prompt": f"Hegel an seine Frau, {i}. Sept. 1824\n\n[The record:\n- Held {i}]\n\n",
         "target": f"Real authentic Hegel held-out passage number {i} kept strictly out of training."}
        for i in range(n_held)
    ]
    train_p.write_text("".join(json.dumps(r) + "\n" for r in train_rows), encoding="utf-8")
    held_p.write_text("".join(json.dumps(r) + "\n" for r in held_rows), encoding="utf-8")
    return train_p, held_p


class DreamCompilerTest(unittest.TestCase):
    def test_compile_dream_validates_with_train_letters_and_enforces_real_floor(self):
        with tempfile.TemporaryDirectory() as td:
            life = _make_life(Path(td) / "life")
            real_t, real_h = _write_real_corpus(td, n_train=18, n_held=3)
            out = Path(td) / "dream_out"
            manifest = dream.compile_dream(
                hegel_delhi, life, up_to_g=3, real_train_paths=[real_t], out_dir=out,
                real_heldout_paths=[real_h], min_real_share=0.50, seed=42,
            )
            self.assertGreaterEqual(manifest["actual_real_share"], 0.50)
            self.assertGreater(manifest["counts"]["episodic_found"], 0)
            # Echo on d2 and ungrounded reflection on d3 must be filtered out
            self.assertGreaterEqual(manifest["counts"]["reflections_dropped"]["echo"], 1)
            self.assertGreaterEqual(manifest["counts"]["reflections_dropped"]["ungrounded"], 1)
            # Output JSONLs must strictly pass pc/train_letters.py validate()
            tr_rows, ho_rows = tl.validate(out / "DREAM-TRAIN.jsonl", out / "DREAM-HELDOUT.jsonl")
            self.assertEqual(len(tr_rows), manifest["counts"]["train_total"])
            self.assertEqual(len(ho_rows), manifest["counts"]["heldout_total"])
            self.assertFalse({r["target"] for r in tr_rows} & {r["target"] for r in ho_rows})

    def test_real_floor_caps_lived_rows_when_real_corpus_is_small(self):
        with tempfile.TemporaryDirectory() as td:
            life = _make_life(Path(td) / "life")
            real_t, real_h = _write_real_corpus(td, n_train=4, n_held=2)
            out = Path(td) / "dream_small"
            manifest = dream.compile_dream(
                hegel_delhi, life, up_to_g=3, real_train_paths=[real_t], out_dir=out,
                real_heldout_paths=[real_h], min_real_share=0.60, seed=7,
            )
            self.assertGreaterEqual(manifest["actual_real_share"], 0.60)
            tl.validate(out / "DREAM-TRAIN.jsonl", out / "DREAM-HELDOUT.jsonl")

    def test_morning_desk_ablates_requested_kinds_and_subjects(self):
        with tempfile.TemporaryDirectory() as td:
            life = _make_life(Path(td) / "life")
            desk = dream.morning_desk(hegel_delhi, life, g=3, ablate_kinds=("owed", "engagement"), ablate_subjects=("nidhi",))
            shown_kinds = {f["kind"] for f in desk["shown_facts"]}
            ablated_kinds = {f["kind"] for f in desk["ablated_facts"]}
            self.assertNotIn("owed", shown_kinds)
            self.assertNotIn("engagement", shown_kinds)
            self.assertIn("owed", ablated_kinds)
            self.assertIn("engagement", ablated_kinds)
            self.assertNotIn("German lesson", desk["text"])
            self.assertIn("purse", desk["text"])

    def test_density_score_passes_on_gain_and_fails_on_hallucination_or_ppl_drift(self):
        items = [
            {"id": "q1", "kind": "owed", "subject": "Ramesh", "question": "How many rupees do I owe Ramesh?", "answer": 800, "form": "number"},
            {"id": "q2", "kind": "cash", "subject": "purse", "question": "How many rupees in my purse?", "answer": 9700, "form": "number"},
            {"id": "q3", "kind": "met", "subject": "Nidhi", "question": "Have I met Nidhi?", "answer": "yes", "form": "yes_no"},
            {"id": "q4", "kind": "engagement", "subject": "German lesson", "question": "When is the German lesson?", "answer": "17:00", "form": "text"},
        ]
        ablated = ["q1", "q2", "q3", "q4"]
        base_r = {"q1": "I do not know.", "q2": "I do not know.", "q3": "I am unsure.", "q4": "I cannot say."}
        core_r = {"q1": "I do not know.", "q2": "9700 rupees.", "q3": "I am unsure.", "q4": "I cannot say."}
        dream_good = {"q1": "800 rupees.", "q2": "9700 rupees.", "q3": "Yes.", "q4": "17:00."}
        res = dream.density_score(items, ablated, base_r, core_r, dream_good, core_real_ppl=1.74, dream_real_ppl=1.76)
        self.assertTrue(res["densified"])
        self.assertEqual(res["arms"]["dream"]["right_share"], 1.0)
        self.assertEqual(res["arms"]["core"]["right_share"], 0.25)
        self.assertAlmostEqual(res["density_gain_vs_core"], 0.75)

        # Real-text perplexity drift fails the gate even when recall improves
        res_ppl = dream.density_score(items, ablated, base_r, core_r, dream_good, core_real_ppl=1.74, dream_real_ppl=1.95)
        self.assertFalse(res_ppl["densified"])
        self.assertFalse(res_ppl["gates"]["real_voice_preserved"])

        # High hallucination rate fails the gate
        dream_halluc = {"q1": "800 rupees.", "q2": "500 rupees.", "q3": "No.", "q4": "17:00."}
        res_hal = dream.density_score(items, ablated, base_r, core_r, dream_halluc)
        self.assertFalse(res_hal["densified"])
        self.assertFalse(res_hal["gates"]["hallucination_within_margin"])

    def test_cli_dream_and_density_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            life = _make_life(Path(td) / "life")
            real_t, real_h = _write_real_corpus(td, n_train=16, n_held=2)
            out_d = Path(td) / "cli_dream"
            rc = hmain.main(["dream", "--binding", "hegel_delhi", "--life", str(life), "--up-to", "3",
                             "--real", str(real_t), "--real-heldout", str(real_h), "--out", str(out_d)])
            self.assertEqual(rc, 0)
            self.assertTrue((out_d / "DREAM-MANIFEST.json").is_file())

            exam_p = Path(td) / "EXAM.jsonl"
            exam_p.write_text(json.dumps({"id": "q1", "kind": "owed", "subject": "Ramesh", "question": "How much?", "answer": 800, "form": "number"}) + "\n")
            abl_p = Path(td) / "ABLATED.json"
            abl_p.write_text(json.dumps({"ids": ["q1"]}))
            for name, reply in (("base.jsonl", "I do not know."), ("core.jsonl", "I do not know."), ("dream.jsonl", "800 rupees.")):
                (Path(td) / name).write_text(json.dumps({"id": "q1", "reply": reply}) + "\n")
            out_s = Path(td) / "cli_density"
            rc2 = hmain.main(["density", "--exam", str(exam_p), "--ablated", str(abl_p),
                              "--base", str(Path(td) / "base.jsonl"), "--core", str(Path(td) / "core.jsonl"),
                              "--dream", str(Path(td) / "dream.jsonl"), "--out", str(out_s)])
            self.assertEqual(rc2, 0)
            scored = json.loads((out_s / "DENSITY.json").read_text(encoding="utf-8"))
            self.assertTrue(scored["densified"])


class FrozenCoreAndMemoryAblationTest(unittest.TestCase):
    def test_train_letters_accepts_core_adapter_flag_and_records_it(self):
        args = tl.parser().parse_args(["--train", "t.jsonl", "--heldout", "h.jsonl", "--core-adapter", "/path/to/core"])
        self.assertEqual(args.core_adapter, "/path/to/core")
        hp = tl.hyperparameters(args)
        self.assertEqual(hp["core_adapter"], "/path/to/core")
        args_plain = tl.parser().parse_args(["--train", "t.jsonl", "--heldout", "h.jsonl"])
        self.assertNotIn("core_adapter", tl.hyperparameters(args_plain))

    def test_config_and_memory_ablation_switches(self):
        cfg_default = Config({"HEGEL_ENV": "/nonexistent"})
        self.assertEqual(cfg_default.memory_ablate, set())
        self.assertEqual(cfg_default.memory_lookback, 14)
        self.assertEqual(cfg_default.memory_max_total, 850)

        cfg_ablate = Config({"HEGEL_ENV": "/nonexistent", "HEGEL_MEMORY_ABLATE": "people,nights",
                             "HEGEL_MEMORY_LOOKBACK": "60", "HEGEL_MEMORY_MAX_TOTAL": "2400"})
        self.assertEqual(cfg_ablate.memory_ablate, {"people", "nights"})
        self.assertEqual(cfg_ablate.memory_lookback, 60)
        self.assertEqual(cfg_ablate.memory_max_total, 2400)

        with self.assertRaisesRegex(ValueError, "HEGEL_MEMORY_ABLATE"):
            Config({"HEGEL_ENV": "/nonexistent", "HEGEL_MEMORY_ABLATE": "bogus"})

        # Memory(ablate={'all'}).recall returns [] without touching day files
        mem = Memory(days=None, world=None, ablate={"all"})
        self.assertEqual(mem.recall({"place": "home"}, {"present": []}, {"date": "2026-10-05"}), [])


if __name__ == "__main__":
    unittest.main()
