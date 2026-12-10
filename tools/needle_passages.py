#!/usr/bin/env python3
"""NEEDLE (pc/NEEDLE.md, Training 6a): his English books cut into passages of 180-300 words, for the rows of the writing call, and
the manifest of what earlier tests and held-out sets used, so that none of it is trained on. Nothing here trains, and nothing is
written into the repository: outputs go to --out.

    python3 tools/needle_passages.py passages [--out C:/Users/hendr/hegel-eval/needle/passages] [--exclude EXCLUDE.json]
    python3 tools/needle_passages.py exclude  --sources SOURCES.json --out EXCLUDE.json

**passages** reads the English shelf (mind/shelf/<id>.txt.gz, cleaned by tools/corpus.py) except haldane-2 and haldane-3, which wait
for Welt. A passage is made of whole paragraphs under one heading, 180-300 words; a paragraph longer than that is cut at sentence ends.
Each passage is judged as the shelf judges its own (tools/corpus.py judge: spoiled words mended; dropped when the scan is damaged or it
names anything on world/data/after_1831.txt). Every passage carries:
- id ("<source>:<n>"), source, heading (the chapter and section it falls under), words, sha256 of its text;
- pen: "occasional" for haldane-1, sibree-history, and in dyde-right the Notes (Hegel's Remarks) and Additions; "systematic" for the
  rest. NEEDLE (Neon's amendment 4) draws rows first from the occasional pen. In dyde-right, "occasional_share" is the share of its
  words that stand in a Note or an Addition, and the pen is occasional when that share is at least one half;
- bare: true when it has no particulars (no figure, no number word, no year, no name, no quoted title), so that it can serve the rows
  that have no material (NEEDLE: a tenth of the rows);
- debris: the marks of the scan it still holds (■, •, {, ^ ...); a passage with any stays out of the rows ("usable" counts those
  with no debris and no exclusion);
- excluded: the EXCLUDE.json entries it matches (by its sha256 or by a run of 12 words in common), when --exclude is given.
It writes PASSAGES.jsonl and SUMMARY.json (counts by source and pen, words, what was dropped and why, the sha256 of PASSAGES.jsonl and of
the EXCLUDE.json applied).

**exclude** builds EXCLUDE.json from SOURCES.json, a list of {"what", "path" (a file or a folder, relative to the repository or
absolute), "rule" ("sha" or "run12"), "skip" (parts of paths left out, such as "/contexts/"), "note"}: every source is read (text, .jsonl, .json and .md files; .gz is read too) and recorded
with its sha256, so that applying the manifest later finds the same bytes or refuses. The manifest's own sha256 is written beside it
(EXCLUDE.json.sha256) and printed."""
import argparse
import gzip
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

from world import shelf  # noqa: E402

SOURCES = ("wallace-logic", "wallace-mind", "dyde-right", "sibree-history", "haldane-1", "baillie-1", "baillie-2", "bosanquet-art")
WAITING = ("haldane-2", "haldane-3")              # their translator's dates are open: they wait for Welt
OCCASIONAL = ("haldane-1", "sibree-history")       # and dyde-right's Notes and Additions
LO, HI = 180, 300
RUN = 12
OUT = Path("C:/Users/hendr/hegel-eval/needle/passages")
FRONT = re.compile(r"translator|index|contents|appendix|errat|footnote|editor", re.I)   # translators' front and back matter, by heading
NOTE, ADDITION, SECTION = re.compile(r"^Note\.\s*—"), re.compile(r"^Addition\.\s*—"), re.compile(r"^§\s*\d+")
YEAR = re.compile(r"\b1[0-9]{3}\b|\b[0-9]{1,4}\s*(?:B\.\s*C|A\.\s*D)\b")
TITLE = re.compile(r"[\"“][A-Z][^\"”]{2,80}[\"”]")
CAPITAL = re.compile(r"\b[A-ZÄÖÜ][a-zäöüßé'-]{2,}")     # any capitalised word, a sentence's first included: a name if the shelf never writes it lowercased
TEXT_MARKS = set(".,;:!?'\"()[]-—–“”‘’&§*/%")   # what a clean passage holds besides letters, figures and spaces
CONCEPT_MIN = 5            # a capitalised word is a concept, not a name, when the shelf uses it lowercased at least this often


