#!/usr/bin/env python3
"""Training 5's data, first half (pc/TRAINING-5.md, ladder 3.2 of pc/LOCAL-MIND.md): his public pen. A card in, his real
passage out, as Training 4 does with his letters. This tool writes the passages and the card requests; the PC runs the model
calls. No model call is made here, and the same input gives the same bytes. Nothing is trained until a run is declared.

    python3 tools/essay5_train.py passages --out F     # no GPU: his essays as passages (train and held out), the OCR rule
    python3 tools/essay5_train.py cards --folder F     # requests: a card for each passage (ESSAY_CARD, temperature 0)
    python3 tools/essay5_train.py build --folder F     # after the final cards: TRAIN.jsonl, HELDOUT.jsonl, TRAIN-MANIFEST.json
    python3 tools/essay5_train.py instrument --folder F --works reformbill     # REQUESTS-instrument-<work>.jsonl: P0 and the real English
    python3 tools/essay5_train.py translate --folder F --replies R --out O     # the English of the P0 replies (ids essay|...)
    python3 tools/essay5_train.py adapter-requests --folder F --works reformbill --scales 0.5 1 [--tag T]   # REQUESTS-adapter[-T]-<work>.jsonl

- **Sources:** the eleven essays held for 3.2 in mind/essays (Bd. 16 and 17 of the Werke, cleaned by tools/corpus.py) and
  the two pieces of the same edition already on his shelf, the Gita review and the Gymnasial-Reden. His own words only.
- **Passages:** each section's paragraphs cut into passages of voice4.LO to voice4.HI words at paragraph ends
  (voice4.chunks). Every HELD_EVERY-th passage of each work is held out, for early stopping.
- **The OCR rule:** as Training 4's, against the essays' own word list: a passage is dropped whole when more than
  OCR_SHARE of its words occur fewer than OCR_KNOWN times in the whole set.
- **The rows (`build`):** one a passage whose card passes Training 4's copy rule, the card's lines in the order the seed draws for
  it, prompted by `works.essay5_prompt`. DEV_WORKS (measured) and SEALED_WORKS (never opened before the bars are met) are in neither
  set; the leak check raises if any target shares LEAK_RUN words in a row with a passage of either.
- **The card:** what the occasion and his source gave him, never what he made of it (ESSAY_CARD)."""
import argparse
import hashlib
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

from tools import voice4  # noqa: E402
from tools import voice4_train as v4t  # noqa: E402
from world import works  # noqa: E402
import corpus  # noqa: E402

SEED = voice4.SEED
HELD_EVERY = 10
DEV_WORKS = ("reformbill",)                      # the development work: measured, never trained
SEALED_WORKS = ("goerres",)                      # the sealed confirmation: never trained, never opened before the bars are met
ADAPTER_TOKENS = 700                             # a passage is 80 to 350 words; German runs about 1.6 tokens a word
ESSAY_FACTS = "Work from the material given; add no event, person, date, number or title that it does not give. "
SENTENCE = "Targets are his own words; inputs are the local model's cards under fixed instructions (pc/TRAINING-5.md)."
SHELF_PIECES = ("gita", "reden")                 # of the same edition, already on his shelf: training on them is allowed
ESSAY_CARD = ("You read a passage from a German essay, review or memorandum of the early nineteenth century and list the material "
              "it works on. Write short English lines, one a line, each beginning with '- '. List the occasion (the book, speech, "
              "play, law, debate or event it discusses), each claim, argument or quotation it reports from someone else, with who "
              "made it, and every fact, event, person, place, date, number and title it states. Do not list the writer's own "
              "judgments, arguments, conclusions or reflections. Add nothing the passage does not state. Answer with the lines only.")


def works_of(texts=None):
    """[(work id, title, text)]: the held essays and the two shelf pieces, in WORKS order; `texts` ({id: text}) stands in for a test."""
    chosen = [w for w in corpus.WORKS if w.get("held") or w["id"] in SHELF_PIECES]
    if texts is not None:
        return [(w["id"], w["work"], texts[w["id"]]) for w in chosen if w["id"] in texts]
    return [(w["id"], w["work"], corpus.read_work(w)) for w in chosen if corpus.path_of(w).exists()]


def sections(text):
    """[(heading, [paragraphs])]: the text cut at its '# ' headings."""
    out, head, paras = [], "", []
    for p in (x.strip() for x in text.split("\n\n")):
        if not p:
            continue
        if p.startswith("#"):
            if paras:
                out.append((head, paras))
            head, paras = p.lstrip("# ").strip(), []
        else:
            paras.append(p)
    if paras:
        out.append((head, paras))
    return out


def passages(texts=None):
    out = []
    for wid, title, text in works_of(texts):
        n = 0
        for head, paras in sections(text):
            for k, chunk in enumerate(voice4.chunks(paras)):
                pid = hashlib.sha256(f"{wid}|{head}|{k}|{chunk}".encode()).hexdigest()[:10]
                n += 1
                out.append({"id": pid, "work": wid, "title": title, "head": head or title, "first": k == 0,
                            "set": "held" if n % HELD_EVERY == 0 else "train", "words": voice4.n_words(chunk), "text": chunk})
    return out


