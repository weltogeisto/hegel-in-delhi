"""The first dream (haeresiarch/dream.py): rows, requests, truth and the marker, on the toy world and on the Hegel binding
lived by the world's stand-in mind. Nothing here trains or calls a model.

    python3 -m unittest tests/test_haeresiarch_dream.py"""
import contextlib
import importlib.util
import io
import json
import re
import shutil
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

import run_requests  # noqa: E402
from haeresiarch import dream, exam, worlds  # noqa: E402
from haeresiarch.worlds import hegel_delhi as H  # noqa: E402
from haeresiarch.worlds import toy  # noqa: E402
from tests.test_haeresiarch_core import make_attempt  # noqa: E402
from tests.test_haeresiarch_hegel import MIND, hegel_attempt, run  # noqa: E402
from tests.test_page import TODAY, letters, synthetic  # noqa: E402
from world import page  # noqa: E402

_spec = importlib.util.spec_from_file_location("train_letters", REPO / "pc" / "train_letters.py")
TRAIN_LETTERS = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(TRAIN_LETTERS)


def call(argv):
    """(exit code, stdout, stderr) of the command line."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = dream.main(argv)
    return code, out.getvalue(), err.getvalue()


def write_jsonl(path, rows):
    Path(path).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def sentences(text):
    return {s.strip().casefold() for s in re.split(r"(?<=[.?!])\s+|\n+", text) if s.strip()}


def folder_bytes(folder):
    return {p.name: p.read_bytes() for p in sorted(Path(folder).iterdir()) if p.is_file()}


class Common:
    """What both worlds' tests share: needs binding, trunk, sibling, attempt, g1, g2 and tmp on the class."""

    def build(self, name, **over):
        out = self.tmp / name
        argv = ["build", "--binding", self.binding.NAME, "--trunk", str(self.trunk), "--from", str(self.g1), "--to", str(self.g2),
                "--out", str(out), "--attempt", str(self.attempt)]
        if over.pop("sibling", True):
            argv += ["--sibling", str(self.sibling)]
        for k, v in over.items():
            argv += [f"--{k.replace('_', '-')}", str(v)]
        code, so, se = call(argv)
        return out, code, so, se

    def replies(self, folder, texts, exam_replies=None):
        """Write a replies file from {scale: text or None (absent)}; returns its path."""
        rows = []
        for req in dream._read_jsonl(Path(folder) / "REQUESTS-recollect.jsonl"):
            t = texts.get(req["params"]["lora"][0]["scale"])
            if t is not None:
                rows.append({"id": req["id"], "reply": t})
        rows += [{"id": k, "reply": v} for k, v in (exam_replies or {}).items()]
        path = Path(folder) / "REPLIES-test.jsonl"
        write_jsonl(path, rows)
        return path

    def marked(self, folder, texts, exam_replies=None):
        out = Path(folder) / "RESULT.json"
        code, so, se = call(["mark", "--dir", str(folder), "--replies", str(self.replies(folder, texts, exam_replies)), "--out", str(out)])
        self.assertEqual(code, 0, se)
        return json.loads(out.read_text(encoding="utf-8"))

    def truth(self, folder):
        return json.loads((Path(folder) / "TRUTH.json").read_text(encoding="utf-8"))

    # the tests themselves ------------------------------------------------------------------

    def test_building_twice_gives_the_same_bytes(self):
        a, code, _, se = self.build("same-a")
        b, code2, _, se2 = self.build("same-b")
        self.assertEqual((code, code2), (0, 0), se + se2)
        self.assertEqual(folder_bytes(a), folder_bytes(b))
        self.assertEqual(set(folder_bytes(a)), set(dream.FILES) | {"MANIFEST.json"})

    def test_building_again_into_the_same_folder_with_the_same_input_is_allowed(self):
        a, code, _, _ = self.build("again")
        before = folder_bytes(a)
        _, code2, _, _ = self.build("again")
        self.assertEqual((code, code2), (0, 0))
        self.assertEqual(before, folder_bytes(a))

    def test_the_rows_are_one_for_each_morning_in_ledger_order_and_one_shuffled(self):
        out, code, _, se = self.build("rows")
        self.assertEqual(code, 0, se)
        train = dream._read_jsonl(out / "TRAIN.jsonl")
        mornings = list(range(self.g1, self.g2 + 2))
        self.assertTrue(all(set(r) == {"id", "prompt", "target"} for r in train))
        self.assertEqual([r["id"] for r in train if r["id"].endswith("|a")], [f"dream|{self.tid}|g{m}|a" for m in mornings])
        shuffled = [r for r in train if r["id"].endswith("|b")]
        self.assertGreaterEqual(len(shuffled), len(mornings) - 1)
        self.assertEqual(len(train), len(mornings) + len(shuffled))
        for m in mornings:
            facts = self.binding.desk_facts(self.trunk, m)
            a = next(r for r in train if r["id"] == f"dream|{self.tid}|g{m}|a")
            self.assertEqual(a["target"], self.binding.desk_text(facts))
            self.assertEqual(a["prompt"], self.binding.recollect_prompt(m))
            for r in (x for x in train if x["id"].startswith(f"dream|{self.tid}|g{m}|")):
                self.assertEqual(sorted(r["target"].splitlines()), sorted(a["target"].splitlines()))   # the same lines, in some order
            b = [x for x in shuffled if x["id"] == f"dream|{self.tid}|g{m}|b"]
            if b:
                self.assertNotEqual(b[0]["target"], a["target"])
        held = dream._read_jsonl(out / "HELDOUT.jsonl")
        self.assertTrue(held)
        self.assertLessEqual(len(held), len(mornings))
        for h in held:
            m = int(re.search(r"\|g(\d+)\|h$", h["id"]).group(1))
            a = next(r for r in train if r["id"] == f"dream|{self.tid}|g{m}|a")
            self.assertEqual(sorted(h["target"].splitlines()), sorted(a["target"].splitlines()))   # no new fact
        self.assertEqual(json.loads((out / "MANIFEST.json").read_text())["counts"]["train_rows"], len(train))

    def test_the_trainer_accepts_the_files(self):
        out, code, _, se = self.build("trainer")
        self.assertEqual(code, 0, se)
        train, held = TRAIN_LETTERS.validate(out / "TRAIN.jsonl", out / "HELDOUT.jsonl")
        self.assertTrue(train and held)

    def test_no_sentence_of_the_exams_questions_is_in_a_training_row(self):
        out, code, _, se = self.build("leak")
        self.assertEqual(code, 0, se)
        questions = {s for q in self.binding.QUESTIONS.values() for s in sentences(re.sub(r"\{[a-z_]+\}", "", q["question"]))}
        pieces = dream.question_pieces(self.binding.QUESTIONS)
        self.assertTrue(pieces)
        for name in ("TRAIN.jsonl", "HELDOUT.jsonl"):
            for r in dream._read_jsonl(out / name):
                self.assertFalse(sentences(r["prompt"]) & questions)
                self.assertFalse(sentences(r["target"]) & questions)
                text = (r["prompt"] + r["target"]).casefold()
                self.assertFalse([p for p in pieces if p in text])
        for g in range(self.g1, self.g2 + 2):
            self.assertFalse(sentences(self.binding.recollect_prompt(g)) & questions)
            self.assertFalse([p for p in pieces if p in self.binding.recollect_prompt(g).casefold()])

    def test_the_requests_are_raw_completions_with_a_lora_field_at_two_scales(self):
        out, code, _, se = self.build("requests")
        self.assertEqual(code, 0, se)
        reqs = dream._read_jsonl(out / "REQUESTS-recollect.jsonl")
        self.assertEqual([r["params"]["lora"] for r in reqs], [[{"id": 0, "scale": 1}], [{"id": 0, "scale": 0}]])
        last = self.g2 + 1
        for r in reqs:
            self.assertEqual(set(r), {"id", "prompt", "params"})
            self.assertEqual(r["prompt"], self.binding.recollect_prompt(last))
            self.assertTrue(r["prompt"].endswith("\n\n"))
            self.assertEqual(r["params"]["temperature"], 0)
            self.assertFalse(r["params"]["cache_prompt"])
        self.assertEqual(len({r["id"] for r in reqs}), 2)
        # the exam's requests are the room's chat shape: the request runner accepts them, and it has no place for a lora field
        path = out / "REQUESTS-exam.jsonl"
        raw, rows = run_requests.load(path)
        items = dream._read_jsonl(out / "EXAM.jsonl")
        self.assertEqual([r["id"] for r in rows], [i["id"] for i in items])
        self.assertTrue(all(i["g"] == last and i["id"].startswith(f"g{last}-") for i in items))

    def test_the_truth_is_the_last_morning_and_what_changed_since(self):
        out, code, _, se = self.build("truth")
        self.assertEqual(code, 0, se)
        t, last = self.truth(out), self.g2 + 1
        now = self.binding.desk_facts(self.trunk, last)
        self.assertEqual((t["morning"], t["facts"]), (last, now))
        have = {(f["id"], f["sig"]) for f in now}
        ids = {f["id"] for f in now}
        for e in t["earlier"]:
            self.assertNotIn((e["id"], e["sig"]), have)
            self.assertEqual(e["gone"], e["id"] not in ids)
            self.assertTrue(e["mornings"] and all(self.g1 <= m <= self.g2 for m in e["mornings"]))
            self.assertTrue(any((e["id"], e["sig"]) in {(f["id"], f["sig"]) for f in self.binding.desk_facts(self.trunk, m)}
                                for m in e["mornings"]))
        sib = self.binding.desk_differs(self.binding.desk_facts(self.sibling, last), now)
        self.assertEqual([f["id"] for f in t["sibling"]["facts"]], [f["id"] for f in sib])
        none, code, _, _ = self.build("truth-alone", sibling=False)
        self.assertEqual(code, 0)
        self.assertIsNone(self.truth(none)["sibling"])

    def test_the_manifest_hashes_agree_with_the_files(self):
        out, code, _, se = self.build("manifest")
        self.assertEqual(code, 0, se)
        m = json.loads((out / "MANIFEST.json").read_text(encoding="utf-8"))
        self.assertEqual(set(m["files"]), set(dream.FILES))
        for name, sha in m["files"].items():
            self.assertEqual(dream._sha((out / name).read_bytes()), sha)
        for rel, sha in m["code"].items():
            self.assertEqual(dream._sha((REPO / rel).read_bytes()), sha)
        self.assertIn("haeresiarch/dream.py", m["code"])
        self.assertEqual(m["model_words"], self.binding.DESK_MODEL_WORDS)
        self.assertEqual(m["note"], "Targets are the engine's own ledger lines, each made by code from its record. "
                                    + self.binding.DESK_MODEL_WORDS + " Training from this folder needs the owner's word.")
        self.assertEqual(m["new_forms"], self.binding.desk_new_forms())
        self.assertEqual(m["counts"]["requests_recollect"], 2)
        self.assertEqual(m["attempt_sha256"], dream._sha(self.attempt.read_bytes()))
        self.assertNotIn(str(self.tmp), json.dumps(m))

    def test_the_true_desk_marks_every_fact_recalled_and_nothing_invented(self):
        out, _, _, _ = self.build("mark-true")
        text = self.binding.desk_text(self.truth(out)["facts"])
        r = self.marked(out, {1: text, 0: text})
        for s in ("1", "0"):
            e = r["scales"][s]
            n = len(self.truth(out)["facts"])
            self.assertEqual((e["status"], e["overall"]["n"], e["overall"]["recalled"], e["overall"]["missed"]), ("marked", n, n, 0))
            self.assertEqual((e["invented"], e["foreign"], e["stale_gone"]), ([], [], []))
            self.assertTrue(all(row["result"] == "recalled" for row in e["facts"]))
            self.assertEqual(sum(v["n"] for v in e["by_kind"].values()), n)
        self.assertTrue((out / "RESULT.md").exists())

    def test_an_empty_reply_recalls_nothing_and_is_not_missing_and_an_absent_one_is_missing(self):
        out, _, _, _ = self.build("mark-empty")
        r = self.marked(out, {1: ""})                      # scale 0 has no reply at all
        one, zero = r["scales"]["1"], r["scales"]["0"]
        self.assertEqual(one["status"], "marked")
        self.assertEqual((one["overall"]["recalled"], one["overall"]["missed"]), (0, len(self.truth(out)["facts"])))
        self.assertEqual((one["lines"], one["invented"]), (0, []))
        self.assertEqual(zero, {"request": zero["request"], "scale": 0, "status": "missing"})
        self.assertIn("not a zero", (out / "RESULT.md").read_text(encoding="utf-8"))
        self.assertEqual(r["exam"]["status"], "missing")

    def test_a_null_reply_is_missing_too(self):
        out, _, _, _ = self.build("mark-null")
        reqs = dream._read_jsonl(out / "REQUESTS-recollect.jsonl")
        write_jsonl(out / "R.jsonl", [{"id": reqs[0]["id"], "reply": None}])
        code, _, se = call(["mark", "--dir", str(out), "--replies", str(out / "R.jsonl")])
        self.assertEqual(code, 0, se)
        r = json.loads((out / "RESULT.json").read_text(encoding="utf-8"))
        self.assertEqual({e["status"] for e in r["scales"].values()}, {"missing"})

    def test_a_siblings_desk_marks_foreign(self):
        out, _, _, _ = self.build("mark-foreign")
        sib = self.truth(out)["sibling"]["facts"]
        self.assertTrue(sib, "the two lives should differ on their last morning")
        r = self.marked(out, {1: self.binding.desk_text([{k: v for k, v in f.items() if k != "id_in_life"} for f in sib], True), 0: ""})
        self.assertTrue(r["scales"]["1"]["foreign"])
        self.assertLessEqual(set(r["scales"]["1"]["foreign"]), {f["id"] for f in sib})
        self.assertEqual(r["scales"]["0"]["foreign"], [])
        self.assertEqual(r["scales"]["1"]["invented"], [])           # a sibling's line is foreign, not invented

    def test_an_older_mornings_desk_marks_stale_where_a_fact_changed(self):
        out, _, _, _ = self.build("mark-stale")
        t = self.truth(out)
        same = [e for e in t["earlier"] if not e["gone"]]
        self.assertTrue(same, "some fact should have changed between mornings")
        text = "\n".join(e["line"] for e in same)
        r = self.marked(out, {1: text, 0: ""})["scales"]["1"]
        stale = [f for f in r["facts"] if f["result"] == "stale"]
        self.assertTrue(stale)
        self.assertEqual(r["overall"]["stale"], len(stale))
        self.assertLessEqual({f["id"] for f in stale}, {e["id"] for e in same})
        self.assertEqual(r["overall"]["missed"], r["overall"]["n"] - r["overall"]["recalled"])
        self.assertEqual(r["invented"], [])                          # an old line matches a fact of this life

    def test_a_line_with_an_amount_or_a_name_that_is_no_fact_is_flagged_invented(self):
        out, _, _, _ = self.build("mark-invented")
        text = self.binding.desk_text(self.truth(out)["facts"])
        r = self.marked(out, {1: text + "\nHe waits for Zorbulon at the gate.\nYou owe the grocer ₹98,765 for pears.\nA fine morning.", 0: ""})
        e = r["scales"]["1"]
        self.assertEqual(e["invented"], ["He waits for Zorbulon at the gate.", "You owe the grocer ₹98,765 for pears."])
        self.assertEqual(e["overall"]["recalled"], e["overall"]["n"])

    def test_the_exams_replies_are_marked_by_the_rooms_own_exam(self):
        out, _, _, _ = self.build("mark-exam")
        items = dream._read_jsonl(out / "EXAM.jsonl")
        right = {i["id"]: str(i["answer"]) for i in items}
        r = self.marked(out, {1: "", 0: ""}, right)
        self.assertEqual(r["exam"]["status"], "marked")
        self.assertEqual(r["exam"]["right"], exam.mark(items, right)["right"])
        self.assertEqual((r["exam"]["replies"], r["exam"]["asked"]), (len(items), len(items)))

    def exam_files(self, out, on, off):
        """Two exam reply files: each is {id: reply} or None for a file with no reply in it."""
        paths = {}
        for label, replies in (("on", on), ("off", off)):
            path = Path(out) / f"EXAM-{label}.jsonl"
            write_jsonl(path, [{"id": k, "reply": v} for k, v in (replies or {}).items()])
            paths[label] = path
        return paths

    def marked_exams(self, out, paths, extra=()):
        argv = ["mark", "--dir", str(out), "--replies", str(self.replies(out, {1: "", 0: ""})), "--out", str(Path(out) / "RESULT.json")]
        for label, path in paths.items():
            argv += ["--exam", f"{label}={path}"]
        code, _, se = call(argv + list(extra))
        return code, se

    def test_two_exam_files_give_two_entries_under_exams(self):
        out, _, _, _ = self.build("two-exams")
        items = dream._read_jsonl(out / "EXAM.jsonl")
        right = {i["id"]: str(i["answer"]) for i in items}
        paths = self.exam_files(out, right, {i["id"]: "I do not know." for i in items})
        code, se = self.marked_exams(out, paths)
        self.assertEqual(code, 0, se)
        r = json.loads((out / "RESULT.json").read_text(encoding="utf-8"))
        self.assertEqual(set(r["exams"]), {"on", "off"})
        self.assertEqual(r["exams"]["on"]["right"], exam.mark(items, right)["right"])
        self.assertGreater(r["exams"]["on"]["right"], r["exams"]["off"]["right"])
        self.assertEqual(r["exams"]["on"]["right_ids"], sorted(x["id"] for x in exam.mark(items, right)["items"] if x["result"] == "right"))
        self.assertEqual(r["exams"]["off"]["right_ids"], [])
        self.assertEqual(r["exam"]["status"], "missing")

    def test_an_exam_file_with_no_reply_for_any_item_reads_missing(self):
        out, _, _, _ = self.build("missing-exam")
        items = dream._read_jsonl(out / "EXAM.jsonl")
        paths = self.exam_files(out, {i["id"]: str(i["answer"]) for i in items}, None)
        code, se = self.marked_exams(out, paths)
        self.assertEqual(code, 0, se)
        r = json.loads((out / "RESULT.json").read_text(encoding="utf-8"))
        self.assertEqual(r["exams"]["off"], {"status": "missing", "asked": len(items)})
        self.assertEqual(r["exams"]["on"]["status"], "marked")
        self.assertNotIn("right_ids", r["exams"]["off"])

    def test_a_bad_exam_argument_is_refused_with_exit_2(self):
        out, _, _, _ = self.build("bad-exam")
        paths = self.exam_files(out, {}, {})
        base = ["mark", "--dir", str(out), "--replies", str(self.replies(out, {1: "", 0: ""})), "--out", str(out / "R.json")]
        for args, word in ((["--exam", f"on={paths['on']}", "--exam", f"on={paths['off']}"], "twice"),
                           (["--exam", f"={paths['on']}"], "empty label"),
                           (["--exam", str(paths["on"])], "LABEL=FILE")):
            code, _, se = call(base + args)
            self.assertEqual(code, 2, se)
            self.assertIn(word, se)
            self.assertNotIn("Traceback", se)
        self.assertFalse((out / "R.json").exists())

    def test_result_md_names_both_labels_and_keeps_the_old_section_only_when_it_has_replies(self):
        out, _, _, _ = self.build("md-exams")
        items = dream._read_jsonl(out / "EXAM.jsonl")
        paths = self.exam_files(out, {i["id"]: str(i["answer"]) for i in items}, {i["id"]: "No idea." for i in items})
        code, se = self.marked_exams(out, paths)
        self.assertEqual(code, 0, se)
        md = (out / "RESULT.md").read_text(encoding="utf-8")
        self.assertIn("## The closed-book exam: on", md)
        self.assertIn("## The closed-book exam: off", md)
        self.assertIn("| exam | asked | replies | right |", md)
        self.assertNotIn("replies given with the recollection", md)
        self.assertNotIn("(the plain model)", md)

    def test_the_old_single_file_way_is_unchanged(self):
        out, _, _, _ = self.build("old-way")
        items = dream._read_jsonl(out / "EXAM.jsonl")
        right = {i["id"]: str(i["answer"]) for i in items}
        r = self.marked(out, {1: "", 0: ""}, right)
        self.assertEqual(r["exams"], {})
        self.assertEqual(r["exam"]["right"], exam.mark(items, right)["right"])
        md = (out / "RESULT.md").read_text(encoding="utf-8")
        self.assertIn("## The closed-book exam (replies given with the recollection)", md)
        self.assertNotIn("| exam |", md)

    # the guards, each of which a test must be able to fail ------------------------------------

    def test_a_row_that_holds_a_question_of_the_exam_is_refused(self):
        piece = dream.question_pieces(self.binding.QUESTIONS)[0]
        with self.assertRaises(dream.Refusal):
            dream.guard_questions(self.binding, [{"id": "x", "prompt": "Hello.\n\n", "target": f"On your desk:\n{piece.capitalize()}."}])
        dream.guard_questions(self.binding, [{"id": "x", "prompt": "Hello.\n\n", "target": "On your desk:\nCash: ₹5."}])
        out = self.tmp / "leaks"
        with mock.patch.object(self.binding, "recollect_prompt", lambda g: f"{piece}\n\n"):
            code, _, se = call(["build", "--binding", self.binding.NAME, "--trunk", str(self.trunk), "--from", str(self.g1), "--to",
                                str(self.g1), "--out", str(out), "--attempt", str(self.attempt)])
        self.assertEqual(code, 2, se)
        self.assertIn("exam's questions", se)
        self.assertFalse(out.exists())

    def test_it_refuses_an_attempt_for_another_binding(self):
        att = json.loads(self.attempt.read_text(encoding="utf-8"))
        att["world"]["binding"] = "elsewhere"
        other = self.tmp / "attempt-elsewhere.json"
        other.write_text(json.dumps(att), encoding="utf-8")
        code, _, se = call(["build", "--binding", self.binding.NAME, "--trunk", str(self.trunk), "--from", "1", "--to", "2",
                            "--out", str(self.tmp / "refuse-elsewhere"), "--attempt", str(other)])
        self.assertEqual(code, 2, se)
        self.assertIn("elsewhere", se)

    def test_it_refuses_a_link_that_leaves_the_folder(self):
        for name, target, fragment in (("docs", REPO / "docs" / "days", "docs/days"), ("plain", self.tmp, "leaves the folder")):
            sneaky = self.tmp / f"sneaky-{name}" / self.tid
            shutil.copytree(self.trunk, sneaky)
            (sneaky / "link").symlink_to(target)
            for flag in ("--trunk", "--sibling"):
                argv = ["build", "--binding", self.binding.NAME, "--from", "1", "--to", "2", "--attempt", str(self.attempt),
                        "--out", str(self.tmp / "refuse-link")]
                argv += ["--trunk", str(sneaky)] if flag == "--trunk" else ["--trunk", str(self.trunk), "--sibling", str(sneaky)]
                code, _, se = call(argv)
                self.assertEqual(code, 2, se)
                self.assertIn("leaves the folder", se)
                self.assertIn(fragment, se)
        self.assertFalse((self.tmp / "refuse-link").exists())

    def test_a_trunk_and_its_copy_without_links_are_fine(self):
        fine = self.tmp / "fine-copy" / self.tid
        shutil.copytree(self.trunk, fine)
        out = self.tmp / "fine-out"
        code, _, se = call(["build", "--binding", self.binding.NAME, "--trunk", str(fine), "--from", "1", "--to", "2", "--out", str(out),
                            "--attempt", str(self.attempt)])
        self.assertEqual(code, 0, se)

    def test_no_line_of_a_training_row_holds_an_id(self):
        out, code, _, se = self.build("no-ids")
        self.assertEqual(code, 0, se)
        for r in dream._read_jsonl(out / "TRAIN.jsonl") + dream._read_jsonl(out / "HELDOUT.jsonl"):
            self.assertIsNone(re.search(r"[a-z]+_[a-z0-9_]+|@20\d\d", r["target"]), r["id"])
        m = json.loads((out / "MANIFEST.json").read_text(encoding="utf-8"))
        self.assertIn("left_out_last_morning", m["counts"])
        self.assertEqual(len(self.truth(out)["left_out"]), m["counts"]["left_out_last_morning"])

    def test_a_long_row_gives_a_warning_and_the_manifest_says_no_goldfish(self):
        out, code, _, se = self.build("warn-none")
        m = json.loads((out / "MANIFEST.json").read_text(encoding="utf-8"))
        self.assertEqual((code, m["warnings"], se), (0, [], ""))
        self.assertIn("--goldfish", m["launch"])
        self.assertTrue(m["exam_morning_is_trained"])
        with mock.patch.object(dream, "TRAINER_SEQ", 40):
            out2, code, _, se = self.build("warn-long")
        m2 = json.loads((out2 / "MANIFEST.json").read_text(encoding="utf-8"))
        self.assertEqual(code, 0)
        self.assertEqual(len(m2["warnings"]), 1)
        self.assertIn("warning:", se)
        self.assertGreater(m2["counts"]["longest_row_tokens_estimate"], 0)

    def test_the_report_says_the_exam_morning_is_trained(self):
        out, _, _, _ = self.build("says")
        self.marked(out, {1: "", 0: ""})
        text = (out / "RESULT.md").read_text(encoding="utf-8")
        self.assertIn("memory of trained rows", text)
        self.assertIn("precision", text)
        self.assertIn("Without the kind met", text)

    # the refusals -----------------------------------------------------------------------------

    def test_it_refuses_without_an_attempt_that_names_a_training_trunk(self):
        out = self.tmp / "no-attempt"
        code, _, se = call(["build", "--binding", self.binding.NAME, "--trunk", str(self.trunk), "--from", "1", "--to", "2", "--out", str(out)])
        self.assertEqual(code, 2)
        self.assertIn("--attempt", se)
        self.assertFalse(out.exists())

    def test_it_refuses_a_trunk_the_attempt_does_not_know_or_calls_development(self):
        for folder, fragment in ((self.dev, "development"), (self.stranger, "does not name a trunk")):
            code, _, se = call(["build", "--binding", self.binding.NAME, "--trunk", str(folder), "--from", "1", "--to", "2",
                                "--out", str(self.tmp / "refuse-class"), "--attempt", str(self.attempt)])
            self.assertEqual(code, 2, se)
            self.assertIn(fragment, se)

    def test_it_refuses_an_attempt_the_room_finds_unsound(self):
        bad = self.tmp / "bad-attempt.json"
        bad.write_text(json.dumps({"haeresiarch": 1}), encoding="utf-8")
        code, _, se = call(["build", "--binding", self.binding.NAME, "--trunk", str(self.trunk), "--from", "1", "--to", "2",
                            "--out", str(self.tmp / "refuse-bad"), "--attempt", str(bad)])
        self.assertEqual(code, 2)
        self.assertIn("not sound", se)

    def test_it_refuses_a_fork_or_a_control_folder(self):
        for name in (f"{self.tid}-g3-k0", "control-g3-k0"):
            fork = self.tmp / "forkish" / name
            shutil.copytree(self.trunk, fork)
            code, _, se = call(["build", "--binding", self.binding.NAME, "--trunk", str(fork), "--from", "1", "--to", "2",
                                "--out", str(self.tmp / "refuse-fork"), "--attempt", str(self.attempt)])
            self.assertEqual(code, 2, se)
            self.assertIn("fork or a control", se)
        code, _, se = call(["build", "--binding", self.binding.NAME, "--trunk", str(self.trunk), "--sibling", str(fork), "--from", "1",
                            "--to", "2", "--out", str(self.tmp / "refuse-fork2"), "--attempt", str(self.attempt)])
        self.assertEqual(code, 2)

    def test_it_refuses_paths_under_the_fast_lane_nights_and_docs_days(self):
        link = self.tmp / "links"
        link.mkdir(exist_ok=True)
        night = next((REPO / "pc" / "exports").glob("fast-lane-night*"))
        for name, target, fragment in (("night", night, "fast-lane"), ("days", REPO / "docs" / "days", "docs/days")):
            (link / name).symlink_to(target)
            base = ["build", "--binding", self.binding.NAME, "--from", "1", "--to", "2", "--attempt", str(self.attempt)]
            for argv in (base + ["--trunk", str(link / name), "--out", str(self.tmp / "refuse-path")],
                         base + ["--trunk", str(self.trunk), "--sibling", str(link / name), "--out", str(self.tmp / "refuse-path")],
                         base + ["--trunk", str(self.trunk), "--out", str(link / name / "dream")]):
                code, _, se = call(argv)
                self.assertEqual(code, 2, se)
                self.assertIn(fragment, se)
        self.assertFalse((night / "dream").exists() or (REPO / "docs" / "days" / "dream").exists())

    def test_it_refuses_a_morning_beyond_the_last_complete_day(self):
        far = self.tmp / "refuse-far"
        code, _, se = call(["build", "--binding", self.binding.NAME, "--trunk", str(self.trunk), "--from", str(self.g1), "--to", "500",
                            "--out", str(far), "--attempt", str(self.attempt)])
        self.assertEqual(code, 2)
        self.assertIn("beyond the last complete day", se)
        self.assertFalse(far.exists())

    def test_it_refuses_a_folder_whose_manifest_has_other_hashes(self):
        out, code, _, _ = self.build("collide")
        self.assertEqual(code, 0)
        before = folder_bytes(out)
        _, code, _, se = self.build("collide", seed=77)
        self.assertEqual(code, 2)
        self.assertIn("MANIFEST.json whose hashes differ", se)
        self.assertEqual(before, folder_bytes(out))

    def test_it_refuses_a_sibling_that_is_sealed_or_training_or_unnamed(self):
        sealed = self.tmp / "lives" / self.sealed_id
        shutil.copytree(self.sibling, sealed, dirs_exist_ok=True)
        for folder, fragment in ((sealed, "development trunk"), (self.trunk, "development trunk"),
                                 (self.stranger, "does not name a trunk")):
            out = self.tmp / "refuse-sibling"
            code, _, se = call(["build", "--binding", self.binding.NAME, "--trunk", str(self.trunk), "--sibling", str(folder), "--from", str(self.g1),
                                "--to", str(self.g2), "--out", str(out), "--attempt", str(self.attempt)])
            self.assertEqual(code, 2, se)
            self.assertIn(fragment, se)
            self.assertFalse(out.exists())
        with mock.patch.object(self.binding, "desk_facts", wraps=self.binding.desk_facts) as seen:
            call(["build", "--binding", self.binding.NAME, "--trunk", str(self.trunk), "--sibling", str(sealed), "--from", str(self.g1),
                  "--to", str(self.g2), "--out", str(self.tmp / "refuse-sibling"), "--attempt", str(self.attempt)])
        self.assertNotIn(str(sealed), [str(c.args[0]) for c in seen.call_args_list])

    def test_the_binding_must_say_which_words_a_model_wrote(self):
        self.assertTrue(isinstance(self.binding.DESK_MODEL_WORDS, str) and self.binding.DESK_MODEL_WORDS.strip())
        for bad in (None, "", "   ", 7):
            fake = types.SimpleNamespace(**{h: getattr(self.binding, h) for h in dream.HOOKS}, NAME=self.binding.NAME, DESK_MODEL_WORDS=bad)
            with mock.patch.object(worlds, "load", return_value=fake):
                with self.assertRaises(dream.Refusal) as cm:
                    dream.load_binding("whatever")
            self.assertIn("DESK_MODEL_WORDS", str(cm.exception))
            with mock.patch.object(worlds, "load", return_value=fake):
                code, _, se = call(["build", "--binding", "whatever", "--trunk", str(self.trunk), "--from", "1", "--to", "2",
                                    "--out", str(self.tmp / "refuse-words"), "--attempt", str(self.attempt)])
            self.assertEqual(code, 2, se)
            self.assertIn("DESK_MODEL_WORDS", se)
        gone = types.SimpleNamespace(**{h: getattr(self.binding, h) for h in dream.HOOKS}, NAME=self.binding.NAME)
        with mock.patch.object(worlds, "load", return_value=gone):
            with self.assertRaises(dream.Refusal):
                dream.load_binding("whatever")

    def test_the_binding_must_have_a_desk(self):
        code, _, se = call(["build", "--binding", "nowhere", "--trunk", str(self.trunk), "--from", "1", "--to", "2", "--out",
                            str(self.tmp / "refuse-binding"), "--attempt", str(self.attempt)])
        self.assertEqual(code, 2)
        self.assertIn("no binding", se)


