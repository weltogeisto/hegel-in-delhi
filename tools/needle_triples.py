#!/usr/bin/env python3
"""NEEDLE's triples for Welt (pc/NEEDLE.md, "Sat 12 Dec", step 6): six SMOKE briefs, each with the pieces of three arms (his live
call L, the plain sitting W* and a candidate), shown blind in an order drawn by a secret salt. His picks are recorded as permitted
preference data and do not gate. Only SMOKE replies are used.

    python3 tools/needle_triples.py make --folder A --arms L,W,X1-100t --out T.html --keys K [--n 6]

T.html is one page: for each triple the material he had before him and the pieces as A, B and C. K/TRIPLES-KEY.json holds which
arm wrote which letter, and stays out of the page's folder until his picks are in."""
import argparse
import html
import json
import random
import secrets
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from tools import needle  # noqa: E402

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Six blind triples</title>
<style>
body {{ font: 17px/1.55 Georgia, serif; max-width: 46rem; margin: 2rem auto; padding: 0 1rem; color: #222; }}
h1 {{ font-size: 1.4rem; }} h2 {{ font-size: 1.15rem; margin-top: 3rem; border-top: 1px solid #ccc; padding-top: 1rem; }}
.mat {{ background: #f4f1ea; padding: .6rem .9rem; font-size: .92rem; white-space: pre-wrap; max-height: 14rem; overflow: auto; }}
.piece {{ margin: 1.2rem 0; }} .piece h3 {{ font-size: 1rem; margin-bottom: .2rem; }} .piece .t {{ white-space: pre-wrap; }}
.how {{ background: #eef3f8; padding: .6rem .9rem; }}
</style></head><body>
<h1>Six blind triples</h1>
<p class="how">Each triple is one moment: what lay before him, and three pieces he wrote then, under three different conditions you are not
told. For each, which is the better contribution by Hegel to thought about what lay before him? Reply in chat as, for example,
<b>1B 2A 3C 4tie 5A 6B</b>. About three minutes. Your picks are kept as preference data; they do not decide anything.</p>
{body}
</body></html>
"""


def make(folder, arms, out, keys, n=6):
    folder, out, keys = Path(folder), Path(out), Path(keys)
    if (keys / "TRIPLES-KEY.json").exists():
        raise ValueError(f"{keys} already holds a key")
    if keys.resolve() == out.resolve().parent:
        raise ValueError("the key is kept out of the page's folder")
    briefs, calls = needle.load_folder(folder)
    smoke = sorted(b for b, x in briefs.items() if x.get("set") == "SMOKE")
    usable = [b for b in smoke if all((a, b) in calls and calls[(a, b)]["reply"] is not None
                                      and needle.piece_of(calls[(a, b)]["reply"]["reply"]) is not None for a in arms)]
    if len(usable) < n:
        raise ValueError(f"only {len(usable)} SMOKE briefs have a usable piece from every arm")
    salt = secrets.token_hex(16)
    rnd = random.Random(salt)
    chosen = sorted(rnd.sample(usable, n))
    body, key = [], {}
    for i, b in enumerate(chosen, 1):
        order = list(arms)
        rnd.shuffle(order)
        key[str(i)] = {"brief": b, **{L: a for L, a in zip("ABC", order)}}
        block, _ = needle.material_block(briefs[b].get("material"))
        parts = [f"<h2>{i}</h2>", f"<div class='mat'>{html.escape(block)}</div>"]
        for L, a in zip("ABC", order):
            title, _, text = needle.piece_of(calls[(a, b)]["reply"]["reply"]).partition("\n\n")
            parts.append(f"<div class='piece'><h3>{L}: {html.escape(title)}</h3><div class='t'>{html.escape(text)}</div></div>")
        body.append("\n".join(parts))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(PAGE.format(body="\n".join(body)), encoding="utf-8")
    keys.mkdir(parents=True, exist_ok=True)
    needle.write_json(keys / "TRIPLES-KEY.json", {"arms": list(arms), "triples": key, "salt": salt, "page_sha256": needle.sha(out),
                                                  "training_eligible": False})
    return {"triples": n, "briefs": chosen, "page": str(out), "page_sha256": needle.sha(out)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make")
    m.add_argument("--folder", required=True)
    m.add_argument("--arms", required=True)
    m.add_argument("--out", required=True)
    m.add_argument("--keys", required=True)
    m.add_argument("--n", type=int, default=6)
    a = ap.parse_args(argv)
    arms = a.arms.split(",")
    if len(arms) != 3:
        raise SystemExit("three arms")
    print(json.dumps(make(a.folder, arms, a.out, a.keys, a.n), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