def words(text):
    return len(text.split())


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def fold_words(text):
    return re.findall(r"[a-z0-9]+", shelf.fold(text))


def runs(text, n=RUN):
    """The runs of n words of a text, folded, as a set."""
    w = fold_words(text)
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def read(source):
    with gzip.open(REPO / "mind/shelf" / f"{source}.txt.gz", "rt", encoding="utf-8") as f:
        return f.read()


# ── cutting ─────────────────────────────────────────────────────────
def segments(text, dyde=False):
    """[(heading, [(paragraph, occasional)])]: the paragraphs of a cleaned work under each heading. occasional is True for a paragraph
    inside a Note or an Addition (dyde-right only), carried on until the next section opens."""
    out, h1, h2, state = [], "", "", False
    cur = None
    for para in (p.strip() for p in text.split("\n\n")):
        if not para:
            continue
        if para.startswith("# ") or para.startswith("## "):
            if para.startswith("## "):
                h2 = para[3:].strip()
            else:
                h1, h2 = para[2:].strip(), ""
            if FRONT.search(h1) or FRONT.search(h2):
                raise ValueError(f"front or back matter on the shelf: {h1!r} {h2!r}")
            cur = None
            continue
        if dyde:
            if NOTE.match(para) or ADDITION.match(para):
                state = True
            elif SECTION.match(para):
                state = False
        if cur is None:
            cur = (", ".join(x for x in (h1, h2) if x), [])
            out.append(cur)
        cur[1].append((" ".join(para.split()), state))
    return out


def sentence_groups(para, lo=LO, hi=HI):
    """A paragraph longer than hi words, cut at sentence ends into groups of at most hi words (a last group shorter than lo joins the one
    before when they fit, else stands as it is)."""
    groups, cur = [], []
    for s in shelf.sentences(para):
        if cur and words(" ".join(cur + [s])) > hi:
            groups.append(" ".join(cur))
            cur = []
        cur.append(s)
    if cur:
        groups.append(" ".join(cur))
    if len(groups) > 1 and words(groups[-1]) < lo and words(groups[-2] + " " + groups[-1]) <= hi:
        groups[-2:] = [groups[-2] + " " + groups[-1]]
    return groups


def cut(paragraphs, lo=LO, hi=HI, dyde=False):
    """[(text, occasional_share)] from the paragraphs under one heading: whole paragraphs, lo-hi words; a run shorter than lo is
    dropped. In dyde-right a passage is closed where the text passes between Hegel's sections and his Notes or Additions, once it holds
    lo words, so that a passage keeps to one pen where it can."""
    out, buf = [], []                                   # buf: [(text, occasional)]

    def flush():
        n = sum(words(t) for t, _ in buf)
        if n >= lo:
            occ = sum(words(t) for t, o in buf if o)
            out.append((" ".join(t for t, _ in buf), round(occ / n, 3)))
        buf.clear()

    for para, occ in paragraphs:
        parts = sentence_groups(para, lo, hi) if words(para) > hi else [para]
        for part in parts:
            n = sum(words(t) for t, _ in buf)
            if buf and (n + words(part) > hi or (dyde and n >= lo and buf[-1][1] != occ)):
                flush()
            buf.append((part, occ))
            if sum(words(t) for t, _ in buf) >= hi:
                flush()
    flush()
    return out


def debris(text):
    """The marks of the scan left in a passage (■, •, {, ^ and the like): such a passage stays out of the rows."""
    return sorted({c for c in text if not (c.isalnum() or c.isspace() or c in TEXT_MARKS)})


def concepts(texts):
    """The capitalised words the shelf also uses lowercased (Spirit, Notion, State): concepts of the translation, not names."""
    low = Counter(w for t in texts for w in re.findall(r"\b[a-z][a-z'-]{2,}\b", t))
    return {w for w, n in low.items() if n >= CONCEPT_MIN}


def particulars(text, known):
    """The particulars of a passage: figures and years, names (a capitalised word, wherever it stands, that the shelf never uses as a
    common word: Plato, India, Greek), and quoted titles."""
    from voice4 import NAME, COMMON
    names = sorted({m for m in NAME.findall(text) + CAPITAL.findall(text) if m not in COMMON and m.lower() not in known})
    return {"numbers": sorted(set(re.findall(r"\b\d+\b", text))), "years": sorted(set(YEAR.findall(text))), "names": names,
            "titles": sorted(set(TITLE.findall(text)))}


