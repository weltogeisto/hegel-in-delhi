"""The room's own work: declare, read, rule, remember. No model, no clock, no network.

    check(attempt, binding=None) -> problems        load_attempt(path, binding=None) -> attempt
    warnings(attempt)                               notes on a sound attempt (a rung no trunk reaches)
    plan(attempt, binding, mind, out, entries=())   PLAN.json: trunks, forks, controls, exams, what is held
                                                    (nothing here runs a command)
    curve(days, measures, record), tails(days, measures)
                                                    read lives: measures by G (forks and trunks), the controls
                                                    by the G of their date, the net of the two, by exact G the
                                                    forks beside the controls of that date ("rungs"), odd lives out
    standing(attempt, binding, scores, sealed=False, entries=()) -> the ruling, every number shown:
                                                    stands, holds or does not stand at each rung; rank, holds_to.
                                                    A row is given once; an arm that leaves out items of a fork
                                                    (or of an exam) is not paired on the rest; resident rows need
                                                    the owner's word load:<resident>
    headroom(attempt, binding, scores) -> what there is to gain at each gate and rung, from the base's rows (a cell
                                                    carries "stops": true only for "no headroom");
                                                    noise (scaled to the full forks) and noise_split (the raw half-width)
    measure_spec(binding, name), ROOM_MEASURES      a measure's spec: the binding's, or the exam's marks (the room's)
    words_in_force(attempt, entries), allowed(attempt, entries, what)   the owner's words: the attempt's own, and the
                                                    passport's `word` entries of the cycle of this attempt only (the
                                                    stretch from the entry that brought it in to the next that
                                                    brought in another), see cycle_span
    cycle_body(attempt, entries, body)              the body of a cycle entry noting a training run (one word, one run)
    Passport(path)  entries() add() verify() ruling() rank() head()  the hash-chained record of a resident (ruling() and
                                                    rank() report the last sealed ruling if there is one)
    introduction(passport, attempt) -> "birth" | "cycle" | None, or a RulingError, writing nothing
                                                    ("cycle" also for a known attempt that is not the latest brought in)
    introduce(passport, attempt, when), require_known(entries, attempt)   pin an attempt to a passport (the birth
                                                    records the owner; a new owner needs the birth owner's word owner:<name>)
    canonical(obj), digest(raw), score_rows(days, arm, trunk, fork)

A binding is a module of haeresiarch/worlds (see README.md). days is the concatenation of the
binding's read_life outputs; scores is a list of
{"arm": "base"|"resident", "trunk", "g", "fork", "item", "measure", "value"}.
"""

import hashlib
import json
import math
import os
import re
import shlex
import statistics

from haeresiarch import CLASSES, FORMAT, LADDER

BUCKETS = ((1, 1), (2, 3), (4, 10), (11, 30), (31, 100), (101, 300), (301, 1000))
KINDS = ("birth", "cycle", "scouting", "ruling", "word")
FORK_NAME = re.compile(r"-g(\d+)-k\d+$")   # a fork's folder: <trunk>-g<G>-k<K>
ID = re.compile(r"[A-Za-z0-9_]+")       # a trunk id is a folder name and part of a fork's: no separators, no hyphen
# two-sided 95% t, by degrees of freedom (the next lower one is used between rows: never too narrow)
T95 = ((1, 12.706), (2, 4.303), (3, 3.182), (4, 2.776), (5, 2.571), (6, 2.447), (7, 2.365), (8, 2.306),
       (9, 2.262), (10, 2.228), (11, 2.201), (12, 2.179), (13, 2.160), (14, 2.145), (15, 2.131), (16, 2.120),
       (17, 2.110), (18, 2.101), (19, 2.093), (20, 2.086), (21, 2.080), (22, 2.074), (23, 2.069), (24, 2.064),
       (25, 2.060), (26, 2.056), (27, 2.052), (28, 2.048), (29, 2.045), (30, 2.042), (40, 2.021), (60, 2.000),
       (120, 1.980))
INTERVAL = {"method": "t", "level": 0.95, "sides": 2, "of": "mean gain over trunks, one gain a trunk"}
WORD_SAMPLER = "sampler:resident"      # the owner's word for the resident to live the lives, exactly
ROOM_MEASURES = {          # the exam's marks, read the same in every world
    "exam_right_open": {"better": "higher", "best": 1, "what": "share of the exam's questions answered right, the prompt's memory in place"},
    "exam_right_closed": {"better": "higher", "best": 1, "what": "share of the exam's questions answered right, the prompt's memory taken out"},
    "exam_wrong_open": {"better": "lower", "best": 0, "what": "share of the exam's questions answered wrong (asserted, not declined), the prompt's memory in place"},
    "exam_wrong_closed": {"better": "lower", "best": 0, "what": "share of the exam's questions answered wrong (asserted, not declined), the prompt's memory taken out"},
}
BOOKS = ("closed", "open")
MAY = {"training": "yield material for the resident",
       "development": "be scouted as often as needed",
       "sealed": "be scouted once, for a final candidate"}


class AttemptError(ValueError):
    def __init__(self, problems):
        self.problems = list(problems)
        super().__init__("the attempt is not sound: " + "; ".join(self.problems))


class RulingError(ValueError):
    pass


def canonical(obj):
    text = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return (text + "\n").encode("utf-8")


def digest(raw):
    return hashlib.sha256(raw.encode("utf-8") if isinstance(raw, str) else raw).hexdigest()


def _int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def _num(x):
    if not isinstance(x, (int, float)) or isinstance(x, bool):
        return False
    try:
        return math.isfinite(x)
    except OverflowError:                       # a whole number too large for a float is no finite number here
        return False


def _text(x):
    return isinstance(x, str) and bool(x.strip())


def is_exam(name):
    return isinstance(name, str) and name.startswith("exam_")


def book_of(name):
    return name.rsplit("_", 1)[1]


def measure_spec(binding, name):
    """A measure's spec ({"better", "what", maybe "best"}): the room's for an exam mark, else the binding's; None if unknown."""
    if name in ROOM_MEASURES:
        return ROOM_MEASURES[name]
    return (getattr(binding, "MEASURES", None) or {}).get(name)


def exam_fork(trunk, g):
    """The one fork an exam's rows name: the exam of that trunk at that G."""
    return f"{trunk}-g{g}-exam"


def ladder_of(attempt):
    raw = attempt.get("ladder")
    if raw is None:
        return list(LADDER)
    return [(r["rank"], r["g"]) for r in raw]


# ---- check -----------------------------------------------------------------------------

def _resident(a):
    r = a.get("resident")
    if not isinstance(r, dict):
        return ["the attempt needs a resident (name, base, job and form)"]
    out = []
    if not _text(r.get("name")):
        out.append("the resident needs a name (a passport belongs to one resident, and the name is how it is found)")
    if not (isinstance(r.get("base"), dict) and _text(r["base"].get("model"))):
        out.append("the resident needs a base that names its model")
    if not _text(r.get("job")):
        out.append("the resident needs a job")
    if not (isinstance(r.get("form"), dict) and r["form"]):
        out.append("the resident needs a form (the shape of the adapter)")
    return out


def _ladder(a):
    raw = a.get("ladder")
    if raw is None:
        return []
    if not (isinstance(raw, list) and raw and all(isinstance(r, dict) for r in raw)):
        return ["the ladder must be a list of rungs, each with a rank and a g"]
    out = []
    names = [r.get("rank") for r in raw]
    gs = [r.get("g") for r in raw]
    if not all(_text(n) for n in names) or len(set(map(str, names))) != len(names):
        out.append("the ladder's rank names must be unique, non-empty words")
    if not all(_int(g) and g >= 1 for g in gs):
        out.append("every rung of the ladder needs a whole number g of at least 1")
        return out
    if any(b <= a_ for a_, b in zip(gs, gs[1:])):
        out.append("the ladder must be strictly rising in g")
    standard = dict(LADDER)
    out += [f"rank {n!r} is the standard name of G={standard[n]}, not of G={g}"
            for n, g in zip(names, gs) if isinstance(n, str) and n in standard and standard[n] != g]
    top = max(gs)
    out += [f"the ladder must hold every standard rung up to its top: {n!r} (G={g}) is missing"
            for n, g in LADDER if g <= top and n not in names]
    return out


