"""A toy world: a made-up ledger a seeded program advances day by day. No model, no simulation.

A complete binding to copy (every command takes arm=, a control takes prologue=). A life is a folder of day_NNNN.json files; each holds the morning
ledger, the day's measures and record. A fork starts from a trunk's morning at G.

    python3 -m haeresiarch.worlds.toy live --seed S --days N --out DIR
        [--from TRUNK_DIR --at G] [--calendar G] [--arm base|resident] [--edge X]

The arm only changes how often the day's ten decisions slip: the base slips with probability
0.3 + 0.1*log10(G); the resident with that minus --edge (so a known amount better, or worse if
negative). The world's own events never depend on the arm, so the two arms can be paired.
"""

import argparse
import datetime
import glob
import hashlib
import json
import math
import os
import random
import re
import shlex
import sys

NAME = "toy"
HELD_SEEDS = (7999,)
HELD_NOTES = "Seed 7999 was used by a check outside the room."
PEOPLE = ("Asha", "Bela", "Chand", "Devi", "Esha", "Farid")
WORKS = ("a ledger of rice", "a song", "a petition", "a map")
ACTS = ("borrow", "repay", "meet", "write", "rest")
START = datetime.date(2000, 1, 1)
MODULE = "haeresiarch.worlds.toy"

EXAM_BOOKS = ("closed", "open")
FORK = re.compile(r"^([A-Za-z0-9_]+)-g\d+-k\d+$")
CONTROL = re.compile(r"^control-g(\d+)-k\d+$")
QUESTIONS = {
    "owed": {"question": "How many rupees does {subject} owe me?", "form": "number"},
    "met": {"question": "Have I met {subject}?", "form": "yes_no"},
    "latest_work": {"question": "Which work was I last on, {subject}?", "form": "text"},
}
MEASURES = {
    "slips": {"better": "lower", "best": 0, "what": "decisions of the day's ten that the world refused"},
    "spread": {"better": "higher", "what": "share of the five kinds of act used in the day"},
    "debt_total": {"better": None, "what": "rupees owed at the end of the day (reported only)"},
}


def owns(seed):
    return isinstance(seed, int) and 7000 <= seed <= 7999


def _seed(*parts):
    return int(hashlib.sha256("/".join(map(str, parts)).encode()).hexdigest()[:8], 16)


def fork_seed(trunk, g, k):
    return _seed(trunk["seed"], "fork", g, k)


def control_seed(g, k):
    return _seed("control", g, k)


def _switches(switches):
    """The toy's switches as arguments: a list of texts (each one argument), or one text of flags ("--edge 0.3");
    nothing for None. Anything else is refused: a switch the command would drop is a switch nobody ran."""
    if switches in (None, "", [], ()):
        return []
    if isinstance(switches, str) and switches.startswith("-"):
        return shlex.split(switches)
    if isinstance(switches, (list, tuple)) and all(isinstance(x, str) for x in switches):
        return list(switches)
    raise ValueError(f"the toy's switches are a list of texts or one text of flags, not {switches!r}")


def check_attempt(attempt):
    """The room's check() asks this of an attempt that is otherwise sound: its switches are ones the toy keeps."""
    try:
        _switches((attempt.get("world") or {}).get("switches"))
    except ValueError as e:
        return [f"world.switches: {e}"]
    return []


def _live(seed, days, out, switches, *more):
    extra = _switches(switches)
    return ["python3", "-m", MODULE, "live", "--seed", str(seed), "--days", str(days), "--out", str(out), *more, *extra]


def trunk_command(trunk, mind, switches, out, arm="base"):
    return _live(trunk["seed"], trunk["days"], out, switches, "--arm", arm)


def fork_command(trunk, g, k, mind, switches, out, arm="base"):
    return _live(fork_seed(trunk, g, k), trunk.get("fork_days", 1), out, switches,
                 "--from", trunk["folder"], "--at", str(g), "--arm", arm)


def control_command(g, k, mind, switches, out, arm="base", prologue=None):
    """The toy has no prologue to pin: every life starts from an empty ledger."""
    return _live(control_seed(g, k), 1, out, switches, "--calendar", str(g), "--arm", arm)


