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

Public: ORDER, DESK_HEAD, NEW_FORMS, ledger, desk, match, differs."""
import datetime as dt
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
ORDER = ("owed", "due", "receipt", "cheque", "commission", "appt", "engage", "letter", "work", "out", "missed", "refused",
         "met", "thesis", "cash")          # the fixed order of kinds on the desk: the ledger's own, never by urgency

# Every sentence form of this module that is not the engine's own wording. The owner may read and change them.
# {nice} is a date as the engine prints it ('Sat 10 Oct'); the rest are fields of the record.
NEW_FORMS = {
    "owed": "You owe {to} ₹{amount} ({why}), since {nice(since)}.",                     # the row words {to} ₹{n} ({why}) are money_line's
    "receipt": "{From} owes you ₹{amount} ({item}), {place}.",                          # ', {place}' is left out when the money is not due at a place
    "cheque": "Cheque from {from}, ₹{amount}, uncashed since {nice(since)}.",
    "commission": "Recurring work, {id}: ₹{amount} a piece, one every {every} days.",
    "work": "{item form of works.manuscripts}, {words} words, last sat {nice(last)}.",  # the first part is the engine's
    "out": "Sent out: {title or id}, {nice(date)}.",
    "missed": "Not kept: {what}, {nice(date)}.",                                        # ', {date}' is left out when the record has no date (a beat, not a session)
    "refused": "You declined {offer id} on {nice(date)}.",
    "met": "You have met {name}, first on {nice(day)}.",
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


def _whats():
    """What an appointment, a session or a beat is called, by beat id or engagement id, from the offers' schedules."""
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
    for o in _json("offers.json")["offers"]:
        walk(o)
    return out