# ── the manifest ────────────────────────────────────────────────────
def source_files(path):
    p = Path(path)
    p = p if p.is_absolute() else REPO / p
    if p.is_file():
        return [p]
    if p.is_dir():
        return sorted(f for f in p.rglob("*") if f.is_file() and re.search(r"\.(txt|jsonl|json|md|gz)$", f.name))
    raise FileNotFoundError(f"an exclusion source is missing: {path}")


def file_text(f):
    data = f.read_bytes()
    if f.suffix == ".gz":
        data = gzip.decompress(data)
    return data, data.decode("utf-8", "replace")


def build_exclude(sources, out):
    entries = []
    for s in sources:
        if s.get("rule") not in ("sha", "run12"):
            raise ValueError(f"unknown rule {s.get('rule')!r} for {s.get('what')!r}")
        files, skip = [], s.get("skip") or []
        for f in source_files(s["path"]):
            rel = f.relative_to(REPO).as_posix() if f.is_relative_to(REPO) else f.as_posix()
            if any(x in "/" + rel for x in skip):
                continue
            data, _ = file_text(f)
            files.append({"path": rel, "sha256": hashlib.sha256(f.read_bytes()).hexdigest(), "bytes": len(data)})
        entries.append({"what": s["what"], "path": s["path"], "rule": s["rule"], "skip": skip, "note": s.get("note", ""), "files": files})
    body = json.dumps({"format": 1, "run_words": RUN, "entries": entries}, indent=1, ensure_ascii=False) + "\n"
    Path(out).write_text(body, encoding="utf-8")
    digest = sha(body)
    Path(str(out) + ".sha256").write_text(digest + "\n", encoding="utf-8")
    return digest


def strings(value):
    """Every string inside parsed JSON, in order."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from strings(v)


def texts_of(p):
    """The texts a source file holds: for .json and .jsonl the strings inside it (so that escapes are read as the characters they
    stand for), else the file's text."""
    _, text = file_text(p)
    name = p.name[:-3] if p.name.endswith(".gz") else p.name
    try:
        if name.endswith(".jsonl"):
            return [x for line in text.splitlines() if line.strip() for x in strings(json.loads(line))]
        if name.endswith(".json"):
            return list(strings(json.loads(text)))
    except ValueError:
        pass
    return [text]


def load_exclude(path):
    """(entries, digest): the manifest, every file checked against the sha256 it recorded."""
    body = Path(path).read_text(encoding="utf-8")
    manifest = json.loads(body)
    for e in manifest["entries"]:
        for f in e["files"]:
            p = Path(f["path"])
            p = p if p.is_absolute() else REPO / p
            if hashlib.sha256(p.read_bytes()).hexdigest() != f["sha256"]:
                raise ValueError(f"an exclusion source has changed since the manifest was made: {f['path']}")
    return manifest["entries"], sha(body)


def apply_exclude(rows, entries, n=RUN):
    """Mark in each row the entries it matches: "run12" when a run of n words of the passage stands in a source, "sha" when a paragraph
    or string of a source is the passage itself. The sources are streamed against the passages' own runs, so a large folder costs
    no memory."""
    owner, by_sha = {}, {r["sha256"]: r for r in rows}
    for r in rows:
        for run in runs(r["text"], n):
            owner.setdefault(run, []).append(r)
    for e in entries:
        for f in e["files"]:
            p = Path(f["path"])
            p = p if p.is_absolute() else REPO / p
            for text in texts_of(p):
                if e["rule"] == "sha":
                    for block in [text] + re.split(r"\n\s*\n", text):
                        r = by_sha.get(sha(" ".join(block.split())))
                        if r is not None and e["what"] not in r["excluded"]:
                            r["excluded"].append(e["what"])
                w = fold_words(text)
                for i in range(len(w) - n + 1):
                    for r in owner.get(" ".join(w[i:i + n]), ()):
                        if e["what"] not in r["excluded"]:
                            r["excluded"].append(e["what"])
    return rows


