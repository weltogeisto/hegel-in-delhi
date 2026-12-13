import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO), str(REPO / "tools")]

import needle  # noqa: E402
import needle_box  # noqa: E402


def folder(tmp):
    a = Path(tmp) / "A"
    a.mkdir()
    briefs = [{"id": "s1", "set": "SMOKE", "morning": "2026-12-01"}, {"id": "s2", "set": "SMOKE", "morning": "2026-12-02"},
              {"id": "d1", "set": "DEV-C", "morning": "2026-12-03"}, {"id": "b1", "set": "BARE", "morning": "2026-12-04"}]
    needle.write_json(a / "BRIEFS.json", briefs)
    w = lambda b, seed: {"id": f"W|{b}", "schema": {"type": "object"}, "messages": [{"role": "system", "content": "s"},
                         {"role": "user", "content": f"sit {b}"}], "params": {"seed": seed, "temperature": 0.7, "max_tokens": 3148,
                         "reasoning_budget_tokens": 2048, "template_kwargs": {"enable_thinking": True}},
                         "lora": [{"id": 0, "scale": 0.0}, {"id": 1, "scale": 0.0}], "cache_prompt": False}
    l = lambda b: dict(w(b, 1), id=f"L|{b}")
    needle.put(a / "REQUESTS-x-1.jsonl", [w("s1", 11), w("s2", 12), w("d1", 13), w("b1", 14), l("s1"), l("s2"), l("d1")])
    needle.put(a / "REPLIES-x-1.jsonl", [{"id": "L|s1", "reply": "{}", "finish_reason": "stop"},
                                         {"id": "L|s2", "reply": "{}", "finish_reason": "stop"}])
    return a


class NeedleBoxTest(unittest.TestCase):
    def test_smoke_gives_every_config_ws_messages_and_seed_and_names_every_adapter(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = folder(tmp)
            res = needle_box.cmd_smoke(a, Path(tmp) / "S", 2, {0: [0.5, 1.0], 1: [1.0]})
            self.assertEqual(res["requests"], 2 * (2 + 4 + 2))
            briefs, calls = needle.load_folder(Path(tmp) / "S")
            self.assertEqual({k[1] for k in calls}, {"s1", "s2"})                     # SMOKE only
            x = calls[("X2-050t", "s1")]["request"]
            self.assertEqual(x["messages"][1]["content"], "sit s1")
            self.assertEqual(x["params"]["seed"], 11)
            self.assertEqual(x["lora"], [{"id": 0, "scale": 0.5}, {"id": 1, "scale": 0.0}])
            self.assertEqual(calls[("X3-100n", "s2")]["request"]["params"]["template_kwargs"]["reasoning_effort"], "off")
            self.assertIsNotNone(calls[("L", "s1")]["reply"])                         # L's SMOKE came along for the gate
            for p in sorted((Path(tmp) / "S").glob("REQUESTS-q4smoke-*.jsonl")):
                needle.load_requests(p, [0, 1])                                       # tools/needle.py run would send them

    def test_dev_builds_q4t_and_the_chosen_configs_on_dev_and_bare(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = folder(tmp)
            c = Path(tmp) / "SMOKE.json"
            c.write_text(json.dumps({"chosen": {"2": {"arm": "X2-100n", "spec": "X:2:1.0:n"}, "3": None}}), encoding="utf-8")
            res = needle_box.cmd_dev(a, Path(tmp) / "D", c, 2)
            self.assertEqual(res["arms"], ["Q4t", "X2-100n"])
            _, calls = needle.load_folder(Path(tmp) / "D")
            self.assertEqual(sorted(calls), [("Q4t", "b1"), ("Q4t", "d1"), ("X2-100n", "b1"), ("X2-100n", "d1")])
            self.assertEqual(calls[("X2-100n", "d1")]["request"]["lora"], [{"id": 0, "scale": 1.0}, {"id": 1, "scale": 0.0}])

    def test_dev_refuses_a_choice_that_is_not_a_box_adapter(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = folder(tmp)
            c = Path(tmp) / "SMOKE.json"
            c.write_text(json.dumps({"chosen": {"1": {"arm": "X1-100t", "spec": "X:1:1.0:t"}}}), encoding="utf-8")
            with self.assertRaises(ValueError):
                needle_box.cmd_dev(a, Path(tmp) / "D", c, 2)

    def test_from_l_is_the_box_model_on_ls_request_with_only_the_system_block_added(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = folder(tmp)
            add = Path(tmp) / "ADD.txt"
            add.write_bytes("\n## Two rules\n\n- one\n".encode("utf-8"))
            res = needle_box.cmd_from_l(a, Path(tmp) / "O", {"SMOKE", "DEV-C"}, "Q4Lc", "q4lcx", 4, add)
            self.assertEqual(res["requests"], 3)
            _, calls = needle.load_folder(Path(tmp) / "O")
            self.assertEqual(sorted(calls), [("Q4Lc", "d1"), ("Q4Lc", "s1"), ("Q4Lc", "s2")])
            _, src = needle.load_folder(a)
            for b in ("s1", "s2", "d1"):
                l, q = src[("L", b)]["request"], calls[("Q4Lc", b)]["request"]
                self.assertEqual(q["messages"][0]["content"], l["messages"][0]["content"] + "\n## Two rules\n\n- one\n")
                self.assertEqual(q["messages"][1:], l["messages"][1:])
                self.assertEqual((q["schema"], q["params"]["seed"], q["params"]["temperature"]), (l["schema"], 1, 0.7))
                self.assertEqual(q["params"]["template_kwargs"], {"enable_thinking": True, "reasoning_effort": "low"})
                self.assertEqual(q["lora"], [{"id": i, "scale": 0.0} for i in range(4)])
            for p in sorted((Path(tmp) / "O").glob("REQUESTS-q4lcx-*.jsonl")):
                needle.load_requests(p, [0, 1, 2, 3])
            with self.assertRaises(ValueError):                                    # a stage is written once
                needle_box.cmd_from_l(a, Path(tmp) / "O", {"SMOKE"}, "Q4Lc", "q4lcx", 4, add)

    def test_from_l_without_a_block_keeps_ls_messages_and_refuses_a_missing_l(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = folder(tmp)
            needle_box.cmd_from_l(a, Path(tmp) / "O", {"SMOKE"}, "Q4Lt", "q4lt", 4)
            _, calls = needle.load_folder(Path(tmp) / "O")
            _, src = needle.load_folder(a)
            self.assertEqual(calls[("Q4Lt", "s1")]["request"]["messages"], src[("L", "s1")]["request"]["messages"])
            with self.assertRaises(ValueError):                                    # L has no BARE request here
                needle_box.cmd_from_l(a, Path(tmp) / "P", {"BARE"}, "Q4Lt", "q4lt", 4)
            with self.assertRaises(ValueError):
                needle_box.cmd_from_l(a, Path(tmp) / "Q", {"SMOKE"}, "L", "l", 4)
            with self.assertRaises(ValueError):
                needle_box.from_l({"id": "L|s1", "messages": [{"role": "user", "content": "x"}], "schema": {},
                                   "params": {"seed": 1, "temperature": 0.7}}, "Q4Lc", 4, "add")


if __name__ == "__main__":
    unittest.main()