def _trunks(a, binding, signal):
    trunks = a.get("trunks")
    if not (isinstance(trunks, list) and trunks):
        return ["the attempt needs trunks, a non-empty list"]
    held = set(getattr(binding, "HELD_SEEDS", ()) or ()) if binding else set()
    out, ids, seeds = [], set(), set()
    for i, t in enumerate(trunks, 1):
        if not isinstance(t, dict):
            out.append(f"trunk {i} must be an object")
            continue
        tid = t.get("id")
        label = f"trunk {tid!r}" if isinstance(tid, str) else f"trunk {i}"
        if not (isinstance(tid, str) and ID.fullmatch(tid)) or tid.lower() in ids or tid.lower() == "control":
            out.append(f"trunk {i} needs a unique id of letters, digits and underscores only "
                       "(case does not make ids differ; 'control' is the controls' own)")
        elif tid:
            ids.add(tid.lower())
        seed = t.get("seed")
        if not _int(seed) or seed in seeds:
            out.append(f"{label} needs a unique seed (a whole number)")
        else:
            if binding and not binding.owns(seed):
                out.append(f"{label} has seed {seed}, which the binding does not own")
            if seed in held:
                out.append(f"{label} has seed {seed}, which is held: outside evaluations have used it")
        seeds.add(seed if _int(seed) else None)
        if t.get("class") not in CLASSES:
            out.append(f"{label} needs a class of {', '.join(CLASSES)}")
        if not _int(t.get("days")) or t["days"] < 1:
            out.append(f"{label} needs days of at least 1")
    if signal:
        have = {t.get("class") for t in trunks if isinstance(t, dict)}
        out += [f"a signal needs at least one {c} trunk" for c in CLASSES if c not in have]
    return out


def _forks(a):
    f = a.get("forks")
    if f is None:
        return []
    if not (isinstance(f, dict) and all(_int(f.get(k, 1)) and f.get(k, 1) >= 1 for k in ("days", "per_g"))):
        return ["forks needs days and per_g as whole numbers of at least 1"]
    return []


def _signal(a):
    sig = a.get("signal")
    if sig is None:
        return []
    if not isinstance(sig, list):
        return ["signal must be a list"]
    out = []
    for i, s in enumerate(sig, 1):
        label = s.get("name") if isinstance(s, dict) and _text(s.get("name")) else i
        if not isinstance(s, dict) or not (_text(s.get("name")) and _text(s.get("rule"))):
            out.append(f"signal {label!r} needs a name and a rule (the id of the rule in code)")
        if not (isinstance(s, dict) and s.get("from") == "training"):
            out.append(f"signal {label!r} must come 'from' \"training\" trunks")
    return out


def _sampler(a):
    s = a.get("sampler", "base")
    if s not in ("base", "resident"):
        return ["sampler must be \"base\" or \"resident\""]
    if s == "base":
        return []
    owner, words = a.get("owner"), a.get("words")
    word = [w for w in words if isinstance(w, dict)] if isinstance(words, list) else []
    ok = _text(owner) and any(w.get("who") == owner and w.get("allows") == WORD_SAMPLER and _text(w.get("date"))
                              for w in word)
    if not ok:
        return [f"the resident sampler needs the owner's word: the attempt names its owner ('owner') and words holds "
                f"an entry of that who, with a date, whose allows is exactly {WORD_SAMPLER!r}"]
    return []


def _real(a):
    r = a.get("real")
    if not isinstance(r, dict):
        return ["the attempt needs real: texts beside, or a why_none"]
    out, beside = [], r.get("beside")
    if beside and not isinstance(beside, list):
        out.append("real.beside must be a list of texts, each with a name, rows above 0 and a sha256")
    elif beside:
        out += [f"real.beside entry {i} needs a name, rows above 0 and a sha256"
                for i, b in enumerate(beside, 1)
                if not (isinstance(b, dict) and _text(b.get("name")) and _int(b.get("rows")) and b["rows"] > 0
                        and _text(b.get("sha256")))]
    elif not _text(r.get("why_none")):
        out.append("real needs texts in beside, or a why_none sentence saying why none and what guards against narrowing")
    if not _text(r.get("sealed")):
        out.append("real needs sealed: what the stretch of the real life kept back is")
    return out


def _known_measure(binding, name):
    spec = measure_spec(binding, name)
    if spec is None:
        return [f"scouter measure {name!r} is not a measure of the binding"]
    if spec.get("better") is None:
        return [f"scouter measure {name!r} has no direction (better is None), so it cannot gate or count as a harm"]
    books = tuple(getattr(binding, "EXAM_BOOKS", ()) or ())
    if is_exam(name) and book_of(name) not in books:
        return [f"scouter measure {name!r} asks the {book_of(name)} book, which the binding cannot ask "
                f"(it asks: {', '.join(books) or 'none'})"]
    return []


def _gate(name, gate):
    if not (isinstance(gate, dict) and _num(gate.get("gain")) and gate["gain"] > 0):
        return [f"the gate of {name!r} needs a gain above 0 (relative gain)"]
    if not _num(gate.get("hold")) or gate["hold"] < 0:
        return [f"the gate of {name!r} needs a hold of 0 or more (what it may lose and still hold, in the measure's own units)"]
    return []


def _exam_counts(s, ms):
    """min_items and exam_items: whole numbers; an exam that asks fewer items than a trunk needs can never be measured."""
    out = []
    for key, default in (("min_items", 20), ("exam_items", 40)):
        if not _int(s.get(key, default)) or s.get(key, default) < 1:
            out.append(f"{key} must be a whole number of at least 1")
    asks = any(isinstance(m, dict) and is_exam(m.get("name")) for m in ms)
    if asks and not out and s.get("min_items", 20) > s.get("exam_items", 40):
        out.append("min_items cannot be more than exam_items: an exam that draws fewer items than a trunk needs could never be measured")
    return out


def _scouter(a, binding, signal):
    s = a.get("scouter")
    if s is None:
        s = {}
    if not isinstance(s, dict):
        return ["scouter must be an object"]
    out, gates, seen = [], 0, set()
    ms = s.get("measures") or []
    if not isinstance(ms, list):
        return ["scouter measures must be a list"]
    for i, m in enumerate(ms, 1):
        if not (isinstance(m, dict) and _text(m.get("name"))):
            out.append(f"scouter measure {i} needs a name")
            continue
        name = m["name"]
        if name in seen:
            out.append(f"scouter measure {name!r} is declared twice; one measure is one gate or one harm")
        seen.add(name)
        if binding:
            out += _known_measure(binding, name)
        if ("gate" in m) == ("harm" in m):
            out.append(f"scouter measure {name!r} needs exactly one of gate or harm")
        elif "gate" in m:
            gates += 1
            out += _gate(name, m["gate"])
        elif not (isinstance(m["harm"], dict) and _num(m["harm"].get("margin")) and m["harm"]["margin"] >= 0):
            out.append(f"the harm of {name!r} needs a margin of 0 or more")
    if signal and not gates:
        out.append("a signal needs at least one gate among the scouter's measures")
    if gates and not any(isinstance(m, dict) and "harm" in m for m in ms):
        out.append("the scouter declares a gate and no harm: rule 7, every gain is read beside its harms "
                   "(declare at least one harm, with a margin)")
    ml = s.get("min_lives", 3)
    if not _int(ml) or ml < 2:
        out.append("min_lives must be a whole number of at least 2")
    per_g = (a.get("forks") or {}).get("per_g", 20) if isinstance(a.get("forks"), dict) else 20
    mf = s.get("min_forks", per_g)
    if not _int(mf) or mf < 1 or (_int(per_g) and mf > per_g):
        out.append("min_forks must be a whole number from 1 to forks.per_g (all of them by default)")
    return out + _exam_counts(s, ms)


def _words(a):
    w = a.get("words")
    if w is None:
        return []
    if not (isinstance(w, list) and all(isinstance(x, dict) and _text(x.get("who")) and _text(x.get("allows"))
                                        and _text(x.get("date")) for x in w)):
        return ["every entry of words needs a who, a date and an allows"]
    return []


