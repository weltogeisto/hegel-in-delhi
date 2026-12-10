#!/usr/bin/env python3
"""NEEDLE Training 6a (pc/NEEDLE.md): the rows of his writing sitting, built from his English passages (tools/needle_passages.py).

    python3 tools/needle_rows.py briefs  --passages P/PASSAGES.jsonl --out DIR [--streams 3]   # REQUESTS-briefs-<n>.jsonl, one call a passage
    python3 tools/needle_rows.py check   --passages P/PASSAGES.jsonl --replies DIR/REPLIES-briefs-*.jsonl --out DIR/BRIEFS.jsonl
    python3 tools/needle_rows.py rows    --passages P/PASSAGES.jsonl --briefs DIR/BRIEFS.jsonl --out DIR --template-server URL

**briefs:** plain Qwen (no adapter, thinking off, temperature 0, a fixed seed) reads each candidate passage once and gives, as one JSON
object (BRIEF_SCHEMA): the brief (BRIEF: what lay before him and the question the passage answers, at most 120 words, never his own
thesis or a step of his argument), "why" (one sentence of why he sits down to write about it: the thinking line) and "question" (a
reader's question the passage answers, for the rows that put a question before him). A candidate is a passage that is not excluded,
not debris and not torn; whether it is usable is decided again when the rows are built, so a later mend of the passages keeps its brief
(the passage's id stays).

**check:** the gates on each reply (pc/NEEDLE.md): the object parses and holds the three fields; the brief has at most BRIEF_WORDS words
and shares no run of COPY_RUN words with the passage (nor do why and question); the particulars of the passage (figures, years, names,
quoted titles, as tools/needle_passages.py finds them) are counted when they are missing from the brief (symmetry: a row whose
passage states what its brief does not would teach him to invent; such a row is kept only when nothing is missing).

**rows:** see build_rows: TRAIN.jsonl, HELDOUT.jsonl ({id, prompt, target} for pc/train_letters.py, with kind, tokens,
passage and messages beside them) and ROWS.json (the counts, the drops and the hashes).
"""
import argparse
import hashlib
import json
import random
import re
import sys
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

SEED = 1831
BRIEF_WORDS = 120
COPY_RUN = 8                 # pc/NEEDLE.md: a brief that shares an 8-word run with its passage is dropped
BRIEF = """You prepare the desk of a philosopher before he sits down to write. You are given a passage he wrote and the heading it stands under. Note only what lay before him: what he was writing about, what others had said, the facts he used, and the question he set out to answer. Leave out everything he himself thought: someone else must be able to write his argument from your notes without your notes giving any of it away.

Answer with one JSON object:
- "subject": what the passage is about, in at most 12 words, as a topic (a noun phrase), not a claim.
- "others": a list of the views, claims or sayings of OTHER people or schools that the passage reports or argues against, each one short sentence saying whose view it is ("Some hold that ...", "Kant held that ...", "The common view is that ..."). Only views the passage itself attributes to others; never the writer's own. Often this list is empty.
- "facts": a list of the facts the passage uses, each one short line: names, events, places, dates, figures, titles of books, and any quotation it cites (with its source). Never the writer's judgments or conclusions. Often this list is empty.
- "question": the question the passage answers, in one sentence of at most 25 words. It must be open: it must not contain or presuppose his answer, nor his special terms for it.
- "why": one sentence in the first person ("I ..."), of why he sits down now to write about this, without his answer.
- "reader_question": one question a thoughtful reader might put to him, in one sentence of at most 25 words, that the passage answers, without its answer.
Use plain present-day English, in your own words: do not copy six words in a row from the passage, except a quotation the passage itself cites, which you give in quotation marks. Do not note the heading, section numbers or what kind of text it is. Do not mention "the passage", "the text" or "the author"."""
BRIEF_SCHEMA = {"type": "object", "properties": {"subject": {"type": "string"}, "others": {"type": "array", "items": {"type": "string"}},
                                                 "facts": {"type": "array", "items": {"type": "string"}}, "question": {"type": "string"},
                                                 "why": {"type": "string"}, "reader_question": {"type": "string"}},
                "required": ["subject", "others", "facts", "question", "why", "reader_question"], "additionalProperties": False}


