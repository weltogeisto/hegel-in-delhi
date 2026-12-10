#!/usr/bin/env python3
"""NEEDLE (pc/NEEDLE.md, Training 6a): his English books cut into passages of 180-300 words, for the rows of the writing call, and
the manifest of what earlier tests and held-out sets used, so that none of it is trained on. Nothing here trains, and nothing is
written into the repository: outputs go to --out.

    python3 tools/needle_passages.py passages [--out C:/Users/hendr/hegel-eval/needle/passages] [--exclude EXCLUDE.json] [--dict WORDS]
    python3 tools/needle_passages.py exclude  --sources SOURCES.json --out EXCLUDE.json

**passages** reads the English shelf (mind/shelf/<id>.txt.gz, cleaned by tools/corpus.py) except haldane-2 and haldane-3, which wait
for Welt. A passage is made of whole paragraphs under one heading, 180-300 words; a paragraph longer than that is cut at sentence ends
into pieces of about equal length. An outline's short subheading ("(b) Cognition in general.") breaks the passages and is not kept.
Each passage is judged as the shelf judges its own (tools/corpus.py judge: spoiled words mended; dropped when the scan is damaged or it
names anything on world/data/after_1831.txt). Every passage carries:
- id ("<source>:<n>"), source, heading (the chapter and section it falls under), words, sha256 of its text;
- pen: "occasional" for haldane-1, sibree-history, and in dyde-right the Notes (Hegel's Remarks) and Additions; "systematic" for the
  rest. NEEDLE (Neon's amendment 4) draws rows first from the occasional pen. In dyde-right, "occasional_share" is the share of its
  words that stand in a Note or an Addition, and the pen is occasional when that share is at least one half;
- bare: true when it has no particulars (no figure or year, no number word of a quantity or a time, no Roman numeral, month or day,
  no name, no quoted title or quoted words of others), so that it can serve the rows that have no material (NEEDLE: a tenth of the
  rows);
- scan_mends: in the five scanned books, the words the scan spoiled in a known way (reahty, aud, AVhat, de-- struction) and what
  they were mended to (see mend_slips: safe and risky slips, names and capitals left alone, KEEP);
- scan_suspects: in the scanned books, the words that still look spoiled (ia, vrill, tliought: see scan_suspects);
- unknown: in the scanned books, the words in small letters that are neither English (an English word list, --dict) nor in the
  proofread books nor a foreign word the shelf uses often (see unknown); a passage with more than UNKNOWN_MAX stays out;
- debris: the marks of the scan it still holds (■, •, {, ^, ª, a stray "/" ...); torn: it, or a paragraph inside it, does not begin
  or end as a sentence does (the scan split a paragraph there). A passage with debris, torn, scan_suspects, too many unknown words or excluded stays out of
  the rows ("usable" counts the rest);
- excluded: the EXCLUDE.json entries it matches (by its sha256 or by a run of 12 words in common, of its text, of the text the judge
  gave, or of the shelf's text before mending), when --exclude is given.
It writes PASSAGES.jsonl and SUMMARY.json (counts by source and pen, words, what was dropped and why, the sha256 of PASSAGES.jsonl and of
the EXCLUDE.json applied).

**exclude** builds EXCLUDE.json from SOURCES.json, a list of {"what", "path" (a file or a folder, relative to the repository or
absolute), "rule" ("sha" or "run12"), "include" and "skip" (patterns of the paths inside the source's folder, such as "hegeltest*"
or "contexts/**"; "*" stays in one folder, "**" crosses folders; an include holds at the source's top, a skip anywhere in it: the
models' inputs are left out, the references kept), "note"}: every file is read (.txt, .jsonl, .json, .md and .html, each also as .gz;
JSON as its strings, alone and, per object and list, those of three words or more joined; JSON that does not parse, with its escapes
undone; HTML without its tags, an inline tag leaving no gap; .md with its entities undone) and recorded with its sha256, so that
applying the manifest later finds the same bytes or refuses. A source that holds no file is refused. The manifest's own sha256 is
written beside it (EXCLUDE.json.sha256) and printed."""
import argparse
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
FRONT = re.compile(r"\b(?:translator'?s?|index|table of contents|appendix|errata|erratum|footnotes?|editor'?s?)\b|^contents$", re.I)
NOTE = re.compile(r"^(?:Note|Hfote|Kote|Nole)\.")      # a Note (Hegel's Remark) opens: the scan lost or changed the dash after it at times
ADDITION = re.compile(r"^Addition\.")
_ENUM = r"[(\[]?(?:[IVXLC]{1,4}|[a-zA-Zα-ω]|\d{1,3})[.)\]]"   # an outline's mark: "(a)", "a.", "II.", "(γ)", "(1)"
SECTION = re.compile(r"^[^\w§]*(?:" + _ENUM + r"\s+[^§\n]{0,100}?[.:—-]\s*)?(§)\s*(\d+)")   # "§ 132.", ". § 132.", "(a) Police. § 231."
NUMBERED = re.compile(r"^[^\w]*(\d{1,3})\.\s")        # a section whose § the scan lost: "112. (c) Though I preserve ...", ". 132. It is"
LAST_SECTION = 360                                   # the Philosophy of Right has §§ 1-360
SUBHEAD = re.compile(r"^" + _ENUM + r"\s+\S")         # "(b) Cognition in general.", "a. The Notion of Development.", "(γ) Sensibility."
SUBHEAD_WORDS = 12
NUMBER = re.compile(r"\d[\d,.]*\d|\d")              # any figure, inside a word too (6th, a footnote's 6)
YEAR = re.compile(r"\b1[0-9]{3}\b|\b[0-9]{1,4}\s*(?:B\.\s*C|A\.\s*D)\b")
_UNITS = (r"(?:years?|days?|months?|weeks?|hours?|generations?|times|men|people|peoples|nations?|books?|volumes?|empires?|tribes?|"
          r"kings?|states?|centur(?:y|ies)|ages?|reigns?|legions?|soldiers|ships|miles|leagues|talents|pounds|dollars)")