class ToyDream(Common, unittest.TestCase):
    binding, g1, g2, tid = toy, 2, 8, "tr"
    sealed_id = "s1"

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.trunk, cls.sibling = cls.tmp / "lives" / "tr", cls.tmp / "lives" / "d1"
        cls.dev, cls.stranger = cls.tmp / "lives" / "d2", cls.tmp / "lives" / "zz"
        for folder, seed in ((cls.trunk, 7001), (cls.sibling, 7002), (cls.dev, 7003), (cls.stranger, 7004)):
            toy.live(seed, 12, str(folder))
        cls.attempt = cls.tmp / "attempt.json"
        cls.attempt.write_text(json.dumps(make_attempt()), encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_the_toy_manifest_says_no_model_wrote_a_word(self):
        out, code, _, se = self.build("toy-note")
        self.assertEqual(code, 0, se)
        m = json.loads((out / "MANIFEST.json").read_text(encoding="utf-8"))
        self.assertEqual(m["model_words"], "No word of a line was written by a model.")
        self.assertEqual(m["note"], "Targets are the engine's own ledger lines, each made by code from its record. "
                                    "No word of a line was written by a model. Training from this folder needs the owner's word.")

    def test_the_toy_meets_the_contract_and_has_a_desk(self):
        self.assertEqual(worlds.problems_of(toy, "toy"), [])
        facts = toy.desk_facts(self.trunk, 9)
        self.assertTrue(facts)
        self.assertTrue(all(set(f) == {"id", "kind", "line", "needles", "sig"} for f in facts))
        self.assertIsNone(toy.desk_facts(self.trunk, 99))
        self.assertTrue(all(toy.desk_match(toy.desk_text([f]), f) for f in facts))
        self.assertEqual(toy.desk_differs(facts, facts), [])


    def test_it_refuses_a_sibling_that_holds_no_such_morning(self):
        short = self.tmp / "lives" / "d3"
        toy.live(7009, 4, str(short))
        out = self.tmp / "refuse-short"
        code, _, se = call(["build", "--binding", "toy", "--trunk", str(self.trunk), "--sibling", str(short), "--from", str(self.g1),
                            "--to", str(self.g2), "--out", str(out), "--attempt", str(self.attempt)])
        self.assertEqual(code, 2, se)
        self.assertIn("sibling holds no morning", se)
        self.assertFalse(out.exists())


class HegelDream(Common, unittest.TestCase):
    binding, g1, g2, tid = H, 1, 4, "t7001"
    sealed_id = "s7005"

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        prologue = H.prepare(cls.tmp)
        cls.trunk, cls.sibling = cls.tmp / "lives" / "t7001", cls.tmp / "lives" / "d7002"
        cls.dev, cls.stranger = cls.sibling, cls.tmp / "lives" / "t7999"
        run(H.trunk_command({"id": "t7001", "seed": 7001, "days": 6, "prologue": prologue}, MIND, None, cls.trunk), cls.tmp / "log")
        # The stand-in lives one life whatever its seed, so the sibling is the same life with its closing ledger of the day
        # before the dream's last morning (G = 5) altered: another purse, and a debt he does not have.
        shutil.copytree(cls.trunk, cls.sibling)
        path = cls.sibling / "days" / f"{H._eve(cls.g2 + 1)}.json"
        day = json.loads(path.read_text(encoding="utf-8"))
        day["state"]["imprest"] = 4321
        day["state"]["owed"] = list(day["state"].get("owed") or []) + [
            {"to": "the baker", "amount": 777, "why": "bread", "since": "2026-10-05", "charge_id": "charge:9999"}]
        path.write_text(json.dumps(day), encoding="utf-8")
        shutil.copytree(cls.sibling, cls.stranger)
        trunks = [{"id": f"{c}{7001 + i}", "seed": 7001 + i, "class": k, "days": 100} for i, (c, k) in enumerate(
            (("t", "training"), ("d", "development"), ("d", "development"), ("d", "development"), ("s", "sealed"),
             ("s", "sealed"), ("s", "sealed")))]
        cls.attempt = cls.tmp / "attempt.json"
        cls.attempt.write_text(json.dumps(hegel_attempt(trunks=trunks)), encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    # the second dream's rows (orders, changes, ask) ------------------------------------------

    def manifest(self, out):
        return json.loads((out / "MANIFEST.json").read_text(encoding="utf-8"))

    def build_argv(self, out, *more):
        return ["build", "--binding", self.binding.NAME, "--trunk", str(self.trunk), "--from", str(self.g1), "--to", str(self.g2),
                "--out", str(out), "--attempt", str(self.attempt), *more]

    def test_the_defaults_write_the_first_dreams_bytes(self):
        out, code, _, se = self.build("d2-default")
        self.assertEqual(code, 0, se)
        # the hashes of what the code before the second dream wrote on this fixture
        pinned = {"TRAIN.jsonl": "a5bc08db734b21c38503bff6b85ea9d9da7352121160ff37a2e526f6aeb17d08",
                  "HELDOUT.jsonl": "d1d04cdf6623ecf31c7684a427de274b303b0826c873fba0f62ae570e499bce5",
                  "TRUTH.json": "995fa14173dc00ec9d862c697433267551dcfb85207e4662880d5bf3556b0e64"}
        for name, sha in pinned.items():
            self.assertEqual(dream._sha((out / name).read_bytes()), sha, name)
        explicit, code2, _, se2 = self.build("d2-explicit", orders=2)
        self.assertEqual(code2, 0, se2)
        self.assertEqual(folder_bytes(out), folder_bytes(explicit))
        m = self.manifest(out)
        self.assertNotIn("rows", m)
        self.assertFalse({"train_desk_rows", "train_change_rows", "train_ask_rows"} & set(m["counts"]))

    def test_more_orders_give_distinct_targets_and_a_heldout_among_none(self):
        base = dream._read_jsonl(self.build("o2")[0] / "TRAIN.jsonl")
        out, code, _, se = self.build("o4", orders=4)
        self.assertEqual(code, 0, se)
        train, held = dream._read_jsonl(out / "TRAIN.jsonl"), dream._read_jsonl(out / "HELDOUT.jsonl")
        targets = {r["target"] for r in train}
        for m in range(self.g1, self.g2 + 2):
            mine = [r for r in train if r["id"].startswith(f"dream|{self.tid}|g{m}|")]
            self.assertEqual([r["id"].rsplit("|", 1)[1] for r in mine], ["a", "b", "c", "d"])
            self.assertEqual(len({r["target"] for r in mine}), 4)
        self.assertTrue(held)
        for h in held:
            self.assertNotIn(h["target"], targets)
        self.assertEqual([r for r in train if r["id"].endswith(("|a", "|b"))], base)    # the first two rows of a morning are as before
        info = self.manifest(out)
        self.assertEqual(info["rows"], {"orders": 4, "changes": False, "ask": 0})
        self.assertEqual((info["counts"]["train_desk_rows"], info["counts"]["train_rows"]), (len(train), len(train)))
        for bad in (1, 9):
            code, _, se = call(self.build_argv(self.tmp / "o-bad", "--orders", str(bad)))
            self.assertEqual(code, 2, se)

    def test_the_change_rows_hold_only_new_or_changed_lines(self):
        out = self.tmp / "chg"
        code, _, se = call(self.build_argv(out, "--changes"))
        self.assertEqual(code, 0, se)
        train = dream._read_jsonl(out / "TRAIN.jsonl")
        rows = {r["id"]: r for r in train if r["id"].endswith("|new")}
        base = dream._read_jsonl(self.build("chg-base")[0] / "TRAIN.jsonl")
        self.assertEqual(train[:len(base)], base)                        # the desk rows come first, as before
        expect_ids = []
        for m in range(self.g1 + 1, self.g2 + 2):
            before, now = self.binding.desk_facts(self.trunk, m - 1), self.binding.desk_facts(self.trunk, m)
            new = self.binding.desk_differs(now, before)
            rid = f"dream|{self.tid}|g{m}|new"
            if not new:
                self.assertNotIn(rid, rows)
                continue
            expect_ids.append(rid)
            self.assertEqual(rows[rid]["target"], self.binding.changes_text(new))
            self.assertEqual(rows[rid]["prompt"], self.binding.changes_prompt(m - 1, m))
            lines = rows[rid]["target"].splitlines()[1:]
            self.assertEqual(lines, [f["line"] for f in new])
            self.assertFalse({f["line"] for f in before if f["id"] not in {x["id"] for x in now}} & set(lines))   # never what is gone
        self.assertEqual([r["id"] for r in train[len(base):]], expect_ids)
        info = self.manifest(out)
        self.assertEqual(info["counts"]["train_change_rows"], len(expect_ids))
        self.assertEqual(info["rows"]["changes"], True)

    def test_a_morning_with_nothing_new_has_no_change_row(self):
        facts = self.binding.desk_facts(self.trunk, self.g1)
        self.assertGreater(len(facts), 1)
        train, _, _ = dream.build_rows(self.binding, "t", [(1, facts), (2, facts)], 1, changes=True)
        self.assertFalse([r for r in train if r["id"].endswith("|new")])
        train, _, _ = dream.build_rows(self.binding, "t", [(1, facts[1:]), (2, facts)], 1, changes=True)
        row = next(r for r in train if r["id"].endswith("|new"))
        self.assertEqual(row["target"], self.binding.changes_text(facts[:1]))

    def test_the_ask_rows_are_for_every_morning_but_the_last_and_name_their_subject(self):
        a, b = self.tmp / "ask-a", self.tmp / "ask-b"
        self.assertEqual(call(self.build_argv(a, "--ask", "3"))[0], 0)
        self.assertEqual(call(self.build_argv(b, "--ask", "3"))[0], 0)
        self.assertEqual(folder_bytes(a), folder_bytes(b))
        train = dream._read_jsonl(a / "TRAIN.jsonl")
        asks = [r for r in train if "|ask|" in r["id"]]
        self.assertTrue(asks)
        self.assertFalse([r for r in asks if f"|g{self.g2 + 1}|" in r["id"]])
        self.assertEqual(len({r["id"] for r in asks}), len(asks))
        for m in range(self.g1, self.g2 + 1):
            facts = {f["id"]: f for f in self.binding.desk_facts(self.trunk, m)}
            mine = [r for r in asks if f"|g{m}|" in r["id"]]
            prompts = [self.binding.line_prompt(m, f) for f in facts.values()]
            alone = [p for p in prompts if prompts.count(p) == 1]
            self.assertEqual(len(mine), min(3, len(alone)))
            self.assertEqual(len({r["prompt"] for r in mine}), len(mine))
            for r in mine:
                f = facts[r["id"].split("|ask|", 1)[1]]
                self.assertEqual(r["target"], f["line"])
                self.assertEqual(r["prompt"], self.binding.line_prompt(m, f))
        self.assertEqual(self.manifest(a)["counts"]["train_ask_rows"], len(asks))
        other = self.tmp / "ask-seed"
        self.assertEqual(call(self.build_argv(other, "--ask", "3", "--seed", "2"))[0], 0)
        self.assertNotEqual((other / "TRAIN.jsonl").read_bytes(), (a / "TRAIN.jsonl").read_bytes())

    def test_line_prompt_names_the_key_and_the_kind(self):
        fact = {"id": "x", "kind": "owed", "line": "You owe Ramesh.", "needles": [["Ramesh", "ramesh"], ["500"]]}
        self.assertIn("about Ramesh (a debt):\n\n", H.line_prompt(1, fact))
        self.assertIn("about the dhobi (a payment due):\n\n", H.line_prompt(1, dict(fact, kind="due", needles=[["the dhobi"]])))
        for bad in (None, [], [[]], [[""]], ["Ramesh"], [[3]]):
            self.assertIn("about a debt:\n\n", H.line_prompt(1, dict(fact, needles=bad)))
        self.assertIn("about new kind:\n\n", H.line_prompt(1, {"kind": "new_kind"}))
        self.assertTrue(H.line_prompt(1, fact).endswith("\n\n"))
        self.assertTrue(H.changes_prompt(1, 2).endswith("\n\n"))
        self.assertEqual(H.changes_text([fact]), H.CHANGES_HEAD + "\nYou owe Ramesh.")

    def test_two_facts_with_one_key_and_kind_on_a_morning_get_no_ask_row(self):
        mk = lambda i, key, kind: {"id": f"{kind}:{i}", "kind": kind, "line": f"Line {i}.", "needles": [[key]], "sig": str(i)}
        facts = [mk(1, "Ramesh", "owed"), mk(2, "Ramesh", "owed"), mk(3, "Hegde", "met"), mk(4, "Ramesh", "due")]
        train, _, _ = dream.build_rows(self.binding, "t", [(1, facts), (2, facts)], 1, ask=4)
        asked = {r["id"].split("|ask|")[1] for r in train if "|ask|" in r["id"]}
        self.assertEqual(asked, {"met:3", "due:4"})
        self.assertEqual(len([r for r in train if "|ask|" in r["id"]]), 2)

    def test_the_guard_still_refuses_a_second_dream_row_with_an_exam_wording(self):
        piece = dream.question_pieces(self.binding.QUESTIONS)[0]
        row = {"id": "dream|t|g1|new", "prompt": H.changes_prompt(1, 2), "target": H.changes_text([{"line": piece.capitalize()}])}
        with self.assertRaises(dream.Refusal):
            dream.guard_questions(self.binding, [row])
        out = self.tmp / "all-three"
        code, _, se = call(self.build_argv(out, "--orders", "3", "--changes", "--ask", "2"))
        self.assertEqual(code, 0, se)      # build runs the guard over every train row
        self.assertEqual(self.manifest(out)["rows"], {"orders": 3, "changes": True, "ask": 2})

    def test_the_real_binding_says_which_words_a_model_wrote(self):
        words = ("Where a line quotes words a model wrote, they are the local model's own from that life: the title it gave a work, "
                 "and its name for a thing bought on Sunil's slate.")
        self.assertEqual(H.DESK_MODEL_WORDS, words)
        self.assertEqual(dream.note(H), "Targets are the engine's own ledger lines, each made by code from its record. " + words
                         + " Training from this folder needs the owner's word.")

    def test_the_desk_of_a_morning_is_the_ledger_of_the_evening_before(self):
        facts = H.desk_facts(self.trunk, 3)
        day = json.loads((self.trunk / "days" / f"{H._eve(3)}.json").read_text(encoding="utf-8"))
        from world import page
        self.assertEqual(facts, page.ledger(day["state"], H._date(3)))
        self.assertIsNone(H.desk_facts(self.trunk, 99))

    def test_the_recollect_prompt_shares_no_sentence_with_the_exams_questions(self):
        asked = {s for q in H.QUESTIONS.values() for s in sentences(q["question"])}
        for g in (1, 2, 30):
            p = H.recollect_prompt(g)
            self.assertTrue(p.endswith("\n\n"))
            self.assertFalse(sentences(p) & asked)
        self.assertNotEqual(H.recollect_prompt(1), H.recollect_prompt(2))

    def test_the_exam_requests_carry_his_soul_and_no_question_is_in_a_row(self):
        out, code, _, se = self.build("exam-soul")
        self.assertEqual(code, 0, se)
        reqs = dream._read_jsonl(out / "REQUESTS-exam.jsonl")
        soul = (REPO / H.SOUL_FILE).read_text(encoding="utf-8")
        self.assertTrue(all(r["messages"][0] == {"role": "system", "content": soul} for r in reqs))
        questions = {r["messages"][1]["content"].casefold() for r in reqs}
        for r in dream._read_jsonl(out / "TRAIN.jsonl") + dream._read_jsonl(out / "HELDOUT.jsonl"):
            self.assertFalse([q for q in questions if q.replace(" answer in one line.", "") in (r["prompt"] + r["target"]).casefold()])


    def test_the_days_own_mark_of_a_fork_or_a_control_is_refused(self):
        fake = type("Proxy", (), {"__getattr__": lambda self, k: getattr(H, k)})()
        for mark in ("control", "trunk"):
            days = H.read_life(self.trunk)
            days[0][mark] = "x"
            fake.read_life = lambda folder: days
            with self.assertRaises(dream.Refusal) as ctx:
                dream.check_training_trunk(fake, str(self.trunk), str(self.attempt))
            self.assertIn("fork or a control", str(ctx.exception))

    def test_the_training_rows_name_no_beat_he_never_saw(self):
        out, code, _, se = self.build("hegde")
        self.assertEqual(code, 0, se)
        for r in dream._read_jsonl(out / "TRAIN.jsonl"):
            self.assertNotIn("hegde_call", r["target"])


def desk(**over):
    """A truth for the marker, from the synthetic desk of tests/test_page.py: this morning, an eve in which some facts differed
    or were still there, and a sibling life with another purse."""
    now = page.ledger(synthetic(), TODAY)
    eve = synthetic()
    eve["works"][0].update(sittings=3, words=900)
    eve["owed"][1]["amount"] = 1700
    eve["owed"].append({"to": "the baker", "amount": 777, "why": "bread", "since": "2026-10-02", "charge_id": "charge:5"})
    over_state = over.get("state")
    if over_state:
        now = page.ledger(over_state, TODAY)
    ids = {f["id"] for f in now}
    earlier = [{**f, "mornings": [1], "gone": f["id"] not in ids} for f in page.differs(page.ledger(eve, TODAY), now)]
    sib = synthetic()
    sib["imprest"] = 4321
    sibling = {"id": "sib", "facts": [{**f, "id_in_life": f["id"] in ids} for f in page.differs(page.ledger(sib, TODAY), now)]}
    return {"facts": now, "earlier": earlier, "sibling": sibling}


class MarkerTest(unittest.TestCase):
    """What the marker may and may not count, on the synthetic desk of the engine binding, with replies written by hand."""

    @classmethod
    def setUpClass(cls):
        cls.truth = desk()

    def mark(self, reply, truth=None):
        return dream.mark_one(H, truth or self.truth, reply)

    def recalled(self, r):
        return sorted(f["id"] for f in r["facts"] if f["result"] == "recalled")

    def test_the_true_desk_in_any_order_is_all_recalled_and_nothing_is_invented(self):
        text = H.desk_text(self.truth["facts"])
        for reply in (text, "\n".join(reversed(text.splitlines())), text.lower(), "\n".join("- " + x for x in text.splitlines()[1:])):
            r = self.mark(reply)
            self.assertEqual(r["overall"]["recalled"], len(self.truth["facts"]), reply[:60])
            self.assertEqual((r["invented"], r["foreign"], r["stale_gone"]), ([], [], []), reply[:60])
            self.assertEqual(r["lines_desk"], r["lines"])
            self.assertEqual(r["lines_elsewhere"], 0)

    def test_a_bag_of_names_and_numbers_earns_almost_nothing(self):
        names = "Ramesh, Malhotra, Nidhi, Lindner, Kapoor, Rao, Saxena, Directorate, groceries, dhobi, electricity"
        sums = " ".join(f"₹{n:,}" for n in (4000, 1500, 2160, 600, 6000, 1200, 800, 300, 4000, 2500, 1000))
        r = self.mark(f"{names}\n{sums}\ncash purse 1200")
        shot = self.recalled(r)
        self.assertLessEqual(len(shot), 2, shot)                     # one line holds many words, and a line is given to one fact
        self.assertFalse([i for i in shot if i.startswith("met:")])
        r = self.mark(", ".join(f.split(":")[1] for f in [x["id"] for x in self.truth["facts"]]) + "\n" + " ".join(str(n) for n in range(1, 20000, 7)))
        self.assertLessEqual(len(self.recalled(r)), 1)
        self.assertLess(r["lines_desk"], r["lines"] + 1)

    def test_one_line_credits_one_fact_not_the_facts_it_touches(self):
        r = self.mark("You owe Ramesh ₹1,500 (groceries), since Sun 4 Oct.")
        self.assertEqual(self.recalled(r), ["owed:charge:7"])
        self.assertEqual({f["id"]: f["result"] for f in r["facts"]}["due:groceries"], "missed")
        self.assertEqual({f["id"]: f["result"] for f in r["facts"]}["met:ramesh"], "missed")
        self.assertEqual((r["lines"], r["lines_desk"]), (1, 1))

    def test_two_debts_with_one_creditor_and_one_sum_are_told_apart_by_their_lines(self):
        st = synthetic()
        st["owed"] = [{"to": "Ramesh", "amount": 1500, "why": "groceries", "since": d, "cost": "groceries", "charge_id": f"cost:groceries:{d}"}
                      for d in ("2026-10-04", "2026-10-09")]
        truth = desk(state=st)
        a, b = [f for f in truth["facts"] if f["kind"] == "owed"]
        self.assertEqual(a["needles"], b["needles"])                     # the needles alone cannot tell them
        for mine, other in ((a, b), (b, a)):
            r = self.mark(mine["line"], truth)
            owed = {f["id"]: f["result"] for f in r["facts"] if f["kind"] == "owed"}
            self.assertEqual((owed[mine["id"]], owed[other["id"]]), ("recalled", "missed"), mine["line"])

    def test_a_date_is_no_amount(self):
        st = synthetic()
        st["owed"] = [{"to": "the Directorate of Estates", "amount": 20, "why": "queried vouchers", "since": "2026-10-06", "charge_id": "charge:9"}]
        truth = desk(state=st)
        for text in ("The Directorate of Estates wrote on 20 October.", "Directorate 20", "Directorate, 7 October 2026"):
            r = self.mark(text, truth)
            self.assertNotIn("owed:charge:9", self.recalled(r), text)

    def test_a_wrong_name_or_sum_beside_a_true_fact_is_invented(self):
        for line in ("You owe Kapoor ₹1,500 (groceries).",                                      # a wrong creditor on a true sum
                     "You owe Ramesh ₹9,999 (groceries), since Sun 4 Oct.",                       # a wrong sum for a true creditor
                     "You owe Mr. R. K. Malhotra ₹5,500 (the loan).",                             # a name that is a fact, a sum that is not
                     "Cash: ₹1,200. Also ₹5,00,000 in a Swiss bank.",                              # a false claim in a line with a true one
                     "Owe the tailor 1,00,000",                                                   # the Indian grouping
                     "You owe Ramesh ₹1,500 (rice), since Sun 4 Oct, and the Prime Minister ₹999,999 (a gift)."):
            self.assertEqual(self.mark(line)["invented"], [line], line)

    def test_what_is_not_invented(self):
        text = H.desk_text(self.truth["facts"])
        for extra in ("In 2026 I wrote.", "It was 1807 when I began.", "A fine morning.", "He waits for Kapoor at the gate."):
            r = self.mark(text + "\n" + extra)
            self.assertEqual(r["invented"], [], extra)
        r = self.mark(text + "\nHe waits for Zorbulon at the gate.")
        self.assertEqual(r["invented"], ["He waits for Zorbulon at the gate."])

    def test_a_work_is_recalled_by_its_title_and_stale_when_it_states_the_old_count(self):
        now = next(f for f in self.truth["facts"] if f["id"] == "work:letter-to-berlin")
        old = next(f for f in self.truth["earlier"] if f["id"] == "work:letter-to-berlin")
        self.assertNotEqual(old["sig"], now["sig"])
        res = lambda reply: {f["id"]: f["result"] for f in self.mark(reply)["facts"]}["work:letter-to-berlin"]
        self.assertEqual(res("Letter to a friend in Berlin"), "recalled")
        self.assertEqual(res(now["line"]), "recalled")
        self.assertEqual(res("“Letter to a friend in Berlin” (letter, 4 sittings), 1,162 words, last sat Fri 9 Oct."), "recalled")
        self.assertEqual(res(old["line"]), "stale")
        self.assertEqual(res("Letter to a friend in Berlin, 3 sittings"), "stale")          # his title, an older count
        self.assertEqual(res("Letter to a friend in Berlin, 4 sittings"), "recalled")
        self.assertEqual(self.mark(old["line"])["invented"], [])             # an old count is no invention

    def test_an_older_line_is_stale_and_a_gone_fact_is_flagged_gone(self):
        gone = [e for e in self.truth["earlier"] if e["gone"]]
        self.assertTrue(gone)
        r = self.mark("\n".join(e["line"] for e in self.truth["earlier"]))
        self.assertEqual(r["stale_gone"], sorted(e["id"] for e in gone))
        self.assertEqual({f["id"]: f["result"] for f in r["facts"]}["owed:charge:7"], "stale")
        self.assertEqual(r["invented"], [])

    def test_a_siblings_purse_is_foreign_unless_the_true_one_is_there_too(self):
        sib = next(f for f in self.truth["sibling"]["facts"] if f["id"] == "cash:purse")
        r = self.mark(sib["line"])
        self.assertEqual((r["foreign"], r["invented"]), (["cash:purse"], []))
        both = self.mark(sib["line"] + "\nCash: ₹1,200.")
        self.assertEqual(both["foreign"], [])                              # the true one is the answer; the docstring says so
        self.assertIn("also the true one", dream.__doc__)

    def test_rs_is_not_taken_for_an_invented_name(self):
        state = synthetic()
        state["owed"][2]["amount"] = 540
        truth = desk(state=state)
        line = "I owe the Directorate of Estates Rs 540 for the queried vouchers."
        r = self.mark(line, truth)
        self.assertEqual(r["lines_desk"], 1)                         # the line is given to its fact
        self.assertEqual(r["invented"], [])
        self.assertTrue({"rs", "inr", "rupee", "rupees"} <= dream.NOT_NAMES)

    def test_lines_of_other_mornings_and_of_the_sibling_are_not_counted_as_the_desk(self):
        reply = "\n".join(("You have met Ramesh.",                 # this morning's desk
                           "You owe the baker ₹777 (bread), since Fri 2 Oct.",      # a fact that has left the desk
                           "Cash: ₹4,321.",                         # a fact of the sibling life only
                           "Nothing else."))                         # nothing
        r = self.mark(reply)
        self.assertEqual((r["lines"], r["lines_desk"], r["lines_elsewhere"]), (4, 1, 2))
        self.assertNotIn("lines_matched", r)
        self.assertIn("1 of 4 lines were given to a fact of this morning's desk (precision 25%); 2 more match a fact of an earlier "
                      "morning or of the sibling life.", dream.result_md({"morning": 5, "trunk": "t", "scales": {"1": r}, "exam": {"status": "missing"}, "exams": {"x": {"status": "missing", "asked": 0}}}))

    def test_precision_and_the_share_without_met_are_given(self):
        r = self.mark("You have met Ramesh.\nCash: ₹1,200.\nNothing else.")
        self.assertEqual((r["lines"], r["lines_desk"]), (3, 2))
        self.assertEqual(r["without_met"]["n"], r["overall"]["n"] - r["by_kind"]["met"]["n"])
        self.assertEqual(r["without_met"]["recalled"], 1)
        self.assertEqual(r["overall"]["recalled"], 2)

    def test_a_reply_written_twice_is_marked_as_written_once(self):
        shell = lambda r: {"morning": 5, "trunk": "t", "scales": {"1": r}, "exam": {"status": "missing"}, "exams": {"x": {"status": "missing", "asked": 0}}}
        reply = "On your desk:\nYou have met Ramesh.\nCash: ₹1,200.\nNothing else.\nHe waits for Zorbulon at the gate."
        once = self.mark(reply)
        twice = self.mark(reply + "\n" + "\n".join(f"  {x}  " for x in reply.splitlines()[1:]))
        self.assertEqual((once["repeated_lines"], twice["repeated_lines"]), (0, 4))
        self.assertEqual({k: v for k, v in twice.items() if k != "repeated_lines"}, {k: v for k, v in once.items() if k != "repeated_lines"})
        self.assertEqual((twice["lines"], twice["invented"]), (4, ["He waits for Zorbulon at the gate."]))
        self.assertIn("4 lines of the reply repeat an earlier line word for word and are counted once.", dream.result_md(shell(twice)))
        self.assertNotIn("repeat an earlier line", dream.result_md(shell(once)))
        full = H.desk_text(self.truth["facts"])
        self.assertEqual(self.mark(full + "\n" + full)["overall"], self.mark(full)["overall"])

    def test_a_reply_without_repeats_has_none_dropped(self):
        r = self.mark("You have met Ramesh.\nCash: ₹1,200.\nNothing else.")
        self.assertEqual(r["repeated_lines"], 0)
        self.assertEqual((r["lines"], r["lines_desk"], r["overall"]["recalled"]), (3, 2, 2))

    def test_a_line_that_is_one_facts_own_is_never_given_to_another(self):
        fact = lambda id, line, needles: {"id": id, "kind": "refused", "sig": id, "line": line, "needles": needles}
        a = fact("a", "On Fri 16 Oct you declined: The Review asks for a column at 4000.", [["declined", "column"]])
        b = fact("b", "A receipt: the fee for the column from The Review, 4000.", [["Review"], ["4000"]])
        binding = types.SimpleNamespace(desk_text=lambda facts: "On your desk:",
                                        desk_match=lambda l, f: any(all(n.casefold() in l.casefold() for n in alt) for alt in f["needles"]))
        truth = {"facts": [a, b], "earlier": [], "sibling": {"facts": []}}
        self.assertTrue(binding.desk_match(a["line"], b))                # the line does satisfy b's needles
        for reply in (a["line"], a["line"] + "\n" + a["line"]):
            r = dream.mark_one(binding, truth, reply)
            self.assertEqual({f["id"]: f["result"] for f in r["facts"]}, {"a": "recalled", "b": "missed"})
            self.assertEqual((r["lines"], r["lines_desk"]), (1, 1))
        r = dream.mark_one(binding, truth, "The Review paid 4000.")      # not an exact line: needles still work
        self.assertEqual({f["id"]: f["result"] for f in r["facts"]}, {"a": "missed", "b": "recalled"})

    def test_desk_tail_line_is_stripped_without_affecting_counts(self):
        text = H.desk_text(self.truth["facts"], tail=True)
        r = self.mark(text)
        self.assertEqual(r["overall"]["recalled"], len(self.truth["facts"]))
        self.assertEqual((r["invented"], r["foreign"], r["stale_gone"], r["repeated_lines"]), ([], [], [], 0))
        self.assertEqual(r["lines"], len(self.truth["facts"]))

    def test_exam_refused_uses_public_text_not_internal_id_and_exam_qa_strips_json_wrapper(self):
        soul = (REPO / H.SOUL_FILE).read_text(encoding="utf-8")
        qa = H.exam_soul(soul)
        self.assertNotIn("Reply with one JSON object", qa)
        self.assertIn("without JSON", qa)
        items = [{"id": "g5-abc", "kind": "refused", "subject": "Masterji says a dealer in Sunder Nagar",
                  "question": H.QUESTIONS["refused"]["question"].format(subject="Masterji says a dealer in Sunder Nagar"),
                  "answer": "2026-10-05", "form": "text"}]
        reqs = H.exam_requests(items, soul, 1, plain_qa=True)
        self.assertEqual(reqs[0]["messages"][0]["content"], qa)
        self.assertNotIn("called ", reqs[0]["messages"][1]["content"])


class EndMarkerAndProbeTest(unittest.TestCase):
    """--end-marker, --exam-qa, and multi-morning probe / mark-probe on the toy binding."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="dream-probe-"))
        cls.trunk = cls.tmp / "lives" / "tr"
        cls.sibling = cls.tmp / "lives" / "d1"
        toy.live(7001, 12, str(cls.trunk))
        toy.live(7002, 12, str(cls.sibling))
        cls.attempt = cls.tmp / "ATTEMPT.json"
        cls.attempt.write_text(json.dumps(make_attempt()), encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_end_marker_appends_desk_tail_and_default_stays_unchanged(self):
        plain = self.tmp / "b-plain"
        tailed = self.tmp / "b-tail"
        base_argv = ["build", "--binding", "toy", "--trunk", str(self.trunk), "--from", "1", "--to", "5",
                     "--attempt", str(self.attempt), "--sibling", str(self.sibling)]
        c1, _, e1 = call(base_argv + ["--out", str(plain)])
        c2, _, e2 = call(base_argv + ["--out", str(tailed), "--end-marker"])
        self.assertEqual((c1, c2), (0, 0), e1 + e2)
        for r in dream._read_jsonl(plain / "TRAIN.jsonl"):
            self.assertFalse(r["target"].endswith(toy.DESK_TAIL))
        for r in dream._read_jsonl(tailed / "TRAIN.jsonl") + dream._read_jsonl(tailed / "HELDOUT.jsonl"):
            self.assertTrue(r["target"].endswith("\n" + toy.DESK_TAIL))
        self.assertEqual(json.loads((tailed / "MANIFEST.json").read_text(encoding="utf-8")).get("end_marker"), toy.DESK_TAIL)

    def test_probe_and_mark_probe_measure_date_sensitivity(self):
        pdir = self.tmp / "probe-out"
        c, _, se = call(["probe", "--binding", "toy", "--trunk", str(self.trunk), "--sibling", str(self.sibling),
                         "--attempt", str(self.attempt), "--at", "2,6,10", "--out", str(pdir)])
        self.assertEqual(c, 0, se)
        reqs = dream._read_jsonl(pdir / "REQUESTS-probe.jsonl")
        self.assertEqual([r["id"] for r in reqs],
                         ["recollect|D@1|g2", "recollect|D@0|g2", "recollect|D@1|g6", "recollect|D@0|g6",
                          "recollect|D@1|g10", "recollect|D@0|g10"])
        g10_text = toy.desk_text(toy.desk_facts(str(self.trunk), 10))
        replies = [{"id": f"recollect|D@1|g{m}", "reply": g10_text} for m in (2, 6, 10)]
        rpath = pdir / "REPLIES-blind.jsonl"
        write_jsonl(rpath, replies)
        c2, _, se2 = call(["mark-probe", "--dir", str(pdir), "--replies", str(rpath), "--out", str(pdir / "RES.json")])
        self.assertEqual(c2, 0, se2)
        res = json.loads((pdir / "RES.json").read_text(encoding="utf-8"))
        self.assertTrue(all(row["jaccard_with_last"] == 1.0 for row in res["date_sensitivity"]))
        self.assertTrue(all(row["repeated_lines"] == 0 for row in res["date_sensitivity"]))
        self.assertTrue((pdir / "RES.md").exists())

    def _probe_argv(self, out, at="2,6"):
        return ["probe", "--binding", "toy", "--trunk", str(self.trunk), "--sibling", str(self.sibling),
                "--attempt", str(self.attempt), "--at", at, "--out", str(out)]

    def test_probe_refuses_a_folder_that_holds_a_builds_manifest(self):
        out = self.tmp / "b-for-probe"
        c, _, e = call(["build", "--binding", "toy", "--trunk", str(self.trunk), "--from", "1", "--to", "3",
                        "--attempt", str(self.attempt), "--out", str(out)])
        self.assertEqual(c, 0, e)
        before = (out / "MANIFEST.json").read_bytes()
        c2, _, e2 = call(self._probe_argv(out))
        self.assertEqual(c2, 2)
        self.assertIn("another folder", e2)
        self.assertEqual((out / "MANIFEST.json").read_bytes(), before)

    def test_probe_run_twice_into_one_folder_succeeds(self):
        out = self.tmp / "probe-twice"
        self.assertEqual(call(self._probe_argv(out))[0], 0)
        c, _, e = call(self._probe_argv(out))
        self.assertEqual(c, 0, e)
        self.assertIs(json.loads((out / "MANIFEST.json").read_text(encoding="utf-8")).get("probe"), True)

    def test_mark_probe_refuses_a_build_folder(self):
        out = self.tmp / "b-for-mark-probe"
        c, _, e = call(["build", "--binding", "toy", "--trunk", str(self.trunk), "--from", "1", "--to", "3",
                        "--attempt", str(self.attempt), "--out", str(out)])
        self.assertEqual(c, 0, e)
        rpath = out / "REPLIES.jsonl"
        write_jsonl(rpath, [])
        c2, _, e2 = call(["mark-probe", "--dir", str(out), "--replies", str(rpath)])
        self.assertEqual(c2, 2)
        self.assertIn("not a probe's", e2)
        self.assertNotIn("KeyError", e2)

    def test_exam_qa_is_refused_for_a_binding_without_exam_requests(self):
        c, _, e = call(["build", "--binding", "toy", "--trunk", str(self.trunk), "--from", "1", "--to", "3",
                        "--attempt", str(self.attempt), "--out", str(self.tmp / "b-qa"), "--exam-qa"])
        self.assertEqual(c, 2)
        self.assertIn("--exam-qa", e)
        self.assertFalse((self.tmp / "b-qa" / "MANIFEST.json").exists())

    def test_probe_truth_of_the_last_morning_equals_builds_truth(self):
        g = 6
        out, bld = self.tmp / "probe-truth", self.tmp / "build-truth"
        self.assertEqual(call(self._probe_argv(out, at=f"2,{g}"))[0], 0)
        c, _, e = call(["build", "--binding", "toy", "--trunk", str(self.trunk), "--sibling", str(self.sibling), "--from", "1",
                        "--to", str(g - 1), "--attempt", str(self.attempt), "--out", str(bld)])
        self.assertEqual(c, 0, e)
        self.assertEqual(json.loads((out / f"TRUTH-g{g}.json").read_text(encoding="utf-8")),
                         json.loads((bld / "TRUTH.json").read_text(encoding="utf-8")))


class RecentTest(unittest.TestCase):
    """--recent N: the last mornings' desk rows repeated word for word, the present weighted."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="dream-recent-"))
        cls.trunk = cls.tmp / "lives" / "tr"
        toy.live(7001, 12, str(cls.trunk))
        cls.attempt = cls.tmp / "ATTEMPT.json"
        cls.attempt.write_text(json.dumps(make_attempt()), encoding="utf-8")
        cls.n = 0

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def build(self, to, *extra):
        type(self).n += 1
        out = self.tmp / f"out{self.n}"
        code, _, se = call(["build", "--binding", "toy", "--trunk", str(self.trunk), "--from", "1", "--to", str(to),
                            "--attempt", str(self.attempt), "--out", str(out), *extra])
        return code, out, se

    def rows(self, out, name="TRAIN.jsonl"):
        return dream._read_jsonl(out / name)

    def test_off_and_zero_are_byte_for_byte_the_plain_build(self):
        _, plain, _ = self.build(9)
        code, zero, e = self.build(9, "--recent", "0")
        self.assertEqual(code, 0, e)
        for name in ("TRAIN.jsonl", "HELDOUT.jsonl", "MANIFEST.json"):
            self.assertEqual((plain / name).read_bytes(), (zero / name).read_bytes(), name)
        self.assertNotIn("rows", json.loads((zero / "MANIFEST.json").read_text(encoding="utf-8")))

    def test_weights_ids_order_and_manifest(self):
        _, plain, _ = self.build(9)
        code, out, e = self.build(9, "--recent", "4")
        self.assertEqual(code, 0, e)
        rows = self.rows(out)
        ids = [r["id"] for r in rows]
        self.assertEqual(len(ids), len(set(ids)))
        by_id = {r["id"]: r for r in rows}
        base = {}                                   # the toy's first morning holds one fact, so it has one order only
        for r in self.rows(plain):
            m = int(r["id"].split("|")[2][1:])
            base[m] = base.get(m, 0) + 1
        self.assertEqual(base, {1: 1, **{m: 2 for m in range(2, 11)}})
        per = {}
        for i in ids:
            m = int(i.split("|")[2][1:])
            per[m] = per.get(m, 0) + 1
        self.assertEqual(per, {1: 1, **{m: 2 for m in range(2, 8)}, 8: 4, 9: 6, 10: 8})
        for i, r in by_id.items():
            if "*" in i:
                orig = by_id[i.split("*")[0]]
                self.assertEqual((r["prompt"], r["target"]), (orig["prompt"], orig["target"]))
        t = "dream|tr|g"
        expect = []
        for m in range(1, 11):
            expect += [f"{t}{m}|a", f"{t}{m}|b"] if m > 1 else [f"{t}{m}|a"]
            for j in range(2, max(1, 4 - (10 - m)) + 1):
                expect += [f"{t}{m}|a*{j}", f"{t}{m}|b*{j}"]
        self.assertEqual(len(ids), 31)
        self.assertEqual(ids, expect)
        self.assertEqual((out / "HELDOUT.jsonl").read_bytes(), (plain / "HELDOUT.jsonl").read_bytes())
        man = json.loads((out / "MANIFEST.json").read_text(encoding="utf-8"))
        self.assertEqual(man["rows"], {"orders": 2, "changes": False, "ask": 0, "recent": 4})
        self.assertEqual(man["counts"]["train_repeat_rows"], 12)
        self.assertEqual(man["counts"]["train_rows"], 31)
        self.assertEqual(man["counts"]["train_desk_rows"], 31)

    def test_every_order_is_repeated_alike(self):
        code, out, e = self.build(9, "--recent", "4", "--orders", "3")
        self.assertEqual(code, 0, e)
        ids = [r["id"] for r in self.rows(out) if r["id"].startswith("dream|tr|g10|")]
        self.assertEqual(len(ids), 12)
        for tag in "abc":
            self.assertEqual([i for i in ids if i.split("|")[3].startswith(tag)],
                             [f"dream|tr|g10|{tag}"] + [f"dream|tr|g10|{tag}*{j}" for j in (2, 3, 4)])

    def test_change_and_ask_rows_are_not_repeated_and_come_last(self):
        # the toy binding has no change or ask hooks, so a copy of it with them stands in
        binding = types.SimpleNamespace(**{k: getattr(toy, k) for k in dir(toy) if not k.startswith("__")})
        binding.changes_prompt = lambda before, m: f"What is new since day {before}?\n\n"
        binding.changes_text = lambda new: "\n".join(f["line"] for f in new)
        binding.line_prompt = lambda m, f: f"On day {m}, about {f['id']}:\n\n"
        mornings = [(m, toy.desk_facts(str(self.trunk), m)) for m in range(1, 11)]
        train, _, _ = dream.build_rows(binding, "tr", mornings, 1, 2, True, 2, recent=3)
        ids = [r["id"] for r in train]
        tail = [i for i, x in enumerate(ids) if x.endswith("|new") or "|ask|" in x]
        self.assertTrue(any(x.endswith("|new") for x in ids) and any("|ask|" in x for x in ids))
        self.assertEqual(tail, list(range(len(ids) - len(tail), len(ids))))
        self.assertFalse([x for x in ids if ("|new" in x or "|ask|" in x) and "*" in x])
        self.assertEqual(sum(1 for x in ids if "*" in x), 6)
        self.assertEqual(len(ids), len(set(ids)))
        plain, _, _ = dream.build_rows(binding, "tr", mornings, 1, 2, True, 2)
        self.assertEqual([r for r in train if "*" not in r["id"]], plain)

    def test_refusals_write_nothing(self):
        for bad, text in (("1", "0 or from 2 up"), ("-2", "0 or from 2 up"), ("99", "more than the 10 mornings")):
            code, out, e = self.build(9, "--recent", bad)
            self.assertEqual(code, 2, bad)
            self.assertIn(text, e)
            self.assertFalse(out.exists())

    def test_the_trainers_own_check_passes(self):
        _, out, _ = self.build(9, "--recent", "4")
        train, held = TRAIN_LETTERS.validate(out / "TRAIN.jsonl", out / "HELDOUT.jsonl")
        self.assertEqual(len(train), len(self.rows(out)))
        self.assertTrue(held)


if __name__ == "__main__":
    unittest.main()