def compose(d):
    """The brief, as code writes it from the fields: the subject, then what others said, then the facts, then the question."""
    parts = [d["subject"].strip().rstrip(".") + "."]
    parts += [x.strip() if x.strip()[-1:] in ".!?\"'”" else x.strip() + "." for x in d["others"] if x.strip()]
    parts += [x.strip() if x.strip()[-1:] in ".!?\"'”" else x.strip() + "." for x in d["facts"] if x.strip()]
    parts.append("The question: " + d["question"].strip())
    return " ".join(" ".join(parts).split())


def rows(path):
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


def put(path, items):
    body = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in items)
    Path(path).write_text(body, encoding="utf-8", newline="\n")
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def candidate(p):
    """A passage that may become a row: not excluded, no debris, not torn (scan words are judged again when the rows are built)."""
    return not p["excluded"] and not p["debris"] and not p["torn"] and len(p.get("unknown", [])) <= 6


def brief_request(p):
    user = (f"Heading: {p['heading']}\n\n" if p.get("heading") else "") + "Passage:\n" + p["text"]
    return {"id": f"brief|{p['id']}", "messages": [{"role": "system", "content": BRIEF}, {"role": "user", "content": user}],
            "params": {"seed": SEED, "temperature": 0, "max_tokens": 600, "cache_prompt": False}, "schema": BRIEF_SCHEMA}


def cmd_briefs(passages, out, streams=3):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    cands = [p for p in rows(passages) if candidate(p)]
    reqs = [brief_request(p) for p in cands]
    shas = [put(out / f"REQUESTS-briefs-{n}.jsonl", reqs[n::streams]) for n in range(streams)]
    return {"candidates": len(cands), "streams": streams, "sha256": shas}


def word_list(text):
    return re.findall(r"[a-z0-9]+", text.lower())


QUOTED = re.compile(r"[\"“][^\"”]{0,600}[\"”]|(?<![A-Za-z])['‘][^'’]{0,400}['’](?![A-Za-z])")


def shares_run(a, b, n=COPY_RUN):
    """Whether text a shares a run of n words with text b (case and marks ignored), leaving out what a gives in quotation marks: a
    quotation the passage cites is material, and the brief may give it word for word."""
    wa, wb = word_list(QUOTED.sub(" | ", a)), word_list(b)
    grams = {tuple(wb[i:i + n]) for i in range(len(wb) - n + 1)}
    return any(tuple(wa[i:i + n]) in grams for i in range(len(wa) - n + 1))


SMALL = 20        # a figure up to this is mostly a list's or a section's number, not a fact the brief must give
COUNTING = re.compile(r"(?:one|two|three|four|five|first|second|third|fourth|fifth|once|twice)"
                      r"(?:\s+(?!(?:years?|months?|days?|hours?|weeks?|centur(?:y|ies)|ages?|decades?|times|generations?)\b)\w+)?")   # counting, not a date or span


def missing_particulars(p, brief):
    """The particulars of the passage (tools/needle_passages.py particulars: figures, years, names, quoted titles ...) that the brief
    does not hold, compared word by word in small letters; small figures, Roman numerals and number words are left out (they number
    lists and sections, or count what the argument counts)."""
    have = " " + " ".join(word_list(brief)) + " "
    out = []
    for kind, items in (p.get("particulars") or {}).items():
        if kind == "roman":
            continue
        for x in items:
            if kind == "numbers" and re.fullmatch(r"\d+", str(x)) and int(x) <= SMALL:
                continue
            if kind == "number_words" and COUNTING.fullmatch(str(x).lower()):
                continue
            w = " ".join(word_list(str(x)))
            if w and f" {w} " not in have:
                out.append(f"{kind}:{x}")
    return out


# A thought that states his answer: the verb's own clause ("I want to show that ...", "explain how quantity becomes quality"), not a
# later relative "that"; such a thought is replaced where the rows are built (thought_of), by the row's kind.
WHY_STATES = re.compile(r"\b(?:explain|show|showing|demonstrate|argue|prove|establish|clarify|correct|expose|refute|reveal|illustrate|"
                        r"examine|explore|understand|determine|investigate|consider|trace|articulate|grasp|see|emphasi[sz]e|insist|"
                        r"point out|make clear)\b(?:\s+[\w'-]+){0,3}?\s+(?:why|that|how)\b|\bby showing\b"
                        r"|\b(?:insufficien\w*|inadequa\w*|to (?:correct|avoid|prevent)|against the (?:charge|view|claim|objection))\b", re.I)