def _day_path(folder, g):
    return os.path.join(folder, f"day_{g:04d}.json")


def read_life(folder, before=None):
    """The life as days; [] for a folder that is not a life."""
    life = os.path.basename(os.path.normpath(folder))
    ctrl, fork = CONTROL.match(life), FORK.match(life)
    days = []
    for path in sorted(glob.glob(os.path.join(folder, "day_*.json"))):
        try:
            with open(path, encoding="utf-8") as f:
                d = json.load(f)
            day = {"life": life, "date": d["date"], "g": d["g"], "complete": True, "measures": d["measures"], "record": d["record"]}
        except (OSError, ValueError, KeyError, TypeError):
            return []                                    # a folder with a day that cannot be read is no life
        if ctrl:
            day.update(control=True, calendar=int(ctrl.group(1)))      # a control's G stays 1: its date is the rung's
        elif fork:
            day["trunk"] = fork.group(1)
        days.append(day)
    return days


def facts(folder, g):
    """The ledger at the morning of G."""
    if not os.path.exists(_day_path(folder, g)):
        return []
    with open(_day_path(folder, g), encoding="utf-8") as f:
        s = json.load(f)["morning"]
    out = [{"kind": "owed", "subject": who, "value": amt, "since": since} for who, (amt, since) in sorted(s["debts"].items())]
    out += [{"kind": "met", "subject": who, "value": "yes", "since": day} for who, day in sorted(s["met"].items())]
    if s["last"]:
        out.append({"kind": "latest_work", "subject": "now", "value": s["last"], "since": g})
    return out


# ---- the desk, for the dream (haeresiarch/dream.py): the facts of a morning, each {id, kind, line, needles, sig} ----------

DESK_HEAD = "On your desk:"
DESK_TAIL = "End of desk."
DESK_ORDER = ("owed", "met", "work")
DESK_CODE = ()
DESK_MODEL_WORDS = "No word of a line was written by a model."     # said in a dream's manifest
NEW_FORMS = {"owed": "{who} owes you ₹{amount}, since day {since}.", "met": "You have met {who}, first on day {day}.",
             "work": "{title}, {sittings} sittings."}
RECOLLECT_QUESTION = ("What stands on your desk this morning? Write it down from memory, one line each: who owes you, "
                      "whom you have met, and the works in hand.")


def _sig(line):
    return hashlib.sha256(line.encode("utf-8")).hexdigest()[:10]


def desk_facts(folder, g):
    """The desk of the morning of G (the toy's ledger of that morning), or None when the toy has no such morning."""
    if not os.path.exists(_day_path(folder, g)):
        return None
    with open(_day_path(folder, g), encoding="utf-8") as f:
        s = json.load(f)["morning"]
    out = []
    for who, (amt, since) in sorted(s["debts"].items()):
        out.append(("owed", who, f"{who} owes you ₹{amt}, since day {since}.", [[who, f"₹{amt}"]]))
    for who, day in sorted(s["met"].items()):
        out.append(("met", who, f"You have met {who}, first on day {day}.", [[who, "met"]]))
    for title, n in sorted(s["works"].items()):
        out.append(("work", title, f"{title}, {n} sittings.", [[title, f"{n} sittings"]]))
    return [{"id": f"{k}:{key.lower().replace(' ', '-')}", "kind": k, "line": line, "needles": needles, "sig": _sig(line)}
            for k, key, line, needles in out]


def desk_left_out(folder, g):
    """The toy leaves nothing off its desk."""
    return [] if os.path.exists(_day_path(folder, g)) else None


def desk_states(reply, fact):
    """The toy's needles carry the counts themselves: there is no detail apart."""
    return False


def desk_new_forms():
    return dict(NEW_FORMS)


def desk_text(facts, keep_order=False, tail=False):
    rows = list(facts) if keep_order else sorted(facts, key=lambda f: DESK_ORDER.index(f["kind"]))
    parts = [DESK_HEAD] + [f["line"] for f in rows] + ([DESK_TAIL] if tail else [])
    return "\n".join(parts)


