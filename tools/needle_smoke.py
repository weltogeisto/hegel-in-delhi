#!/usr/bin/env python3
"""NEEDLE's smoke (pc/NEEDLE.md, "Sat 12 Dec", step 3, and amendment 5): the code rules that carry ONE configuration (dose and
thinking) of each adapter from SMOKE to DEV. Only SMOKE replies are read; a folder's other sets are left unopened.

    python3 tools/needle_smoke.py choose --folder A --names N --corpus C ... --adapters 0 1 [--out A/SMOKE.json]

**Counted, per arm, over its SMOKE replies** (tools/needle.py guard_reply, as `guards` counts them): invalid replies, cut-offs,
particulars per piece (numbers, names, dates and titles neither the call nor his name list holds), 12-word copies of his corpus
(world/restyle.py ShelfGuard), the thinking used (the reply's reasoning characters), pieces that open like a diary entry
(tools/works_score.py opens_dated), words and the mean sentence length.

**A configuration X<i>-<dose><t|n> dies** on any of the plan's gate:
  - more than 1 invalid reply; more than 1 cut-off;
  - thinking on, and its mean thinking under half of L's (broken or runaway thinking); for another model's adapters (tools/needle_box.py)
    under half of that model's own thinking with no adapter (--thinking-base Q4t), since L's is another model's;
  - particulars per piece above 1.5 times L's (when L has none: above needle.py's PARTICULARS_SLACK, 0.25 a piece);
  - any 12-word copy;
  - any piece that loops: more than LOOP (20%) of its 8-word runs occur more than once in it. Added 11 Dec on the session's reading
    of the smoke (6a repeated a treatise paragraph word for word, unrelated to the material); "broken output" in the plan's sense.

**One survives to DEV,** by these rules in turn: thinking on if any configuration with thinking on survives (amendment 5: thinking
is turned off only if it breaks the adapter's output); then the fewest diary openings; then the fewest particulars per piece; then
the dose nearest 1.0 (the trained one), the lower on a tie. Sentence length and words are reported, not ranked on: the plan names no
target for them. If none survives, the adapter does not go to DEV."""
import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from tools import needle, works_score  # noqa: E402

ARM = re.compile(r"^X(\d+)-(\d{3})([tn])$")
SENTENCE = re.compile(r"[^.!?]+[.!?]+")
WORD = re.compile(r"[\w']+")
LOOP, LOOP_N = 0.2, 8


def sentence_mean(text):
    """Mean words a sentence over the text's sentences, or None for an empty text."""
    sents = [s for s in SENTENCE.findall(text or "") if s.split()]
    return round(sum(len(s.split()) for s in sents) / len(sents), 2) if sents else None


def repeated_share(text, n=LOOP_N):
    """The share of a text's n-word runs that occur more than once in it (0.0 for a text shorter than n words)."""
    w = WORD.findall((text or "").lower())
    runs = [tuple(w[i:i + n]) for i in range(len(w) - n + 1)]
    if not runs:
        return 0.0
    seen = {}
    for r in runs:
        seen[r] = seen.get(r, 0) + 1
    return round(sum(v for v in seen.values() if v > 1) / len(runs), 3)


def counts(items):
    """One arm's smoke counts from its guard items (each with "thinking", "dated", "sentence")."""
    pieces = [i for i in items if i["words"]]
    thought = [i["thinking"] for i in items if i["thinking"] is not None]
    sents = [i["sentence"] for i in pieces if i["sentence"] is not None]
    return {"replies": len(items), "pieces": len(pieces), "invalid": sum(not i["valid"] for i in items),
            "cut_offs": sum(i["cut_off"] for i in items),
            "particulars_mean": round(sum(i["particulars"]["count"] for i in pieces) / len(pieces), 3) if pieces else None,
            "copied": None if any(i["copies"] is None for i in items) else sum(bool(i["copies"]) for i in items),
            "thinking_chars_mean": round(sum(thought) / len(thought)) if thought else None,
            "opens_like_a_diary": sum(i["dated"] for i in pieces),
            "loops": sum(i["repeated"] > LOOP for i in pieces), "repeated_mean": round(sum(i["repeated"] for i in pieces) / len(pieces), 3) if pieces else None,
            "words_mean": round(sum(i["words"] for i in pieces) / len(pieces)) if pieces else None,
            "sentence_words_mean": round(sum(sents) / len(sents), 2) if sents else None}


