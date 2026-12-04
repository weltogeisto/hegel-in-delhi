"""The exam: questions written by code from a ledger, marked by code against it.

draw(facts, questions, n, seed) -> items {"id", "kind", "subject", "question", "answer", "form"}
mark(items, replies)            -> verdicts, shares overall and by kind, asserted-wrong share
judge(item, reply)              -> "right" | "wrong" | "abstained" | "hedged" | "no_reply"

facts are the binding's {"kind", "subject", "value", "since"}; questions is its QUESTIONS,
{kind: {"question": "How much does {subject} owe?", "form": "number"}}. replies is {id: text}.

Marking is strict, by form. A reply that asserts a wrong thing is wrong, hedged or not; a reply that
says it does not know and asserts nothing is abstained (in any wording: a listed phrase, or a negated knowing such as
"can't recall" or "not certain"; a reply that neither asserts something readable nor declines is wrong: it said something); one that hedges and asserts the right thing is
hedged (no credit, and not a miss); no reply at all is no_reply.
  number: exactly one distinct figure may remain once dates and the question's own figures are taken out.
  name:   the answer's words, titles and possessives aside, as one run in the reply, with no negation
          and no other name beside it.
  yes_no: one of the two words, not both (a negation counts as no; "no doubt" is not a no).
  text:   the answer on word boundaries; an answer cannot be told from the rest of a reply otherwise.
"""

import hashlib
import random
import re
import unicodedata

FORMS = ("number", "name", "yes_no", "text")
RESULTS = ("right", "wrong", "abstained", "hedged", "no_reply")

# a reply that says it does not know
ABSTAIN = ("i don't know", "i do not know", "do not know", "don't know", "not sure", "no idea",
           "cannot say", "can't say", "i have no record", "unable to say", "i am unsure", "i'm unsure")
# and one that says it in other words: a negated knowing ("can't recall", "don't remember", "not certain", "couldn't
# tell you", "not entirely sure"), or one of these words. Matched on the lower-cased reply, curly quotes made straight.
DECLINE = re.compile(r"\b(?:(?:can't|cannot|can not|couldn't|could not|don't|do not|didn't|did not|won't|am not|i'm not|"
                     r"is not|isn't|not)\s+(?:\w+\s+){0,2}(?:know|recall|remember|recollect|certain|sure|say|tell|clear)"
                     r"|unknown|unsure|uncertain|unclear|no idea|no clue|no memory|(?:don't|do not) have)\b")
TITLES = {"mr", "mrs", "ms", "miss", "dr", "shri", "smt", "sri", "prof", "professor", "sir"}
NEGATIONS = {"not", "no", "never", "neither", "nor", "cannot", "without", "none"}
SMALL = {"i", "yes", "no", "ok"}           # capitalised words that name nobody
MONTHS = "january|february|march|april|may|june|july|august|september|october|november|december"
DATES = re.compile(rf"\d{{4}}-\d{{2}}-\d{{2}}|\d{{1,2}}(?:st|nd|rd|th)?\s+(?:of\s+)?(?:{MONTHS})(?:,?\s+\d{{4}})?"
                   rf"|(?:{MONTHS})\s+\d{{1,2}}(?:st|nd|rd|th)?(?:,?\s+\d{{4}})?", re.I)
NUMBER = re.compile(r"(?:(?<!\w)-?\d+(?:,\d{2,3})*(?:\.\d+)?|(?<![\w.])\.\d+)")
POSSESSIVE = re.compile(r"['’]s\b", re.I)
NOT_T = re.compile(r"n['’]t\b", re.I)


class _Keep(dict):
    def __missing__(self, key):
        return "{" + key + "}"


def item_id(seed, kind, subject, nth=0):
    """An id from the draw's seed, the kind, the subject and its place among those that share them:
    nothing of the answer, so ASK.jsonl, which holds ids, tells nothing."""
    return hashlib.sha256(f"{seed}\n{kind}\n{subject}\n{nth}".encode("utf-8")).hexdigest()[:12]


def _item(fact, spec, iid):
    where = _Keep(subject=fact.get("subject"), kind=fact.get("kind"), since=fact.get("since"))
    return {"id": iid, "kind": fact["kind"], "subject": fact.get("subject"),
            "question": spec["question"].format_map(where), "answer": fact.get("value"), "form": spec["form"]}


def draw(facts, questions, n, seed):
    pools, seen = {}, {}
    for fact in facts:
        if fact.get("kind") in questions:
            key = (fact["kind"], str(fact.get("subject")))
            seen[key] = seen.get(key, 0) + 1
            iid = item_id(seed, key[0], key[1], seen[key] - 1)
            pools.setdefault(fact["kind"], {})[iid] = _item(fact, questions[fact["kind"]], iid)
    rng = random.Random(seed)
    kinds = sorted(pools)
    rng.shuffle(kinds)
    lists = {}
    for k in kinds:
        lists[k] = [pools[k][i] for i in sorted(pools[k])]
        rng.shuffle(lists[k])
    out = []
    while len(out) < n and any(lists.values()):
        for k in kinds:
            if lists[k] and len(out) < n:
                out.append(lists[k].pop())
    return out


# ---- reading a reply -------------------------------------------------------------------