META = re.compile(r"\bthe (?:text|passage)\b|\bsections?\s+\d|\bparagraphs?\s+\d|\bfootnotes?\b|§", re.I)   # the brief's notes on the book
LEADING = re.compile(r"\s*why\b", re.I)     # a reader's "Why ...?" presupposes the answer
ASKING = ("A question I want to think through: ", "The question I sat down with: ", "What I keep coming back to: ",
          "I want to get clear about this: ", "Something I have not yet thought through: ", "The question on my mind: ")
ASKED = ("A reader's question has stayed with me since this morning.", "Someone has asked me something I cannot answer in a line.",
         "I owe a reader a proper answer.", "A question came to me today, and it deserves more than a quick reply.",
         "I want to answer the question I was asked, and answer it properly.", "The question I was given is better than it looks.")
EMPTY = ("I want to think something through from the beginning.", "Nothing is before me; I want to begin from the question itself.",
         "I sat down without notes, to think a thing through.")
NOTES_Q = ("The question in my notes will not leave me alone.", "I want to work out the question I noted down.",
           "My notes end in a question I have not answered yet.", "I have the material; the question at the end of it is what matters.",
           "I want to think through what my notes leave open.", "The notes are ready; now the question they raise.")


def check_reply(p, reply):
    """(record, problems) for one reply to a brief request: the brief composed by code from the fields (compose)."""
    try:
        d = json.loads(reply)
    except (TypeError, ValueError):
        return None, ["not json"]
    if (not isinstance(d, dict) or not all(isinstance(d.get(k), str) and d[k].strip() for k in ("subject", "question", "why", "reader_question"))
            or not all(isinstance(d.get(k), list) and all(isinstance(x, str) for x in d[k]) for k in ("others", "facts"))):
        return None, ["fields"]
    dropped = [x for k in ("others", "facts") for x in d[k] if shares_run(x, p["text"]) or META.search(x)]   # copies and book-notes go
    d = dict(d, others=[x for x in d["others"] if x not in dropped], facts=[x for x in d["facts"] if x not in dropped])
    if LEADING.match(d["question"]) and not LEADING.match(d["reader_question"]):
        d = dict(d, question=d["reader_question"])   # the notes end in an open question: a "Why ...?" there gives the answer away
    brief = compose(d)
    why, question = " ".join(d["why"].split()), " ".join(d["reader_question"].split())
    rec = {"id": p["id"], "brief": brief, "dropped_lines": dropped, "why": why, "question": question, "fields": d,
           "open_question": " ".join(d["question"].split()), "brief_words": len(brief.split()),
           "why_states": bool(WHY_STATES.search(why)), "question_leads": bool(LEADING.match(question))}
    problems = []                    # the length is judged where the rows are built: the notes must fit NOTES_CHARS whole
    for k in ("brief", "why", "question"):
        if shares_run(rec[k], p["text"]):
            problems.append(f"{k} copies the passage")
    rec["missing"] = missing_particulars(p, brief)
    return rec, problems


def cmd_check(passages, replies, out):
    ps = {p["id"]: p for p in rows(passages)}
    got, bad = [], {}
    for f in replies:
        for r in rows(f):
            pid = r["id"].split("|", 1)[1]
            rec, problems = check_reply(ps[pid], r.get("reply"))
            if rec is None or problems:
                bad[pid] = problems
                if rec is None:
                    continue
            got.append(dict(rec, problems=problems))
    got.sort(key=lambda r: r["id"])
    sha = put(out, got)
    return {"replies": len(got) + sum(1 for v in bad.values() if v in (["not json"], ["fields"])), "kept": sum(not r["problems"] for r in got),
            "problems": {k: sum(k in v for v in bad.values()) for k in {x for v in bad.values() for x in v}},
            "with_missing": sum(bool(r["missing"]) for r in got if not r["problems"]), "sha256": sha}


