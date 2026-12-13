#!/usr/bin/env python3
"""NEEDLE's arms for another model, run in the sealed box (/home/ai/ladder/box.sh; pc/NEEDLE.md, pc/LOCAL-MIND.md, Security 6).

    python3 tools/needle_box.py smoke --folder A --out S --adapters 4 --doses 0:0.5,0.75,1.0 --doses 1:1.0 ...
    python3 tools/needle_box.py dev   --folder A --out D --chosen S/SMOKE.json --adapters 4
    python3 tools/needle_box.py from-l --folder A --out O --sets SEALED --name Q4Lc --stage q4lcsealed --adapters 4 [--system-add F] [--seed-shift 1]
    python3 tools/needle_box.py best  --folder A5 --drafts Q4Lc,Q4Lc2 --name Q4Lp --names NAMES.txt --out O --stage q4lpdev

The other model gets W's requests as they are: the same briefs, the same shared decision, the same system prompt and sitting, the
same seed. Only the model, its thinking switch and its adapters change. Arms:
  Q4t, Q4n     the box's model with no adapter, thinking on (reasoning_effort "low", the budget W has) or off ("off").
  X<k>-<dose><t|n>
               the box's model with its adapter k-2 (the box serves adapters 0, 1, ...; X0 and X1 are already the trial server's
               6a and 6b, so the box's adapter 0 is X2, its adapter 1 is X3, and so on), at that dose, thinking on or off.
Every request names every adapter the box serves, with its scale (0 for the others), and asks with the prompt cache off, as
tools/needle.py run demands. Requests are spread over three files, one a slot, brief by brief.

**smoke** writes S with BRIEFS.json, L's SMOKE requests and replies from A (SMOKE may be read), and the SMOKE requests of Q4t, Q4n and
every adapter dose in both thinking modes. tools/needle_smoke.py choose then picks one configuration an adapter by NEEDLE's code rules.
**dev** writes D with BRIEFS.json and the DEV-C, DEV-P and BARE requests of Q4t and of each configuration S/SMOKE.json chose. No reply
of DEV, BARE or SEALED is opened here: only requests are read from A.
**from-l** writes O with the requests of one arm that is the box's model on L's own requests (the live call's messages, schema and
seed; thinking on as Q4t), named --name, for the briefs of --sets; with --system-add, that file's text appended to the end of L's system
message, the arm's only other change (Q4Lt has none; Q4Lc adds two rules, sets/Q4Lc/DECLARED.md); --seed-shift moves every seed (a
second draft of the same arm). It writes no BRIEFS.json.
**best** writes O with an arm made of several drafts of one arm, run on the same messages at different seeds: for each brief the
code keeps the valid, uncut draft with the fewest unsupported particulars as tools/needle.py's guard counts them (guard_reply, with
the same name list), the first draft on a tie or when none is valid and uncut. Its request is the kept draft's, its reply the kept
draft's text with the seconds of all the drafts summed (as if run one after another). No text is shown: only counts are returned.
Selecting on the guard's own counter makes that guard pass by construction: for such an arm the particulars guard is no evidence."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO), str(REPO / "tools")]

import needle  # noqa: E402

OFFSET = 2                      # the box's adapter 0 is X2 (X0, X1: the trial server's 6a, 6b)
SHARDS = 3
THINK = {"t": {"max_tokens": 3148, "reasoning_budget_tokens": 2048,
               "template_kwargs": {"enable_thinking": True, "reasoning_effort": "low"}},
         "n": {"max_tokens": 1100, "template_kwargs": {"enable_thinking": False, "reasoning_effort": "off"}}}
SETS = {"smoke": ("SMOKE",), "dev": ("DEV-C", "DEV-P", "BARE")}


def w_requests(folder, sets, briefs):
    """{brief id: W's request} for the briefs of these sets."""
    want = {b for b, x in briefs.items() if x.get("set") in sets}
    got = {}
    for p in sorted(Path(folder).glob("REQUESTS-*.jsonl")):
        for r in needle.rows(p):
            arm, brief = needle.arm_brief(r)
            if arm == "W" and brief in want:
                got[brief] = r
    missing = sorted(want - set(got))
    if missing:
        raise ValueError(f"W has no request for {len(missing)} briefs: {missing[:3]}")
    return got


def arm_name(adapter, dose, mode):
    return "Q4" + mode if adapter is None else f"X{adapter + OFFSET}-{round(dose * 100):03d}{mode}"


def request(w, adapter, dose, mode, n_adapters):
    """One arm's request: W's messages, schema and seed; the box model's thinking switch; every adapter named with its scale."""
    if adapter is not None and not (0 <= adapter < n_adapters and 0 < dose <= 2):
        raise ValueError(f"adapter {adapter} at {dose}: the box serves {n_adapters} adapters; a dose above 0 and at most 2")
    _, brief = needle.arm_brief(w)
    p = {"seed": w["params"]["seed"], "temperature": w["params"]["temperature"], "cache_prompt": False,
         **json.loads(json.dumps(THINK[mode]))}
    return {"id": f"{arm_name(adapter, dose, mode)}|{brief}", "schema": w["schema"], "messages": w["messages"], "params": p,
            "lora": [{"id": i, "scale": float(dose) if i == adapter else 0.0} for i in range(n_adapters)], "cache_prompt": False}


def write_shards(out, stage, by_brief):
    """REQUESTS-<stage>-1..3.jsonl, brief by brief over the three slots; their names."""
    shards = [[] for _ in range(SHARDS)]
    for i, b in enumerate(sorted(by_brief)):
        shards[i % SHARDS].extend(by_brief[b])
    names = []
    for i, rows in enumerate(shards, 1):
        p = Path(out) / f"REQUESTS-{stage}-{i}.jsonl"
        needle.put(p, rows)
        names.append(p.name)
    return names


def parse_doses(specs):
    """{adapter: [doses]} from "k:d1,d2"."""
    got = {}
    for s in specs or []:
        k, _, ds = s.partition(":")
        got[int(k)] = [float(d) for d in ds.split(",") if d]
    return got


def cmd_smoke(folder, out, n_adapters, doses):
    folder, out = Path(folder), Path(out)
    briefs, calls = needle.load_folder(folder)
    out.mkdir(parents=True, exist_ok=True)
    smoke = {b for b, x in briefs.items() if x.get("set") == "SMOKE"}
    needle.write_json(out / "BRIEFS.json", [briefs[b] for b in sorted(briefs)])
    l_req, l_rep = [], []
    for (arm, bid), call in sorted(calls.items()):
        if arm == "L" and bid in smoke:
            if call["reply"] is None:
                raise ValueError(f"L has no SMOKE reply for {bid}")
            l_req.append(call["request"])
            l_rep.append(call["reply"])
    needle.put(out / "REQUESTS-L-smoke.jsonl", l_req)
    needle.put(out / "REPLIES-L-smoke.jsonl", l_rep)
    ws = w_requests(folder, SETS["smoke"], briefs)
    by_brief = {}
    for b, w in ws.items():
        rs = [request(w, None, 0.0, m, n_adapters) for m in "tn"]
        for k in sorted(doses):
            rs += [request(w, k, d, m, n_adapters) for d in doses[k] for m in "tn"]
        by_brief[b] = rs
    names = write_shards(out, "q4smoke", by_brief)
    arms = sorted({needle.arm_brief(r)[0] for rs in by_brief.values() for r in rs})
    needle.write_json(out / "ARMS-q4smoke.json", {"arms": arms, "adapters": n_adapters, "offset": OFFSET, "files": names,
                                                  "requests": sum(map(len, by_brief.values())), "training_eligible": False})
    return {"arms": arms, "requests": sum(map(len, by_brief.values())), "files": names}


def cmd_dev(folder, out, chosen_file, n_adapters):
    folder, out = Path(folder), Path(out)
    briefs, _ = needle.load_folder(folder)
    chosen = json.loads(Path(chosen_file).read_text(encoding="utf-8"))["chosen"]
    configs = [(None, 0.0, "t")]
    for k, c in sorted(chosen.items(), key=lambda kv: int(kv[0])):
        if c:
            _, i, dose, mode = c["spec"].split(":")
            if int(i) != int(k) or int(k) < OFFSET:
                raise ValueError(f"chosen {k}: {c['spec']} is not one of the box's adapters")
            configs.append((int(k) - OFFSET, float(dose), mode))
    out.mkdir(parents=True, exist_ok=True)
    needle.write_json(out / "BRIEFS.json", [briefs[b] for b in sorted(briefs)])
    ws = w_requests(folder, SETS["dev"], briefs)
    by_brief = {b: [request(w, a, d, m, n_adapters) for a, d, m in configs] for b, w in ws.items()}
    names = write_shards(out, "q4dev", by_brief)
    arms = [arm_name(a, d, m) for a, d, m in configs]
    needle.write_json(out / "ARMS-q4dev.json", {"arms": arms, "adapters": n_adapters, "offset": OFFSET, "files": names,
                                                "chosen_from": str(chosen_file), "requests": sum(map(len, by_brief.values())),
                                                "training_eligible": False})
    return {"arms": arms, "requests": sum(map(len, by_brief.values())), "files": names}


def from_l(l_req, name, n_adapters, system_add=None, seed_shift=0):
    """One request of an arm on L's request: request()'s thinking-on switches and adapters at 0, the id <name>|<brief>, the seed
    moved by seed_shift, and the system message with system_add appended (nothing else of the messages changes)."""
    r = request(l_req, None, 0.0, "t", n_adapters)
    r["params"]["seed"] += seed_shift
    _, brief = needle.arm_brief(l_req)
    r["id"] = f"{name}|{brief}"
    if system_add:
        if not r["messages"] or r["messages"][0].get("role") != "system":
            raise ValueError(f"{brief}: L's request opens with no system message")
        r["messages"] = [dict(r["messages"][0], content=r["messages"][0]["content"] + system_add)] + r["messages"][1:]
    return r


def cmd_from_l(folder, out, sets, name, stage, n_adapters, system_add_file=None, seed_shift=0):
    folder, out = Path(folder), Path(out)
    if not name or "|" in name or name in ("L", "L2", "L3", "W", "Wn", "Q4t", "Q4n"):
        raise ValueError(f"{name!r} cannot name a new arm")
    briefs, calls = needle.load_folder(folder)
    want = {b for b, x in briefs.items() if x.get("set") in sets}
    ls = {b: c["request"] for (arm, b), c in calls.items() if arm == "L" and b in want}
    missing = sorted(want - set(ls))
    if missing:
        raise ValueError(f"L has no request for {len(missing)} briefs: {missing[:3]}")
    add = Path(system_add_file).read_bytes().decode("utf-8") if system_add_file else None
    out.mkdir(parents=True, exist_ok=True)
    if any(out.glob(f"REQUESTS-{stage}-*.jsonl")):
        raise ValueError(f"{out} already holds the stage {stage}")
    by_brief = {b: [from_l(r, name, n_adapters, add, seed_shift)] for b, r in ls.items()}
    names = write_shards(out, stage, by_brief)
    report = {"arms": [name], "from": "L", "sets": sorted(sets), "adapters": n_adapters, "offset": OFFSET, "files": names,
              "requests": len(by_brief), "thinking": THINK["t"], "seed_shift": seed_shift,
              "system_add_sha256": hashlib.sha256(add.encode("utf-8")).hexdigest() if add else None, "training_eligible": False}
    needle.write_json(out / f"ARMS-{stage}.json", report)
    return {k: report[k] for k in ("arms", "requests", "files", "system_add_sha256")}


def kept_draft(guards):
    """The index of the draft to keep from their guard_reply results: the fewest particulars among the valid, uncut drafts, the
    first on a tie; the first when none is valid and uncut."""
    ok = [k for k, g in enumerate(guards) if g["valid"] and not g["cut_off"]] or [0]
    return min(ok, key=lambda k: (guards[k]["particulars"]["count"], k))


def cmd_best(folder, drafts, name, stage, names_file, out):
    folder, out = Path(folder), Path(out)
    if len(drafts) < 2 or len(set(drafts)) != len(drafts) or name in drafts or "|" in name:
        raise ValueError("best needs two or more distinct drafts and a new name")
    briefs, calls = needle.load_folder(folder)
    names = needle.read_names(names_file)
    ids = sorted(b for (a, b) in calls if a == drafts[0])
    by_req, by_rep, picked, ties, changed = {}, {}, [0] * len(drafts), 0, 0
    before = after = 0
    for b in ids:
        cs = [calls.get((d, b)) for d in drafts]
        if any(c is None or c["reply"] is None for c in cs):
            raise ValueError(f"{b}: not every draft has a reply")
        if len({json.dumps(c["request"]["messages"], ensure_ascii=False, sort_keys=True) for c in cs}) != 1:
            raise ValueError(f"{b}: the drafts were not asked the same messages")
        gs = [needle.guard_reply(c, briefs.get(b), names) for c in cs]
        k = kept_draft(gs)
        counts = [g["particulars"]["count"] for g in gs]
        picked[k] += 1
        ties += counts.count(counts[k]) > 1
        before += counts[0]
        after += counts[k]
        secs = [c["reply"].get("seconds") for c in cs]
        total = round(sum(secs), 2) if all(isinstance(x, (int, float)) for x in secs) else None
        by_req[b] = [dict(cs[k]["request"], id=f"{name}|{b}")]
        by_rep[b] = [dict(cs[k]["reply"], id=f"{name}|{b}", draft=k + 1, seconds=total, seconds_drafts=secs)]
    out.mkdir(parents=True, exist_ok=True)
    if any(out.glob(f"REQUESTS-{stage}-*.jsonl")) or any(out.glob(f"REPLIES-{stage}-*.jsonl")):
        raise ValueError(f"{out} already holds the stage {stage}")
    names_req = write_shards(out, stage, by_req)
    shards = [[] for _ in range(SHARDS)]
    for i, b in enumerate(sorted(by_rep)):
        shards[i % SHARDS].extend(by_rep[b])
    names_rep = []
    for i, rws in enumerate(shards, 1):
        p = out / f"REPLIES-{stage}-{i}.jsonl"
        needle.put(p, rws)
        names_rep.append(p.name)
    report = {"arm": name, "drafts": drafts, "briefs": len(ids), "kept_per_draft": dict(zip(drafts, picked)), "ties": ties,
              "particulars_first_draft": before, "particulars_kept": after, "names_sha256": needle.sha(names_file),
              "files": names_req + names_rep, "rule": "fewest unsupported particulars among valid uncut drafts; first on a tie",
              "training_eligible": False}
    needle.write_json(out / f"BEST-{stage}.json", report)
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("smoke")
    s.add_argument("--folder", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--adapters", type=int, required=True, help="how many adapters the box serves")
    s.add_argument("--doses", action="append", help="k:d1,d2 for the box's adapter k")
    d = sub.add_parser("dev")
    d.add_argument("--folder", required=True)
    d.add_argument("--out", required=True)
    d.add_argument("--chosen", required=True)
    d.add_argument("--adapters", type=int, required=True)
    f = sub.add_parser("from-l")
    f.add_argument("--folder", required=True)
    f.add_argument("--out", required=True)
    f.add_argument("--sets", required=True, help="comma-separated: DEV-C, DEV-P, BARE, SEALED")
    f.add_argument("--name", required=True)
    f.add_argument("--stage", required=True)
    f.add_argument("--adapters", type=int, required=True)
    f.add_argument("--system-add", help="a file whose text is appended to L's system message")
    f.add_argument("--seed-shift", type=int, default=0, help="move every seed by this much (another draft of the arm)")
    t = sub.add_parser("best")
    t.add_argument("--folder", required=True)
    t.add_argument("--drafts", required=True, help="comma-separated arm names, the first kept on a tie")
    t.add_argument("--name", required=True)
    t.add_argument("--stage", required=True)
    t.add_argument("--names", required=True, help="the guard's name list (NAMES.txt)")
    t.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "smoke":
        res = cmd_smoke(a.folder, a.out, a.adapters, parse_doses(a.doses))
    elif a.cmd == "dev":
        res = cmd_dev(a.folder, a.out, a.chosen, a.adapters)
    elif a.cmd == "from-l":
        res = cmd_from_l(a.folder, a.out, set(a.sets.split(",")), a.name, a.stage, a.adapters, a.system_add, a.seed_shift)
    else:
        res = cmd_best(a.folder, a.drafts.split(","), a.name, a.stage, a.names, a.out)
    print(json.dumps(res))


if __name__ == "__main__":
    main()