# ── the command ─────────────────────────────────────────────────────
def make(exclude=None):
    """(passages, summary)."""
    import corpus
    from world.world import wordlist
    later = wordlist("after_1831.txt", "s?")
    cut_works = {}
    for sid in SOURCES + WAITING:                       # the waiting volumes are cut too, so that the shelf's vocabulary is the shelf's
        dyde = sid == "dyde-right"
        cut_works[sid] = [(head, text, occ) for head, paras in segments(read(sid), dyde) for text, occ in cut(paras, dyde=dyde)]
    judged = {w["id"]: w for w in corpus.judge({sid: [(h, t) for h, t, _ in c] for sid, c in cut_works.items()}, later)}
    known = concepts(t for sid in SOURCES for _, t, _ in cut_works[sid])
    entries, ex_digest = load_exclude(exclude) if exclude else ([], None)
    out, summary = [], {"sources": {}, "lo": LO, "hi": HI, "run_words": RUN, "exclude_sha256": ex_digest}
    for sid in SOURCES:
        w = judged[sid]
        kept = list(w["passages"])
        cands = cut_works[sid]
        k, n = 0, 0
        for head, text, occ in cands:                      # judge keeps the order and drops some: walk both, matching by heading and words
            if k < len(kept) and kept[k][0] == head and words(kept[k][1]) == words(text):
                mended = kept[k][1]
                k += 1
            else:
                continue
            pen = "occasional" if sid in OCCASIONAL or (sid == "dyde-right" and occ >= 0.5) else "systematic"
            parts = particulars(mended, known)
            row = {"id": f"{sid}:{n}", "source": sid, "heading": head, "words": words(mended), "sha256": sha(mended), "pen": pen,
                   "bare": not any(parts.values()), "particulars": parts, "debris": debris(mended), "excluded": []}
            if sid == "dyde-right":
                row["occasional_share"] = occ
            row["text"] = mended
            out.append(row)
            n += 1
        if k != len(kept):
            raise AssertionError(f"{sid}: {len(kept) - k} judged passages were not matched to their cut")
    if exclude:
        apply_exclude(out, entries)
    for sid in SOURCES:
        w, rows = judged[sid], [r for r in out if r["source"] == sid]
        summary["sources"][sid] = {"cut": len(cut_works[sid]), "kept": len(rows), "dropped": w["dropped"], "mended_words": w["mended"],
                                   "words": sum(r["words"] for r in rows), "bare": sum(r["bare"] for r in rows),
                                   "excluded": sum(bool(r["excluded"]) for r in rows), "debris": sum(bool(r["debris"]) for r in rows),
                                   "pen": dict(Counter(r["pen"] for r in rows))}
    summary["total"] = {"passages": len(out), "words": sum(r["words"] for r in out),
                        "pen": dict(Counter(r["pen"] for r in out)), "bare": sum(r["bare"] for r in out),
                        "excluded": sum(bool(r["excluded"]) for r in out),
                        "debris": sum(bool(r["debris"]) for r in out),
                        "usable": sum(not r["excluded"] and not r["debris"] for r in out),
                        "usable_by_pen": dict(Counter(r["pen"] for r in out if not r["excluded"] and not r["debris"]))}
    return out, summary


def cmd_passages(out_dir, exclude=None):
    out_dir = Path(out_dir)
    if out_dir.resolve().is_relative_to(REPO.resolve()):
        raise SystemExit("the passages go outside the repository")
    out_dir.mkdir(parents=True, exist_ok=True)
    rows, summary = make(exclude)
    body = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    (out_dir / "PASSAGES.jsonl").write_text(body, encoding="utf-8")
    summary["passages_sha256"] = sha(body)
    (out_dir / "SUMMARY.json").write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
    return summary


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("passages")
    p.add_argument("--out", default=str(OUT))
    p.add_argument("--exclude")
    e = sub.add_parser("exclude")
    e.add_argument("--sources", required=True)
    e.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "passages":
        s = cmd_passages(a.out, a.exclude)
        print(json.dumps(s["total"]), s["passages_sha256"])
    else:
        print(build_exclude(json.loads(Path(a.sources).read_text(encoding="utf-8")), a.out))


if __name__ == "__main__":
    main()
