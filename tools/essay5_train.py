#!/usr/bin/env python3
"""Training 5's data, first half (pc/TRAINING-5.md, ladder 3.2 of pc/LOCAL-MIND.md): his public pen. A card in, his real
passage out, as Training 4 does with his letters. This tool writes the passages and the card requests; the PC runs the model
calls. No model call is made here, and the same input gives the same bytes. Nothing is trained until a run is declared.

    python3 tools/essay5_train.py passages --out F     # no GPU: his essays as passages (train and held out), the OCR rule
    python3 tools/essay5_train.py cards --folder F     # requests: a card for each passage (ESSAY_CARD, temperature 0)

- **Sources:** the eleven essays held for 3.2 in mind/essays (Bd. 16 and 17 of the Werke, cleaned by tools/corpus.py) and
  the two pieces of the same edition already on his shelf, the Gita review and the Gymnasial-Reden. His own words only.
- **Passages:** each section's paragraphs cut into passages of voice4.LO to voice4.HI words at paragraph ends
  (voice4.chunks). Every HELD_EVERY-th passage of each work is held out, for early stopping.
- **The OCR rule:** as Training 4's, against the essays' own word list: a passage is dropped whole when more than
  OCR_SHARE of its words occur fewer than OCR_KNOWN times in the whole set.
- **The card:** what the occasion and his source gave him, never what he made of it (ESSAY_CARD)."""
import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

from tools import voice4  # noqa: E402
from tools import voice4_train as v4t  # noqa: E402
import corpus  # noqa: E402

SEED = voice4.SEED
HELD_EVERY = 10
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


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("passages").add_argument("--out", required=True)
    sub.add_parser("cards").add_argument("--folder", required=True)
    a = ap.parse_args(argv)
    print(json.dumps(cmd_passages(a.out) if a.cmd == "passages" else cmd_cards(a.folder)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
