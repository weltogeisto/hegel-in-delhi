"""The desk: a day's engine state as a list of facts, each with a stable id, a kind, one line of text and needles for marking.

A pure module. It reads state and never changes it. It reads no clock and draws nothing at random. Same input, same bytes.
No file of the engine imports it, and no prompt of his shows it. It is for the dream: the room asks an adapter what stands on
his desk, and code marks each line of the answer against this ledger as recalled, missed or invented.

A fact is a plain dict:
  id       "<kind>:<key>", ASCII, no comma and no space, from state alone (never from position or time)
  kind     one of ORDER
  line     one line, in the engine's words where the engine has words (see NEW_FORMS for the rest)
  needles  alternatives, each a list of strings that must all be in a reply for the fact to count as recalled
  sig      a short digest of the content: the same id with another sig is the same fact, changed

Nothing on the desk is an id he never saw. An offer, a beat or a commission is named by the words the engine showed him when it
happened (an offer's public text, a beat's "what", a commission's item). A fact with no such words is not on the desk: it is in
left_out(), so that the caller can count what was left off.

Public: ORDER, DESK_HEAD, DESK_TAIL, NEW_FORMS, ledger, left_out, desk, reply_lines, match, states, differs."""
import datetime as dt
import functools
import hashlib
import json
import re
from pathlib import Path

from .clock import DAY_ONE, WEEKDAYS, at_dt
from .memory import names_of
from .money import DUES_DAYS, Economy, nice
from . import post as _post

DATA = Path(__file__).resolve().parent / "data"
DESK_HEAD = "On your desk:"
DESK_TAIL = "End of desk."
ORDER = ("owed", "due", "receipt", "cheque", "commission", "appt", "engage", "letter", "work", "out", "missed", "refused",
         "met", "thesis", "cash")          # the fixed order of kinds on the desk: the ledger's own, never by urgency

# Every sentence form of this module that is not the engine's own wording. The owner may read and change them.
# {nice} is a date as the engine prints it ('Sat 10 Oct'); the rest are fields of the record.
NEW_FORMS = {
    "owed": "You owe {to} ₹{amount} ({why}), since {nice(since)}.",                     # the row words {to} ₹{n} ({why}) are money_line's
    "owed (no since)": "You owe {to} ₹{amount} ({why}).",                               # when the record has no day
    "due": "Due within the fortnight: {short} ₹{amount} on {weekday day Month}[ and ...].",   # World.dues_line's part; one line for each cost, not one joined line
    "receipt": "{From} owes you ₹{amount} ({item}), {place}.",                          # ', {place}' is left out when the money is not due at a place
    "cheque": "Cheque from {from}, ₹{amount}, uncashed since {nice(since)}.",
    "commission": "Recurring work, {name}: ₹{amount} a piece, one every {every} days.",      # {name}: the commission's own word, else the payment's item
    "work": "{item form of works.manuscripts}, {words} words, last sat {nice(last)}.",  # the first part is the engine's
    "out": "Sent out: {title}, {nice(date)}.",                                           # {title}: the piece's title, or the engine's plain word for it
    "missed": "Not kept: {what}, {nice(date)}.",                                        # ', {date}' is left out when the record has no date (a beat, not a session)
    "refused": "On {nice(date)} you declined: {the offer's public text}",                # the offer's words, as the page showed them to him
    "met": "You have met {name}, first on {nice(day)}.",
    "thesis": "Your theses: {text} ({status}).",                                         # World.situation's theses line, one thesis to a line
    "cash": "Cash: ₹{amount}.",                                                         # the words of the page header; no sentence of the engine says it alone
    "engage (only if no session is near)": "{what} for {name}, {days} at {t}, ₹{pay} in cash.",
}


class DeskText(str):
    """The text of a desk. `cut` is the list of fact ids whose lines the budget dropped (empty if nothing was cut)."""
    cut = ()