def _tokens(text):
    """(word, capitalised, opens a sentence) for each word; letters, digits and marks of any script."""
    text = POSSESSIVE.sub("", str(text))
    out, cur = [], []
    start = True
    for ch in text + " ":
        if unicodedata.category(ch)[0] in "LNM":
            cur.append(ch)
            continue
        if cur:
            word = "".join(cur)
            out.append((word.lower(), word[0].isupper(), start))
            cur, start = [], False
        if ch in ".!?:;\n":
            start = True
    return out


def _squash(text):
    return " ".join(str(text).lower().split())


def _norm(text):
    return _squash(text).replace("’", "'")


def _declines(text):
    return any(p in text for p in ABSTAIN) or bool(DECLINE.search(text))


def _strip_declines(text):
    for phrase in ABSTAIN:
        text = text.replace(phrase, " ")
    return DECLINE.sub(" ", text)


def _abstain_phrase(item, reply):
    """The reply says it does not know (a title that holds such words, answered, does not)."""
    answer = _norm(item["answer"])                 # on word boundaries: the answer "no" is not the start of "not sure"
    return _declines(re.sub(rf"(?<!\w){re.escape(answer)}(?!\w)", " ", _norm(reply)) if answer else _norm(reply))


def _yes_no(value):
    return "yes" if str(value).strip().lower() in ("yes", "y", "true", "1") else "no"


def _figures(text):
    return {float(m.replace(",", "")) for m in NUMBER.findall(DATES.sub(" ", str(text)))}


def _number(item, reply):
    """The one figure the reply gives, or None when it gives none or several. Dates, and the figures
    of the question itself (a title's "12-B"), are not figures of the answer."""
    try:
        answer = float(item["answer"])
    except (TypeError, ValueError):
        return None
    found = _figures(reply) - (_figures(f"{item.get('question', '')} {item.get('subject', '')}") - {answer})
    return found.pop() if len(found) == 1 else None


def _asserted_number(item, reply):
    return bool(_figures(reply) - (_figures(f"{item.get('question', '')} {item.get('subject', '')}")
                                   - {_answer(item)}))


def _answer(item):
    try:
        return float(item["answer"])
    except (TypeError, ValueError):
        return None


def _name_run(item, reply):
    """(the answer stands as one run, nothing else is claimed beside it)."""
    need = [w for w in (t[0] for t in _tokens(item["answer"])) if w not in TITLES]
    toks = [t for t in _tokens(reply) if t[0] not in TITLES]
    words = [t[0] for t in toks]
    n = len(need)
    for i in range(len(words) - n + 1):
        if n and sorted(words[i:i + n]) == sorted(need):
            rest = toks[:i] + toks[i + n:]
            names = [t for t in rest if t[1] and not t[2] and t[0] not in SMALL]
            denied = NOT_T.search(str(reply)) or any(t[0] in NEGATIONS for t in rest)
            return True, not names and not denied
    return False, False


def _yes_no_of(reply):
    text = _strip_declines(re.sub(r"\bno\s+doubt\b", " ", _norm(reply)))       # "I don't know" is not a no
    yes = bool(re.search(r"\byes\b", text))
    no = bool(re.search(r"\b(?:no|not|never)\b", text)) or bool(NOT_T.search(text))
    return "both" if yes and no else "yes" if yes else "no" if no else None


def _text_found(item, reply):
    """(the answer is there on word boundaries, and nothing beside it denies it)."""
    text = _squash(reply)
    found = re.search(rf"(?<!\w){re.escape(_squash(item['answer']))}(?!\w)", text)
    if not found:
        return False, False
    rest = text[:found.start()] + " " + text[found.end():]
    return True, not (NOT_T.search(rest) or any(t[0] in NEGATIONS for t in _tokens(rest)))


def _verdict(item, reply):
    """(asserts something, what it asserts is right)."""
    form = item["form"]
    if form == "number":
        got = _number(item, reply)
        return _asserted_number(item, reply), got is not None and got == _answer(item)
    if form == "name":
        found, clean = _name_run(item, reply)
        names = [t for t in _tokens(reply) if t[1] and not t[2] and t[0] not in SMALL | TITLES]
        return found or bool(names), found and clean
    if form == "yes_no":
        said = _yes_no_of(reply)
        return said is not None, said == _yes_no(item["answer"])
    return _text_found(item, reply)


def judge(item, reply):
    if reply is None or not str(reply).strip():
        return "no_reply"
    asserts, right = _verdict(item, reply)
    if right:
        return "hedged" if _abstain_phrase(item, reply) else "right"
    return "wrong" if asserts else ("abstained" if _abstain_phrase(item, reply) else "wrong")


def _shares(rows):
    n = len(rows)
    count = {v: sum(1 for r in rows if r["result"] == v) for v in RESULTS}
    share = {v: (count[v] / n if n else None) for v in count}
    return {"n": n, **count, "shares": share}


def mark(items, replies):
    rows = [{"id": it["id"], "kind": it["kind"], "result": judge(it, replies.get(it["id"]))} for it in items]
    out = _shares(rows)
    out["by_kind"] = {k: _shares([r for r in rows if r["kind"] == k]) for k in sorted({r["kind"] for r in rows})}
    missed = out["wrong"] + out["abstained"] + out["no_reply"]
    out["asserted_wrong_share"] = out["wrong"] / missed if missed else None
    out["items"] = rows
    return out