# ── the rows ────────────────────────────────────────────────────────
SEQ = 1536                    # the trainer's --seq: Training 5's, proven at 23.2 GiB reserved (pc/NEEDLE.md: "otherwise 1,536")
PROVEN_TOKENS = 1416   # Training 5 (9 Dec) trained every row of its set on this card; its longest was 1,416 tokens (peak 22.4 GiB of 24)
SEQ_MARGIN = 8                # the rows are counted by the server's tokenizer; the trainer counts again with the model's, and must drop none
MAX_WORDS, TAIL_WORDS, NOTES_CHARS = 300, 220, 800   # pc/NEEDLE.md's budget at 1,536: passages, the manuscript tail, the material
HELD = 100
QUESTION_SHARE, NOTHING_SHARE, MANUSCRIPT_SHARE = 0.15, 0.10, 0.15
NOTES = "Your notes"
QUESTION_SOURCE = "A reader's question"
TITLE_MAX = 100
FIRST_DAY, DAYS = date(2026, 10, 1), 61               # October and November 2026
PLACE_SHORTS = ("home", "Lodhi Gardens", "Khan Market", "the IIC", "the Gymkhana", "Gandhi Smriti", "Safdarjung's Tomb", "the Directorate")
READ_WORD = 3                 # a heading's word not in the dictionary must stand at least this often in the passages' text


def usable(p, unknown_max):
    """tools/needle_passages.py's usable: not excluded, no debris, not torn, no scan suspect, at most unknown_max unknown words."""
    return (not p["excluded"] and not p["debris"] and not p["torn"] and not p["scan_suspects"]
            and len(p.get("unknown", [])) <= unknown_max)


def cut_title(text, n=TITLE_MAX):
    """text in one line, cut at a word to at most n characters, without a closing mark."""
    t = " ".join(text.split()).strip(" .;:,")
    if len(t) > n:
        t = t[:n + 1].rsplit(" ", 1)[0].rstrip(" .;:,—-")
    return t


def title_of(p, brief, known):
    """The title of the piece: the chapter's heading (its own last part when the book strings its parents before it), when every word of it reads (in the dictionary, or often in the passages' text);
    else the brief's subject. At most TITLE_MAX characters (WRITE_SCHEMA)."""
    h = " ".join((p.get("heading") or "").split())
    h = h.rsplit("—", 1)[-1].strip()                          # "Period I.—division I.—thales to Anaxagoras": the section's own
    parts = [x for i, x in enumerate(h.split(", ")) if x and x not in h.split(", ")[:i]]   # "A, B, B": once each
    h = parts[-1] if parts and len(", ".join(parts)) > TITLE_MAX else ", ".join(parts)    # too long: the last, the section's own
    h = h[:1].upper() + h[1:]
    if h and all(w.lower() in known for w in re.findall(r"[A-Za-z]{3,}", h)):
        return cut_title(h)
    subject = cut_title(brief["fields"]["subject"])
    return subject[:1].upper() + subject[1:]


OPENING = re.compile(r"^(?:\s*(?:§+\s*\d+[a-z]?\.?|\(?\d{1,3}\.?\)|\d{1,3}\.(?=\s)|\(?[a-zα-ωß]{1,2}\)|[a-zα-ω]\.(?=\s)|[IVX]{1,5}\.(?=\s)"
                     r"|(?:Note|Addition|Remark)\.?[\s\-—–]*))+\s*")
CAPS_WORD = re.compile(r"^([A-Z])([A-Z’']+)(?=\s+[a-z])")
WHOLE_START = re.compile(r"^[\"“‘'(]?[A-Z]")              # his piece begins with a capital (a torn start: "the rest of it", ") treats")