def _enough(a):
    """Trunks enough to be measured at all: min_lives lives of each class that is scouted."""
    s, trunks = a.get("scouter"), a.get("trunks")
    if not (isinstance(s, dict) and s.get("measures") and isinstance(trunks, list)) or not _int(s.get("min_lives", 3)):
        return []
    ml = s.get("min_lives", 3)
    have = [t.get("class") for t in trunks if isinstance(t, dict)]
    out = []
    if have.count("development") < ml:
        out.append(f"{have.count('development')} development trunks cannot give min_lives {ml} lives: "
                   "no rung could ever be measured")
    if have.count("sealed") and have.count("sealed") < ml:
        out.append(f"{have.count('sealed')} sealed trunks cannot give min_lives {ml} lives: the sealed life could not be ruled on")
    return out


def check(attempt, binding=None):
    if not isinstance(attempt, dict):
        return ["the attempt must be a JSON object"]
    out = []
    if not (_int(attempt.get("haeresiarch")) and attempt["haeresiarch"] == FORMAT):
        out.append(f"the format number must be \"haeresiarch\": {FORMAT}")
    world = attempt.get("world")
    if not (isinstance(world, dict) and _text(world.get("binding"))):
        out.append("world must name a binding")
    if not _text(attempt.get("owner")):
        out.append("the attempt needs an owner (text): the one whose word opens a training run and each loading of the resident")
    out += _resident(attempt)
    out += _ladder(attempt)
    signal = bool(attempt.get("signal"))
    out += _trunks(attempt, binding, signal)
    out += _forks(attempt) + _signal(attempt) + _sampler(attempt) + _real(attempt)
    out += _scouter(attempt, binding, signal) + _words(attempt) + _enough(attempt)
    hook = getattr(binding, "check_attempt", None)
    if not out and callable(hook):
        out += list(hook(attempt))
    return out


def warnings(attempt):
    """Things a sound attempt does that its author may not mean (an empty list when none)."""
    out = []
    trunks = [t for t in attempt.get("trunks") or [] if isinstance(t, dict) and _int(t.get("days"))]
    if (attempt.get("scouter") or {}).get("measures") and trunks:
        reach = max(t["days"] for t in trunks)
        out += [f"rung {n!r} (G={g}): no trunk lives {g} days, so no fork is drawn there and the rung stays 'not measured'"
                for n, g in ladder_of(attempt) if g > reach]
    return out


def load_attempt(path, binding=None):
    try:
        with open(path, encoding="utf-8") as f:
            attempt = json.load(f)
    except (OSError, ValueError) as e:
        raise AttemptError([f"the attempt file {path} cannot be read as JSON ({e})"]) from None
    problems = check(attempt, binding)
    if problems:
        raise AttemptError(problems)
    return attempt


# ---- plan ------------------------------------------------------------------------------

def _seed_of(binding, name, *args):
    fn = getattr(binding, name, None)
    return fn(*args) if fn else None


def _run(kind, rid, args, folder, **more):
    return {"id": rid, "kind": kind, **more, "out": folder, "command": args, "shell": shlex.join(args)}


def fork_ids(attempt):
    """{(trunk, g): [fork ids]} the plan draws: a rung is reached only by a trunk that lives that long."""
    per_g = {"per_g": 20, **(attempt.get("forks") or {})}["per_g"]
    return {(t["id"], g): [f"{t['id']}-g{g}-k{k}" for k in range(per_g)]
            for t in attempt["trunks"] for _, g in ladder_of(attempt) if g <= t["days"]}


def _word_ok(w, owner):
    return (isinstance(w, dict) and _text(owner) and w.get("who") == owner and _text(w.get("date")) and _text(w.get("allows")))


def _brings_in(e):
    """True for an entry that brings an attempt into the passport: the birth, or the cycle that `declare` writes
    (it carries `trunks`; a cycle that notes a training run never does)."""
    return (isinstance(e, dict) and isinstance(e.get("body"), dict) and e.get("kind") in ("birth", "cycle")
            and (e["kind"] == "birth" or "trunks" in e["body"]) and _text(e["body"].get("attempt_sha256")))


def cycle_span(entries, sha):
    """(start, end) indexes of the cycle of the attempt with this sha256: the latest entry that brought it in, and the next
    that brought in another (len(entries) if none). None if the passport was never given this attempt."""
    entries = list(entries)
    ins = [i for i, e in enumerate(entries) if _brings_in(e)]
    mine = [i for i in ins if entries[i]["body"]["attempt_sha256"] == sha]
    if not mine:
        return None
    start = mine[-1]
    return start, next((i for i in ins if i > start), len(entries))


def words_in_force(attempt, entries=()):
    """The owner's words that count: the attempt's own `words`, and the bodies of the passport's `word` entries that lie in
    the cycle of this attempt (after the entry that brought it in, before the next that brought in another), each of the
    attempt's owner, with a date and an allows. A word of anybody else opens nothing. A passport not given this
    attempt adds nothing."""
    owner = attempt.get("owner")
    words = attempt.get("words") if isinstance(attempt.get("words"), list) else []
    entries = [e for e in entries if isinstance(e, dict)]
    span = cycle_span(entries, digest(canonical(attempt)))
    inside = entries[span[0] + 1:span[1]] if span else []
    bodies = [e.get("body") for e in inside if e.get("kind") == "word"]
    return [{"who": w["who"], "date": w["date"], "allows": w["allows"]} for w in list(words) + bodies if _word_ok(w, owner)]


def allowed(attempt, entries, what):
    """True if a word in force allows exactly `what`."""
    return any(w["allows"] == what for w in words_in_force(attempt, entries))


def _planned_exams(attempt, binding, out):
    """One exam for each development and sealed trunk and each rung it reaches, when the scouter asks any exam measure."""
    s = attempt.get("scouter") or {}
    if not any(is_exam(m.get("name")) for m in s.get("measures") or [] if isinstance(m, dict)):
        return None
    n, exams = s.get("exam_items", 40), []
    for t in attempt["trunks"]:
        for _, g in ladder_of(attempt):
            if t["class"] == "training" or g > t["days"]:
                continue
            eid, folder = exam_fork(t["id"], g), os.path.join(out, "exams", exam_fork(t["id"], g))
            args = ["python3", "-m", "haeresiarch", "exam", "--binding", binding.NAME, "--life", os.path.join(out, "lives", t["id"]),
                    "--at", str(g), "--n", str(n), "--seed", str(t["seed"]), "--out", folder]
            exams.append({"id": eid, "trunk": t["id"], "g": g, "class": t["class"], "out": folder, "command": args,
                          "shell": shlex.join(args)})
    return exams


