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


if __name__ == "__main__":
    unittest.main()
