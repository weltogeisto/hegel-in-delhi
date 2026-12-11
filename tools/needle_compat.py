#!/usr/bin/env python3
"""NEEDLE, Saturday step 2 (pc/NEEDLE.md): does the trial binary serve per-request adapters cleanly?

    python3 tools/needle_compat.py probe --server URL --requests R --n 3 --passes '[[]]' --out P-plain.json
    python3 tools/needle_compat.py probe --server URL --requests R --n 3 --passes '[[0,0],[1,0],[0,0],[0,1],[0,0]]' --out P-lora.json
    python3 tools/needle_compat.py judge --plain P-plain.json --lora P-lora.json --adapters A1 A2 --out LORA-COMPAT.json

probe asks the first n requests of R at temperature 0 (seed 1, thinking off, at most 160 tokens, the prompt cache off), one after another
on slot 0, once for each pass: a pass is the list of scales, one an adapter ([] sends no adapter field: the plain server). judge passes
when (1) the server lists exactly the adapters given, in order; (2) every all-zero pass equals the plain server's answers, before and
after an adapter was at work on the same slot (no adapter leaks into a later call); (3) every adapter at 1 changes at least one
answer (it is applied at all). Standard library only."""
import argparse
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

TOKENS = 160


def post(server, body, timeout=600):
    req = urllib.request.Request(server.rstrip("/") + "/v1/chat/completions", data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        got = json.loads(r.read())
    return got["choices"][0]["message"].get("content") or ""


def adapters(server):
    try:
        with urllib.request.urlopen(server.rstrip("/") + "/lora-adapters", timeout=30) as r:
            return [{"id": a.get("id"), "path": a.get("path"), "scale": a.get("scale")} for a in json.loads(r.read())]
    except Exception as e:                       # the plain server may answer 404 or an empty list
        return {"error": str(e)}


def body_of(row, scales):
    b = {"model": "qwen", "messages": row["messages"], "temperature": 0, "seed": 1, "max_tokens": TOKENS, "cache_prompt": False,
         "id_slot": 0, "chat_template_kwargs": {"enable_thinking": False}}
    if row.get("schema"):
        b["response_format"] = {"type": "json_schema", "json_schema": {"name": "answer", "schema": row["schema"]}}
    if scales:
        b["lora"] = [{"id": i, "scale": float(s)} for i, s in enumerate(scales)]
    return b


def probe(server, requests, n, passes, out, send=post):
    rows = [json.loads(l) for l in Path(requests).read_text(encoding="utf-8").splitlines() if l.strip()][:n]
    res = {"server": server, "adapters": adapters(server), "requests": [r["id"] for r in rows], "passes": []}
    for scales in passes:
        res["passes"].append({"scales": scales, "answers": [send(server, body_of(r, scales)) for r in rows]})
    Path(out).write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return res


def judge(plain, lora, want, out):
    p, q = (json.loads(Path(x).read_text(encoding="utf-8")) for x in (plain, lora))
    base = p["passes"][0]["answers"]
    listed = [a.get("path") for a in q["adapters"]] if isinstance(q["adapters"], list) else None
    zero = [x for x in q["passes"] if not any(x["scales"])]
    on = {}
    for x in q["passes"]:
        for i, s in enumerate(x["scales"]):
            if s and all(t == 0 for j, t in enumerate(x["scales"]) if j != i):
                on.setdefault(i, []).append(x["answers"] != base)
    checks = {"lists_the_adapters": listed == list(want),
              "zero_equals_plain": bool(zero) and all(x["answers"] == base for x in zero),
              "zero_after_use_equals_plain": len(zero) > 1 and zero[-1]["answers"] == base,
              "each_adapter_changes_an_answer": len(on) == len(want) and all(any(v) for v in on.values())}
    res = {"pass": all(checks.values()), "checks": checks, "listed": listed, "want": list(want), "probes": len(base),
           "sha256": {Path(x).name: hashlib.sha256(Path(x).read_bytes()).hexdigest() for x in (plain, lora)}}
    Path(out).write_text(json.dumps(res, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("probe")
    p.add_argument("--server", required=True)
    p.add_argument("--requests", required=True)
    p.add_argument("--n", type=int, default=3)
    p.add_argument("--passes", required=True, help="JSON: a list of passes, each a list of scales ([] = no adapter field)")
    p.add_argument("--out", required=True)
    j = sub.add_parser("judge")
    j.add_argument("--plain", required=True)
    j.add_argument("--lora", required=True)
    j.add_argument("--adapters", nargs="+", required=True)
    j.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    res = probe(a.server, a.requests, a.n, json.loads(a.passes), a.out) if a.cmd == "probe" else judge(a.plain, a.lora, a.adapters, a.out)
    print(json.dumps({k: v for k, v in res.items() if k != "passes"}, ensure_ascii=False, indent=1))
    return 0 if a.cmd == "probe" or res["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