MID_SECTION = re.compile(r"\s§+\s*\d+[a-z]?\.\s+")
CROSS_REF = re.compile(r"\s*\((?:see\s+)?(?:above,?\s+|below,?\s+)?§+\s*\d+[^()]{0,40}\)")
MID_LABEL = re.compile(r"\s+(?:Note|Addition|Remark)\s*\.\s*[-—–][\s\-—–]*")   # "... persons. Addition. — Since ..."
FOOT_MARK = re.compile(r"(?<=[A-Za-z.,;:])\(\d{1,4}\)")                         # "Mind(134)"
EDITORIAL = re.compile(r"§|Sub-Section|\b[A-Z]{4,}\s+SECTION\b|\bCHAPTER\s+[IVXL]+\b|\b[A-Z]{5,},\s+[A-Z]{5,}"
                       r"|\((?:supra|infra)\.?,?\s*pp?\.|\((?:Vol\.\s*I+\.,\s*)?pp?\.\s*\d+(?:,\s*\d+)*(?:\s+et seq\.)?\)"
                       r"|[.;:]\s+\d{1,3}\.\s+\(")   # what still refers to the book's own parts or pages: the passage is no row


def piece_text(text):
    """The passage as his piece: opening_cleaned, and without the editor's section heads and cross-references inside it
    ("... theory. § 62. According ...", "(see § 34)"), the labels of his remarks and additions ("Addition. —") and footnote marks
    ("Mind(134)"): a live essay has no sections to refer to."""
    t = FOOT_MARK.sub("", MID_LABEL.sub(" ", CROSS_REF.sub("", MID_SECTION.sub(" ", opening_cleaned(text)))))
    return re.sub(r"[ \t]{2,}", " ", t)


def opening_cleaned(text):
    """The passage as his piece: without the editor's marks at its head (a section's §, a number, a list letter, "Note. —",
    "Addition. —"), and with a first word in capitals (the printer's) in ordinary letters."""
    t = OPENING.sub("", text, count=1)
    t = CAPS_WORD.sub(lambda m: m.group(1) + m.group(2).lower(), t, count=1)
    return t if len(t.split()) >= 20 else text


def real_extra(kind, v, text, dic):
    """Whether a particular the brief lacks is one to add to the notes: it stands in his piece (text); a "name" that is an ordinary
    word (Meanwhile, Employing: capitalised at a sentence's head) or stands only inside a quotation (a German line) is not; a "title"
    that is his own text (an unclosed quote mark taken for an opening one) or a word or two of English in quotes is not; nor is
    anything over 25 words. A dictionary word is ordinary only where every use of it opens a sentence."""
    low = text.lower()
    if v.lower() not in low or len(v.split()) > 25:
        return False
    if kind == "names":
        import needle_passages
        at = [m.start() for m in re.finditer(re.escape(v), text)]
        if v.lower() in dic and at and all(needle_passages.sentence_start(text, i) for i in at):
            return False              # "Meanwhile" heads a sentence; Kant, Spinoza, Rome stand in the dictionary too but not only there
        spans = [m.span() for m in QUOTED.finditer(text) if len(m.group().split()) <= 25]
        if at and all(any(a <= i < b for a, b in spans) for i in at):
            return False
    if kind == "numbers" and not re.search(rf"(?<![\d§])(?<!§ )\b{re.escape(v)}\b", text):
        return False
    if kind == "titles" and shares_run(v, text):
        return False
    if kind == "titles" and len(word_list(v)) < 3 and all(w in dic for w in word_list(v)):
        return False                  # his own word in quotes ('Ego,', "Now"), not a title
    return True


def notes_of(b, text, dic=frozenset()):
    """The notes before him: the brief, and what the passage (as text, his piece) names that the brief does not (real_extra), so that
    the passage states nothing the material does not give (the symmetry rule)."""
    extra = [v for kind, v in (x.split(":", 1) for x in b["missing"]) if real_extra(kind, v, text, dic)]
    if not extra:
        return b["brief"]
    also = "Also in the material: " + "; ".join(extra)
    also += "" if re.search(r"[.!?][\"”’']*$", also) else "."
    head, sep, question = b["brief"].rpartition("The question: ")
    return f"{head}{also} {sep}{question}" if sep else f"{b['brief']} {also}"


def target_of(title, continues, text):
    return json.dumps({"title": title, "kind": "essay", "to": None, "continues": continues, "text": text}, ensure_ascii=False)


def post(url, body, timeout=120):
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


class Server:
    """The plain server's /apply-template and /tokenize: the prompt as the served writing call makes it, thinking off."""

    def __init__(self, url):
        self.url = url.rstrip("/")

    def prompt(self, messages):
        return post(self.url + "/apply-template", {"messages": messages, "chat_template_kwargs": {"enable_thinking": False}})["prompt"]

    def tokens(self, text):
        return len(post(self.url + "/tokenize", {"content": text, "add_special": False, "parse_special": True})["tokens"])