def word_list(rows):
    count = Counter()
    for p in rows:
        count.update(v4t.tokens(p["text"]))
    return {w for w, n in count.items() if n >= v4t.OCR_KNOWN}


def cmd_passages(out, texts=None):
    out = Path(out)
    every = passages(texts)
    kept, dropped = v4t.split_ocr(every, word_list(every))
    out.mkdir(parents=True, exist_ok=True)
    (out / "DROPPED-OCR.json").write_text(json.dumps({"known_at_least": v4t.OCR_KNOWN, "share_over": v4t.OCR_SHARE, "dropped": dropped},
                                                     ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    res = {"passages": voice4.put(out / "PASSAGES.jsonl", kept), "dropped_ocr": len(dropped)}
    for s in ("train", "held"):
        mine = [p for p in kept if p["set"] == s]
        res[s] = {"passages": len(mine), "words": sum(p["words"] for p in mine),
                  "by_work": dict(sorted(Counter(p["work"] for p in mine).items()))}
    res["constants"] = {"LO": voice4.LO, "HI": voice4.HI, "HELD_EVERY": HELD_EVERY, "OCR_KNOWN": v4t.OCR_KNOWN, "OCR_SHARE": v4t.OCR_SHARE}
    (out / "PASSAGES-MANIFEST.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    return res


def cmd_cards(folder):
    folder = Path(folder)
    reqs = [{"id": f"card|{p['id']}", "messages": [{"role": "system", "content": ESSAY_CARD}, {"role": "user", "content": p["text"]}],
             "params": dict(voice4.T0, max_tokens=900)} for p in voice4.rows(folder / "PASSAGES.jsonl")]
    return voice4.put(folder / "REQUESTS-cards.jsonl", reqs)


def cards_of(folder):
    return {c["id"]: c["card"].split("\n") for c in voice4.rows(Path(folder) / "CARDS.jsonl")}


def split_copies(passages, cards):
    """(the passages whose card passes the copy rule, the ids of those whose card hands him his own words); no card, no entry."""
    ok, copied = [], []
    for p in passages:
        if p["id"] in cards:
            (copied.append(p["id"]) if v4t.copies(cards[p["id"]], p["text"]) else ok.append(p))
    return ok, copied


def row_of(p, lines):
    """The passage's one row: the card's lines in the order the seed draws for it."""
    order = list(lines)
    random.Random(f"{SEED}|order|{p['id']}").shuffle(order)
    return {"id": p["id"], "prompt": works.essay5_prompt(p["head"], order, goes_on=not p["first"]), "target": p["text"]}


def cmd_build(folder):
    folder = Path(folder)
    passages = voice4.rows(folder / "PASSAGES.jsonl")
    cards = cards_of(folder)
    ok, copied = split_copies(passages, cards)
    apart = DEV_WORKS + SEALED_WORKS
    kept = [p for p in ok if p["work"] not in apart]
    sealed = set()
    for p in passages:
        if p["work"] in apart:
            sealed |= v4t.grams(p["text"])
    for p in kept:
        if v4t.grams(p["text"]) & sealed:
            raise ValueError(f"leak: a passage shares {v4t.LEAK_RUN} words in a row with {' or '.join(apart)}: {p['text'][:60]!r}")
    mine = {s: [p for p in kept if p["set"] == s] for s in ("train", "held")}
    train, held = ([row_of(p, cards[p["id"]]) for p in mine[s]] for s in ("train", "held"))
    res = {"train": voice4.put(folder / "TRAIN.jsonl", train), "held": voice4.put(folder / "HELDOUT.jsonl", held)}
    side = {w: {"passages": sum(p["work"] == w for p in passages), "after_copy_rule": sum(p["work"] == w for p in ok),
                "ids": [p["id"] for p in passages if p["work"] == w]} for w in apart}
    manifest = {"passages": len(mine["train"]), "rows": len(train), "held": len(held),
                "words": {"train_passages": sum(p["words"] for p in mine["train"]), "train_targets": sum(voice4.n_words(r["target"]) for r in train),
                          "held_passages": sum(p["words"] for p in mine["held"])},
                "by_work": {s: dict(sorted(Counter(p["work"] for p in mine[s]).items())) for s in mine},
                "sha256": {"TRAIN.jsonl": res["train"]["sha256"], "HELDOUT.jsonl": res["held"]["sha256"],
                           "PASSAGES.jsonl": v4t.sha(folder / "PASSAGES.jsonl"), "CARDS.jsonl": v4t.sha(folder / "CARDS.jsonl")},
                "dropped": {"card_copies_his_words": len(copied), "copied": copied},
                "dev": {w: side[w] for w in DEV_WORKS}, "sealed": {w: side[w] for w in SEALED_WORKS},
                "constants": {"SEED": SEED, "OCR_KNOWN": v4t.OCR_KNOWN, "OCR_SHARE": v4t.OCR_SHARE, "LEAK_RUN": v4t.LEAK_RUN, "LO": voice4.LO,
                              "HI": voice4.HI, "HELD_EVERY": HELD_EVERY},
                "leak_check": f"no run of {v4t.LEAK_RUN} words shared with {' or '.join(apart)}",
                "note": SENTENCE}
    (folder / "TRAIN-MANIFEST.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    short = {w: {k: v for k, v in d.items() if k != "ids"} for w, d in side.items()}
    return {k: manifest[k] for k in ("passages", "rows", "held", "words", "by_work")} | {"copy_rule_drops": len(copied), "apart": short}


# ── the instrument (the development work only) ──────────────────────

def year_of(work_id):
    """The year a work was written: the year after "written" in its year line, else its first four-digit number."""
    line = next(w["year"] for w in corpus.WORKS if w["id"] == work_id)
    return int(re.search(r"(?:written )?(\d{4})", line.split("written ")[-1])[1])


def soul_year(year, names=None):
    """The latest year of a stage-2 soul file at or before `year`; `names` (file names) stands in for a test."""
    names = names if names is not None else [f.name for f in voice4.STAGE2.glob("soul-*.md")]
    return max(y for y in (int(m[1]) for m in map(re.compile(r"soul-(\d{4})\.md$").match, names) if m) if y <= year)


def essay_messages(soul, title, card, year, words):
    about = max(voice4.LO, round(words / 10) * 10)
    ask = (f"{title}.\n\nThe material:\n{card}\n\nWrite this passage of your piece in German, as you wrote in {year}: about {about} words. "
           f"{ESSAY_FACTS}Answer with the passage only.")
    return [{"role": "system", "content": soul}, {"role": "user", "content": ask}]


def work_passages(folder, work):
    """[(passage, card lines)] of a work whose card passes the copy rule, in PASSAGES order."""
    cards = cards_of(folder)
    return [(p, cards[p["id"]]) for p in split_copies([p for p in voice4.rows(Path(folder) / "PASSAGES.jsonl") if p["work"] == work], cards)[0]]


def cmd_instrument(folder, work, soul=None):
    folder = Path(folder)
    year = year_of(work)
    soul = soul if soul is not None else (voice4.STAGE2 / f"soul-{soul_year(year)}.md").read_text(encoding="utf-8")
    reqs = []
    for p, lines in work_passages(folder, work):
        reqs.append({"id": f"essay|P0|{p['id']}", "messages": essay_messages(soul, p["title"], "\n".join(lines), year, p["words"]),
                     "params": {"seed": SEED, "temperature": 0.7, "max_tokens": 1100, "cache_prompt": False}})
        reqs.append(voice4.translation(f"real|{p['id']}", p["text"]))
    return voice4.put(folder / f"REQUESTS-instrument-{work}.jsonl", reqs)


def cmd_translate(folder, replies, out):
    folder = Path(folder)
    reqs = [voice4.translation("english|" + r["id"].split("|", 1)[1], r["reply"]) for r in voice4.rows(folder / replies)
            if r["id"].startswith("essay|")]
    return voice4.put(folder / out, reqs)


def cmd_adapter_requests(folder, work, scales, tag=""):
    """The adapter's arms, T5<tag>@<scale>: each passage's plain completion prompt (works.essay5_prompt, the card's own order)."""
    folder = Path(folder)
    reqs = []
    for p, lines in work_passages(folder, work):
        prompt = works.essay5_prompt(p["head"], lines, goes_on=not p["first"])
        for s in scales:
            reqs.append({"id": f"essay|T5{tag}@{s:g}|{p['id']}", "prompt": prompt,
                         "params": {"seed": SEED, "temperature": 0.7, "n_predict": ADAPTER_TOKENS, "lora": [{"id": 0, "scale": s}],
                                    "cache_prompt": False}})
    return voice4.put(folder / f"REQUESTS-adapter{'-' + tag if tag else ''}-{work}.jsonl", reqs)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("passages").add_argument("--out", required=True)
    sub.add_parser("cards").add_argument("--folder", required=True)
    sub.add_parser("build").add_argument("--folder", required=True)
    p = sub.add_parser("translate")
    p.add_argument("--folder", required=True)
    p.add_argument("--replies", required=True)
    p.add_argument("--out", required=True)
    for name in ("instrument", "adapter-requests"):
        p = sub.add_parser(name)
        p.add_argument("--folder", required=True)
        p.add_argument("--works", required=True, choices=DEV_WORKS)         # the sealed work is not a choice
        if name == "adapter-requests":
            p.add_argument("--scales", required=True, nargs="+", type=float)
            p.add_argument("--tag", default="")
    a = ap.parse_args(argv)
    res = (cmd_passages(a.out) if a.cmd == "passages" else cmd_cards(a.folder) if a.cmd == "cards" else cmd_build(a.folder) if a.cmd == "build"
           else cmd_instrument(a.folder, a.works) if a.cmd == "instrument" else cmd_translate(a.folder, a.replies, a.out) if a.cmd == "translate"
           else cmd_adapter_requests(a.folder, a.works, a.scales, a.tag))
    print(json.dumps(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