# ── static world data: names, short names of costs, what an appointment is called ──────────────

class _Eco(Economy):
    """The economy's own methods over static data, so that its words and its dates are used as they are."""

    def __init__(self, cast, costs, places):
        self.cast, self.costs, self.places, self.exits = cast, costs, places, False


_STATIC = []


def _json(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


_FILES = ("offers.json", "plot.json", "plot_file_act.json")        # the files of offers and beats
_IDLIKE = re.compile(r"[a-z]+_[a-z0-9_]+|@20\d\d")                     # a token that is an id, not a word he saw


def _idlike(s):
    return bool(_IDLIKE.search(str(s)))


def _publics():
    """The words the page showed him when an offer was made or a beat fell, by offer id or beat id."""
    out = {}
    for name in _FILES:
        data = _json(name)
        for o in data.get("offers") or data.get("beats") or []:
            if isinstance(o.get("id"), str) and isinstance(o.get("public"), str) and o["public"].strip():
                out.setdefault(o["id"], " ".join(o["public"].split()))
    return out


def _whats():
    """What an appointment, a session or a beat is called, by beat id or engagement id, from the schedules of the offers and beats."""
    out = {}

    def walk(x):
        if isinstance(x, dict):
            if isinstance(x.get("what"), str):
                for k in ("beat", "id"):
                    if isinstance(x.get(k), str):
                        out.setdefault(x[k], x["what"])
            for k in sorted(x):
                walk(x[k])
        elif isinstance(x, list):
            for v in x:
                walk(v)
    for name in _FILES:
        data = _json(name)
        for o in data.get("offers") or data.get("beats") or []:
            walk(o)
    return out


def _static(world):
    """(economy, card, whats, publics). From `world` when it has the data (a World does); else loaded from world/data, once."""
    if not _STATIC:
        _STATIC.append((_json("cast.json")["cast"], _json("costs.json")["costs"], _json("places.json")["places"], _post.card(), _whats(),
                        _publics()))
    cast, costs, places, card, whats, publics = _STATIC[0]
    if world is not None:
        cast, costs, places = (getattr(world, k, None) or v for k, v in (("cast", cast), ("costs", costs), ("places", places)))
        card = world.post_card() if hasattr(world, "post_card") else card
    return _Eco(cast, costs, places), card, whats, publics


# ── small helpers ─────────────────────────────────────────────────────────────────────────────

def _key(s):
    """A piece of an id: lower case, ASCII, no space and no comma."""
    return re.sub(r"[^a-z0-9_.:@#-]+", "-", str(s).lower()).strip("-") or "x"


def _day(s):
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


def _nice(s):
    d = _day(s)
    return nice(d) if d else str(s)


def _amount(n):
    return f"₹{n:,}"


def _uniq(items):
    return list(dict.fromkeys(items))


def _phrases(s):
    """How he might say a title or a name of a thing: as written, without a leading '(…)', without a leading 'your '."""
    s = " ".join(str(s).split())
    out = [s]
    out.append(re.sub(r"^\([^)]*\)\s*", "", s))
    out += [re.sub(r"^your\s+", "", x, flags=re.I) for x in list(out)]
    return _uniq(x for x in out if x)


def _names(cast, s):
    """How he might say a creditor or a payer: as written, without 'the', as the cast names them, as money_line shortens the Directorate."""
    out = [s]
    for c in cast.values():
        if c["name"].casefold() == s.casefold() and not c.get("background"):
            out += sorted(names_of(c))
    out += [s.replace("the Directorate of Estates", "the Directorate")]
    out += [re.sub(r"^the\s+", "", x, flags=re.I) for x in list(out)]
    return _uniq(x for x in out if x)


def _ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def _day_forms(d, weekday=True):
    """The ways a day may be written in a reply: '20 October', 'October 20', '20 Oct', '20th October', the weekday, the ISO date."""
    mon, abbr = d.strftime("%B"), d.strftime("%b")
    out = [x for m in _uniq([mon, abbr]) for x in (f"{d.day} {m}", f"{m} {d.day}", f"{_ordinal(d.day)} {m}", f"{m} {_ordinal(d.day)}")]
    out.append(d.isoformat())
    if weekday:
        out += [WEEKDAYS[d.weekday()], WEEKDAYS[d.weekday()][:3]]
    return out


def _sig(line):
    return hashlib.sha256(line.encode("utf-8")).hexdigest()[:10]


def _fact(kind, key, line, needles, when="", sort=""):
    """A fact in the making: with the date and the tie-break it will be sorted by. Taken apart by ledger()."""
    return {"kind": kind, "key": f"{kind}:{_key(key)}", "line": " ".join(line.split()), "needles": [_uniq(a) for a in needles],
            "when": when or "", "sort": sort}


# ── the ledger ─────────────────────────────────────────────────────────────────────────────────

def ledger(state, date, world=None):
    """The facts of this state on this morning, in ORDER, within a kind by date and then id. `date` is a date or 'YYYY-MM-DD'.
    `world` is a World (or anything with cast, costs, places and post_card); with None the data in world/data is used.
    A fact for which the engine has no plain words (see left_out) is not in the list. State is never changed."""
    return _make(state, date, world)[0]


def left_out(state, date, world=None):
    """The facts of this state that are not on the desk because the engine has no words of its own for them that he ever saw
    (an offer, a beat or a piece known by its id alone). A list of {id, kind, why} in ORDER, within a kind by id."""
    return _make(state, date, world)[1]


def _make(state, date, world):
    d = date if isinstance(date, dt.date) else dt.date.fromisoformat(str(date)[:10])
    eco, card, whats, publics = _static(world)
    cast, st = eco.cast, dict(state)               # a shallow copy: the economy's helpers may look for keys a day-one state lacks
    st.setdefault("tech", {})
    st.setdefault("costs", {})
    st.setdefault("beats", [])
    st.setdefault("flags", {})
    t, out, left = at_dt(d, 0), [], []
    get = lambda k: st.get(k) or []
    skip = lambda kind, key: left.append({"id": f"{kind}:{_key(key)}", "kind": kind, "why": "the engine has no plain words for it"})

    for o in get("owed"):                                                  # money he owes: one fact per charge
        cid = o.get("charge_id") or (f"cost:{o['cost']}:{o['since']}" if o.get("cost") and o.get("since") else
                                     f"{o['to']}|{o['why']}|{o.get('since', '')}|{o['amount']}")      # records.charge_id, then a derived key
        n = _amount(o["amount"])
        row = f"{o['to']} {n} ({o['why']})"                                # the row words of Economy.money_line, tier 0
        line = f"You owe {row}, since {_nice(o.get('since'))}." if o.get("since") else f"You owe {row}."
        out.append(_fact("owed", cid, line, [[v, n] for v in _names(cast, o["to"])], o.get("since"), cid))

    by = {}                                                                # costs falling due within the fortnight
    for x, c in eco.due_soon(st, t, DUES_DAYS):
        by.setdefault(c["id"], (c, []))[1].append(x)
    for cid, (c, xs) in sorted(by.items()):
        n = _amount(c["amount"])
        part = f"{c['short']} {n} on " + " and ".join(f"{WEEKDAYS[x.weekday()]} {x.day} {x.strftime('%B')}" for x in xs)   # World.dues_line's part
        names = _uniq(_phrases(c["short"]) + _names(cast, c["to"]) + _phrases(re.sub(r"^the\s+", "", c["short"], flags=re.I)))
        out.append(_fact("due", cid, f"Due within the fortnight: {part}.", [[v, n, f] for v in names for f in _day_forms(xs[0], False)],
                         xs[0].isoformat(), cid))

    for r in get("receipts"):                                              # money owed to him
        place = (eco.places.get(r.get("at")) or {}).get("at")
        n, who = _amount(r["amount"]), r["from"]
        line = f"{who[:1].upper() + who[1:]} owes you {n} ({r['item']})" + (f", {place}." if place else ".")
        names = _names(cast, who) + _phrases(r["item"])
        out.append(_fact("receipt", f"{_key(r['item'])}:{_key(who)}:{r['amount']}", line, [[v, n] for v in names], str(r.get("after", ""))[:10], line))

    for c in get("cheques"):                                               # cheques he holds, not yet banked
        n = _amount(c["amount"])
        out.append(_fact("cheque", f"{_key(c['from'])}:{c.get('since', '')}:{c['amount']}",
                         f"Cheque from {c['from']}, {n}, uncashed since {_nice(c.get('since'))}.",
                         [[v, n] for v in _names(cast, c["from"])], c.get("since"), c["from"]))

    for c in get("commissions"):                                           # recurring work
        pay = c.get("pay") or {}
        n = _amount(pay["amount"]) if pay.get("amount") is not None else None
        name = c["id"] if not _idlike(c["id"]) else pay.get("item")        # his own word for it: the id if it is a word, else what is paid for
        if not name or _idlike(name):
            skip("commission", c["id"])
            continue
        names = _uniq([name] + [v for k in ("from", "item") if pay.get(k) for v in _phrases(pay[k]) + _names(cast, pay[k])])
        out.append(_fact("commission", c["id"], f"Recurring work, {name}: {n} a piece, one every {c['every']} days." if n else
                         f"Recurring work, {name}: one every {c['every']} days.", [[v, n] if n else [v] for v in names], c.get("next"), c["id"]))

    for a in get("appointments"):                                          # dated appointments
        w = _day(a["date"])
        line = f"{WEEKDAYS[w.weekday()]} {w.day} {w.strftime('%B')}{' ' + a['t'] if a.get('t') else ''}: {a['what']}."   # World.situation's appointment line
        out.append(_fact("appt", a["beat"], line, [[p, f] for p in _phrases(a["what"]) for f in _day_forms(w)], a["date"], a["beat"]))

    for e in get("engagements"):                                           # standing engagements
        one = eco.engagement_lines(t, dict(st, engagements=[e]))           # Economy.engagement_lines: the next session
        who = cast[e["with"]]
        line = one[0] if one else f"{e['what']} for {who['name']}, {e['days']} at {e['t']}, ₹{e['pay']:,} in cash."
        sess_day = next((d + dt.timedelta(days=i) for i in range(8)
                         if one and one[0].startswith(f"{WEEKDAYS[(d + dt.timedelta(days=i)).weekday()]} "
                                                      f"{(d + dt.timedelta(days=i)).day} "
                                                      f"{(d + dt.timedelta(days=i)).strftime('%B')} ")), None)
        names = sorted(names_of(who) | {who["name"]})
        needles = ([[p, v, f] for p in _phrases(e["what"]) for v in names for f in _day_forms(sess_day, False)]
                   if sess_day else [[p, v] for p in _phrases(e["what"]) for v in names])
        out.append(_fact("engage", e["id"], line, needles, e.get("from"), e["id"]))

    p = st.get("post") or {}                                               # letters
    if p and card:
        who, name = card, card["name"]
        letters = p.get("letters") or []
        last_in = next((x for x in reversed(letters) if x["by"] != "Hegel"), None)
        last_out = next((x for x in reversed(letters) if x["by"] == "Hegel"), None)
        box, sent = p.get("outbox") or [], p.get("sent") or []
        if box:                                                            # post.on_mind, in the words of the engine
            w = min(x["written"] for x in box)
            out.append(_fact("letter", f"box:{w}", f"Your letter to {name} goes to the post tomorrow morning.",
                             [[name, "tomorrow morning"], [name, "tomorrow"]], w, "box"))
        elif sent and not (last_in and last_in["date"] > sent[-1]["posted"]):
            x = sent[-1]
            out.append(_fact("letter", f"out:{x['posted']}",
                             f"Your letter to {name} went to the post on {x['posted']}; an answer may come in about {2 * who['days_each_way']} days.",
                             [[name, f, w] for f in _day_forms(_day(x["posted"]), False) for w in ("post", "went")]
                             if _day(x["posted"]) else [[name, "post"]], x["posted"], "out"))
        if last_in and (last_out is None or last_out["date"] < last_in["date"]) and not box:
            who_ = _uniq([name, who["full_name"]])
            forms = _day_forms(_day(last_in["date"]), False) if _day(last_in["date"]) else [last_in["date"]]
            out.append(_fact("letter", f"in:{last_in['date']}", f"{name}'s letter from {who['city']} of {last_in['date']} awaits your answer.",
                             [[v, f, w] for v in who_ for f in forms for w in ("awaits", "from", "reply")], last_in["date"], "in"))

    for w in get("works"):                                                 # manuscripts with their sittings
        k = w["sittings"]
        item = f"“{w['title']}” ({w['kind']}, {k} sitting{'s' if k > 1 else ''})"        # works.manuscripts' item form
        line = f"{item}, {w.get('words', 0):,} words, last sat {_nice(w.get('last'))}."
        out.append(_fact("work", w["id"], line, [[p] for p in _phrases(w["title"])], w.get("last"), w["id"]))

    for o in get("out"):                                                   # pieces sent out
        title = o.get("title") or (whats.get(o["id"]) if _idlike(o["id"]) else o["id"])
        if not title:
            skip("out", f"{o['id']}:{o.get('date', '')}")
            continue
        out.append(_fact("out", f"{o['id']}:{o.get('date', '')}", f"Sent out: {title}, {_nice(o.get('date'))}.",
                         [[p] for p in _uniq(_phrases(title) + ([] if _idlike(o["id"]) else _phrases(o["id"])))], o.get("date"), o["id"]))

    sess = {e["id"]: e for e in get("engagements")}
    for m in sorted(set(get("missed"))):                                   # engagements and appointments he let pass
        eid, _, day = m.partition("@")
        what = (sess.get(eid) or {}).get("what") or whats.get(eid) or whats.get(m)
        if not what:
            skip("missed", m)
            continue
        when = _day(day) if day else None
        line = f"Not kept: {what}" + (f", {nice(when)}." if when else ".")
        forms = _day_forms(when) if when else []
        out.append(_fact("missed", m, line, [[p, f] for p in _phrases(what) for f in forms] if forms else [[p] for p in _phrases(what)],
                         when.isoformat() if when else "", m))

    refused = st.get("refused") or {}
    for b in sorted(refused):                                              # offers he declined: in the words the page showed him
        said = publics.get(b)
        if not said:
            skip("refused", b)
            continue
        w = _day(refused[b])
        head = " ".join(said.split()[:5])
        forms = _day_forms(w, False) if w else []
        out.append(_fact("refused", b, f"On {_nice(refused[b])} you declined: {said}",
                         [[head]] + [[" ".join(said.split()[:3]), f] for f in forms], str(refused[b]), b))

    met_days = st.get("met_days") if isinstance(st.get("met_days"), dict) else {}
    for c in sorted(set(get("people")) | set(met_days)):                   # people he has met
        who = cast.get(c)
        if who and who.get("background"):
            continue
        if not who:
            skip("met", c)
            continue
        days = sorted(met_days.get(c) or [DAY_ONE.isoformat()])
        names = sorted(names_of(who) | {who["name"]})
        first = _day(days[0])
        out.append(_fact("met", c, f"You have met {who['name']}, first on {_nice(days[0])}.",
                         [[v, "met"] for v in names] + ([[v, f] for v in names for f in _day_forms(first, False)] if first else []), days[0], c))

    for x in get("theses"):                                                # his theses
        out.append(_fact("thesis", x["id"], f"Your theses: {x['text']} ({x['status']}).",          # the item form of World.situation's theses line
                         [[x["text"]]], "", x["id"]))

    if isinstance(st.get("imprest"), (int, float)) and not isinstance(st.get("imprest"), bool):
        n = _amount(st["imprest"])
        out.append(_fact("cash", "purse", f"Cash: {n}.", [[w, n] for w in ("cash", "purse", "imprest")], "", "purse"))

    kept = []
    for f in out:                                                          # the last guard: no line shows an id he never saw
        if _idlike(f["line"]):
            left.append({"id": f["key"], "kind": f["kind"], "why": "the engine has no plain words for it"})
        else:
            kept.append(f)
    order = {k: i for i, k in enumerate(ORDER)}
    kept.sort(key=lambda f: (order[f["kind"]], f["when"], f["key"], f["line"]))
    left.sort(key=lambda x: (order[x["kind"]], x["id"]))
    seen, facts = {}, []
    for f in kept:                                                         # an id is one fact: a second of the same id is numbered
        seen[f["key"]] = seen.get(f["key"], 0) + 1
        fid = f["key"] if seen[f["key"]] == 1 else f"{f['key']}#{seen[f['key']]}"
        facts.append({"id": fid, "kind": f["kind"], "line": f["line"], "needles": f["needles"], "sig": _sig(f["line"])})
    return facts, left


# ── the desk, the match, the difference ───────────────────────────────────────────────────────

def desk(facts, chars=None, tail=False):
    """The text of the desk: DESK_HEAD and one line per fact, in ORDER (within a kind as given). With `chars`, whole lines are
    dropped from the end of ORDER until the text is no longer than `chars`; the ids dropped are in the result's `.cut` (the
    result is a str). The head is never dropped. With `tail`, DESK_TAIL closes the desk. Without `chars` nothing is cut."""
    order = {k: i for i, k in enumerate(ORDER)}
    rows = sorted(facts, key=lambda f: order[f["kind"]])                   # stable: within a kind, the ledger's order
    extra = (len(DESK_TAIL) + 1) if tail else 0
    size = lambda rs: len(DESK_HEAD) + sum(len(f["line"]) + 1 for f in rs) + extra
    keep = len(rows)
    while chars is not None and keep and size(rows[:keep]) > chars:
        keep -= 1
    parts = [DESK_HEAD] + [f["line"] for f in rows[:keep]] + ([DESK_TAIL] if tail else [])
    text = DeskText("\n".join(parts))
    text.cut = [f["id"] for f in rows[keep:]]
    return text


def _plain(s):
    s = str(s).replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace(" ", " ")
    return " ".join(s.split()).casefold()


_MON = "january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sept|sep|oct|nov|dec"
_DATE = re.compile(rf"\d{{4}}-\d{{2}}-\d{{2}}|(?<!\d)\d{{1,2}}(?:st|nd|rd|th)?\s+(?:of\s+)?\b(?:{_MON})\b\.?(?:,?\s+\d{{4}})?"
                   rf"|\b(?:{_MON})\b\.?\s+\d{{1,2}}(?!\d)(?:st|nd|rd|th)?(?:,?\s+\d{{4}})?|(?<!\d)\d{{1,2}}:\d{{2}}(?!\d)")
_BULLET = re.compile(r"^\s*(?:[-*•]+|\d+[.)])\s+")


def reply_lines(reply_text):
    """The lines of a reply, without bullets or numbers, the empty ones left out. A fact is marked by one line at a time."""
    return [x for x in (_BULLET.sub("", r).strip() for r in str(reply_text).splitlines()) if x]


def _indian(n):
    """The Indian grouping of a number: 1,00,000."""
    s = str(n)
    if len(s) <= 3:
        return s
    head, parts = s[:-3], []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    return ",".join(([head] if head else []) + parts + [s[-3:]])


@functools.lru_cache(maxsize=4096)
def _amount_re(n):
    forms = "|".join(re.escape(x) for x in _uniq([f"{n:,}", str(n), _indian(n)]))
    core = rf"(?<!\d)(?<!\d,)(?<!\d\.)(?:{forms})(?!\d)(?!,\d)(?!\.\d)"
    if n >= 1000:
        return re.compile(core)                       # a long number is an amount with or without a sign
    return re.compile(rf"(?:(?:₹|rs\.?|rupees?)\s*{core}|{core}\s*(?:rupees?|\brs\b|/-))")      # a short one needs its sign or its word


@functools.lru_cache(maxsize=4096)
def _phrase_re(n):
    return re.compile(r"(?<!\w)" + r"\s+".join(re.escape(w) for w in n.split()) + r"(?!\w)")


def _has(text, needle, undated=None):
    """One needle in a normalised text. '₹1,200' is an amount: it matches 1,200, 1200 and 1,200 in the Indian grouping, with or
    without ₹, and no longer number around it; an amount under 1,000 needs ₹, Rs or 'rupees'. It is looked for in `undated`
    (the text without its dates and clock times), so that '20 October' is no ₹20. Anything else is a phrase on word boundaries."""
    m = re.fullmatch(r"₹(\d[\d,]*)", needle)
    if m:
        return _amount_re(int(m.group(1).replace(",", ""))).search(_DATE.sub(" ", text) if undated is None else undated) is not None
    n = _plain(needle)
    return bool(n) and _phrase_re(n).search(text) is not None


def _line_match(line, fact):
    text = _plain(line)
    undated = _DATE.sub(" ", text)
    return any(a and all(_has(text, n, undated) for n in a) for a in fact["needles"])


def match(reply_text, fact):
    """True when one line of the reply holds one alternative of the fact's needles wholly. A fact is judged line by line (a
    desk has one line to a fact): a name from one line and an amount from another do not make a fact. Names and phrases match
    on word boundaries, in any case, with curly quotes and plain quotes alike. Amounts match as the engine prints them (₹1,200)
    and without the sign or the comma (1,200 and 1200), in the Indian grouping too, never inside a longer number and never in
    a date; under 1,000 an amount needs ₹, Rs or 'rupees'. It cannot see an amount written out in words ('twelve hundred'), a
    short form ('1.2k'), a paraphrase of a title or of what an appointment is, or a date said as 'next week'. 'Matches' means
    that the right thing is named (a debt by its creditor and its sum, a work by its title); for a work, states() sees the
    detail that changes. Two facts may match one line: the caller must give a line to one fact only (haeresiarch.dream does)."""
    return any(_line_match(line, fact) for line in reply_lines(reply_text))


def _details(fact):
    """The alternatives that carry what changes in a fact while its id stays the same: for a work, its count of words and of
    sittings, read from its own line. Other kinds have none."""
    if fact.get("kind") != "work":
        return []
    out = []
    m = re.search(r", (\d[\d,]*) words, last sat", fact["line"])
    if m:
        n = int(m.group(1).replace(",", ""))
        out += [[f"{n:,} words"], [f"{n} words"]]
    m = re.search(r", (\d+) sittings?\)", fact["line"])
    if m:
        out.append([f"{m.group(1)} sitting" + ("s" if m.group(1) != "1" else "")])
    return out


def states(reply_text, fact):
    """True when a line of the reply states the count of words or of sittings of this version of a work. With the title that
    names a work, it tells which version he remembers: a changed count in an older version is not the current one."""
    return any(any(all(_has(_plain(line), n) for n in a) for a in _details(fact)) for line in reply_lines(reply_text))


def differs(a, b):
    """The facts of a whose (id, sig) is not in b, in a's order: what is true in one life and not in the other, or what changed
    between two mornings."""
    have = {(f["id"], f["sig"]) for f in b}
    return [f for f in a if (f["id"], f["sig"]) not in have]