def plan(attempt, binding, mind, out, entries=()):
    """The exact commands, in order. Extras given to the binding: trunk["folder"] (where the trunk is
    lived), trunk["fork_days"] and trunk["prologue"] (the folder the room pins the first morning in);
    every command takes arm= ("base" or "resident": whose replies the life holds) and a control takes
    prologue=. Training trunks and their forks are lived by the sampler arm, every other trunk by the base (so a
    resident sampler holds only the training lives); each development and sealed
    fork is run twice, once for each arm (the resident's in out/resident/forks). A command of the
    resident arm is written only if the owner allowed `load:<resident>` (the attempt's words, or the
    passport's entries): otherwise it is listed under "held". A binding may add fork_seed(trunk, g, k)
    and control_seed(g, k) so the plan can show seeds. When the scouter asks an exam measure, "exams"
    holds the command that draws each trunk's exam at each rung it reaches."""
    switches = (attempt.get("world") or {}).get("switches")
    fk = {"days": 1, "per_g": 20, **(attempt.get("forks") or {})}
    sampler = attempt.get("sampler", "base")
    name = attempt["resident"]["name"]
    load = allowed(attempt, entries, f"load:{name}")
    out = str(out)
    prologue = os.path.join(out, "prologue")
    trunks, forks, controls, held = [], [], [], []

    def may(arm, kind, rid):
        if arm == "resident" and not load:
            held.append({"id": rid, "kind": kind, "arm": arm, "needs": f"load:{name}"})
        return arm != "resident" or load

    top = max(t["days"] for t in attempt["trunks"])
    for t in attempt["trunks"]:
        folder = os.path.join(out, "lives", t["id"])
        tr = dict(t, folder=folder, fork_days=fk["days"], prologue=prologue)
        lives = sampler if t["class"] == "training" else "base"       # the resident lives the lives that yield its own material only
        if may(lives, "trunk", t["id"]):
            trunks.append(_run("trunk", t["id"], list(binding.trunk_command(tr, mind, switches, folder, arm=lives)), folder,
                               trunk=t["id"], seed=t["seed"], arm=lives, **{"class": t["class"], "days": t["days"]}))
        for _, g in ladder_of(attempt):
            for k in range(fk["per_g"]) if g <= t["days"] else ():
                fid = f"{t['id']}-g{g}-k{k}"
                for arm in ([sampler] if t["class"] == "training" else ["base", "resident"]):
                    own = t["class"] == "training" or arm == "base"
                    path = os.path.join(out, "forks", fid) if own else os.path.join(out, "resident", "forks", fid)
                    if may(arm, "fork", fid):
                        forks.append(_run("fork", fid, list(binding.fork_command(tr, g, k, mind, switches, path, arm=arm)), path,
                                          trunk=t["id"], g=g, k=k, arm=arm, seed=_seed_of(binding, "fork_seed", tr, g, k),
                                          **{"class": t["class"]}))
    for _, g in ladder_of(attempt):
        for k in range(fk["per_g"]) if g <= top else ():
            cid = f"control-g{g}-k{k}"
            path = os.path.join(out, "controls", cid)
            controls.append(_run("control", cid, list(binding.control_command(g, k, mind, switches, path, arm="base",
                                                                              prologue=prologue)), path,
                                 g=g, k=k, arm="base", seed=_seed_of(binding, "control_seed", g, k)))
    exams = _planned_exams(attempt, binding, out)
    order = [{"step": 1, "do": "live every trunk straight on, every morning saved",
              "trunks": [t["id"] for t in trunks], "note": "run two side by side"}]
    for _, g in ladder_of(attempt):
        here = [f for f in forks if f["g"] == g and (f["class"] == "training" or f["arm"] == "base")]
        if not here and not any(c["g"] == g for c in controls):
            continue
        order.append({"step": len(order) + 1, "do": f"run the forks at G={g}", "g": g,
                      "material": [f["id"] for f in here if f["class"] == "training"],
                      "development": [f["id"] for f in here if f["class"] == "development"],
                      "sealed": [f["id"] for f in here if f["class"] == "sealed"],
                      "controls": [c["id"] for c in controls if c["g"] == g]})
    if exams:
        order.append({"step": len(order) + 1, "do": "draw each trunk's exam, ask it of both arms, mark it", "exams": [e["id"] for e in exams]})
    classes = {c: {"may": MAY[c], "trunks": [t["id"] for t in attempt["trunks"] if t["class"] == c]} for c in CLASSES}
    res = {"plan": 1, "attempt": attempt.get("attempt"), "attempt_sha256": digest(canonical(attempt)), "binding": binding.NAME,
           "switches": switches, "mind": mind, "out": out, "prologue": prologue, "sampler": sampler, "forks_per_g": fk,
           "classes": classes, "trunks": trunks, "forks": forks, "controls": controls, "held": held, "order": order}
    if exams is not None:
        res["exams"] = exams
    return res


# ---- reading lives ---------------------------------------------------------------------

def bucket_of(g):
    for lo, hi in BUCKETS:
        if lo <= g <= hi:
            return (lo, hi)
    return None


def _values(days, name):
    return [d["measures"][name] for d in days if _num((d.get("measures") or {}).get(name))]


def _by_life(days):
    """The complete days of each life, by G. Control days are no life of the room's ladder: they stay out."""
    lives = {}
    for d in days:
        if d.get("complete") and not d.get("control"):
            lives.setdefault(d["life"], []).append(d)
    return {k: sorted(v, key=lambda d: d["g"]) for k, v in lives.items()}


def _quartiles(vals):
    if len(vals) == 1:
        return vals[0], vals[0]
    q = statistics.quantiles(vals, n=4, method="inclusive")
    return q[0], q[2]


def _trunk_of(d):
    """The trunk a day belongs to: a fork's, else the life itself."""
    return d.get("trunk") or d["life"]


def _stats(days, name, field):
    """lives, trunks, days, median, quartiles over days, the median of per-life medians and of per-trunk medians."""
    per_life, per_trunk = {}, {}
    for d in days:
        if _num((d.get(field) or {}).get(name)):
            per_life.setdefault(d["life"], []).append(d[field][name])
            per_trunk.setdefault(_trunk_of(d), []).append(d[field][name])
    flat = [v for vs in per_life.values() for v in vs]
    row = {"lives": len(per_life), "trunks": len(per_trunk), "days": len(flat), "median": None, "q1": None, "q3": None,
           "median_of_life_medians": None, "median_of_trunk_medians": None}
    if flat:
        row["median"] = statistics.median(flat)
        row["q1"], row["q3"] = _quartiles(flat)
        row["median_of_life_medians"] = statistics.median(statistics.median(v) for v in per_life.values())
        row["median_of_trunk_medians"] = statistics.median(statistics.median(v) for v in per_trunk.values())
    return row


def _bucket_rows(complete, name, field, at="g"):
    """One row per bucket of `at` (the day's G, or a control's calendar G): see _stats."""
    return [{"bucket": f"{lo}" if lo == hi else f"{lo}-{hi}", "lo": lo, "hi": hi,
             **_stats([d for d in complete if lo <= d[at] <= hi], name, field)} for lo, hi in BUCKETS]


def _anchor(d):
    """True for the day a fork started at: its g is the G of its folder's name (a later day of a longer fork is not)."""
    found = FORK_NAME.search(str(d.get("life")))
    return not found or d["g"] == int(found.group(1))


def _rung_rows(forks, ctl, name):
    """One row for each exact G that has fork days: the forks at that G (the anchor day of each fork, the day whose g
    is the G it started at) beside the controls whose calendar is that G, and the difference of their medians."""
    rows = []
    for g in sorted({d["g"] for d in forks}):
        here = [d for d in ctl if d["calendar"] == g]
        row = {"g": g, "forks": _stats([d for d in forks if d["g"] == g], name, "measures"),
               "controls": _stats(here, name, "measures") if here else None, "difference": None}
        if row["controls"] and row["forks"]["median"] is not None and row["controls"]["median"] is not None:
            row["difference"] = row["forks"]["median"] - row["controls"]["median"]
        rows.append(row)
    return rows


def _net(rows, controls):
    """For each bucket where the forks' and trunks' days and the controls' days both exist: the one against the other."""
    out = []
    for r, c in zip(rows, controls):
        if r["median"] is not None and c["median"] is not None:
            out.append({"bucket": r["bucket"], "median": r["median"], "controls_median": c["median"],
                        "difference": r["median"] - c["median"]})
    return out