_COUNT = (r"(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|"
          r"nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)(?:-(?:one|two|three|four|five|six|seven|eight|nine))?")
_ORDINAL = (r"(?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth|thirteenth|fourteenth|fifteenth|"
            r"sixteenth|seventeenth|eighteenth|nineteenth|twentieth)")
NUMBER_WORD = re.compile(r"\b(?:hundreds?|thousands?|millions?|centur(?:y|ies)|decades?)\b|\b" + _COUNT + r"\s+" + _UNITS + r"\b|\b"
                         + _ORDINAL + r"\s+" + _UNITS + r"\b", re.I)
ROMAN = re.compile(r"\b(?=[MDCLXVI]{2,}\b)M{0,4}(?:CM|CD|D?C{0,3})(?:XC|XL|L?X{0,3})(?:IX|IV|V?I{0,3})\b"
                   r"|\b(?:Book|Part|Vol\.?|Volume|Chapter|Section|Henry|Charles|Louis|Pope|Frederick|George|Edward|William|Philip)\s+[IVXLC]+\b")
DATE_WORD = re.compile(r"\b(?:January|February|March|April|June|July|August|September|October|November|December|Monday|Tuesday|"
                       r"Wednesday|Thursday|Friday|Saturday|Sunday)\b|\bMay\s+\d|\b(?:in|of|during|since|until|till|before|after|on)\s+May\b")
TITLE = re.compile(r"[\"“]\s*[A-Z][^\"”]{0,400}[\"”]?|(?<![A-Za-z])['‘][A-Z][^'’\n]{0,80}['’](?![A-Za-z])")   # quoted titles, quoted words of others
CAPITAL = re.compile(r"\b[A-ZÄÖÜÆŒ][a-zäöüßéèæœ]+(?:['’-][a-zäöüßéèæœ]+)*")   # any capitalised word, a sentence's first included
NOT_NAMES = {"God", "Lord"}
TEXT_MARKS = set(".,;:!?'\"()[]-—–“”‘’&§*%=+")   # what a clean passage holds besides letters, figures and spaces ("/" only between figures)
START = re.compile(r"^(?:" + _ENUM + r"\s+)?[\"“‘'(\[]*[A-ZÄÖÜÆŒ0-9§]")   # a sentence, or an outline's item ("a. By the above ...")
END = re.compile(r"[.!?][\"'”’)\]]*$")
END_INSIDE = re.compile(r"(?:[.!?:;]|--|—|–)[\"'”’)\]]*$")   # inside a passage a paragraph may also lead on: "... three parts:"
BROKEN = re.compile(r"\b([a-z]+)-{1,2}\s+([a-z]+)\b")   # a word the scan broke at a line's end: "de-- struction"
TWO_LETTER = {"am", "an", "as", "at", "be", "by", "do", "go", "he", "if", "in", "is", "it", "me", "my", "no", "of", "oh", "on", "or", "so",
              "to", "up", "us", "we", "ye", "lo", "ah", "ox", "ad", "et", "de", "ex", "re", "id", "la", "le", "du", "al", "eh", "se", "ii",
              "vi", "xi", "cf", "qu", "co", "un", "th", "st", "nd", "rd", "pp", "ed", "aa", "bb", "gg", "ab", "ne", "eo"}
