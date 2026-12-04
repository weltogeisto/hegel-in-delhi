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
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

import run_requests  # noqa: E402
from haeresiarch import dream, exam, worlds  # noqa: E402
from haeresiarch.worlds import hegel_delhi as H  # noqa: E402
from haeresiarch.worlds import toy  # noqa: E402
from tests.test_haeresiarch_core import make_attempt  # noqa: E402
from tests.test_haeresiarch_hegel import MIND, hegel_attempt, run  # noqa: E402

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
            self.assertFalse(sentences(self.binding.recollect_prompt(g)) & {sentences(q["question"]).pop() for q in self.binding.QUESTIONS.values()})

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
        self.assertEqual(m["note"], "Targets are the engine's own ledger lines. No model wrote a target. "
                                    "Training from this folder needs the owner's word.")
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

    def test_the_binding_must_have_a_desk(self):
        code, _, se = call(["build", "--binding", "nowhere", "--trunk", str(self.trunk), "--from", "1", "--to", "2", "--out",
                            str(self.tmp / "refuse-binding"), "--attempt", str(self.attempt)])
        self.assertEqual(code, 2)
        self.assertIn("no binding", se)


class ToyDream(Common, unittest.TestCase):
    binding, g1, g2, tid = toy, 2, 8, "tr"

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.trunk, cls.sibling = cls.tmp / "lives" / "tr", cls.tmp / "lives" / "sib"
        cls.dev, cls.stranger = cls.tmp / "lives" / "d1", cls.tmp / "lives" / "zz"
        for folder, seed in ((cls.trunk, 7001), (cls.sibling, 7002), (cls.dev, 7003), (cls.stranger, 7004)):
            toy.live(seed, 12, str(folder))
        cls.attempt = cls.tmp / "attempt.json"
        cls.attempt.write_text(json.dumps(make_attempt()), encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_the_toy_meets_the_contract_and_has_a_desk(self):
        self.assertEqual(worlds.problems_of(toy, "toy"), [])
        facts = toy.desk_facts(self.trunk, 9)
        self.assertTrue(facts)
        self.assertTrue(all(set(f) == {"id", "kind", "line", "needles", "sig"} for f in facts))
        self.assertIsNone(toy.desk_facts(self.trunk, 99))
        self.assertTrue(all(toy.desk_match(toy.desk_text([f]), f) for f in facts))
        self.assertEqual(toy.desk_differs(facts, facts), [])


class HegelDream(Common, unittest.TestCase):
    binding, g1, g2, tid = H, 1, 4, "t7001"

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


if __name__ == "__main__":
    unittest.main()