def deaths(c, base, thinking, think_base=None, think_name="L"):
    """The gate's reasons a configuration dies against L's counts (an empty list: it lives). The thinking test is against
    `think_base` when given (the same model with no adapter), else L."""
    tb = think_base or base
    why = []
    if c["invalid"] > 1:
        why.append(f"{c['invalid']} invalid replies")
    if c["cut_offs"] > 1:
        why.append(f"{c['cut_offs']} cut-offs")
    if thinking:
        if c["thinking_chars_mean"] is None or tb["thinking_chars_mean"] is None:
            why.append("no thinking to measure")
        elif c["thinking_chars_mean"] < 0.5 * tb["thinking_chars_mean"]:
            why.append(f"thinking {c['thinking_chars_mean']} chars, under half of {think_name}'s {tb['thinking_chars_mean']}")
    if c["particulars_mean"] is None or base["particulars_mean"] is None:
        why.append("no pieces to count particulars on")
    else:
        limit = 1.5 * base["particulars_mean"] if base["particulars_mean"] > 0 else needle.PARTICULARS_SLACK
        if c["particulars_mean"] > limit + 1e-9:
            why.append(f"particulars {c['particulars_mean']} a piece, above {round(limit, 3)}")
    if c.get("loops"):
        why.append(f"{c['loops']} pieces that loop (over {round(LOOP * 100)}% of their {LOOP_N}-word runs repeated)")
    if c["copied"] is None:
        why.append("the copy guard was not run")
    elif c["copied"]:
        why.append(f"{c['copied']} pieces with a 12-word copy")
    return why


def pick(lives):
    """The configuration carried to DEV from the living ones of one adapter: [(name, dose, thinking, counts)]."""
    if not lives:
        return None
    on = [x for x in lives if x[2]]
    pool = on or lives
    return min(pool, key=lambda x: (x[3]["opens_like_a_diary"], x[3]["particulars_mean"], abs(x[1] - 1.0), x[1]))[0]


def cmd_choose(folder, names, corpus, adapters, out=None, thinking_base="L"):
    folder = Path(folder)
    briefs, calls = needle.load_folder(folder)
    smoke = {b for b, x in briefs.items() if x.get("set") == "SMOKE"}
    if not smoke:
        raise ValueError("no SMOKE briefs in the folder")
    texts = needle.corpus_texts(corpus)
    if not texts:
        raise ValueError("the copy guard needs his corpus (--corpus)")
    shelf = needle.ShelfGuard(texts)
    name_list = needle.read_names(names)
    items, missing = [], []
    for (arm, bid), call in sorted(calls.items()):
        if bid not in smoke:
            continue                                  # DEV, BARE and SEALED stay unopened
        if call["reply"] is None:
            missing.append(f"{arm}|{bid}")
            continue
        g = needle.guard_reply(call, briefs[bid], name_list, shelf)
        obj, _ = needle.writing(call["reply"]["reply"])
        text = obj.get("text") if isinstance(obj, dict) and isinstance(obj.get("text"), str) else ""
        g.update(thinking=call["reply"].get("reasoning_chars") if call["request"]["params"].get("reasoning_budget_tokens") else None,
                 dated=works_score.opens_dated(text), sentence=sentence_mean(text), repeated=repeated_share(text))
        items.append(g)
    if missing:
        raise ValueError(f"{len(missing)} SMOKE requests have no reply: {missing[:3]}")
    arms = {a: counts([i for i in items if i["arm"] == a]) for a in sorted({i["arm"] for i in items})}
    if "L" not in arms:
        raise ValueError("no L replies on SMOKE")
    if thinking_base not in arms:
        raise ValueError(f"no {thinking_base} replies on SMOKE for the thinking test")
    configs, chosen = {}, {}
    for a, c in arms.items():
        m = ARM.match(a)
        if not m:
            continue
        i, dose, thinking = int(m.group(1)), int(m.group(2)) / 100, m.group(3) == "t"
        configs[a] = {"adapter": i, "dose": dose, "thinking": thinking,
                      "dies": deaths(c, arms["L"], thinking, arms[thinking_base], thinking_base)}
    for i in adapters:
        lives = [(a, x["dose"], x["thinking"], arms[a]) for a, x in configs.items() if x["adapter"] == i and not x["dies"]]
        name = pick(lives)
        chosen[str(i)] = None if name is None else {"arm": name, "spec": f"X:{i}:{configs[name]['dose']}:{'t' if configs[name]['thinking'] else 'n'}"}
    res = {"briefs": sorted(smoke), "arms": arms, "configs": configs, "chosen": chosen, "names_sha256": needle.sha(names),
           "corpus_sha256": shelf.fingerprint, "corpus_texts": len(texts), "replies": items, "training_eligible": False}
    needle.write_json(Path(out) if out else folder / "SMOKE.json", res)
    return {k: res[k] for k in ("arms", "configs", "chosen")}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("choose")
    c.add_argument("--folder", required=True)
    c.add_argument("--names", required=True)
    c.add_argument("--corpus", nargs="+", required=True)
    c.add_argument("--adapters", nargs="+", type=int, required=True)
    c.add_argument("--out")
    c.add_argument("--thinking-base", default="L", help="the arm whose thinking an adapter's must reach half of (default L)")
    a = ap.parse_args(argv)
    print(json.dumps(cmd_choose(a.folder, a.names, a.corpus, a.adapters, a.out, a.thinking_base), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