#                                                                    English, Latin ("ab extra", "ne plus ultra", "eo ipso"), marks of print
TWO_ENGLISH = {"am", "an", "as", "at", "be", "by", "do", "go", "he", "if", "in", "is", "it", "me", "my", "no", "of", "on", "or", "so", "to",
               "up", "us", "we"}            # the only two-letter words a mend may make
TWO_MENDS = {"ia": "in", "iu": "in", "ip": "in", "uo": "no", "ho": "no", "ot": "of", "ol": "of", "tc": "to", "tu": "to", "au": "an",
             "hj": "by"}                    # two-letter slips of the scans, each read in its places on the shelf (ia reality, uo longer)
CONCEPT_MIN = 5            # a capitalised word is a concept, not a name, when the shelf uses it lowercased at least this often
CLEAN = ("wallace-logic", "wallace-mind", "bosanquet-art")   # proofread texts (Project Gutenberg); the other books are scans
SAFE_SLIPS = (("h", "li"), ("li", "h"), ("vv", "w"), ("vp", "w"), ("av", "w"), ("vr", "w"), ("ii", "u"), ("ii", "n"), ("rn", "m"),
              ("xm", "un"), ("im", "un"), ("mn", "um"), ("fi", "ff"), ("lf", "ff"))      # the scans' own slips: they rarely make an English word
CAPITAL_SLIPS = (("h", "li"), ("k", "li"), ("av", "w"), ("vv", "w"), ("vp", "w"))   # the slips of a capital: Hfe, Kght, AVhat, VVe
RISKY_SLIPS = (("h", "b"), ("b", "h"), ("m", "rn"), ("cl", "d"), ("o", "e"), ("a", "n"), ("i", "l"), ("l", "i"), ("id", "ul"), ("c", "e"),
               ("e", "c"), ("ti", "h"), ("u", "n"), ("n", "u"), ("j", "f"), ("k", "li"), ("ui", "in"), ("iu", "in"))
SLIPS = SAFE_SLIPS + RISKY_SLIPS
SLIP_MIN = 3               # a mend's word must stand at least this often in the proofread texts
RISKY_LEN = 6              # a risky slip mends only words this long, or into one of the commonest words
COMMONEST = 200
DICT = Path("C:/Users/hendr/hegel-eval/dict/scowl-80-v3.txt")
FOREIGN_MIN = 5            # a word no English list holds is a foreign word of the shelf (sich, priori) when used this often
UNKNOWN_MAX = 2            # a scanned book's passage with more unknown words than this stays out (calibrated: see unknown)
KEEP = {"hero", "heroes", "beat", "tolls", "toll", "laud", "alms", "riding", "rider", "cat", "car", "rod", "polo", "loads", "load",
        "loading", "wore", "boasts", "boast", "oven", "tie", "tier", "hut", "clay", "horn", "ease", "eases", "band", "bear", "hare", "rid",
        "lead", "hold", "mould", "hound", "hook", "clown", "clutch", "yon", "homo", "modo", "fiat", "weil", "teil", "ton", "bad", "had",
        "hand", "lest", "tact", "bent", "lame", "lane", "ore", "arc", "clue", "solo", "farm", "plains", "lords", "adore", "hiding",
        "jar", "injected", "polities", "pli", "proscribed"}   # English (and Latin, German, French) words: never mended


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
        s = m = n = None
        if re.search(r"(?m)^#{1,6} ", para) and not re.match(r"#{1,6} ", para):
            raise ValueError(f"a heading inside a paragraph: {para[:80]!r}")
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
            n = int(s.group(2)) if s else int(m.group(1)) if m else None
            if NOTE.match(para) or ADDITION.match(para):
                state = True
            elif (s and n <= LAST_SECTION) or (m and last < n <= min(last + 12, LAST_SECTION)):   # a lost § only where it is due
                state, last = False, n
                if s:
                    para = para[s.start(1):]             # "(a) Police. § 231. Law." keeps its section, not its outline heading
        flat = " ".join(para.split())
        if SUBHEAD.match(flat) and words(flat) <= SUBHEAD_WORDS and not (dyde and n is not None and last == n):
            cur = None                                   # a subheading inside a chapter: the passages break there, and it is not kept
            continue
        if cur is None:
            cur = (", ".join(x for x in (h1, h2) if x), [])
            out.append(cur)
        cur[1].append((" ".join(para.split()), state))
    return out


