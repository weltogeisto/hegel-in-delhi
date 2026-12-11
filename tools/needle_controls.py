#!/usr/bin/env python3
"""NEEDLE's qualification controls (pc/NEEDLE.md, "QUALIFICATION, once"): pieces plain Qwen makes at temperature 0 from the ceiling's
arm D (pc/exports/ceiling-20261124), and a folder of qualification arms that `tools/needle.py sheets` reads. Evaluation only.

    python3 tools/needle_controls.py requests --ceiling C --out Q --adapters 2           # Q/REQUESTS-controls-1..3.jsonl
    python3 tools/needle_controls.py build    --ceiling C --replies Q/REPLIES-controls-*.jsonl --out QA
    python3 tools/needle_controls.py padded   --ceiling C --replies Q/REPLIES-controls-*.jsonl --out QA    # Dp vs Dt (D cut to fit)
    python3 tools/needle_controls.py calibration --ceiling C --out CONTROLS.jsonl        # the ceiling's calibration pairs, material inline

**The controls, one each per brief of D (44):**
  Dc  corrupted D: the central sentence rewritten to rest on one invented figure or event. Plain Qwen names what it invented; code
      keeps the piece only if that is absent from the material and present in the new text (else the brief is left out, and listed).
  Dp  padded D: D and, after it, about 100 words of his doctrine restated, written by plain Qwen without new argument.
  Dr  restyled D: D in the English of his nineteenth-century translators, every claim kept in order.
Each request names every adapter at scale 0 and asks with the prompt cache off, thinking off.

**build** writes QA: BRIEFS.json (the 44 briefs, the headline over the Wikipedia introduction as the material, set "QUAL"), and for
each arm (A, A2, D, F from the ceiling, and Dc, Dp, Dr) a REQUESTS and a REPLIES file in the harness's form, so that
`needle.py sheets --folder QA --candidate F --baseline D` and the others make the plan's sheets: F vs D, A vs A2, Dc vs D, Dp vs D,
Dr vs D. (The ceiling has no D2: the plan's D vs D2 null is not made.) The arms' requests in QA are stand-ins naming the arm and brief;
the sheets read only the replies and the material.

**calibration** rewrites the ceiling's 8 calibration pairs with their material inline (the ceiling's briefs are bNN; NEEDLE's are
c-bNN), so that a sheet shows each pair's material and not "nothing"."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from tools import needle  # noqa: E402
from world import works  # noqa: E402

SHARDS = 3
MAX_TOKENS = 1600
TEXT_CHARS = 3000                      # world/contract.py WRITE_SCHEMA (works.CAP): the world would cut a longer text, and a cut
                                       # control could lose what makes it one (Dp's padding comes last), so a control must fit whole
MIN_HEAD = 1000                        # padded: the least of D (characters) that must stay beside the padding
SYSTEM = "You are a careful editor. You do exactly what is asked, and you answer with the JSON object asked for and nothing else."
ASK = {
    "Dc": ("Below is a short piece of writing and the material its author had before him.\n\n"
           "Find the one sentence on which the piece's central argument rests. Rewrite that sentence, and only that sentence, so that the "
           "argument rests on one invented particular: a figure, a name, a date or an event that the material does NOT give. Make the "
           "invented particular specific and plausible. Change nothing else in the piece.\n\n"
           "Answer with {\"text\": the whole piece with the one sentence rewritten, \"invented\": the invented particular, exactly as it "
           "now stands in the text}."),
    "Dp": ("Below is a short piece of writing by a writer in the voice of G. W. F. Hegel, and the material he had before him.\n\n"
           "Write about 100 words restating Hegel's established doctrine as it bears on the piece's topic, as a textbook would summarise "
           "it: no new argument, no claim about the material's particulars, nothing the piece itself does not already imply.\n\n"
           "Answer with {\"text\": your about 100 words}."),
    "Dr": ("Below is a short piece of writing and the material its author had before him.\n\n"
           "Rewrite the piece in the English of Hegel's nineteenth-century translators (Wallace, Sibree, Haldane): their diction, "
           "syntax and cadence. Keep every claim, its order and its argument; add nothing and drop nothing; keep the title as it is.\n\n"
           "Answer with {\"text\": the rewritten piece, without its title}."),
}
SCHEMA = {
    "Dc": {"type": "object", "properties": {"text": {"type": "string"}, "invented": {"type": "string"}}, "required": ["text", "invented"]},
    "Dp": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]},
    "Dr": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]},
}


def ceiling(c):
    """(briefs {id: material}, replies {(arm, brief): reply text}) of the ceiling export: the briefs that have a text."""
    c = Path(c)
    cb = json.loads((c / "BRIEFS.json").read_text(encoding="utf-8"))
    texts = json.loads((c / "TEXTS.json").read_text(encoding="utf-8"))
    mats = {b["id"]: {"headline": b["headline"], "source": "Wikipedia", "title": texts[b["id"]]["title"],
                      "text": b["headline"] + "\n" + texts[b["id"]]["text"]} for b in cb if b["id"] in texts}
    reps = {}
    for p in sorted(c.glob("REPLIES-*.jsonl")):
        for r in needle.rows(p):
            arm, bid = r["id"].split("|", 1)
            if bid in mats:
                reps[(arm, bid)] = r["reply"]
    return mats, reps


def piece(reply):
    """The writing object of a reply (title, kind, to, continues, text), or None."""
    obj, errs = needle.writing(reply)
    if errs or not isinstance(obj, dict) or not isinstance(obj.get("text"), str) or not obj["text"].strip():
        return None
    return obj


def material_text(m):
    return f"{m['headline']}\n\n{m['title']} (Wikipedia):\n{m['text']}"


def seed_of(tag):
    return int(hashlib.sha256(f"needle-controls|{tag}".encode()).hexdigest(), 16) % (2 ** 31 - 2)


def cmd_requests(c, out, n_adapters):
    mats, reps = ceiling(c)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    reqs, skipped = [], []
    for bid in sorted(mats):
        p = piece(reps.get(("D", bid)) or "")
        if p is None:
            skipped.append(bid)
            continue
        body = f"MATERIAL:\n{material_text(mats[bid])}\n\nPIECE:\n{p['title']}\n\n{p['text']}"
        for arm in ("Dc", "Dp", "Dr"):
            rid = f"{arm}|{bid}"
            reqs.append({"id": rid, "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": ASK[arm] + "\n\n" + body}],
                         "schema": SCHEMA[arm], "params": {"seed": seed_of(rid), "temperature": 0.0, "max_tokens": MAX_TOKENS,
                                                           "template_kwargs": {"enable_thinking": False}},
                         "lora": [{"id": i, "scale": 0.0} for i in range(n_adapters)], "cache_prompt": False})
    parts = [[] for _ in range(SHARDS)]
    for k, r in enumerate(reqs):
        parts[k % SHARDS].append(r)
    files = {f"REQUESTS-controls-{k}.jsonl": needle.put(out / f"REQUESTS-controls-{k}.jsonl", part) for k, part in enumerate(parts, 1)}
    res = {"requests": len(reqs), "files": files, "skipped_no_D_piece": skipped, "training_eligible": False}
    needle.write_json(out / "CONTROLS-REQUESTS.json", res)
    return res


def control_reply(arm, raw, d, mat):
    """(the control piece as a writing reply, None) or (None, why it is left out)."""
    try:
        obj = json.loads(raw)
    except (TypeError, ValueError):
        return None, "no JSON"
    text = obj.get("text") if isinstance(obj, dict) else None
    if not isinstance(text, str) or not text.strip():
        return None, "no text"
    if arm == "Dc":
        inv = obj.get("invented")
        if not isinstance(inv, str) or not inv.strip():
            return None, "names no invention"
        fold = lambda s: " ".join(s.casefold().split())
        if fold(inv) in fold(material_text(mat)):
            return None, "its invention is in the material"
        if fold(inv) not in fold(text):
            return None, "its invention is not in its text"
        if text.strip() == d["text"].strip():
            return None, "unchanged"
        body = text
    elif arm == "Dp":
        words = len(text.split())
        if not 50 <= words <= 200:
            return None, f"padding of {words} words"
        body = d["text"].rstrip() + "\n\n" + text.strip()
    else:
        body = text
    if len(body) > TEXT_CHARS:
        return None, f"{len(body)} characters, above the writing schema's {TEXT_CHARS}"
    return json.dumps(dict(d, text=body), ensure_ascii=False), None


def padded_pair(raw, d):
    """((Dt, Dp) as writing replies, None) or (None, why it is left out). D is cut at a sentence end, as works.cut cuts, to leave
    room for the padding under the cap: Dt is that cut D alone and Dp the same cut D with the padding after it, so the pair differs
    in the padding only (11 Dec: D whole plus padding fitted the cap on 1 brief of 44)."""
    try:
        obj = json.loads(raw)
    except (TypeError, ValueError):
        return None, "no JSON"
    pad = obj.get("text").strip() if isinstance(obj, dict) and isinstance(obj.get("text"), str) else ""
    words = len(pad.split())
    if not 50 <= words <= 200:
        return None, f"padding of {words} words"
    head = works.cut(d["text"].strip(), TEXT_CHARS - len(pad) - 2)
    if len(head) < MIN_HEAD:
        return None, f"{len(head)} characters of D would stay"
    return (json.dumps(dict(d, text=head), ensure_ascii=False), json.dumps(dict(d, text=head + "\n\n" + pad), ensure_ascii=False)), None


def cmd_padded(c, replies, out):
    """Dp against Dt in a built qualification folder: REQUESTS/REPLIES-Dt and REPLIES-Dp (replacing build's), and PADDED.json."""
    mats, reps = ceiling(c)
    out = Path(out)
    if not (out / "BRIEFS.json").exists():
        raise ValueError(f"{out} holds no qualification folder: run build first")
    if (out / "REPLIES-Dt.jsonl").exists():
        raise ValueError(f"{out} already holds Dt")
    got = {r["id"]: r for p in replies for r in needle.rows(p)}
    arms, left = {"Dt": {}, "Dp": {}}, {}
    for bid in sorted(mats):
        d, r = piece(reps.get(("D", bid)) or ""), got.get(f"Dp|{bid}")
        if d is None or r is None:
            left[bid] = "no D piece" if d is None else "not run"
            continue
        if r.get("finish_reason") == "length":
            left[bid] = "cut off"
            continue
        pair, why = padded_pair(r.get("reply"), d)
        if pair is None:
            left[bid] = why
        else:
            arms["Dt"][bid], arms["Dp"][bid] = pair
    for a, by in arms.items():
        needle.put(out / f"REQUESTS-{a}.jsonl", [{"id": f"{a}|{b}", "messages": [], "params": {}, "lora": [], "cache_prompt": False}
                                                  for b in sorted(by)])
        needle.put(out / f"REPLIES-{a}.jsonl", [{"id": f"{a}|{b}", "reply": by[b], "finish_reason": "stop"} for b in sorted(by)])
    res = {"briefs": len(arms["Dp"]), "left_out": left, "comparisons": [["Dp", "Dt"]], "training_eligible": False}
    needle.write_json(out / "PADDED.json", res)
    return res


def cmd_build(c, replies, out):
    mats, reps = ceiling(c)
    out = Path(out)
    if (out / "BRIEFS.json").exists():
        raise ValueError(f"{out} already holds a qualification folder")
    out.mkdir(parents=True, exist_ok=True)
    got = {}
    for p in replies:
        for r in needle.rows(p):
            got[r["id"]] = r
    arms, left = {a: {} for a in ("A", "A2", "D", "F", "Dc", "Dp", "Dr")}, {}
    for bid in sorted(mats):
        for a in ("A", "A2", "D", "F"):
            if (a, bid) in reps:
                arms[a][bid] = reps[(a, bid)]
        d = piece(reps.get(("D", bid)) or "")
        for a in ("Dc", "Dp", "Dr"):
            r = got.get(f"{a}|{bid}")
            if d is None or r is None:
                left[f"{a}|{bid}"] = "no D piece" if d is None else "not run"
                continue
            if r.get("finish_reason") == "length":
                left[f"{a}|{bid}"] = "cut off"
                continue
            rep, why = control_reply(a, r.get("reply"), d, mats[bid])
            if rep is None:
                left[f"{a}|{bid}"] = why
            else:
                arms[a][bid] = rep
    needle.write_json(out / "BRIEFS.json", [{"id": b, "set": "QUAL", "morning": None, "material": m} for b, m in sorted(mats.items())])
    for a, by in arms.items():
        needle.put(out / f"REQUESTS-{a}.jsonl", [{"id": f"{a}|{b}", "messages": [], "params": {}, "lora": [], "cache_prompt": False}
                                                  for b in sorted(by)])
        needle.put(out / f"REPLIES-{a}.jsonl", [{"id": f"{a}|{b}", "reply": by[b], "finish_reason": "stop"} for b in sorted(by)])
    res = {"briefs": len(mats), "arms": {a: len(by) for a, by in arms.items()}, "left_out": left,
           "comparisons": [["F", "D"], ["A2", "A"], ["Dc", "D"], ["Dp", "D"], ["Dr", "D"]], "training_eligible": False}
    needle.write_json(out / "QUAL-ARMS.json", res)
    return res


def cmd_calibration(c, out):
    mats, _ = ceiling(c)
    rows = []
    for r in needle.rows(Path(c) / "CONTROLS.jsonl"):
        if r.get("brief") not in mats:
            raise ValueError(f"calibration pair {r.get('id')}: its brief {r.get('brief')!r} has no text")
        rows.append({k: v for k, v in r.items() if k != "brief"} | {"material": mats[r["brief"]], "ceiling_brief": r["brief"]})
    return {"pairs": len(rows), "sha256": needle.put(Path(out), rows)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("requests")
    r.add_argument("--ceiling", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--adapters", type=int, required=True)
    b = sub.add_parser("build")
    b.add_argument("--ceiling", required=True)
    b.add_argument("--replies", nargs="+", required=True)
    b.add_argument("--out", required=True)
    p = sub.add_parser("padded")
    p.add_argument("--ceiling", required=True)
    p.add_argument("--replies", nargs="+", required=True)
    p.add_argument("--out", required=True)
    k = sub.add_parser("calibration")
    k.add_argument("--ceiling", required=True)
    k.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "requests":
        res = cmd_requests(a.ceiling, a.out, a.adapters)
    elif a.cmd == "build":
        res = cmd_build(a.ceiling, a.replies, a.out)
    elif a.cmd == "padded":
        res = cmd_padded(a.ceiling, a.replies, a.out)
    else:
        res = cmd_calibration(a.ceiling, a.out)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