def curve(days, measures, record=()):
    """Per measure and bucket: lives, trunks, days, median, quartiles over days, median of per-life
    medians and of per-trunk medians (a fork's trunk, else the life itself). The same for each field of the
    record the days carry (the ledger he wakes to: its size, by G), under "record", for the names in `record`.
    Per measure, the drift of each life with six complete days: mean of its first third against its last third.
    Control days (a first day lived on the calendar date of a rung: "control": True, "calendar": G) are none of
    these: they are read apart under "controls", per measure and bucket of their calendar G (their "trunks" column
    is blank: each control is its own life), and "net" sets each bucket's median of the others' days against the
    controls' (both empty when there are no controls). "rungs" reads by exact G, for each measure, where fork days
    exist (the day each fork started at, among the days with "trunk"): the forks whose g is that G beside the controls whose calendar is that G, and the
    difference (empty when there are no forks). Only complete days count; null values are skipped. A control day
    without a whole-number calendar, or a day of a life named like a fork that carries no "trunk", is a RulingError."""
    complete = [d for d in days if d.get("complete")]
    own = [d for d in complete if not d.get("control")]
    ctl = [d for d in complete if d.get("control")]
    for d in ctl:
        if not _int(d.get("calendar")):
            raise RulingError(f"a control day of life {d.get('life')!r} has no calendar (the whole-number G of its date): "
                              "a control is read by the date it was lived on")
    for d in own:
        if not d.get("trunk") and FORK_NAME.search(str(d.get("life"))):
            raise RulingError(f"life {d.get('life')!r} is named like a fork (<trunk>-g<G>-k<K>) but its day carries no trunk: "
                              "the binding's read_life must name the trunk a fork came from")
    res = {"buckets": [list(b) for b in BUCKETS], "outside_buckets": sum(1 for d in own if not bucket_of(d["g"]))
           + sum(1 for d in ctl if not bucket_of(d["calendar"])),
           "measures": {}, "record": {}, "drift": {}, "controls": {}, "net": {}, "rungs": {}}
    forks = [d for d in own if d.get("trunk") and _anchor(d)]
    lives = _by_life(days)
    for name in measures:
        res["measures"][name] = _bucket_rows(own, name, "measures")
        if ctl:
            res["controls"][name] = _bucket_rows(ctl, name, "measures", at="calendar")
            for r in res["controls"][name]:
                r["trunks"] = None                  # a control is its own life: the column would only repeat "lives"
            res["net"][name] = _net(res["measures"][name], res["controls"][name])
        if forks:
            res["rungs"][name] = _rung_rows(forks, ctl, name)
        drift = []
        for life, ds in sorted(lives.items()):
            if len(ds) < 6:
                continue
            third = len(ds) // 3
            first, last = _values(ds[:third], name), _values(ds[-third:], name)
            if first and last:
                a, b = statistics.mean(first), statistics.mean(last)
                drift.append({"life": life, "days": len(ds), "first_third": a, "last_third": b, "change": b - a})
        res["drift"][name] = drift
    for name in record:
        res["record"][name] = _bucket_rows(own, name, "record")
    return res


def record_names(days):
    """The names of the record's fields that any of the days carries, sorted."""
    return sorted({k for d in days if not d.get("control") for k in (d.get("record") or {})})


def _robust_z(x, xs):
    med = statistics.median(xs)
    mad = statistics.median(abs(v - med) for v in xs)
    if mad:
        return 0.6745 * (x - med) / mad
    spread = statistics.mean(abs(v - med) for v in xs)
    return (x - med) / (1.2533 * spread) if spread else 0.0


def tails(days, measures, k=3):
    """The k lives furthest from the others, by robust z of their per-measure means.
    Returns {"tails": [...], "lives": n, "why": None or the reason the list is empty}."""
    names = list(measures)
    vectors = {}
    for life, ds in _by_life(days).items():
        if len(ds) >= 3:
            vectors[life] = {"days": len(ds), "means": {m: (statistics.mean(v) if (v := _values(ds, m)) else None)
                                                         for m in names}}
    if len(vectors) < 4:
        return {"tails": [], "lives": len(vectors),
                "why": f"only {len(vectors)} lives have three complete days; at least four are needed to say which lie furthest"}
    rows = []
    for life, v in sorted(vectors.items()):
        z = {}
        for m in names:
            xs = [w["means"][m] for w in vectors.values() if w["means"][m] is not None]
            z[m] = _robust_z(v["means"][m], xs) if v["means"][m] is not None and len(xs) >= 2 else None
        seen = {m: abs(x) for m, x in z.items() if x is not None}
        top = max(sorted(seen), key=lambda m: seen[m]) if seen else None
        rows.append({"life": life, "days": v["days"], "means": v["means"], "z": z,
                     "max_abs_z": seen[top] if top else None, "measure": top})
    rows.sort(key=lambda r: (-(r["max_abs_z"] or 0), r["life"]))
    return {"tails": rows[:k], "lives": len(vectors), "why": None}


def score_rows(days, arm, trunk, fork):
    """Score rows from the days of one fork: one row per complete day and non-null measure,
    item "day<g>". The arm says whose reply the day holds."""
    return [{"arm": arm, "trunk": trunk, "g": d["g"], "fork": fork, "item": f"day{d['g']}", "measure": m, "value": v}
            for d in days if d.get("complete") for m, v in sorted((d.get("measures") or {}).items()) if _num(v)]


# ---- standing --------------------------------------------------------------------------

def _mean(xs):
    return sum(xs) / len(xs)


def _interval(gains):
    """The 0.95 interval of the mean of the trunks' gains: t, two-sided, and honest at 2 lives or 200."""
    n = len(gains)
    mean = _mean(gains)
    if n < 2:
        return [mean, mean]
    t = [v for df, v in T95 if df <= n - 1][-1]
    half = t * statistics.stdev(gains) / math.sqrt(n)
    return [mean - half, mean + half]


def _items_of(rows, fork):
    return {i for f, i in rows if f == fork}


def _matched(b, r, fork):
    """Both arms answered the fork with the same items, or (the items named differently) with as many. An arm
    that left out some of a fork's items, and the other not, has not answered the fork the other did."""
    ib, ir = _items_of(b, fork), _items_of(r, fork)
    return ib == ir or (not ib & ir and len(ib) == len(ir))


def _per_trunk(cell, expected, need, exam=False):
    """One entry for each trunk either arm has rows for. A trunk is measured only on the forks both arms
    answered with the same items, and only if there are `need` of them (min_forks); what each arm lacks is
    listed, and so are the forks whose items differ. On an exam measure there is one fork, and a trunk is
    measured only if both arms answered the same items, and at least `need` of them (min_items)."""
    out = []
    for t in sorted(set(cell["base"]) | set(cell["resident"])):
        b, r = cell["base"].get(t, {}), cell["resident"].get(t, {})
        if exam:
            out.append(_exam_trunk(t, b, r, need))
            continue
        fb, fr = {f for f, _ in b}, {f for f, _ in r}
        paired = sorted(f for f in fb & fr if _matched(b, r, f))
        row = {"trunk": t, "measured": len(paired) >= need, "forks": len(paired), "forks_expected": len(expected.get(t, ())),
               "forks_base": len(fb), "forks_resident": len(fr),
               "forks_missing": sorted(set(expected.get(t, ())) - set(paired)),
               "forks_mismatched": sorted((fb & fr) - set(paired)), "pairing": None, "pairs": 0}
        if row["measured"]:
            b = {k: v for k, v in b.items() if k[0] in paired}
            r = {k: v for k, v in r.items() if k[0] in paired}
            keys = sorted(set(b) & set(r), key=repr)
            if len(keys) == len(b) == len(r):
                bm, rm, how = _mean([_mean(b[k]) for k in keys]), _mean([_mean(r[k]) for k in keys]), "item"
            else:
                bm, rm, how = (_mean([v for vs in b.values() for v in vs]),
                               _mean([v for vs in r.values() for v in vs]), "trunk")
            row.update(pairing=how, pairs=len(keys), base=bm, resident=rm)
        out.append(row)
    return out


def _exam_trunk(trunk, b, r, need):
    ib, ir = {i for _, i in b}, {i for _, i in r}
    row = {"trunk": trunk, "measured": ib == ir and len(ib) >= need, "items": len(ib & ir), "items_base": len(ib),
           "items_resident": len(ir), "items_missing": sorted(ib ^ ir, key=str), "pairing": None, "pairs": 0}
    if row["measured"]:
        mean = lambda rows: _mean([_mean(v) for v in rows.values()])
        row.update(pairing="item", pairs=len(ib), base=mean(b), resident=mean(r))
    return row


