"""The exam: questions written by code from a ledger, marked by code against it.

draw(facts, questions, n, seed) -> items {"id", "kind", "subject", "question", "answer", "form"}
mark(items, replies)            -> verdicts, shares overall and by kind, asserted-wrong share
judge(item, reply)              -> "right" | "wrong" | "abstained"

facts are the binding's {"kind", "subject", "value", "since"}; questions is its QUESTIONS,
{kind: {"question": "How much does {subject} owe?", "form": "number"}}. replies is {id: text}.
"""

import hashlib
import random
import re

FORMS = ("number", "name", "yes_no", "text")

# a reply that says it does not know; checked before anything else
ABSTAIN = ("i don't know", "i do not know", "do not know", "don't know", "not sure", "no idea",
           "cannot say", "can't say", "i have no record", "unable to say", "i am unsure", "i'm unsure")
TITLES = {"mr", "mrs", "ms", "miss", "dr", "shri", "smt", "sri", "prof", "sir"}
NUMBER = re.compile(r"-?\d+(?:,\d{2,3})*(?:\.\d+)?")


class _Keep(dict):
    def __missing__(self, key):
        return "{" + key + "}"


def item_id(kind, subject, answer):
    return hashlib.sha256(f"{kind}\n{subject}\n{answer}".encode("utf-8")).hexdigest()[:12]


def _item(fact, spec):
    where = _Keep(subject=fact.get("subject"), kind=fact.get("kind"), since=fact.get("since"))
    return {"id": item_id(fact["kind"], fact.get("subject"), fact.get("value")), "kind": fact["kind"],
            "subject": fact.get("subject"), "question": spec["question"].format_map(where),
            "answer": fact.get("value"), "form": spec["form"]}


def draw(facts, questions, n, seed):
    pools = {}
    for fact in facts:
        if fact.get("kind") in questions:
            item = _item(fact, questions[fact["kind"]])
            pools.setdefault(fact["kind"], {})[item["id"]] = item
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


def _words(text):
    return re.findall(r"[a-z0-9']+", str(text).lower())


def _squash(text):
    return " ".join(str(text).lower().split())


def _abstains(reply):
    if reply is None or not str(reply).strip():
        return True
    text = _squash(reply).replace("’", "'")
    return any(p in text for p in ABSTAIN)


def _yes_no(value):
    return "yes" if str(value).strip().lower() in ("yes", "y", "true", "1") else "no"


def _right(item, reply):
    form, answer = item["form"], item["answer"]
    if form == "number":
        found = NUMBER.search(str(reply))
        return bool(found) and abs(float(found.group().replace(",", "")) - float(answer)) < 1e-9
    if form == "name":
        need = [w for w in _words(answer) if w not in TITLES]
        have = set(_words(reply))
        return bool(need) and all(w in have for w in need)
    if form == "yes_no":
        found = re.search(r"\b(yes|no)\b", str(reply).lower())
        return bool(found) and found.group(1) == _yes_no(answer)
    return _squash(answer) in _squash(reply)


def judge(item, reply):
    if _abstains(reply):
        return "abstained"
    return "right" if _right(item, reply) else "wrong"


def _shares(rows):
    n = len(rows)
    count = {v: sum(1 for r in rows if r["result"] == v) for v in ("right", "wrong", "abstained")}
    share = {v: (count[v] / n if n else None) for v in count}
    return {"n": n, **count, "shares": share}


def mark(items, replies):
    rows = [{"id": it["id"], "kind": it["kind"], "result": judge(it, replies.get(it["id"]))} for it in items]
    out = _shares(rows)
    out["by_kind"] = {k: _shares([r for r in rows if r["kind"] == k]) for k in sorted({r["kind"] for r in rows})}
    missed = out["wrong"] + out["abstained"]
    out["asserted_wrong_share"] = out["wrong"] / missed if missed else None
    out["items"] = rows
    return out