def plan_kinds(ids, bare, rng):
    """{passage id: kind}: "question" and "nothing" only for bare passages (no particulars: the question and the empty desk give no fact,
    so the passage may state none), in the ratio QUESTION_SHARE : NOTHING_SHARE of all rows, as far as the bare passages go; "notes"
    for the rest."""
    want_q, want_n = round(QUESTION_SHARE * len(ids)), round(NOTHING_SHARE * len(ids))
    pool = [i for i in ids if i in bare]
    rng.shuffle(pool)
    if len(pool) < want_q + want_n:
        want_q = round(len(pool) * QUESTION_SHARE / (QUESTION_SHARE + NOTHING_SHARE))
        want_n = len(pool) - want_q
    kinds = {i: "notes" for i in ids}
    kinds.update({i: "question" for i in pool[:want_q]})
    kinds.update({i: "nothing" for i in pool[want_q:want_q + want_n]})
    return kinds


def previous_of(pid, ps):
    """The passage numbered before this one in the same chapter (the same book and the same heading, not empty), or None. The
    numbers count the passages the shelf's judge kept, so a damaged passage it dropped may lie between the two."""
    src, n = pid.rsplit(":", 1)
    q = ps.get(f"{src}:{int(n) - 1}")
    p = ps[pid]
    return q if q and p.get("heading") and q.get("heading") == p["heading"] else None


def fitted_notes(p, b, text, dic):
    """(notes, lines left out): the notes (notes_of) whole within NOTES_CHARS, so that render_sitting never cuts them and their
    question. Over it, the facts go from the last, then the others down to one; what the passage names and the shorter brief no
    longer holds is added again (missing_particulars). (None, 0) if even that is too long."""
    d = b["fields"]
    others, facts = list(d["others"]), list(d["facts"])
    while True:
        brief = compose(dict(d, others=others, facts=facts))
        notes = notes_of(dict(b, brief=brief, missing=missing_particulars(p, brief)), text, dic)
        if len(notes) <= NOTES_CHARS:
            return notes, len(d["others"]) + len(d["facts"]) - len(others) - len(facts)
        if facts:
            facts.pop()
        elif len(others) > 1:
            others.pop()
        else:
            return None, 0


def question_of(b):
    """The reader's question a "question" row puts before him: the brief's open question when the reader's begins "Why"."""
    return b["open_question"] if b["question_leads"] else b["question"]


def thought_of(b, kind, pid):
    """What he was thinking as he sat down: the brief's "why", unless it states his answer (WHY_STATES); then, by the row's kind and
    never repeating what the sitting shows: a reader's question that stays with him (question rows), the reader's question or the
    question his notes end in (notes rows), the brief's open question (an empty desk). The wording varies by the passage's id."""
    if not b["why_states"]:
        return b["why"]
    h = int(hashlib.sha256(pid.encode()).hexdigest(), 16)
    if kind == "question":
        return ASKED[h % len(ASKED)]
    if kind == "notes":
        if b["question_leads"] or b["question"] == b["open_question"]:
            return NOTES_Q[h % len(NOTES_Q)]
        return ASKING[h % len(ASKING)] + b["question"]
    if LEADING.match(b["open_question"]):
        return EMPTY[h % len(EMPTY)] if b["question_leads"] else ASKING[h % len(ASKING)] + b["question"]
    return ASKING[h % len(ASKING)] + b["open_question"]