def _cell(cell, spec, better, min_lives, g, expected, need):
    kind = "gate" if "gate" in spec else "harm"
    exam = is_exam(spec["name"])
    res = {"measure": spec["name"], "kind": kind, "g": g, "better": better, "min_lives": min_lives,
           "min_items" if exam else "min_forks": need}
    res["bar" if kind == "gate" else "margin"] = spec[kind]["gain" if kind == "gate" else "margin"]
    if kind == "gate":
        res["hold"] = spec["gate"]["hold"]
    every = _per_trunk(cell, expected, need, exam)
    per = [p for p in every if p["measured"]]
    res["trunks"] = len(per)
    res["per_trunk"] = every
    if len(per) < min_lives:
        res["status"] = "not measured"
        return res
    sign = 1 if better == "higher" else -1
    gains = [sign * (p["resident"] - p["base"]) for p in per]
    base = _mean([p["base"] for p in per])
    res.update(base_mean=base, resident_mean=_mean([p["resident"] for p in per]), gain=_mean(gains))
    res["relative_gain"] = res["gain"] / abs(base) if base else None
    res["interval"] = lo_hi = _interval(gains)
    if kind == "gate":
        ok = res["relative_gain"] is not None and res["relative_gain"] >= res["bar"] and lo_hi[0] > 0
        res["status"] = "stands" if ok else "holds" if lo_hi[0] >= -res["hold"] else "does not stand"
    else:
        res["status"] = "passes" if lo_hi[0] >= -res["margin"] else "exceeded"
    return res


def _rung_status(cells):
    """A measured failure is a failure, whatever else is unread. A rung needs at least one gate cell and
    every cell measured; it stands when every gate stands and holds when some gate only holds."""
    if any(c["status"] in ("does not stand", "exceeded") for c in cells):
        return "does not stand"
    gates = [c for c in cells if c["kind"] == "gate"]
    if not gates or any(c["status"] == "not measured" for c in cells):
        return "not measured"
    return "stands" if all(c["status"] == "stands" for c in gates) else "holds"


def _row(i, r):
    """One score row, or a RulingError naming it."""
    if not isinstance(r, dict):
        raise RulingError(f"score row {i} is not an object")
    if r.get("arm") not in ("base", "resident"):
        raise RulingError(f"score row {i} names arm {r.get('arm')!r}; it must be base or resident")
    for key in ("trunk", "fork", "measure"):
        if not isinstance(r.get(key), str):
            raise RulingError(f"score row {i} needs a {key} that is text, not {r.get(key)!r}")
    if not _int(r.get("g")):
        raise RulingError(f"score row {i} needs g as a whole number, not {r.get('g')!r}")
    if not (r.get("item") is None or isinstance(r["item"], str) or _num(r["item"])):
        raise RulingError(f"score row {i} needs an item that is text or a number, not {r.get('item')!r}")
    if not _num(r.get("value")):
        raise RulingError(f"score row {i} has a value that is not a finite number ({r.get('value')!r})")
    return r


def _forks_of(planned, trunk, g, measure):
    """The forks a row of this measure may name for (trunk, g): the plan's, or the exam alone on an exam measure."""
    ids = planned.get((trunk, g), ())
    if is_exam(measure):
        return [exam_fork(trunk, g)] if ids else []
    return ids


def _read_rows(attempt, scores, want):
    """The score rows as {(g, measure): {"base": {trunk: {(fork, item): [value]}}, "resident": ...}} for the
    trunks of class `want`, and the counts of rows used, ignored and of the other class. A row that is not a row,
    names an arm, trunk or fork it may not, repeats an earlier row (one value for each arm, fork, item and measure,
    whichever file it came from), or comes from a training trunk is a RulingError naming it (rule 3)."""
    classes = {t["id"]: t["class"] for t in attempt["trunks"]}
    by_name = {m["name"] for m in (attempt.get("scouter") or {}).get("measures") or []}
    rungs = {g for _, g in ladder_of(attempt)}
    planned = fork_ids(attempt)
    table, used, ignored, skipped, seen = {}, 0, 0, 0, {}
    for i, r in enumerate(scores, 1):
        r = _row(i, r)
        trunk = r["trunk"]
        key = (r["arm"], trunk, r["fork"], r.get("item"), r["measure"])
        if key in seen:
            raise RulingError(f"score row {i} repeats row {seen[key]} (arm {r['arm']!r}, fork {r['fork']!r}, item "
                              f"{r.get('item')!r}, measure {r['measure']!r}): a value is given once, in one file only")
        seen[key] = i
        if trunk not in classes:
            raise RulingError(f"score row {i} names trunk {trunk!r}, which the attempt does not declare")
        if classes[trunk] == "training":
            raise RulingError(f"score row {i} comes from training trunk {trunk!r}: "
                              "a trunk that trains the resident cannot be scouted (rule 3)")
        if classes[trunk] != want:
            skipped += 1
        elif r["g"] not in rungs or r["measure"] not in by_name:
            ignored += 1
        else:
            if r["fork"] not in _forks_of(planned, trunk, r["g"], r["measure"]):
                what = (f"the exam of trunk {trunk!r} at G={r['g']} ({exam_fork(trunk, r['g'])!r}), the only fork an exam measure is read on"
                        if is_exam(r["measure"]) else f"a fork the plan draws from trunk {trunk!r} at G={r['g']}")
                raise RulingError(f"score row {i}: fork {r['fork']!r} is not {what}")
            cell = table.setdefault((r["g"], r["measure"]), {"base": {}, "resident": {}})
            cell[r["arm"]].setdefault(trunk, {}).setdefault((r["fork"], r.get("item")), []).append(r["value"])
            used += 1
    return table, {"used": used, "ignored": ignored, "other_class": skipped}


def _sound(attempt, binding):
    problems = check(attempt, binding)
    if problems:
        raise AttemptError(problems)
    scouter = attempt.get("scouter") or {}
    specs = list(scouter.get("measures") or [])
    if not any("gate" in m for m in specs):
        raise RulingError("the attempt's scouter declares no gate, so nothing can stand: a rank needs something measured")
    return scouter, specs


def _need(scouter, attempt, name):
    """How many forks (or, on an exam measure, items) a trunk needs to be measured."""
    if is_exam(name):
        return scouter.get("min_items", 20)
    per_g = {"per_g": 20, **(attempt.get("forks") or {})}["per_g"]
    return scouter.get("min_forks", per_g)


def _expected(attempt, planned, g, want):
    classes = {t["id"]: t["class"] for t in attempt["trunks"]}
    return {t: ids for (t, gg), ids in planned.items() if gg == g and classes[t] == want}


def standing(attempt, binding, scores, sealed=False, entries=()):
    """The ruling. A gate stands, holds or does not stand; a rung stands, holds, does not stand or is not measured;
    the rank is the highest rung that stands within the run from the bottom that stands or holds, and holds_to the
    highest G of that run. The owner and the words in force (the attempt's, and the passport's `entries`) are written in."""
    scouter, specs = _sound(attempt, binding)
    want = "sealed" if sealed else "development"
    ladder = ladder_of(attempt)
    planned = fork_ids(attempt)
    table, rows = _read_rows(attempt, scores, want)
    name = attempt["resident"]["name"]
    if any(r["arm"] == "resident" for r in scores) and not allowed(attempt, entries, f"load:{name}"):
        raise RulingError(f"the resident's rows are ruled on only if the owner's word let it be loaded (rule 9): the attempt's "
                          f"words or the passport hold no word of {attempt.get('owner')!r}, with a date, that allows exactly 'load:{name}'")
    min_lives = scouter.get("min_lives", 3)
    out_rungs, density, rank, holds_to, climbing = [], None, None, None, True
    for name, g in ladder:
        expected = _expected(attempt, planned, g, want)
        cells = []
        for m in specs:
            cell = table.get((g, m["name"]), {"base": {}, "resident": {}})
            cells.append(_cell(cell, m, measure_spec(binding, m["name"])["better"], min_lives, g, expected,
                               _need(scouter, attempt, m["name"])))
        status = _rung_status(cells)
        climbing = climbing and status in ("stands", "holds")
        if climbing:
            holds_to = g
            if status == "stands":
                density, rank = g, name
        out_rungs.append({"rank": name, "g": g, "status": status, "cells": cells})
    per_g = {"per_g": 20, **(attempt.get("forks") or {})}["per_g"]
    return {"attempt_sha256": digest(canonical(attempt)), "sealed": sealed, "classes_used": want,
            "owner": attempt.get("owner"), "words": words_in_force(attempt, entries),
            "density": density, "rank": rank, "holds_to": holds_to, "min_lives": min_lives,
            "min_forks": scouter.get("min_forks", per_g), "min_items": scouter.get("min_items", 20),
            "interval": dict(INTERVAL), "rows": rows, "rungs": out_rungs}