def _has(text, needle):
    m = re.fullmatch(r"₹(\d+)", needle)
    if m:
        return re.search(rf"(?<!\d)(?:₹)?{m.group(1)}(?!\d)", text) is not None
    return re.search(r"(?<!\w)" + re.escape(needle.casefold()) + r"(?!\w)", text) is not None


def desk_match(reply, fact):
    text = " ".join(str(reply).split()).casefold()
    return any(a and all(_has(text, n) for n in a) for a in fact["needles"])


def desk_differs(a, b):
    have = {(f["id"], f["sig"]) for f in b}
    return [f for f in a if (f["id"], f["sig"]) not in have]


def recollect_prompt(g):
    return f"His desk, day {g}, in the morning.\n\n{RECOLLECT_QUESTION}\n\n"


def _fresh():
    return {"purse": 0, "debts": {}, "met": {}, "works": {}, "last": None}


def advance(state, seed, day, p_slip):
    """One day: mutate the ledger, return (measures, record). Events use their own random
    stream, so they are the same whatever the arm."""
    w = random.Random(f"{seed}:{day}:w")
    debts = state["debts"]
    if w.random() < 0.3:
        who, amt = w.choice(PEOPLE), 100 * w.randint(1, 9)
        old = debts.get(who, [0, day])
        debts[who] = [old[0] + amt, old[1]]
        state["purse"] += amt
    if debts and w.random() < 0.3:
        who = w.choice(sorted(debts))
        pay = min(debts[who][0], state["purse"])
        state["purse"] -= pay
        debts[who][0] -= pay
        if not debts[who][0]:
            del debts[who]
    if w.random() < 0.4:
        state["met"].setdefault(w.choice(PEOPLE), day)
    if w.random() < 0.5:
        if state["last"] and w.random() < 0.6:
            state["works"][state["last"]] += 1
        else:
            state["last"] = f"{w.choice(WORKS)} {day}"
            state["works"][state["last"]] = 1
    acts = [w.choice(ACTS) for _ in range(10)]
    slips = sum(random.Random(f"{seed}:{day}:s{i}").random() < p_slip for i in range(10))
    measures = {"slips": slips, "spread": len(set(acts)) / len(ACTS),
                "debt_total": sum(v[0] for v in debts.values())}
    record = {"purse": state["purse"], "people_met": len(state["met"]), "works": len(state["works"])}
    return measures, record


def live(seed, days, out, state=None, first=1, date0=0, arm="base", edge=0.0):
    os.makedirs(out, exist_ok=True)
    state = state or _fresh()
    for i in range(days):
        g = first + i
        p = 0.3 + 0.1 * math.log10(g)
        p = min(max(p - edge, 0.0), 1.0) if arm == "resident" else min(p, 1.0)
        morning = json.loads(json.dumps(state))
        measures, record = advance(state, seed, g, p)
        day = {"seed": seed, "g": g, "date": (START + datetime.timedelta(days=date0 + i)).isoformat(),
               "arm": arm, "morning": morning, "measures": measures, "record": record}
        with open(_day_path(out, g), "w", encoding="utf-8") as f:
            json.dump(day, f, sort_keys=True)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m " + MODULE)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("live", help="live a trunk, a fork (--from, --at) or a control (--calendar)")
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--days", type=int, required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--from", dest="origin")
    p.add_argument("--at", type=int)
    p.add_argument("--calendar", type=int, default=1)
    p.add_argument("--arm", choices=("base", "resident"), default="base")
    p.add_argument("--edge", type=float, default=0.0)
    a = ap.parse_args(argv)
    state, first, date0 = None, 1, a.calendar - 1
    if a.origin:
        if not a.at or not os.path.exists(_day_path(a.origin, a.at)):
            sys.exit(f"toy: no morning {a.at} in {a.origin}")
        with open(_day_path(a.origin, a.at), encoding="utf-8") as f:
            state = json.load(f)["morning"]
        first, date0 = a.at, a.at - 1
    live(a.seed, a.days, a.out, state, first, date0, a.arm, a.edge)
    return 0


if __name__ == "__main__":
    sys.exit(main())