def build_rows(passages, briefs, server, unknown_max, seed=SEED, held=HELD, seq=SEQ, served_system=None, briefed_texts=None):
    """(train, heldout, report). One row a usable passage of at most MAX_WORDS words with a kept brief (no problem; the brief made from
    this very text). Its prompt is the served writing call, system and user, through the server's chat template with thinking off; the
    user message is world.contract.render_sitting(when, place, why, material, manuscript) with:
      when, place: a day of October or November 2026 between 07:00 and 21:50, one of his places, by the seed;
      thought: the brief's "why", or in its place, when it states his answer, a line by the row's kind (thought_of);
      material: the notes (fitted_notes) as "Your notes"; for "question" rows the reader's question; for "nothing" rows none;
      manuscript: for about MANUSCRIPT_SHARE of the rows whose passage has at most TAIL_WORDS words and a previous passage in the same
        chapter that is not held out: that passage, under the chapter's title; the row then continues it, under the same title.
    The target is the writing call's JSON (WRITE_SCHEMA's order): the title (title_of), "essay", null, continues, and the passage.
    A row longer than seq - SEQ_MARGIN tokens (the server's count of prompt + target + the end token) is dropped, never cut; so is one
    whose notes pass NOTES_CHARS (render_sitting would cut them, and with them the question)."""
    from world import contract
    rng = random.Random(seed)
    ps = {p["id"]: p for p in passages}
    dic = frozenset(dictionary_words())
    known = set(dic)
    counts = {}
    for p in passages:
        for w in re.findall(r"[a-z]{3,}", p["text"].lower()):
            counts[w] = counts.get(w, 0) + 1
    known |= {w for w, c in counts.items() if c >= READ_WORD}
    report = {"passages": len(passages), "briefs": len(briefs), "dropped": {}}

    def drop(why):
        report["dropped"][why] = report["dropped"].get(why, 0) + 1

    bs = {}
    for b in briefs:
        p = ps.get(b["id"])
        if p is None:
            drop("brief without passage")
        elif b["problems"]:
            drop("brief problem")
        elif briefed_texts is not None and briefed_texts.get(b["id"]) != p["text"]:
            drop("passage changed since its brief")
        elif not usable(p, unknown_max):
            drop("passage not usable")
        elif p["words"] > MAX_WORDS:
            drop("passage over the words")
        elif not WHOLE_START.match(piece_text(p["text"])):
            drop("passage starts torn")
        elif EDITORIAL.search(piece_text(p["text"])):
            drop("passage refers to a section")     # "as stated in § 3", "(p. 370)", "CHAPTER III": a live essay has none
        else:
            bs[b["id"]] = b
    ids = sorted(bs)
    rng.shuffle(ids)
    held_ids = set(ids[:held])
    kinds = plan_kinds(ids, {i for i in ids if ps[i]["bare"]}, rng)
    def tail_from(i):                 # a tail only from a passage that is itself a row (usable, not excluded, briefed) and not held out
        q = previous_of(i, ps)
        return q is not None and q["id"] in bs and q["id"] not in held_ids
    tail_ok = [i for i in ids if kinds[i] == "notes" and ps[i]["words"] <= TAIL_WORDS and tail_from(i)]
    rng.shuffle(tail_ok)
    with_tail = set(tail_ok[:round(MANUSCRIPT_SHARE * len(ids))])
    system = served_system if served_system is not None else served()
    train, heldout = [], []
    for pid in sorted(ids):
        p, b = ps[pid], bs[pid]
        kind = kinds[pid]
        title = title_of(p, b, known)
        manuscript = None
        if pid in with_tail:
            prev = previous_of(pid, ps)
            title = title_of(prev, bs[prev["id"]], known)
            manuscript = {"title": title, "text": piece_text(prev["text"])}
        text = piece_text(p["text"])
        if kind == "notes":
            notes, cut = fitted_notes(p, b, text, dic)
            if notes is None:
                drop("notes over the characters")
                continue
            material = {"source": NOTES, "title": None, "text": notes}
        else:
            cut = 0
            material = {"source": QUESTION_SOURCE, "title": None, "text": question_of(b)} if kind == "question" else None
        day = FIRST_DAY + timedelta(days=rng.randrange(DAYS))
        when = datetime(day.year, day.month, day.day, rng.randrange(7, 22), rng.choice((0, 10, 20, 30, 40, 50)))
        place = rng.choice(PLACE_SHORTS)
        why = thought_of(b, kind, pid)
        user = contract.render_sitting(when, place, why, material, manuscript)
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        prompt = server.prompt(messages)
        target = target_of(title, manuscript is not None, text)
        n = server.tokens(prompt) + server.tokens(target) + 1
        if n > seq - SEQ_MARGIN:
            drop("over the sequence")
            continue
        if n > PROVEN_TOKENS:
            drop("over the proven length")    # the card's memory is proven only up to the longest row it has trained on
            continue
        row = {"id": f"t6a|{pid}", "prompt": prompt, "target": target, "kind": kind + ("+manuscript" if manuscript else ""),
               "tokens": n, "passage": text, "messages": messages, "thought_replaced": why != b["why"], "notes_cut": cut,
               "scan_words": len(p.get("unknown") or [])}
        (heldout if pid in held_ids else train).append(row)
    report["thoughts_replaced"] = sum(r["thought_replaced"] for r in train + heldout)
    report["questions_opened"] = sum(r["kind"] == "question" and bs[r["id"].split("|", 1)[1]]["question_leads"]
                                     and not LEADING.match(question_of(bs[r["id"].split("|", 1)[1]])) for r in train + heldout)
    report["notes_shortened"] = sum(r["notes_cut"] > 0 for r in train + heldout)
    report["rows_with_scan_words"] = sum(r["scan_words"] > 0 for r in train + heldout)   # 1 or 2 words the dictionary lacks (UNKNOWN_MAX)
    report.update(train=len(train), heldout=len(heldout), kinds={k: sum(r["kind"] == k for r in train + heldout)
                                                                for k in sorted({r["kind"] for r in train + heldout})},
                  tokens_max=max((r["tokens"] for r in train + heldout), default=0),
                  words=sum(ps[r["id"].split("|", 1)[1]]["words"] for r in train))
    return train, heldout, report