# ---- headroom --------------------------------------------------------------------------

def _units(rows, exam):
    """{unit: mean value}: a fork's (or, on an exam, an item's): the things the noise split deals out."""
    by = {}
    for (fork, item), vs in rows.items():
        by.setdefault(item if exam else fork, []).extend(vs)
    return {u: _mean(v) for u, v in by.items()}


def _halves(units, exam):
    """(even, odd) unit values: forks by their k, an exam's items by their sorted ids, dealt alternately."""
    if exam:
        ids = sorted(units, key=str)
        return [units[i] for i in ids[0::2]], [units[i] for i in ids[1::2]]
    ks = {u: int(m.group(1)) for u in units if (m := re.search(r"-k(\d+)$", u))}
    return [units[u] for u, k in ks.items() if k % 2 == 0], [units[u] for u, k in ks.items() if k % 2 == 1]


def _noise(trunks, sign, exam):
    """(noise_split, noise, None) or (None, None, why). noise_split is the half-width of the interval of the trunks'
    odd-against-even gains: each half holds half the forks. noise is that over the square root of 2: what both arms on
    all the forks, unpaired, would show of a null resident. Pairing both arms on the same morning can only narrow
    it (the fork effect cancels); the base alone cannot say by how much."""
    gains = []
    for units in trunks:
        even, odd = _halves(units, exam)
        if not even or not odd:
            return None, None, ("a trunk has fewer than 2 " + ("items" if exam else "forks")
                                + ", or none on one side of the split: its even and odd cannot be set against each other")
        gains.append(sign * (_mean(odd) - _mean(even)))
    lo, hi = _interval(gains)
    return (hi - lo) / 2, (hi - lo) / 2 / math.sqrt(2), None


def _headroom_cell(spec, spec_of, g, rows, scouter, attempt):
    name, exam = spec["name"], is_exam(spec["name"])
    need, min_lives = _need(scouter, attempt, name), scouter.get("min_lives", 3)
    units = {t: _units(r, exam) for t, r in sorted(rows.items())}
    per = {t: u for t, u in units.items() if len(u) >= need}
    res = {"measure": name, "g": g, "better": spec_of["better"], "bar": spec["gate"]["gain"], "hold": spec["gate"]["hold"],
           "min_lives": min_lives, "min_items" if exam else "min_forks": need, "trunks": len(per),
           "per_trunk": [{"trunk": t, "measured": t in per, "items" if exam else "forks": len(u)} for t, u in units.items()]}
    if len(per) < min_lives:
        res["status"] = "not measured"
        return res
    sign = 1 if spec_of["better"] == "higher" else -1
    base = _mean([_mean(list(u.values())) for u in per.values()])
    res.update(base_mean=base, bar_units=spec["gate"]["gain"] * abs(base))
    res["noise_split"], res["noise"], note = _noise(list(per.values()), sign, exam)
    res["noise_df"] = len(per) - 1
    if note:
        res["noise_note"] = note
    best = spec_of.get("best")
    if best is not None:
        res["best"] = best
    res["perfect_gain"] = sign * (best - base) if best is not None else None
    res["perfect_relative"] = res["perfect_gain"] / abs(base) if best is not None and base else None
    if not base or (res["perfect_relative"] is not None and res["perfect_relative"] < spec["gate"]["gain"]):
        res["status"] = "no headroom"
    elif res["noise"] is None:
        res["status"] = "noise unknown"
    elif res["bar_units"] <= res["noise"]:          # a gain at the bar then has an interval from zero: it cannot stand
        res["status"] = "below unpaired noise"
    else:
        res["status"] = "headroom"
    return res


def headroom(attempt, binding, scores):
    """What there is to gain, from the base's own forks alone: for each gate at each rung, the base's mean, the
    declared gain in the measure's units, the noise of this design (the base's even forks against its odd, scaled to
    the full count of forks: "noise_split" is the raw half-width; pairing can only narrow it), and what a resident at
    the measure's best value would gain. Development trunks only; resident rows are validated and then ignored.
    Status: not measured, no headroom, noise unknown, below unpaired noise, headroom;
    "stops" is true on a cell whose status is no headroom (it ends a cycle), false otherwise."""
    scouter, specs = _sound(attempt, binding)
    table, rows = _read_rows(attempt, scores, "development")
    rungs = []
    for name, g in ladder_of(attempt):
        cells = [_headroom_cell(m, measure_spec(binding, m["name"]), g, table.get((g, m["name"]), {"base": {}})["base"], scouter, attempt)
                 for m in specs if "gate" in m]
        for c in cells:
            c["stops"] = c["status"] == "no headroom"
        rungs.append({"rank": name, "g": g, "cells": cells})
    return {"attempt_sha256": digest(canonical(attempt)), "classes_used": "development", "rows": rows,
            "interval": dict(INTERVAL, of="odd-against-even gain of each trunk's base forks, one gain a trunk"), "rungs": rungs}


# ---- passport --------------------------------------------------------------------------