def _static(world):
    """(economy, card, whats). From `world` when it has the data (a World does); else loaded from world/data, once."""
    if not _STATIC:
        _STATIC.append((_json("cast.json")["cast"], _json("costs.json")["costs"], _json("places.json")["places"], _post.card(), _whats()))
    cast, costs, places, card, whats = _STATIC[0]
    if world is not None:
        cast, costs, places = (getattr(world, k, None) or v for k, v in (("cast", cast), ("costs", costs), ("places", places)))
        card = world.post_card() if hasattr(world, "post_card") else card
    return _Eco(cast, costs, places), card, whats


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
    State is never changed."""
    d = date if isinstance(date, dt.date) else dt.date.fromisoformat(str(date)[:10])
    eco, card, whats = _static(world)
    cast, st = eco.cast, dict(state)               # a shallow copy: the economy's helpers may look for keys a day-one state lacks
    st.setdefault("tech", {})
    st.setdefault("costs", {})
    st.setdefault("beats", [])
    st.setdefault("flags", {})
    t, out = at_dt(d, 0), []
    get = lambda k: st.get(k) or []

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
        out.append(_fact("due", cid, f"Due within the fortnight: {part}.", [[v, n] for v in names], xs[0].isoformat(), cid))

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
        names = _uniq([c["id"]] + ([v for k in ("from", "item") if pay.get(k) for v in _phrases(pay[k]) + _names(cast, pay[k])]))
        out.append(_fact("commission", c["id"], f"Recurring work, {c['id']}: {n} a piece, one every {c['every']} days." if n else
                         f"Recurring work, {c['id']}: one every {c['every']} days.", [[v, n] if n else [v] for v in names], c.get("next"), c["id"]))

    for a in get("appointments"):                                          # dated appointments
        w = _day(a["date"])
        line = f"{WEEKDAYS[w.weekday()]} {w.day} {w.strftime('%B')}{' ' + a['t'] if a.get('t') else ''}: {a['what']}."   # World.situation's appointment line
        out.append(_fact("appt", a["beat"], line, [[p, f] for p in _phrases(a["what"]) for f in _day_forms(w)], a["date"], a["beat"]))

    for e in get("engagements"):                                           # standing engagements
        one = eco.engagement_lines(t, dict(st, engagements=[e]))           # Economy.engagement_lines: the next session
        who = cast[e["with"]]
        line = one[0] if one else f"{e['what']} for {who['name']}, {e['days']} at {e['t']}, ₹{e['pay']:,} in cash."
        out.append(_fact("engage", e["id"], line, [[p, v] for p in _phrases(e["what"]) for v in sorted(names_of(who) | {who["name"]})],
                         e.get("from"), e["id"]))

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
                             [[name, f] for f in _day_forms(_day(x["posted"]), False)] if _day(x["posted"]) else [[name]], x["posted"], "out"))
        if last_in and (last_out is None or last_out["date"] < last_in["date"]) and not box:
            who_ = _uniq([name, who["full_name"]])
            forms = _day_forms(_day(last_in["date"]), False) if _day(last_in["date"]) else [last_in["date"]]
            out.append(_fact("letter", f"in:{last_in['date']}", f"{name}'s letter from {who['city']} of {last_in['date']} awaits your answer.",
                             [[v, f] for v in who_ for f in forms], last_in["date"], "in"))

    for w in get("works"):                                                 # manuscripts with their sittings
        k = w["sittings"]
        item = f"“{w['title']}” ({w['kind']}, {k} sitting{'s' if k > 1 else ''})"        # works.manuscripts' item form
        line = f"{item}, {w.get('words', 0):,} words, last sat {_nice(w.get('last'))}."
        out.append(_fact("work", w["id"], line, [[p] for p in _phrases(w["title"])], w.get("last"), w["id"]))

    for o in get("out"):                                                   # pieces sent out
        title = o.get("title") or o["id"]
        out.append(_fact("out", f"{o['id']}:{o.get('date', '')}", f"Sent out: {title}, {_nice(o.get('date'))}.",
                         [[p] for p in _uniq(_phrases(title) + _phrases(o["id"]))], o.get("date"), o["id"]))

    sess = {e["id"]: e for e in get("engagements")}
    for m in sorted(set(get("missed"))):                                   # engagements and appointments he let pass
        eid, _, day = m.partition("@")
        what = (sess.get(eid) or {}).get("what") or whats.get(eid) or whats.get(m) or m
        when = _day(day) if day else None
        line = f"Not kept: {what}" + (f", {nice(when)}." if when else ".")
        forms = _day_forms(when) if when else []
        out.append(_fact("missed", m, line, [[p, f] for p in _phrases(what) for f in forms] if forms else [[p] for p in _phrases(what)],
                         when.isoformat() if when else "", m))

    refused = st.get("refused") or {}
    for b in sorted(refused):                                              # offers he declined
        w = _day(refused[b])
        out.append(_fact("refused", b, f"You declined {b} on {_nice(refused[b])}.",
                         [[v] for v in _uniq([b, b.replace("_", " ")])], str(refused[b]), b))

    met_days = st.get("met_days") if isinstance(st.get("met_days"), dict) else {}
    for c in sorted(set(get("people")) | set(met_days)):                   # people he has met
        who = cast.get(c)
        if who and who.get("background"):
            continue
        days = sorted(met_days.get(c) or [DAY_ONE.isoformat()])
        names = sorted(names_of(who) | {who["name"]}) if who else [c]
        out.append(_fact("met", c, f"You have met {who['name'] if who else c}, first on {_nice(days[0])}.", [[v] for v in names], days[0], c))

    for x in get("theses"):                                                # his theses
        out.append(_fact("thesis", x["id"], f"Your theses: {x['text']} ({x['status']}).",          # the item form of World.situation's theses line
                         [[x["text"]]], "", x["id"]))

    if isinstance(st.get("imprest"), (int, float)) and not isinstance(st.get("imprest"), bool):
        n = _amount(st["imprest"])
        out.append(_fact("cash", "purse", f"Cash: {n}.", [[w, n] for w in ("cash", "purse", "imprest")], "", "purse"))

    order = {k: i for i, k in enumerate(ORDER)}
    out.sort(key=lambda f: (order[f["kind"]], f["when"], f["key"], f["line"]))
    seen, facts = {}, []
    for f in out:                                                          # an id is one fact: a second of the same id is numbered
        seen[f["key"]] = seen.get(f["key"], 0) + 1
        fid = f["key"] if seen[f["key"]] == 1 else f"{f['key']}#{seen[f['key']]}"
        facts.append({"id": fid, "kind": f["kind"], "line": f["line"], "needles": f["needles"], "sig": _sig(f["line"])})
    return facts


# ── the desk, the match, the difference ───────────────────────────────────────────────────────

def desk(facts, chars=None):
    """The text of the desk: DESK_HEAD and one line per fact, in ORDER (within a kind as given). With `chars`, whole lines are
    dropped from the end of ORDER until the text is no longer than `chars`; the ids dropped are in the result's `.cut` (the
    result is a str). The head is never dropped. Without `chars` nothing is cut."""
    order = {k: i for i, k in enumerate(ORDER)}
    rows = sorted(facts, key=lambda f: order[f["kind"]])                   # stable: within a kind, the ledger's order
    size = lambda rs: len(DESK_HEAD) + sum(len(f["line"]) + 1 for f in rs)
    keep = len(rows)
    while chars is not None and keep and size(rows[:keep]) > chars:
        keep -= 1
    text = DeskText("\n".join([DESK_HEAD] + [f["line"] for f in rows[:keep]]))
    text.cut = [f["id"] for f in rows[keep:]]
    return text


def _plain(s):
    s = str(s).replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace(" ", " ")
    return " ".join(s.split()).casefold()


def _has(text, needle):
    """One needle in a normalised text. '₹1,200' is an amount: it matches 1,200 and 1200, with or without ₹, and no longer number
    around it. Anything else is a phrase on word boundaries, in any case."""
    m = re.fullmatch(r"₹(\d[\d,]*)", needle)
    if m:
        n = int(m.group(1).replace(",", ""))
        forms = "|".join(re.escape(x) for x in _uniq([f"{n:,}", str(n)]))
        return re.search(rf"(?<!\d)(?<!\d,)(?<!\d\.)(?:{forms})(?!\d)(?!,\d)(?!\.\d)", text) is not None
    n = _plain(needle)
    return bool(n) and re.search(r"(?<!\w)" + r"\s+".join(re.escape(w) for w in n.split()) + r"(?!\w)", text) is not None


def match(reply_text, fact):
    """True when one alternative of the fact's needles is wholly present in the reply. Names and phrases match on word
    boundaries, in any case, with curly quotes and plain quotes alike. Amounts match as the engine prints them (₹1,200) and
    without the sign or the comma (1,200 and 1200), never inside a longer number. It cannot see an amount written out in words
    ('twelve hundred'), a short form ('1.2k'), a paraphrase of a title or of what an appointment is, or a date said as 'next week'."""
    text = _plain(reply_text)
    return any(a and all(_has(text, n) for n in a) for a in fact["needles"])


def differs(a, b):
    """The facts of a whose (id, sig) is not in b, in a's order: what is true in one life and not in the other, or what changed
    between two mornings."""
    have = {(f["id"], f["sig"]) for f in b}
    return [f for f in a if (f["id"], f["sig"]) not in have]