def sentence_groups(para, lo=LO, hi=HI):
    """A paragraph longer than hi words, cut at sentence ends into as few groups as fit in hi words, of about equal length, so that the
    last is not left shorter than lo. A sentence longer than hi stays whole (and its passage is then dropped)."""
    sents = shelf.sentences(para)
    sizes = [words(s) for s in sents]
    k = -(-words(para) // hi)
    while True:
        groups, cur = [], []
        for i, s in enumerate(sents):
            n, rest = sum(sizes[i - len(cur):i]), sum(sizes[i:])
            left = k - len(groups)                       # the groups still to make, this one counted
            target = (n + rest) / left if left > 1 else hi   # the average of what is left
            if target < lo:                              # even pieces would all be too short: fill the first ones to hi instead
                target = hi
            starves = n >= lo and rest >= lo and 0 < rest - sizes[i] < lo and n + rest > hi   # taking s would leave too little after
            if cur and (n + sizes[i] > hi or (left > 1 and n >= target and rest >= lo) or starves):
                groups.append(" ".join(cur))
                cur = []
            cur.append(s)
        if cur:
            groups.append(" ".join(cur))
        if len(groups) <= k or k >= len(sents):
            return groups
        k += 1


def cut(paragraphs, lo=LO, hi=HI, dyde=False):
    """[(text, occasional_share, torn)] from the paragraphs under one heading: whole paragraphs, lo-hi words; a run shorter than lo, or
    a single sentence longer than hi, is dropped. A paragraph longer than hi is cut at sentence ends and its pieces stand alone, never
    joined to their neighbours. torn is True when any paragraph in the passage does not begin or end as a sentence does (the scan cut
    it at a page: "... assumed by the If the genus ..."). In dyde-right a passage is closed where the text passes between Hegel's
    sections and his Notes or Additions, once it holds lo words, so that a passage keeps to one pen where it can."""
    out, buf = [], []                                   # buf: [(text, occasional, torn)]

    def flush():
        n = sum(words(t) for t, _, _ in buf)
        if lo <= n <= hi:
            occ = sum(words(t) for t, o, _ in buf if o)
            out.append((" ".join(t for t, _, _ in buf), round(occ / n, 3), any(x for _, _, x in buf)))
        buf.clear()

    for para, occ in paragraphs:
        if words(para) > hi:
            flush()
            for part in sentence_groups(para, lo, hi):
                buf.append((part, occ, torn(part, inside=True)))
                flush()
            continue
        n = sum(words(t) for t, _, _ in buf)
        if buf and (n + words(para) > hi or (dyde and n >= lo and any(o != occ for _, o, _ in buf))):
            flush()
        buf.append((para, occ, torn(para, inside=True)))
        if sum(words(t) for t, _, _ in buf) >= hi:
            flush()
    flush()
    return out


def debris(text):
    """The marks of the scan left in a passage (■, •, {, ^, ª, superscript figures, a "/" not between figures and the like): such a
    passage stays out of the rows."""
    marks = {c for c in text if not ((c.isalpha() and c not in "ªº") or c.isdecimal() or c.isspace() or c in TEXT_MARKS or c == "/")}
    if re.search(r"(?<!\d)/|/(?!\d)", text):
        marks.add("/")
    return sorted(marks)


def torn(text, inside=False):
    """True when a passage does not begin as a sentence (or an outline's item) begins, or does not end on a sentence's end: the scan
    split a paragraph there, and such a passage stays out of the rows. inside: a paragraph within a passage, which may also end on a
    colon, a semicolon or a dash that leads on to the next ("... the words of the poet are true:")."""
    return not START.match(text) or not (END_INSIDE if inside else END).search(text)


def vocabularies():
    """({word: count} of the proofread texts, {word: count} of the whole English shelf), folded."""
    count = {sid: Counter(re.findall(r"[a-z]+", shelf.fold(read(sid)))) for sid in SOURCES + WAITING}
    return sum((count[s] for s in CLEAN), Counter()), sum(count.values(), Counter())


def dictionary(path=DICT):
    """The English words of a SCOWL word list (app.aspell.net, size 80, US, GB and CA spellings with their variants: shew, connexion),
    lowercased: the words after the list's "---" line, one a line. Welt allowed its download on 10 December (no cost); it is data
    outside the repository, so a missing list stops the run rather than passing silently without it."""
    path = Path(path)
    if not path.exists():
        raise SystemExit(f"no dictionary at {path}: give --dict (a SCOWL word list)")
    text = path.read_text(encoding="utf-8")
    body = text.split("\n---\n", 1)[1] if "\n---\n" in text else text
    return frozenset(w.strip().lower() for w in body.splitlines() if w.strip())


WORD = re.compile(r"(?<![A-Za-z'’\-])[a-z]{3,}(?![A-Za-z\-])")      # a word in small letters, not a part of a hyphened word


def unknown(text, clean, whole, dic):
    """The words in small letters of a passage that are neither English (dic) nor in the proofread texts nor on KEEP, and are not a
    foreign word the shelf uses often (at least FOREIGN_MIN times, and no safe slip away from an English word: sich, priori, causa)."""
    out = []
    for w in WORD.findall(text):
        if w in dic or clean[w] or w in KEEP:
            continue
        if whole[w] >= FOREIGN_MIN and not any(v in dic for v, _, _ in slips(w, SAFE_SLIPS)):
            continue
        out.append(w)
    return out


def slips(word, kinds=SLIPS):
    """(variant, (from, to), position): the words one slip of the scan away (reahty: reality; aud: and; AVhat: what)."""
    for x, y in kinds:
        i = word.find(x)
        while i >= 0:
            yield word[:i] + y + word[i + len(x):], (x, y), i
            i = word.find(x, i + 1)


def sentence_start(text, i):
    """True when position i of a text opens a sentence (the text's start, or after . ! ? : and any opening quote or bracket)."""
    before = text[:i].rstrip(" \"“‘'([")
    return not before or before[-1] in ".!?:—"


def mend_slips(text, clean, cache, whole=None, dic=None):
    """(text, [[from, to]]) for a passage of a scanned book:
    - a word broken at a line's end ("de-- struction") is joined when the whole word stands on the shelf;
    - a word the proofread texts never use is mended to a word one slip of the scan away that they use at least SLIP_MIN times (or,
      for the scans' own safe slips, that the shelf uses ten and five times as often as the word itself). A risky slip (o for e, l for
      i ...) mends only a word of RISKY_LEN letters or more, or into one of the COMMONEST words. A word on KEEP is never mended.
      A word of seven letters or more that no one slip mends may be mended by two, one of them safe (iudividuahty: individuality).
      A mend never makes a two-letter word that is not English (accom'pli stays).
      A mend that lands on a word only the scans use goes on while it can (imiversahty: universahty: universality).
    - a two-letter word in small letters is mended only from TWO_MENDS (ia: in, uo: no), each read in its places on the shelf;
    - a capitalised word inside a sentence may be a name: it is mended only where the scan read li as H or K at its start (Httle:
      little, Kght: light), written lowercase then, or W as AV or VV (AVhat: What), which keeps its capital; capitals stay capitals.
    With an English word list (dic, see dictionary): a word on it is not mended (tier, jar, homo, fiat; but see protected), and a mend may also land on a
    word of the list that the shelf uses (once for a safe slip, SLIP_MIN times for a risky one): nobihty: nobility, sohtary: solitary."""
    whole = whole if whole is not None else clean
    english = (lambda v, n: v in dic and whole[v] >= n) if dic is not None else (lambda v, n: False)

    def protected(low):
        """A word of the list is left alone, unless the proofread texts never use it and one slip makes one of the COMMONEST words,
        used a hundred times as often (aud: and; the list holds "aud" as an abbreviation)."""
        return (dic is not None and low in dic and
                not (clean[low] == 0 and any(v in common and whole[v] >= 100 * max(whole[low], 1) for v, _, _ in slips(low))))
    common = cache.setdefault("\0common", {w for w, _ in clean.most_common(COMMONEST)})
    mends = []

    def join(m):
        a, b = m.group(1), m.group(2)
        if clean[a + b] >= 1 or whole[a + b] >= 3:
            mends.append([m.group(0), a + b])
            return a + b
        return m.group(0)

    def good(v, safe, low):
        return ((len(v) > 2 or v in TWO_ENGLISH) and
                (clean[v] >= SLIP_MIN or (safe and whole[v] >= 10 and whole[v] >= 5 * max(whole[low], 1) and (dic is None or v in dic))
                 or english(v, 1 if safe else SLIP_MIN)))

    def target(low, inside_capital, lower=True):
        key = (low, inside_capital, lower)
        if key not in cache:
            cache[key] = None                            # while it is worked out: a chain of mends cannot come back to it
            found = []
            if len(low) == 2:
                found = [TWO_MENDS[low]] if low in TWO_MENDS and lower else []
            elif len(low) >= 3 and low not in clean and low not in KEEP and not protected(low):
                for v, kind, pos in slips(low):
                    safe = kind in SAFE_SLIPS
                    if inside_capital and not (pos == 0 and kind in CAPITAL_SLIPS):
                        continue
                    if not safe and len(low) < RISKY_LEN and v not in common:
                        continue
                    if good(v, safe, low):
                        found.append(v)
                if not found and len(low) >= 7 and not inside_capital:   # two slips in a long word (iudividuahty, wliicli)
                    found = [v2 for v, kind, _ in slips(low) for v2, kind2, _ in slips(v)
                             if (kind in SAFE_SLIPS or kind2 in SAFE_SLIPS) and v2 not in KEEP
                             and (clean[v2] >= SLIP_MIN or english(v2, SLIP_MIN))]
            best = max(found, key=lambda v: (clean[v], whole[v])) if found else None
            if best and clean[best] < SLIP_MIN and not (dic is not None and best in dic):   # a word only the scans use may be spoilt itself: universahty
                best = target(best, inside_capital) or best
            cache[key] = best
        return cache[key]

    def fix(m):
        w = m.group(0)
        inside_capital = w[0].isupper() and not w.isupper() and not sentence_start(m.string, m.start())
        to = target(w.lower(), inside_capital, w.islower())
        if to is None:
            return w
        if w.isupper() and len(w) > 1:
            to = to.upper()
        elif w[0].isupper() and not (inside_capital and to[0] == "l"):   # Httle: little; AVhat: What
            to = to.capitalize()
        mends.append([w, to])
        return to

    text = BROKEN.sub(join, text)
    return re.sub(r"\b[A-Za-z]+\b", fix, text), mends


def scan_suspects(text, clean, whole, cache, dic=None):
    """The words of a passage that still look spoiled by the scan: a two-letter word that is neither English nor Latin nor a mark of print
    (ia, iu, eo), or a word the proofread texts never use that one slip turns into a word the shelf uses ten and five times as often
    (vrill, tliought, assmned). Calibrated on the proofread books, each read against the shelf without it: 18 of their 775 passages
    (2 in a hundred) are flagged there for a real word (sui, win, readers, wont); with an English word list (dic) a word on it is never
    a suspect. A passage with any stays out of the rows."""
    found = []
    for m in re.finditer(r"(?<![A-Za-z\-])[a-z]{2,}(?![A-Za-z\-])", text):
        w = m.group(0)
        if len(w) == 2:
            bad = w not in TWO_LETTER and not text.startswith(".", m.end())
        else:
            if w not in cache:
                cache[w] = (w not in clean and w not in KEEP and not (dic is not None and w in dic) and
                            any(whole[v] >= 10 and whole[v] >= 5 * max(whole[w], 1) for v, _, _ in slips(w)))
            bad = cache[w]
        if bad:
            found.append(w)
    return found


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


def glob_rx(pattern):
    """A path pattern as a regular expression: "*" stays inside one folder, "**" crosses folders."""
    return "".join(".*" if part == "**" else "[^/]*" if part == "*" else re.escape(part) for part in re.split(r"(\*\*|\*)", pattern))


def matches(rel, patterns, anywhere=True):
    """True when a path inside a source (posix, relative to the source's folder) matches a pattern: at the source's top, or (anywhere)
    after any "/" too. "contexts/**" matches contexts/a.json and x/contexts/a/b.json; "hegeltest*" with anywhere=False only files at the
    top whose name begins so."""
    prefix = "(?:.*/)?" if anywhere else ""
    return any(re.fullmatch(prefix + glob_rx(p), rel) for p in patterns)


def file_text(f):
    data = f.read_bytes()
    if f.suffix.lower() == ".gz":
        data = gzip.decompress(data)
    text = data.decode("utf-8", "replace")
    if re.search(r"\.(html?|md)(\.gz)?$", f.name, re.I):         # Markdown may hold HTML too: <em>re</em>ality is one word
        text = re.sub(r"<(script|style)\b.*?</\1>", " ", text, flags=re.S | re.I)
        tag = r"""<(/?)([a-zA-Z][\w-]*)(?:[^>"']|"[^"]*"|'[^']*')*>"""            # a tag, with ">" inside its quoted attributes too
        inline = {"em", "i", "b", "strong", "span", "u", "sub", "sup", "a", "small", "mark", "abbr", "cite", "q", "s", "font"}
        text = html.unescape(re.sub(tag, lambda m: "" if m.group(2).lower() in inline else " ", text))
    return data, text


def build_exclude(sources, out):
    entries = []
    for s in sources:
        if s.get("rule") not in ("sha", "run12"):
            raise ValueError(f"unknown rule {s.get('rule')!r} for {s.get('what')!r}")
        files, skip, include = [], s.get("skip") or [], s.get("include") or ["**"]
        base = Path(s["path"]) if Path(s["path"]).is_absolute() else REPO / s["path"]
        for f in source_files(s["path"]):
            inner = f.relative_to(base).as_posix() if base.is_dir() else f.name
            if matches(inner, skip) or not matches(inner, include, anywhere=False):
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


JOIN_REACH = 3                       # strings this many apart in one object or list are joined too (a prompt, a source, a reference)


def record_texts(value):
    """The strings of parsed JSON, each alone; for every object and list in it the strings of three words or more inside it joined
    (a passage quoted across two fields or two items, with an "id" between); and every two of its strings at most JOIN_REACH apart
    joined, whatever their length (a passage split into "w0 w1" and the rest, or with a title of three words or more between its
    halves: Neon's third review of #259, Finding 4)."""
    out = list(strings(value))

    def walk(v):
        if isinstance(v, (dict, list)):
            every = list(strings(v))
            long = [s for s in every if len(s.split()) >= 3]
            if len(long) > 1:
                out.append(" ".join(long))
            for i in range(len(every)):
                for j in range(i + 1, min(i + 1 + JOIN_REACH, len(every))):
                    out.append(every[i] + " " + every[j])
            for x in (v.values() if isinstance(v, dict) else v):
                walk(x)

    walk(value)
    return out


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
                    out.append(unescape(line))
        return out
    if name.endswith(".json"):
        try:
            return record_texts(json.loads(text))
        except ValueError:
            return [unescape(text)]
    if name.endswith(".md"):
        return [html.unescape(text)]
    return [text]


def unescape(raw):
    """JSON that does not parse, read with its common escapes undone, so that "\\nThe" is not read as the word "nthe"."""
    raw = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), raw)
    return re.sub(r"\\[nrt]", " ", raw).replace('\\"', '"')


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
        for t in {r["text"], r.get("before") or r["text"], r.get("judged") or r["text"]}:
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
def make(exclude=None, dic_path=DICT):
    """(passages, summary)."""
    import corpus
    from world.world import wordlist
    later = wordlist("after_1831.txt", "s?")
    cut_works = {}
    for sid in SOURCES + WAITING:                       # the waiting volumes are cut too, so that the shelf's vocabulary is the shelf's
        dyde = sid == "dyde-right"
        cut_works[sid] = [(head, text, occ, tear) for head, paras in segments(read(sid), dyde)
                          for text, occ, tear in cut(paras, dyde=dyde)]
    # the judge hands each passage's ref back untouched: the ref is the passage's index in its cut, so judged and cut pair exactly
    judged = {w["id"]: w for w in corpus.judge({sid: [(i, c[1]) for i, c in enumerate(cs)] for sid, cs in cut_works.items()}, later)}
    clean, whole = vocabularies()
    dic = dictionary(dic_path)
    mend_cache, suspect_cache = {}, {}
    entries, ex_digest = load_exclude(exclude) if exclude else ([], None)
    out, summary = [], {"sources": {}, "lo": LO, "hi": HI, "run_words": RUN, "exclude_sha256": ex_digest,
                        "dictionary": {"path": str(dic_path), "sha256": hashlib.sha256(Path(dic_path).read_bytes()).hexdigest(),
                                       "words": len(dic)}, "unknown_max": UNKNOWN_MAX}
    slip_pairs = Counter()
    for sid in SOURCES:
        cands = cut_works[sid]
        for n, (i, judged_text) in enumerate(judged[sid]["passages"]):
            head, before, occ, tear = cands[i]
            text, mends = (judged_text, []) if sid in CLEAN else mend_slips(judged_text, clean, mend_cache, whole, dic)
            slip_pairs.update(f"{a.lower()}>{b.lower()}" for a, b in mends)
            pen = "occasional" if sid in OCCASIONAL or (sid == "dyde-right" and occ >= 0.5) else "systematic"
            row = {"id": f"{sid}:{n}", "source": sid, "heading": head, "words": words(text), "sha256": sha(text), "pen": pen,
                   "debris": debris(text), "torn": tear or torn(text), "scan_mends": mends,
                   "scan_suspects": [] if sid in CLEAN else scan_suspects(text, clean, whole, suspect_cache, dic),
                   "unknown": [] if sid in CLEAN else unknown(text, clean, whole, dic), "excluded": []}
            if sid == "dyde-right":
                row["occasional_share"] = occ
            row["text"] = text
            row["before"], row["judged"] = before, judged_text   # as the shelf had it, and as the judge gave it: matched too; not written
            out.append(row)
    known = concepts(r["text"] for r in out)               # after the mends, so that a mended word is as known as the shelf makes it
    for r in out:
        parts = particulars(r["text"], known)
        r["bare"], r["particulars"] = not any(parts.values()), parts
        r["text"] = r.pop("text")                          # the text last, for reading
    if exclude:
        apply_exclude(out, entries)
    for r in out:
        del r["before"], r["judged"]

    def usable(r):
        return (not r["excluded"] and not r["debris"] and not r["torn"] and not r["scan_suspects"]
                and len(r["unknown"]) <= UNKNOWN_MAX)

    for sid in SOURCES:
        w, rows = judged[sid], [r for r in out if r["source"] == sid]
        summary["sources"][sid] = {"cut": len(cut_works[sid]), "kept": len(rows), "dropped": w["dropped"], "mended_words": w["mended"],
                                   "scan_mends": sum(len(r["scan_mends"]) for r in rows),
                                   "words": sum(r["words"] for r in rows), "bare": sum(r["bare"] for r in rows),
                                   "excluded": sum(bool(r["excluded"]) for r in rows), "debris": sum(bool(r["debris"]) for r in rows),
                                   "torn": sum(r["torn"] for r in rows), "scan_suspects": sum(bool(r["scan_suspects"]) for r in rows),
                                   "unknown_over": sum(len(r["unknown"]) > UNKNOWN_MAX for r in rows),
                                   "usable": sum(usable(r) for r in rows),
                                   "pen": dict(Counter(r["pen"] for r in rows))}
    summary["scan_mends_most"] = dict(slip_pairs.most_common(60))
    summary["total"] = {"passages": len(out), "words": sum(r["words"] for r in out),
                        "pen": dict(Counter(r["pen"] for r in out)), "bare": sum(r["bare"] for r in out),
                        "excluded": sum(bool(r["excluded"]) for r in out),
                        "debris": sum(bool(r["debris"]) for r in out), "torn": sum(r["torn"] for r in out),
                        "scan_suspects": sum(bool(r["scan_suspects"]) for r in out),
                        "unknown_over": sum(len(r["unknown"]) > UNKNOWN_MAX for r in out),
                        "scan_mends": sum(len(r["scan_mends"]) for r in out),
                        "usable": sum(usable(r) for r in out),
                        "usable_bare": sum(usable(r) and r["bare"] for r in out),
                        "usable_by_pen": dict(Counter(r["pen"] for r in out if usable(r)))}
    return out, summary


def cmd_passages(out_dir, exclude=None, dic_path=DICT):
    out_dir = Path(out_dir)
    if out_dir.resolve().is_relative_to(REPO.resolve()):
        raise SystemExit("the passages go outside the repository")
    out_dir.mkdir(parents=True, exist_ok=True)
    rows, summary = make(exclude, dic_path)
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
    p.add_argument("--dict", default=str(DICT), help="a SCOWL English word list (see dictionary)")
    e = sub.add_parser("exclude")
    e.add_argument("--sources", required=True)
    e.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "passages":
        s = cmd_passages(a.out, a.exclude, a.dict)
        print(json.dumps(s["total"]), s["passages_sha256"])
    else:
        print(build_exclude(json.loads(Path(a.sources).read_text(encoding="utf-8")), a.out))


if __name__ == "__main__":
    main()