class Passport:
    """One resident's record: a JSON list, one entry per line, each chained to the one before."""

    def __init__(self, path):
        self.path = str(path)

    def entries(self):
        if not os.path.exists(self.path):
            return []
        with open(self.path, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            raise ValueError("a passport file holds a list of entries")
        return data

    def add(self, kind, body, when):
        if kind not in KINDS:
            raise ValueError(f"an entry is one of {', '.join(KINDS)}, not {kind!r}")
        es = self.entries()
        if not es and kind != "birth":
            raise ValueError("the first entry of a passport must be a birth")
        if es and kind == "birth":
            raise ValueError("a passport has one birth")
        if es and self.verify():
            raise ValueError("this passport is broken; nothing is added to it")
        entry = {"n": len(es) + 1, "kind": kind, "when": when, "body": body,
                 "prev": es[-1]["sha256"] if es else None}
        entry["sha256"] = digest(canonical(entry))
        lines = ",\n".join(json.dumps(e, sort_keys=True, ensure_ascii=False) for e in es + [entry])
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write("[\n" + lines + "\n]\n")
        os.replace(tmp, self.path)
        return json.loads(json.dumps(entry))

    def verify(self):
        try:
            es = self.entries()
        except (OSError, ValueError) as e:
            return [f"the passport cannot be read: {e}"]
        problems, prev = [], None
        for i, e in enumerate(es, 1):
            if not (isinstance(e, dict) and {"n", "kind", "when", "body", "prev", "sha256"} <= set(e)):
                problems.append(f"entry {i} is not a whole entry")
                break
            label = f"entry {i} ({e['kind']})"
            if e["n"] != i:
                problems.append(f"{label} is numbered {e['n']}")
            if e["kind"] not in KINDS or (i == 1 and e["kind"] != "birth"):
                problems.append(f"{label} is not a valid {'birth' if i == 1 else 'kind'}")
            if not isinstance(e["body"], dict):
                problems.append(f"{label} has a body that is not an object")
            if e["prev"] != prev:
                problems.append(f"{label} does not follow the entry before it: its prev is not that entry's sha256")
            if digest(canonical({k: v for k, v in e.items() if k != "sha256"})) != e["sha256"]:
                problems.append(f"{label} was changed after it was written: its sha256 does not match its content")
            prev = e["sha256"]
        return problems

    def head(self):
        """The sha256 of the last entry: pin it outside the file (print it, commit it), for the chain alone
        cannot tell a cut tail or a rewrite from any line on."""
        es = self.entries()
        return es[-1]["sha256"] if es else None

    def pinned(self, head):
        """Problems with a pinned head: it must be an entry of this chain (a later entry is the chain
        grown since; an absent one is a tail cut or a rewrite)."""
        if head and head not in [e.get("sha256") for e in self.entries()]:
            return [f"the pinned head {head[:12]} is not in this passport: its tail was cut or a line rewritten"]
        return []

    def ruling(self):
        """The ruling the passport reports: the last sealed one if there is one (the final candidate's, which a
        later development ruling under a moved bar does not replace), else the last; None if there is none."""
        rulings = [e["body"] for e in self.entries() if e.get("kind") == "ruling" and isinstance(e.get("body"), dict)]
        return ([b for b in rulings if b.get("sealed")] or rulings or [None])[-1]

    def rank(self):
        body = self.ruling()
        return (body.get("rank"), body.get("density")) if body else (None, None)


# ---- the passport holds the attempt -----------------------------------------------------

def trunk_record(attempt):
    """The trunks as the passport keeps them: id, seed, class."""
    return sorted(({"id": t["id"], "seed": t["seed"], "class": t["class"]} for t in attempt["trunks"]),
                  key=lambda t: t["id"])


def resident_sha256(attempt):
    return digest(canonical(attempt["resident"]))


def _known_trunks(entries):
    return [t for e in entries if e.get("kind") in ("birth", "cycle") for t in (e.get("body") or {}).get("trunks") or []]


def known_attempts(entries):
    return {(e.get("body") or {}).get("attempt_sha256") for e in entries if e.get("kind") in ("birth", "cycle")} - {None}


def require_known(entries, attempt):
    """RulingError unless this is the resident of the passport's birth, in every part, and an attempt
    the passport has been given (by its birth or by a cycle entry)."""
    birth = entries[0]["body"]
    name = attempt["resident"].get("name")
    if birth.get("resident") != name:
        raise RulingError(f"the passport belongs to {birth.get('resident')!r}, not to {name!r}")
    if birth.get("resident_sha256") != resident_sha256(attempt):
        raise RulingError("the resident of this attempt (base, job, form or parent) is not the one the passport was born for")
    if digest(canonical(attempt)) not in known_attempts(entries):
        raise RulingError("this attempt is not one the passport knows: its sha256 is in no birth or cycle entry "
                          "(declare it into the passport first; its bars, measures and classes may not move after the first output)")


def _cycle_problems(body):
    if not isinstance(body, dict):
        return ["the body of a cycle note must be a JSON object"]
    out = [f"the body of a cycle note must not hold {k!r}: the room writes it" for k in ("attempt_sha256", "trained", "trunks") if k in body]
    out += [f"the body of a cycle note must not hold {k!r}: it holds material, rule, real and run, and nothing else"
            for k in body if k not in ("material", "rule", "real", "run", "attempt_sha256", "trained", "trunks")]
    material = body.get("material")
    if not (isinstance(material, list) and material and all(
            isinstance(m, dict) and _text(m.get("name")) and _int(m.get("rows")) and m["rows"] >= 0 and _text(m.get("sha256"))
            for m in material)):
        out.append("material must be a non-empty list, each entry with a name, rows (a whole number, 0 or more) and a sha256")
    if not _text(body.get("rule")):
        out.append("rule must be text: the rule in code that sorted the material")
    if not isinstance(body.get("real"), list):
        out.append("real must be a list (it may be empty): the real texts that stood beside the material")
    run = body.get("run")
    if not (isinstance(run, dict) and _text(run.get("id"))):
        out.append("run must be an object with a text id: the training run")
    return out


def cycle_body(attempt, entries, body):
    """The body of a cycle entry that notes a training run, or a RulingError in a sentence: the attempt must be one
    the passport knows, the body whole, and one owner's word `train:<resident>` in force for each run (a second run needs a second word)."""
    if not entries:
        raise RulingError("the passport holds no entries: declare the attempt into it first")
    require_known(entries, attempt)
    problems = _cycle_problems(body)
    if problems:
        raise RulingError("the cycle note is not sound: " + "; ".join(problems))
    name = attempt["resident"]["name"]
    if not allowed(attempt, entries, f"train:{name}"):
        raise RulingError(f"a training run is entered only on the owner's word: the attempt's words or the passport hold no word "
                          f"of {attempt.get('owner')!r}, with a date, that allows exactly 'train:{name}'")
    run = body["run"]["id"]
    if any(((e.get("body") or {}).get("run") or {}).get("id") == run for e in entries if e.get("kind") == "cycle"):
        raise RulingError(f"the training run {run!r} is in the passport already: a run is entered once")
    sha = digest(canonical(attempt))
    runs = len([e for e in entries if e.get("kind") == "cycle" and (e.get("body") or {}).get("trained") is True
                and (e.get("body") or {}).get("attempt_sha256") == sha])
    words = len([w for w in words_in_force(attempt, entries) if w["allows"] == f"train:{name}"])
    if runs >= words:
        raise RulingError(f"a training run needs a word of its own: {runs} run(s) of this attempt are in the passport and "
                          f"{words} word(s) 'train:{name}' are in force for it; a second run needs a second word")
    return {**body, "attempt_sha256": digest(canonical(attempt)), "trained": True}


def _owners(entries):
    """The owners the passport has on record: the birth's first, then each cycle's. Empty for a passport written
    before owners were recorded."""
    return [o for e in entries if e.get("kind") in ("birth", "cycle") for o in [(e.get("body") or {}).get("owner")] if o]


def _owner_problem(es, attempt):
    """None, or why this attempt's owner may not enter: an owner the passport has not seen is let in only by the word
    'owner:<name>' of the owner of its birth, in the passport (the new owner's own words cannot let itself in)."""
    owners, new = _owners(es), attempt["owner"]
    if not owners or new in owners:
        return None
    word = f"owner:{new}"
    if any(w.get("who") == owners[0] and w.get("allows") == word and _text(w.get("date"))
           for w in (e.get("body") for e in es if e.get("kind") == "word") if isinstance(w, dict)):
        return None
    return (f"the owner of this attempt, {new!r}, is not an owner this passport knows ({', '.join(map(repr, owners))}): "
            f"only a word of {owners[0]!r}, in the passport, that allows exactly {word!r} lets a new owner in")


def introduction(passport, attempt):
    """What giving the passport this attempt would do, writing nothing: "birth" if it has none, "cycle" for a new
    attempt (also for a known one that the latest cycle did not begin with, so that words noted from then on lie in its
    cycle), None if it is the one the latest cycle began with; a RulingError if it would refuse. A trunk's id and seed never change class
    from one cycle to the next, and a new owner needs the birth owner's word."""
    es = passport.entries()
    if not es:
        return "birth"
    if passport.verify():
        raise RulingError("the passport is broken; run the passport command to see where")
    birth, r = es[0]["body"], attempt["resident"]
    if birth.get("resident") != r["name"] or birth.get("resident_sha256") != resident_sha256(attempt):
        raise RulingError("the resident of this attempt is not the one the passport was born for")
    sha = digest(canonical(attempt))
    if sha in known_attempts(es):
        latest = [e for e in es if _brings_in(e)][-1]
        if latest["body"]["attempt_sha256"] == sha:
            return None
    for t in trunk_record(attempt):
        for k in _known_trunks(es):
            if (k["id"] == t["id"] or k["seed"] == t["seed"]) and k != t:
                raise RulingError(f"trunk {t['id']!r} (seed {t['seed']}, {t['class']}) was {k['id']!r} (seed {k['seed']}, "
                                  f"{k['class']}) in an earlier cycle: a trunk's id, seed and class are fixed: "
                                  "a life has one class, for ever (rule 3)")
    problem = _owner_problem(es, attempt)
    if problem:
        raise RulingError(problem)
    return "cycle"


def introduce(passport, attempt, when):
    """Give the passport an attempt: the birth if it has none, else a cycle entry (nothing if the passport's
    latest cycle began with this attempt), after the same refusals as introduction(). Both entries record the owner."""
    kind = introduction(passport, attempt)
    sha, rec, r = digest(canonical(attempt)), trunk_record(attempt), attempt["resident"]
    if kind == "birth":
        passport.add("birth", {"resident": r["name"], "resident_sha256": resident_sha256(attempt), "base": r["base"],
                               "job": r["job"], "form": r["form"], "parent": r.get("parent"), "owner": attempt["owner"],
                               "attempt": attempt.get("attempt"), "attempt_sha256": sha, "trunks": rec}, when)
    elif kind == "cycle":
        passport.add("cycle", {"attempt": attempt.get("attempt"), "attempt_sha256": sha, "owner": attempt["owner"],
                               "trunks": rec}, when)
    return kind
