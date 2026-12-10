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
- bare: true when it has no particulars (no figure or year, no number word of a quantity or a time, no Roman numeral, month or day,
  no name, no quoted title or quoted words of others), so that it can serve the rows that have no material (NEEDLE: a tenth of the
  rows);
- scan_mends: in the five scanned books, the words the scan spoiled in a known way (reahty, aud, AVhat) and what they were mended to:
  a word the proofread books (CLEAN) never use, one slip (SLIPS) away from a word they use;
- debris: the marks of the scan it still holds (■, •, {, ^ ...); torn: it does not begin or end as a sentence does (the scan split a
  paragraph there). A passage with debris, torn, or excluded stays out of the rows ("usable" counts the rest);
- excluded: the EXCLUDE.json entries it matches (by its sha256 or by a run of 12 words in common, of its text or of the shelf's text
  before mending), when --exclude is given.
It writes PASSAGES.jsonl and SUMMARY.json (counts by source and pen, words, what was dropped and why, the sha256 of PASSAGES.jsonl and of
the EXCLUDE.json applied).

**exclude** builds EXCLUDE.json from SOURCES.json, a list of {"what", "path" (a file or a folder, relative to the repository or
absolute), "rule" ("sha" or "run12"), "include" and "skip" (patterns of the paths inside the source's folder, such as "hegeltest*"
or "contexts/*": the models' inputs are left out, the references kept), "note"}: every file is read (.txt, .jsonl, .json, .md and
.html, each also as .gz; JSON as its strings, alone and joined per record; HTML without its tags) and recorded with its sha256, so that
applying the manifest later finds the same bytes or refuses. A source that holds no file is refused. The manifest's own sha256 is
written beside it (EXCLUDE.json.sha256) and printed."""
import argparse
import fnmatch
import gzip
import hashlib
import html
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
NOTE = re.compile(r"^(?:Note|Hfote|Kote|Nole)\.")      # a Note (Hegel's Remark) opens: the scan lost or changed the dash after it at times
ADDITION = re.compile(r"^Addition\.")
SECTION = re.compile(r"^§\s*(\d+)")
NUMBERED = re.compile(r"^(\d{1,3})\.\s")             # a section whose § the scan lost: "112. (c) Though I preserve ..."
NUMBER = re.compile(r"\d[\d,.]*\d|\d")              # any figure, inside a word too (6th, a footnote's 6)
YEAR = re.compile(r"\b1[0-9]{3}\b|\b[0-9]{1,4}\s*(?:B\.\s*C|A\.\s*D)\b")
NUMBER_WORD = re.compile(r"\b(?:hundreds?|thousands?|millions?|centur(?:y|ies)|decades?)\b|\b(?:two|three|four|five|six|seven|eight|nine|"
                         r"ten|eleven|twelve|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)\s+(?:years?|days|months|weeks|"
                         r"generations|times|men|people|nations|books|volumes)\b", re.I)
ROMAN = re.compile(r"\b[IVXLC]{2,}\b")
DATE_WORD = re.compile(r"\b(?:January|February|March|April|June|July|August|September|October|November|December|Monday|Tuesday|"
                       r"Wednesday|Thursday|Friday|Saturday|Sunday)\b|\bMay\s+\d")
TITLE = re.compile(r"[\"“]\s*[A-Z][^\"”]{0,80}[\"”]?|['‘]\s*[A-Z][\w-]*(?:[ ,]+[\w-]+)+[,.]?['’]")   # quoted titles, quoted words of others
CAPITAL = re.compile(r"\b[A-ZÄÖÜÆŒ][a-zäöüßéèæœ]+(?:['’-][a-zäöüßéèæœ]+)*")   # any capitalised word, a sentence's first included
NOT_NAMES = {"God", "Lord"}
TEXT_MARKS = set(".,;:!?'\"()[]-—–“”‘’&§*/%=+")   # what a clean passage holds besides letters, figures and spaces
START = re.compile(r"^[\"“‘'(\[§A-ZÄÖÜÆŒ0-9]")
END = re.compile(r"[.!?][\"'”’)\]]*$")
CONCEPT_MIN = 5            # a capitalised word is a concept, not a name, when the shelf uses it lowercased at least this often
CLEAN = ("wallace-logic", "wallace-mind", "bosanquet-art")   # proofread texts (Project Gutenberg); the other books are scans
SLIPS = (("h", "li"), ("h", "b"), ("rn", "m"), ("m", "rn"), ("vv", "w"), ("vp", "w"), ("av", "w"), ("cl", "d"), ("ii", "u"), ("ii", "n"),
         ("o", "e"), ("a", "n"), ("i", "l"), ("l", "i"), ("id", "ul"), ("c", "e"), ("e", "c"), ("ti", "h"), ("u", "n"), ("n", "u"))
SLIP_MIN = 3               # a mend's word must stand at least this often in the proofread texts
KEEP = {"hero", "heroes", "beat", "tolls", "laud", "alms", "riding", "cat", "car", "rod", "polo", "loads", "loading", "wore", "boasts",
        "oven", "tie", "hut", "clay", "horn", "ease", "eases", "band", "bear", "hare", "rid", "lead", "hold", "mould"}   # English words, never mended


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
    out, h1, h2, state, last = [], "", "", False, 0
    cur = None
    for para in (p.strip() for p in text.split("\n\n")):
        if not para:
            continue
        if re.match(r"#{1,6} ", para):
            if "\n" in para or para.startswith("###"):
                raise ValueError(f"a heading the cutting does not know: {para[:80]!r}")
            if para.startswith("## "):
                h2 = para[3:].strip()
            else:
                h1, h2 = para[2:].strip(), ""
            if FRONT.search(h1) or FRONT.search(h2):
                raise ValueError(f"front or back matter on the shelf: {h1!r} {h2!r}")
            cur, state = None, False
            continue
        if dyde:
            s, m = SECTION.match(para), NUMBERED.match(para)
            if NOTE.match(para) or ADDITION.match(para):
                state = True
            elif s or (m and (last < int(m.group(1)) <= last + 20 or len(m.group(1)) == 3)):
                state, last = False, int((s or m).group(1))
        if cur is None:
            cur = (", ".join(x for x in (h1, h2) if x), [])
            out.append(cur)
        cur[1].append((" ".join(para.split()), state))
    return out


def sentence_groups(para, lo=LO, hi=HI):
    """A paragraph longer than hi words, cut at sentence ends into as few groups as fit in hi words, of about equal length, so that the
    last is not left shorter than lo. A sentence longer than hi stays whole (and its passage is then dropped)."""
    sents = shelf.sentences(para)
    k = -(-words(para) // hi)
    while True:
        target, groups, cur = words(para) / k, [], []
        if target < lo:                                  # even pieces would all be too short: fill the first ones to hi instead
            target = hi
        for s in sents:
            if cur and (words(" ".join(cur + [s])) > hi or (len(groups) < k - 1 and words(" ".join(cur)) >= target)):
                groups.append(" ".join(cur))
                cur = []
            cur.append(s)
        if cur:
            groups.append(" ".join(cur))
        if len(groups) <= k or k >= len(sents):
            return groups
        k += 1


def cut(paragraphs, lo=LO, hi=HI, dyde=False):
    """[(text, occasional_share)] from the paragraphs under one heading: whole paragraphs, lo-hi words; a run shorter than lo, or a
    single sentence longer than hi, is dropped. A paragraph longer than hi is cut at sentence ends and its pieces stand alone, never
    joined to their neighbours. In dyde-right a passage is closed where the text passes between Hegel's sections and his Notes or
    Additions, once it holds lo words, so that a passage keeps to one pen where it can."""
    out, buf = [], []                                   # buf: [(text, occasional)]

    def flush():
        n = sum(words(t) for t, _ in buf)
        if lo <= n <= hi:
            occ = sum(words(t) for t, o in buf if o)
            out.append((" ".join(t for t, _ in buf), round(occ / n, 3)))
        buf.clear()

    for para, occ in paragraphs:
        if words(para) > hi:
            flush()
            for part in sentence_groups(para, lo, hi):
                buf.append((part, occ))
                flush()
            continue
        n = sum(words(t) for t, _ in buf)
        if buf and (n + words(para) > hi or (dyde and n >= lo and any(o != occ for _, o in buf))):
            flush()
        buf.append((para, occ))
        if sum(words(t) for t, _ in buf) >= hi:
            flush()
    flush()
    return out


def debris(text):
    """The marks of the scan left in a passage (■, •, {, ^, superscript figures and the like): such a passage stays out of the rows."""
    return sorted({c for c in text if not (c.isalpha() or c.isdecimal() or c.isspace() or c in TEXT_MARKS)})


def torn(text):
    """True when a passage does not begin as a sentence begins or does not end on a sentence's end: the scan split a paragraph there,
    and such a passage stays out of the rows."""
    return not START.match(text) or not END.search(text)


def clean_vocabulary():
    """{word: count} of the proofread texts on the shelf, folded."""
    return Counter(w for sid in CLEAN for w in re.findall(r"[a-z]+", shelf.fold(read(sid))))


def slips(word):
    """The words one slip of the scan away (reahty: reality; aud: and; AVhat: what)."""
    for x, y in SLIPS:
        i = word.find(x)
        while i >= 0:
            yield word[:i] + y + word[i + len(x):]
            i = word.find(x, i + 1)


def mend_slips(text, clean, cache):
    """(text, [[from, to]]): every word of a scanned passage that the proofread texts never use, and that one slip of the scan turns into
    a word they use at least SLIP_MIN times, mended to that word (the most used, when there are more), keeping its capital."""
    mends = []

    def fix(m):
        w = m.group(0)
        low = w.lower()
        if low not in cache:
            best = max(slips(low), key=lambda v: clean[v], default=None) if low not in clean and low not in KEEP and len(low) >= 3 else None
            cache[low] = best if best and clean[best] >= SLIP_MIN else None
        to = cache[low]
        if to is None:
            return w
        to = to.capitalize() if w[0].isupper() else to
        mends.append([w, to])
        return to

    return re.sub(r"\b[A-Za-z]+\b", fix, text), mends


def concepts(texts):
    """The lowercase words of the shelf used at least CONCEPT_MIN times (spirit, notion, state, world): a capitalised word made of them
    is a concept of the translation, not a name."""
    low = Counter(w for t in texts for w in re.findall(r"(?<![A-Za-zÄÖÜäöüß])[a-zäöüßéèæœ]{2,}(?![A-Za-zÄÖÜäöüß])", t))
    return {w for w, n in low.items() if n >= CONCEPT_MIN}


def particulars(text, known):
    """The particulars of a passage: figures, years, number words of a quantity or a time (two thousand years, the nineteenth century),
    Roman numerals, months and days, names (a capitalised word, wherever it stands, with a part the shelf never writes lowercased:
    Plato, India, Greek), and quoted titles or words of others ('Cogito, ergo sum')."""
    names = set()
    for m in CAPITAL.findall(text):
        base = re.sub(r"['’]s$", "", m)
        if base not in NOT_NAMES and any(p.lower() not in known for p in re.split(r"['’-]", base) if p):
            names.add(base)
    return {"numbers": sorted(set(NUMBER.findall(text))), "years": sorted(set(YEAR.findall(text))),
            "number_words": sorted({m.lower() for m in NUMBER_WORD.findall(text)}), "roman": sorted(set(ROMAN.findall(text))),
            "dates": sorted(set(DATE_WORD.findall(text))), "names": sorted(names), "titles": sorted(set(TITLE.findall(text)))}


# ── the manifest ────────────────────────────────────────────────────
TEXT_FILE = re.compile(r"\.(txt|jsonl|json|md|html?)(\.gz)?$", re.I)


def source_files(path):
    p = Path(path)
    p = p if p.is_absolute() else REPO / p
    if p.is_file():
        return [p]
    if p.is_dir():
        return sorted(f for f in p.rglob("*") if f.is_file() and TEXT_FILE.search(f.name))
    raise FileNotFoundError(f"an exclusion source is missing: {path}")


def matches(rel, patterns):
    """True when a path inside a source (posix, relative to the source's folder) matches a pattern, at its start or after any "/"
    ("contexts/*" matches contexts/a.json and x/contexts/a.json; "TRAIN.jsonl" matches only a file of that name)."""
    return any(fnmatch.fnmatchcase(rel, p) or fnmatch.fnmatchcase(rel, "*/" + p) for p in patterns)


def file_text(f):
    data = f.read_bytes()
    if f.suffix.lower() == ".gz":
        data = gzip.decompress(data)
    text = data.decode("utf-8", "replace")
    if re.search(r"\.html?(\.gz)?$", f.name, re.I):
        text = html.unescape(re.sub(r"<(script|style)\b.*?</\1>|<[^>]+>", " ", text, flags=re.S | re.I))
    return data, text


def build_exclude(sources, out):
    entries = []
    for s in sources:
        if s.get("rule") not in ("sha", "run12"):
            raise ValueError(f"unknown rule {s.get('rule')!r} for {s.get('what')!r}")
        files, skip, include = [], s.get("skip") or [], s.get("include") or ["*"]
        base = Path(s["path"]) if Path(s["path"]).is_absolute() else REPO / s["path"]
        for f in source_files(s["path"]):
            inner = f.relative_to(base).as_posix() if base.is_dir() else f.name
            if matches(inner, skip) or not matches(inner, include):
                continue
            rel = f.relative_to(REPO).as_posix() if f.is_relative_to(REPO) else f.as_posix()
            data, _ = file_text(f)
            files.append({"path": rel, "sha256": hashlib.sha256(f.read_bytes()).hexdigest(), "bytes": len(data)})
        if not files:
            raise ValueError(f"an exclusion source holds no file: {s['what']!r}")
        entries.append({"what": s["what"], "path": s["path"], "rule": s["rule"], "include": include, "skip": skip,
                        "note": s.get("note", ""), "files": files})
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


def record_texts(value):
    """The strings of one parsed JSON record, each alone and all of them joined, so that a passage quoted across two fields or two items
    of a list (a prompt and its reference) is found too."""
    parts = list(strings(value))
    return parts + ([" ".join(parts)] if len(parts) > 1 else [])


def texts_of(p):
    """The texts a source file holds: for .json and .jsonl the strings inside it (so that escapes are read as the characters they
    stand for), a line that does not parse read as it stands; for .html the text without its tags and entities; else the file's
    text."""
    _, text = file_text(p)
    name = (p.name[:-3] if p.name.lower().endswith(".gz") else p.name).lower()
    if name.endswith(".jsonl"):
        out = []
        for line in text.splitlines():
            if line.strip():
                try:
                    out += record_texts(json.loads(line))
                except ValueError:
                    out.append(line)
        return out
    if name.endswith(".json"):
        try:
            return record_texts(json.loads(text))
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
    """Mark in each row the entries it matches: "run12" when a run of n words of the passage, as it stands or as the shelf had it before
    any mending (a row's "before"), stands in a source; "sha" when a source's text, one of its paragraphs or one of its strings is the
    passage itself. The sources are streamed against the passages' own runs, so a large folder costs no memory."""
    owner, by_sha = {}, {}
    for r in rows:
        for t in {r["text"], r.get("before") or r["text"]}:
            by_sha.setdefault(sha(" ".join(t.split())), []).append(r)
            for run in runs(t, n):
                owner.setdefault(run, set()).add(id(r))
    rows_by_id = {id(r): r for r in rows}

    def mark(r, what):
        if what not in r["excluded"]:
            r["excluded"].append(what)

    for e in entries:
        for f in e["files"]:
            p = Path(f["path"])
            p = p if p.is_absolute() else REPO / p
            for text in texts_of(p):
                if e["rule"] == "sha":
                    for block in [text] + re.split(r"\n\s*\n", text):
                        for r in by_sha.get(sha(" ".join(block.split())), ()):
                            mark(r, e["what"])
                else:
                    w = fold_words(text)
                    for i in range(len(w) - n + 1):
                        for k in owner.get(" ".join(w[i:i + n]), ()):
                            mark(rows_by_id[k], e["what"])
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
    # the judge hands each passage's ref back untouched: the ref is the passage's index in its cut, so judged and cut pair exactly
    judged = {w["id"]: w for w in corpus.judge({sid: [(i, t) for i, (_, t, _) in enumerate(c)] for sid, c in cut_works.items()}, later)}
    known = concepts(t for sid in SOURCES for _, t in judged[sid]["passages"])
    clean, cache = clean_vocabulary(), {}
    entries, ex_digest = load_exclude(exclude) if exclude else ([], None)
    out, summary = [], {"sources": {}, "lo": LO, "hi": HI, "run_words": RUN, "exclude_sha256": ex_digest}
    slip_pairs = Counter()
    for sid in SOURCES:
        cands = cut_works[sid]
        for n, (i, judged_text) in enumerate(judged[sid]["passages"]):
            head, before, occ = cands[i]
            text, mends = (judged_text, []) if sid in CLEAN else mend_slips(judged_text, clean, cache)
            slip_pairs.update(f"{a.lower()}>{b.lower()}" for a, b in mends)
            pen = "occasional" if sid in OCCASIONAL or (sid == "dyde-right" and occ >= 0.5) else "systematic"
            parts = particulars(text, known)
            row = {"id": f"{sid}:{n}", "source": sid, "heading": head, "words": words(text), "sha256": sha(text), "pen": pen,
                   "bare": not any(parts.values()), "particulars": parts, "debris": debris(text), "torn": torn(text),
                   "scan_mends": mends, "excluded": []}
            if sid == "dyde-right":
                row["occasional_share"] = occ
            row["text"] = text
            row["before"] = before                         # as the shelf had it: the exclusion matches this too; not written out
            out.append(row)
    if exclude:
        apply_exclude(out, entries)
    for r in out:
        del r["before"]

    def usable(r):
        return not r["excluded"] and not r["debris"] and not r["torn"]

    for sid in SOURCES:
        w, rows = judged[sid], [r for r in out if r["source"] == sid]
        summary["sources"][sid] = {"cut": len(cut_works[sid]), "kept": len(rows), "dropped": w["dropped"], "mended_words": w["mended"],
                                   "scan_mends": sum(len(r["scan_mends"]) for r in rows),
                                   "words": sum(r["words"] for r in rows), "bare": sum(r["bare"] for r in rows),
                                   "excluded": sum(bool(r["excluded"]) for r in rows), "debris": sum(bool(r["debris"]) for r in rows),
                                   "torn": sum(r["torn"] for r in rows), "usable": sum(usable(r) for r in rows),
                                   "pen": dict(Counter(r["pen"] for r in rows))}
    summary["scan_mends_most"] = dict(slip_pairs.most_common(60))
    summary["total"] = {"passages": len(out), "words": sum(r["words"] for r in out),
                        "pen": dict(Counter(r["pen"] for r in out)), "bare": sum(r["bare"] for r in out),
                        "excluded": sum(bool(r["excluded"]) for r in out),
                        "debris": sum(bool(r["debris"]) for r in out), "torn": sum(r["torn"] for r in out),
                        "scan_mends": sum(len(r["scan_mends"]) for r in out),
                        "usable": sum(usable(r) for r in out),
                        "usable_bare": sum(usable(r) and r["bare"] for r in out),
                        "usable_by_pen": dict(Counter(r["pen"] for r in out if usable(r)))}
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