def dictionary_words():
    import needle_passages
    return needle_passages.dictionary()


def served():
    """The writing call's system message, as the engine serves it (tests/test_soul_write.py SERVED)."""
    from world.task_prompt import CONTRACTS
    return (REPO / "mind/soul-write.md").read_text(encoding="utf-8").rstrip() + "\n\n## This call\n\n" + CONTRACTS["writing"] + "\n"


def briefed(requests):
    """{passage id: the passage text its brief was made from}, read back from the brief requests."""
    out = {}
    for f in requests:
        for r in rows(f):
            user = r["messages"][1]["content"]
            out[r["id"].split("|", 1)[1]] = user.split("Passage:\n", 1)[1]
    return out


def cmd_rows(passages, briefs, requests, out, server_url, unknown_max=None):
    import needle_passages
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    um = needle_passages.UNKNOWN_MAX if unknown_max is None else unknown_max
    train, heldout, report = build_rows(rows(passages), rows(briefs), Server(server_url), um, briefed_texts=briefed(requests))
    sys_text = served()
    report.update(seq=SEQ, proven_tokens=PROVEN_TOKENS, seed=SEED, unknown_max=um, template_server=server_url,
                  system_sha256=hashlib.sha256(sys_text.encode("utf-8")).hexdigest(),
                  inputs={str(Path(x)): hashlib.sha256(Path(x).read_bytes()).hexdigest() for x in [passages, briefs, *requests]},
                  TRAIN=put(out / "TRAIN.jsonl", train), HELDOUT=put(out / "HELDOUT.jsonl", heldout))
    (out / "ROWS.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("briefs")
    b.add_argument("--passages", required=True)
    b.add_argument("--out", required=True)
    b.add_argument("--streams", type=int, default=3)
    c = sub.add_parser("check")
    c.add_argument("--passages", required=True)
    c.add_argument("--replies", nargs="+", required=True)
    c.add_argument("--out", required=True)
    w = sub.add_parser("rows")
    w.add_argument("--passages", required=True)
    w.add_argument("--briefs", required=True)
    w.add_argument("--requests", nargs="+", required=True, help="the brief requests, to check each passage is the text its brief read")
    w.add_argument("--out", required=True)
    w.add_argument("--template-server", required=True, help="the plain server whose /apply-template and /tokenize make the prompt")
    a = ap.parse_args(argv)
    if a.cmd == "briefs":
        print(json.dumps(cmd_briefs(a.passages, a.out, a.streams)))
    elif a.cmd == "check":
        print(json.dumps(cmd_check(a.passages, a.replies, a.out)))
    elif a.cmd == "rows":
        print(json.dumps(cmd_rows(a.passages, a.briefs, a.requests, a.out, a.template_server), ensure_ascii=False))


if __name__ == "__main__":
    main()
