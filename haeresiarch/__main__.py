"""The commands of the room; each is a thin wrapper over core, exam and a binding.

    python3 -m haeresiarch check    ATTEMPT.json
    python3 -m haeresiarch declare  ATTEMPT.json --mind URL --out FOLDER [--passport PASSPORT.json] [--when TEXT]
    python3 -m haeresiarch weigh    --binding NAME --lives FOLDER [FOLDER ...] [--before FOLDER ...] --out FOLDER
    python3 -m haeresiarch score    PLAN.json --out FOLDER [--arm base|resident]
    python3 -m haeresiarch headroom ATTEMPT.json --scores SCORES.jsonl [SCORES.jsonl ...] --out FOLDER
    python3 -m haeresiarch exam     --binding NAME --life FOLDER --at G[,G ...] [--n 40] [--seed 1] --out FOLDER
    python3 -m haeresiarch mark     --exam EXAM.jsonl --replies REPLIES.jsonl --out FOLDER
                                    [--arm ARM --trunk ID --book closed|open]
    python3 -m haeresiarch scout    ATTEMPT.json --scores SCORES.jsonl [SCORES.jsonl ...] --passport PASSPORT.json
                                    --out FOLDER [--sealed] [--head SHA256] [--when TEXT]
    python3 -m haeresiarch note     PASSPORT.json --kind word --who NAME --date DATE --allows TEXT [--when TEXT]
    python3 -m haeresiarch note     PASSPORT.json --kind cycle --attempt ATTEMPT.json --body BODY.json [--when TEXT]
    python3 -m haeresiarch passport PASSPORT.json [--head SHA256]

declare writes PLAN.json (and PLAN.md): the trunks, forks, controls and exams as exact commands, and the commands of
the resident arm held for want of the owner's word; with --passport it asks the passport first and writes nothing if it
refuses; an attempt the passport knows but its latest cycle did not begin with enters again as a new cycle (words noted
from then on are of that cycle: the owner's words last one cycle, a train word one run). weigh reads lives (curve, controls, net, by rung, tails). score reads the forks the plan drew into score rows,
one file for each arm, after checking the plan against itself (a fork's class and folder are the plan's own). headroom
reads the base's rows alone (its HEADROOM.json marks a cell "stops" only for no headroom). exam records the trunk whose life it asks about; mark with --arm, --trunk and --book also
writes the exam's marks as score rows, of that trunk only. scout refuses a sealed scouting that measured no rung. note
adds the owner's word, or a training run (one train word each), to the passport. passport prints the last sealed ruling's density if there is one.

JSON is written for programs and Markdown tables for people. Every command exits non-zero with
a plain sentence on bad input. The passport's chain cannot tell a cut tail or a rewrite from any line
on: scout, note and passport print its head, and --head checks a head you kept elsewhere against the file.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys

from haeresiarch import core, exam, worlds


class Refusal(Exception):
    pass


def read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f, parse_constant=_not_a_number)
    except OSError as e:
        raise Refusal(f"cannot read {path}: {e.strerror}") from None
    except ValueError as e:
        raise Refusal(f"{path} is not valid JSON ({e})") from None


def _not_a_number(name):
    raise ValueError(f"{name} is not a number")


def read_jsonl(path, objects=False):
    rows = []
    try:
        with open(path, encoding="utf-8") as f:
            for n, line in enumerate(f, 1):
                if line.strip():
                    try:
                        row = json.loads(line, parse_constant=_not_a_number)
                    except ValueError as e:
                        raise Refusal(f"{path} line {n} is not valid JSON ({e})") from None
                    if objects and not isinstance(row, dict):
                        raise Refusal(f"{path} line {n} is not a JSON object")
                    rows.append(row)
    except OSError as e:
        raise Refusal(f"cannot read {path}: {e.strerror}") from None
    return rows


def write(folder, name, text):
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def write_json(folder, name, obj):
    return write(folder, name, json.dumps(obj, indent=1, sort_keys=True, ensure_ascii=False) + "\n")


def write_jsonl(folder, name, rows):
    return write(folder, name, "".join(json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n" for r in rows))


def fmt(x):
    if x is None:
        return "-"
    return f"{x:.4g}" if isinstance(x, float) else str(x)


def table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    return "\n".join(lines + ["| " + " | ".join(fmt(c) for c in r) + " |" for r in rows]) + "\n"


def bound_attempt(path):
    raw = read_json(path)
    world = raw.get("world") if isinstance(raw, dict) else None
    name = world.get("binding") if isinstance(world, dict) else None
    binding = worlds.load(name) if isinstance(name, str) else None
    return core.load_attempt(path, binding), binding


def cmd_check(a):
    attempt, _ = bound_attempt(a.attempt)
    print("The attempt is sound.")
    for line in core.warnings(attempt):
        print("Note: " + line)


def plan_md(p):
    text = f"# Plan: {p['attempt']}\n\nAttempt sha256 `{p['attempt_sha256']}`. Nothing here has run.\n\n"
    text += "## Classes\n\n" + table(["class", "may", "trunks"], [[c, v["may"], ", ".join(v["trunks"])]
                                                                for c, v in p["classes"].items()])
    text += "\n## Trunks\n\n" + table(["id", "class", "days", "command"], [[t["id"], t["class"], t["days"], f"`{t['shell']}`"]
                                                                          for t in p["trunks"]])
    text += "\nA training trunk and a training fork are lived by the sampler arm and every other trunk by the base; a "
    text += "development or sealed fork is run twice, once for each arm (the resident's in resident/forks).\n"
    text += held_md(p.get("held") or [])
    if "exams" in p:
        text += (f"\n{len(p['exams'])} exams are planned (PLAN.json, \"exams\"): one for each development and sealed trunk at each "
                 "rung it reaches, drawn from that trunk's ledger and asked of both arms.\n")
    text += "\n## Order\n\n"
    for s in p["order"]:
        if "trunks" in s:
            text += f"{s['step']}. {s['do']} ({', '.join(s['trunks'])}); {s['note']}.\n"
        elif "exams" in s:
            text += f"{s['step']}. {s['do']}: {len(s['exams'])} exams.\n"
        else:
            text += (f"{s['step']}. {s['do']}: {len(s['material'])} for material, {len(s['development'])} development, "
                     f"{len(s['sealed'])} sealed, {len(s['controls'])} controls.\n")
    return text + "\nThe fork and control commands are in PLAN.json.\n"


def held_md(held):
    """How many commands wait for the owner's word, and for which."""
    if not held:
        return ""
    words = sorted({h["needs"] for h in held})
    return (f"\n**{len(held)} commands of the resident arm are held**, for want of the owner's word `{'`, `'.join(words)}`: "
            "they are listed under \"held\" in PLAN.json and written into the plan once the word is in the attempt's words "
            "or the passport.\n")


def passport_entries(path):
    """The entries of a passport that is there and whole; none for a file that is not there yet."""
    passport = core.Passport(path)
    try:
        entries = passport.entries()
    except (OSError, ValueError) as e:
        raise Refusal(f"cannot read the passport: {e}") from None
    if entries and passport.verify():
        raise Refusal("the passport is broken; run the passport command to see where")
    return entries


def cmd_declare(a):
    attempt, binding = bound_attempt(a.attempt)
    entries = passport_entries(a.passport) if a.passport else []
    if a.passport:
        # the passport may refuse: then nothing is written. An attempt about to begin a cycle has no words of that cycle yet.
        if core.introduction(core.Passport(a.passport), attempt):
            entries = []
    p = core.plan(attempt, binding, a.mind, a.out, entries)
    prepare = getattr(binding, "prepare", None)
    if prepare:
        prepare(a.out)
    j = write_json(a.out, "PLAN.json", p)
    m = write(a.out, "PLAN.md", plan_md(p))
    print(f"Wrote {j} and {m}.")
    if p["held"]:
        print(f"Held: {len(p['held'])} commands of the resident arm wait for the owner's word {p['held'][0]['needs']}.")
    if a.passport:
        kind = core.introduce(core.Passport(a.passport), attempt, a.when)
        print(f"The passport {'was born with' if kind == 'birth' else 'was given' if kind else 'already knows'} "
              f"this attempt{' (a new cycle)' if kind == 'cycle' else ''} ({p['attempt_sha256'][:12]}). Head {core.Passport(a.passport).head()}.")


def _lives_in(binding, folder, extra):
    """[(folder, days)] a folder holds: itself if it is a life, else each of its subfolders that is one."""
    life = binding.read_life(folder, **extra)
    if life:
        return [(folder, life)]
    paths = [os.path.join(folder, sub) for sub in sorted(os.listdir(folder))]
    return [(path, binding.read_life(path, **extra)) for path in paths if os.path.isdir(path)]


def read_lives(binding, folders, before=None):
    """The days of every life in the folders. Two different folders that read as one life id are refused, naming both."""
    extra = {"before": list(before)} if before else {}
    days, owner, seen = [], {}, set()
    for folder in folders:
        if not os.path.isdir(folder):
            raise Refusal(f"{folder} is not a folder")
        for path, life in _lives_in(binding, folder, extra):
            real = os.path.realpath(path)
            if real in seen:
                continue                                     # the same folder met twice is read once
            seen.add(real)
            for name in sorted({d["life"] for d in life}):
                if name in owner:
                    raise Refusal(f"two folders read as the same life {name!r}: {owner[name]} and {path}; "
                                  "name each life by a folder of its own (a symlink with a unique name will do)")
                owner[name] = path
            days += life
    return days


CURVE_HEAD = ["lives", "trunks", "days", "median", "q1", "q3", "median of lives"]


def bucket_table(rows, first="G"):
    return table([first] + CURVE_HEAD, [[r["bucket"], r["lives"], r["trunks"], r["days"], r["median"], r["q1"], r["q3"],
                                         r["median_of_life_medians"]] for r in rows])


def net_md(rows):
    return "".join(f"- G {r['bucket']}: median {fmt(r['median'])} against the controls' {fmt(r['controls_median'])}: "
                   f"difference {fmt(r['difference'])}\n" for r in rows)


RUNG_HEAD = ["G", "fork lives", "trunks", "days", "median", "q1", "q3", "median of trunks", "control days", "controls' median",
             "difference"]


def rungs_md(rows):
    def line(r):
        f, c = r["forks"], r["controls"] or {}
        return [r["g"], f["lives"], f["trunks"], f["days"], f["median"], f["q1"], f["q3"], f["median_of_trunk_medians"],
                c.get("days"), c.get("median"), r["difference"]]
    return table(RUNG_HEAD, [line(r) for r in rows])


def curve_md(c, better):
    md = "# Curve\n\n"
    for m, rows in c["measures"].items():
        md += f"## {m} ({better(m)})\n\n"
        if any(r["forks"]["days"] for r in c["rungs"].get(m, ())):
            md += ("By rung, the forks at exactly that G beside the controls whose calendar is that G (the date taken out; "
                   "a fork's later days and a trunk's own days are not in it):\n\n" + rungs_md(c["rungs"][m]) + "\nBy bucket:\n\n")
        md += bucket_table(rows)
        if c["drift"][m]:
            md += "\nFirst third against last third of each long life:\n\n"
            md += table(["life", "days", "first", "last", "change"],
                        [[d["life"], d["days"], d["first_third"], d["last_third"], d["change"]] for d in c["drift"][m]])
        if any(r["days"] for r in c["controls"].get(m, ())):
            md += ("\nThe controls, a first day lived on the calendar date of each rung (G is the calendar's):\n\n"
                   + bucket_table(c["controls"][m], "G (calendar)"))
            md += ("\nNet, the forks' and trunks' days against the controls' of the same G:\n\n"
                   + (net_md(c["net"][m]) or "No bucket has both.\n"))
        md += "\n"
    for m, rows in c["record"].items():
        md += f"## record: {m}\n\n" + bucket_table(rows) + "\n"
    return md


def cmd_weigh(a):
    binding = worlds.load(a.binding)
    days = read_lives(binding, a.lives, a.before)
    if not days:
        raise Refusal("no lives were found in those folders")
    names = list(binding.MEASURES)
    c, t = core.curve(days, names, core.record_names(days)), core.tails(days, names)
    write_json(a.out, "CURVE.json", c)
    write_json(a.out, "TAILS.json", t)
    write(a.out, "CURVE.md", curve_md(c, lambda m: "reported only" if binding.MEASURES[m]["better"] is None
                                      else f"{binding.MEASURES[m]['better']} is better"))
    md = "# Tails\n\n" + (t["why"] + "\n" if t["why"] else table(
        ["life", "days", "furthest on", "max |z|"], [[r["life"], r["days"], r["measure"], r["max_abs_z"]] for r in t["tails"]]))
    write(a.out, "TAILS.md", md)
    print(f"Read {len(days)} days; wrote CURVE and TAILS in {a.out}.")


FORK_ID = re.compile(r"^(.+)-g(\d+)-k\d+$")


def read_fork(binding, fork):
    """The complete days of a planned fork at its G; [] for a folder that is missing or reads as no life. Every
    day must carry the fork's own trunk: a folder that holds another trunk's life is refused."""
    try:
        days = binding.read_life(fork["out"])
    except (OSError, ValueError, KeyError, TypeError):
        return []
    days = [d for d in days if d.get("complete") and d.get("g") == fork["g"]]
    for d in days:
        if d.get("trunk") != fork["trunk"]:
            raise Refusal(f"the folder {fork['out']} of fork {fork['id']!r} holds a day of trunk {d.get('trunk')!r}, "
                          f"not of trunk {fork['trunk']!r}")
    return days


def class_of(plan, trunk):
    return next((c for c, v in plan["classes"].items() if isinstance(v, dict) and isinstance(v.get("trunks"), list)
                 and trunk in v["trunks"]), None)


def plan_forks(plan, path):
    """The forks of a plan, each checked against the plan itself: a fork is an object with an id, a trunk, a G, a k,
    an arm, a class and a folder; its id is <trunk>-g<G>-k<K>; its class is the one the plan's classes give its trunk;
    its folder is where the plan puts it (out/forks/<id>, or out/resident/forks/<id> for a resident's scouted fork).
    A plan edited to read another fork's folder, or to call a trunk by another class, is refused."""
    out = plan.get("out")
    if not isinstance(out, str):
        raise Refusal(f"{path} is not a plan the room wrote: it names no out folder")
    for i, f in enumerate(plan["forks"], 1):
        ok = (isinstance(f, dict) and all(isinstance(f.get(k), str) for k in ("id", "trunk", "arm", "class", "out"))
              and all(isinstance(f.get(k), int) and not isinstance(f.get(k), bool) for k in ("g", "k")))
        if not ok:
            raise Refusal(f"{path}: fork {i} needs an id, trunk, arm, class and out (text) and a g and k (whole numbers)")
        if f["arm"] not in ("base", "resident") or f["class"] not in core.CLASSES:
            raise Refusal(f"{path}: fork {f['id']!r} has arm {f['arm']!r} and class {f['class']!r}; an arm is base or resident "
                          f"and a class one of {', '.join(core.CLASSES)}")
        if f["id"] != f"{f['trunk']}-g{f['g']}-k{f['k']}":
            raise Refusal(f"{path}: fork {f['id']!r} is not <trunk>-g<G>-k<K> of its own trunk, G and k")
        if class_of(plan, f["trunk"]) != f["class"]:
            raise Refusal(f"{path}: fork {f['id']!r} is of class {f['class']!r}, but the plan's classes give trunk "
                          f"{f['trunk']!r} class {class_of(plan, f['trunk'])!r}")
        own = f["class"] == "training" or f["arm"] == "base"
        where = os.path.join(out, "forks", f["id"]) if own else os.path.join(out, "resident", "forks", f["id"])
        if f["out"] != where:
            raise Refusal(f"{path}: fork {f['id']!r} reads {f['out']!r}, not the folder the plan gives it ({where!r})")
    for h in plan.get("held") or ():
        if not (isinstance(h, dict) and isinstance(h.get("id"), str)):
            raise Refusal(f"{path}: every entry of held needs an id (text)")
    return plan["forks"]


def score_md(plan, counts, held):
    text = f"# Score: {plan['attempt']}\n\nAttempt sha256 `{plan['attempt_sha256']}`.\n\n"
    text += table(["class", "trunk", "G", "arm", "forks planned", "forks held", "forks read"],
                  [[c, t, g, arm, v["planned"], v["held"], v["read"]] for (c, t, g, arm), v in sorted(counts.items())])
    if held:
        text += (f"\n## Held\n\n{len(held)} forks of the resident arm are held for want of the owner's word "
                 f"`{held[0]['needs']}`; they are neither planned nor read:\n\n" + "".join(f"- {h['id']} ({h['arm']})\n" for h in held))
    return text


def cmd_score(a):
    plan = read_json(a.plan)
    if not (isinstance(plan, dict) and isinstance(plan.get("forks"), list) and isinstance(plan.get("classes"), dict)):
        raise Refusal(f"{a.plan} is not a plan the room wrote (declare writes PLAN.json)")
    if not isinstance(plan.get("binding"), str):
        raise Refusal(f"{a.plan} names no binding (it is a plan from before score: declare the attempt again)")
    binding = worlds.load(plan["binding"])
    forks = plan_forks(plan, a.plan)
    arms = [a.arm] if a.arm else ["base", "resident"]
    rows, counts = {arm: [] for arm in arms}, {}

    def count(cls, trunk, g, arm):
        return counts.setdefault((cls, trunk, g, arm), {"planned": 0, "held": 0, "read": 0})

    for f in forks:
        if f["class"] in ("development", "sealed") and f["arm"] in arms:
            days = read_fork(binding, f)
            here = count(f["class"], f["trunk"], f["g"], f["arm"])
            here["planned"] += 1
            here["read"] += bool(days)
            rows[f["arm"]] += core.score_rows(days, f["arm"], f["trunk"], f["id"])
    held = [h for h in plan.get("held") or [] if h.get("kind") == "fork" and h.get("arm") in arms]
    kept = []
    for h in held:
        found = FORK_ID.match(h["id"])
        cls = class_of(plan, found.group(1)) if found else None
        if cls in ("development", "sealed"):
            count(cls, found.group(1), int(found.group(2)), h["arm"])["held"] += 1
            kept.append(h)
    for arm in arms:
        write_jsonl(a.out, f"SCORES-{arm}.jsonl", rows[arm])
    write(a.out, "SCORE.md", score_md(plan, counts, kept))
    n, read = sum(v["planned"] for v in counts.values()), sum(v["read"] for v in counts.values())
    print(f"Read {read} of {n} planned forks into {sum(len(r) for r in rows.values())} rows"
          f"{f', {len(kept)} held' if kept else ''}; wrote {', '.join(f'SCORES-{x}.jsonl' for x in arms)} and SCORE.md in {a.out}.")


def cell_line(c):
    if c["status"] == "not measured":
        return f"{c['measure']}: not measured ({c['trunks']} of {c['min_lives']} trunks)"
    noise = "unknown" if c["noise"] is None else fmt(c["noise"])
    return (f"{c['measure']}: {c['status']} (base {fmt(c['base_mean'])}, bar {fmt(c['bar_units'])}, noise {noise} "
            f"on {c['noise_df']} degrees of freedom, a perfect resident gains {fmt(c['perfect_gain'])})")


def headroom_md(h):
    rows = [[u["rank"], u["g"], c["measure"], c["trunks"], c.get("base_mean"), c["bar"], c.get("bar_units"), c.get("noise"),
             c.get("noise_split"), c.get("noise_df"), c.get("best"), c.get("perfect_gain"), c.get("perfect_relative"), c["status"]]
            for u in h["rungs"] for c in u["cells"]]
    text = "# Headroom\n\nFrom the base's own forks on the development trunks; no resident is read.\n\n"
    text += table(["rung", "G", "gate", "trunks", "base", "bar", "bar in units", "noise", "noise split", "noise df", "best",
                   "perfect gain", "perfect relative", "status"], rows)
    text += ("\nThe noise split is the half-width of the base's even forks set against its odd, each half holding half the forks; "
             "the noise is that over the square root of 2, what both arms on all the forks would show of a null resident "
             "unpaired. Pairing both arms on the same morning can only narrow it, by an amount the base alone cannot say. "
             "It rests on as many degrees of freedom as there are trunks less one: with few trunks it is itself uncertain.\n")
    notes = sorted({c["noise_note"] for u in h["rungs"] for c in u["cells"] if c.get("noise_note")})
    text += "".join(f"\nNoise unknown: {n}.\n" for n in notes)
    return text + ("\n`no headroom` ends a cycle.\n"
                   "`below unpaired noise` is a caution and not a stop: pairing both arms on one morning and one seed "
                   "can only narrow the noise.\n")


def read_scores(paths):
    return [r for path in paths for r in read_jsonl(path, objects=True)]


def cmd_headroom(a):
    attempt, binding = bound_attempt(a.attempt)
    h = core.headroom(attempt, binding, read_scores(a.scores))
    write_json(a.out, "HEADROOM.json", h)
    write(a.out, "HEADROOM.md", headroom_md(h))
    for u in h["rungs"]:
        print(f"{u['rank']} (G={u['g']}): " + "; ".join(cell_line(c) for c in u["cells"]))


def cmd_exam(a):
    binding = worlds.load(a.binding)
    try:
        gs = [int(x) for x in a.at.split(",") if x.strip()]
    except ValueError:
        raise Refusal(f"--at {a.at!r} is not a list of whole-number G separated by commas") from None
    if not gs or any(g < 1 for g in gs):
        raise Refusal(f"--at {a.at!r} needs at least one G, each a whole number from 1")
    if a.n < 1:
        raise Refusal("--n must be at least 1: an exam asks at least one question")
    name = os.path.basename(os.path.normpath(a.life))
    life = {"trunk": name} if core.ID.fullmatch(name) else {}       # the trunk whose life this is: mark checks it
    items = []
    for g in gs:
        facts = binding.facts(a.life, g)
        if not facts:
            raise Refusal(f"the life in {a.life} holds no ledger at the morning of G={g} (the day before it is not there): "
                          "nothing is drawn from an older ledger")
        for it in exam.draw(facts, binding.QUESTIONS, a.n, a.seed):
            items.append({**it, "id": f"g{g}-{it['id']}", "g": g, **life})
    if not items:
        raise Refusal("the ledger of that life holds no facts to ask about at those G")
    write_jsonl(a.out, "EXAM.jsonl", items)
    write_jsonl(a.out, "ASK.jsonl", [{"id": i["id"], "g": i["g"], "question": i["question"]} for i in items])
    kinds = sorted({i["kind"] for i in items})
    write(a.out, "EXAM.md", "# Exam\n\n" + table(["kind", "items"], [[k, sum(1 for i in items if i["kind"] == k)] for k in kinds]))
    print(f"Drew {len(items)} items; EXAM.jsonl holds the answers, ASK.jsonl only the questions.")


def exam_rows(items, marked, arm, trunk, book):
    """Two score rows for each exam item: right (1 or 0) and wrong (1 or 0), on the exam's own fork."""
    rows = []
    for it, verdict in zip(items, marked["items"]):
        if not (isinstance(it.get("g"), int) and not isinstance(it.get("g"), bool)):
            raise Refusal(f"the exam item {it.get('id')!r} has no g: score rows need the G the question was asked at")
        base = {"arm": arm, "trunk": trunk, "g": it["g"], "fork": core.exam_fork(trunk, it["g"]), "item": it["id"]}
        rows += [{**base, "measure": f"exam_{kind}_{book}", "value": int(verdict["result"] == kind)} for kind in ("right", "wrong")]
    return rows


def cmd_mark(a):
    given = [a.arm, a.trunk, a.book]
    if any(x is not None for x in given) and not all(x is not None for x in given):
        raise Refusal("--arm, --trunk and --book go together: give all three to write the exam's marks as score rows, or none")
    if a.trunk is not None and not core.ID.fullmatch(a.trunk):
        raise Refusal(f"--trunk {a.trunk!r} is not a trunk id (letters, digits and underscores)")
    items = read_jsonl(a.exam, objects=True)
    for n, it in enumerate(items, 1):
        if not (isinstance(it.get("id"), str) and isinstance(it.get("kind"), str) and it.get("form") in exam.FORMS
                and "answer" in it):
            raise Refusal(f"{a.exam} item {n} needs an id and a kind (text), a form of {', '.join(exam.FORMS)} and an answer")
    drawn = sorted({it["trunk"] for it in items if isinstance(it.get("trunk"), str)} - {a.trunk}) if a.trunk else []
    if drawn:
        raise Refusal(f"the exam was drawn from the life of trunk {drawn[0]!r}, not {a.trunk!r}: its marks are rows of the "
                      "trunk whose life it asked about")
    replies = {}
    for n, r in enumerate(read_jsonl(a.replies, objects=True), 1):
        if not isinstance(r.get("id"), str):
            raise Refusal(f"{a.replies} line {n} needs an id that is text")
        replies[r["id"]] = r.get("reply", r.get("text"))
    m = exam.mark(items, replies)
    rows = exam_rows(items, m, a.arm, a.trunk, a.book) if a.arm else None
    write_json(a.out, "MARKS.json", m)
    head = ["kind", "n", "right", "wrong", "abstained", "hedged", "no reply"]
    table_rows = [["all", m["n"], m["right"], m["wrong"], m["abstained"], m["hedged"], m["no_reply"]]] + [
        [k, v["n"], v["right"], v["wrong"], v["abstained"], v["hedged"], v["no_reply"]] for k, v in m["by_kind"].items()]
    write(a.out, "MARKS.md", "# Marks\n\n" + table(head, table_rows)
          + f"\nShare of misses that were asserted, not abstained: {fmt(m['asserted_wrong_share'])}\n")
    if rows is not None:
        write_jsonl(a.out, "SCORES.jsonl", rows)
    print(f"Marked {m['n']}: {m['right']} right, {m['wrong']} wrong, {m['abstained']} abstained, "
          f"{m['hedged']} hedged (right, but not sure), {m['no_reply']} without a reply."
          + (f" Wrote {len(rows)} score rows (SCORES.jsonl)." if rows is not None else ""))


def ruling_md(r):
    rows = [[u["rank"], u["g"], c["measure"], c["kind"], c["trunks"], c.get("base_mean"), c.get("resident_mean"),
             c.get("relative_gain"), c.get("interval") and f"{c['interval'][0]:.3g}..{c['interval'][1]:.3g}",
             c.get("hold"), c["status"]]
            for u in r["rungs"] for c in u["cells"]]
    text = f"# Ruling\n\nDensity: {fmt(r['density'])}. Rank: {r['rank'] or 'none'}. Holds to: {fmt(r['holds_to'])}.\n\n"
    text += f"Owner: {r['owner']}. Words in force: " + (", ".join(f"{w['allows']} ({w['date']})" for w in r["words"]) or "none") + ".\n\n"
    text += table(["rung", "G", "measure", "kind", "trunks", "base", "resident", "relative gain", "interval", "hold", "status"], rows)
    text += "\n" + table(["rung", "G", "status"], [[u["rank"], u["g"], u["status"]] for u in r["rungs"]])
    return text


def scouting_body(ruling, paths, sealed):
    shas = []
    for path in paths:
        with open(path, "rb") as f:
            shas.append(hashlib.sha256(f.read()).hexdigest())
    cells = [{"g": c["g"], "measure": c["measure"], "trunks": c["trunks"], "base": c.get("base_mean"),
              "resident": c.get("resident_mean")} for u in ruling["rungs"] for c in u["cells"]]
    return {"scores_sha256": shas, "sealed": sealed, "rows": ruling["rows"], "measures": cells}


def cmd_scout(a):
    attempt, binding = bound_attempt(a.attempt)
    scores = read_scores(a.scores)
    passport = core.Passport(a.passport)
    try:
        entries = passport.entries()
    except (OSError, ValueError) as e:
        raise Refusal(f"cannot read the passport: {e}") from None
    if entries:
        if passport.verify():
            raise Refusal("the passport is broken; run the passport command to see where")
        pinned = passport.pinned(a.head)
        if pinned:
            raise Refusal(pinned[0])
        core.require_known(entries, attempt)
        if a.sealed and any(e["kind"] == "scouting" and e["body"].get("sealed") for e in entries):
            raise Refusal("the sealed life has been scouted for this resident already; it is opened once")
    ruling = core.standing(attempt, binding, scores, sealed=a.sealed, entries=entries)
    if a.sealed and all(u["status"] == "not measured" for u in ruling["rungs"]):
        raise Refusal("no rung was measured, and the sealed life is opened once: give the rows of both arms for the sealed "
                      "trunks (nothing was written)")
    if not entries:
        core.introduce(passport, attempt, a.when)
    passport.add("scouting", scouting_body(ruling, a.scores, a.sealed), a.when)
    passport.add("ruling", ruling, a.when)
    head = passport.head()
    write_json(a.out, "RULING.json", {**ruling, "passport": {"head": head, "entries": len(passport.entries())}})
    write(a.out, "RULING.md", ruling_md(ruling) + f"\nPassport head: `{head}`. Keep it outside the file.\n")
    print(f"Density: {fmt(ruling['density'])} (rank {ruling['rank'] or 'none'}). Wrote RULING in {a.out}. Passport head {head}.")


def cmd_note(a):
    entries = passport_entries(a.passport)
    if not entries:
        raise Refusal(f"{a.passport} holds no entries: declare an attempt into it first (declare --passport)")
    passport = core.Passport(a.passport)
    if a.kind == "word":
        word = {"who": a.who, "date": a.date, "allows": a.allows}
        if not all(isinstance(v, str) and v.strip() for v in word.values()):
            raise Refusal("a word needs --who, --date and --allows, each a non-empty text")
        passport.add("word", word, a.when)
        what = f"the word {a.allows!r} of {a.who}"
    else:
        if not (a.attempt and a.body):
            raise Refusal("a cycle note needs --attempt and --body")
        attempt, _ = bound_attempt(a.attempt)
        body = core.cycle_body(attempt, entries, read_json(a.body))
        passport.add("cycle", body, a.when)
        what = f"a training run ({body['run']['id']})"
    print(f"Noted {what} in {a.passport}. Passport head {passport.head()}.")


def cmd_passport(a):
    p = core.Passport(a.passport)
    try:
        entries = p.entries()
    except (OSError, ValueError) as e:
        raise Refusal(f"cannot read the passport: {e}") from None
    if not entries:
        raise Refusal(f"{a.passport} holds no entries")
    problems = p.verify() + p.pinned(a.head)
    for e in entries:
        if isinstance(e, dict) and {"n", "kind", "when", "sha256"} <= set(e):
            print(f"{e['n']!s:>3}  {e['kind']!s:<9} {e['when']}  {str(e['sha256'])[:12]}")
    for line in problems:
        print("BROKEN: " + line)
    body = p.ruling() if not problems else None
    name, g = p.rank() if body else (None, None)
    which = " from the sealed ruling" if body and body.get("sealed") else " from the last ruling" if body else ""
    print(f"Density: {fmt(g)} (rank {name or 'none'}){which}. Head: {p.head() if not problems else None}. "
          f"Chain: {'broken' if problems else 'intact' + ('' if a.head else ', head not pinned')}.")
    if problems:
        raise Refusal("the passport's chain is broken")


def cmd_dream(a):
    from haeresiarch import dream as dream_mod
    binding = worlds.load(a.binding)
    manifest = dream_mod.compile_dream(
        binding, a.life, a.up_to, a.real, a.out,
        real_heldout_paths=a.real_heldout or (),
        min_real_share=a.min_real_share,
        heldout_share=a.heldout_share,
        seed=a.seed,
        include_reflections=not a.no_reflections,
    )
    c = manifest["counts"]
    print(f"Dream compiled into {a.out}: {c['train_total']} train ({c['train_real']} real [{manifest['actual_real_share']:.1%}], "
          f"{c['train_lived']} lived), {c['heldout_total']} held-out.")


def cmd_density(a):
    from haeresiarch import dream as dream_mod
    items = dream_mod._read_jsonl(a.exam)
    ablated = json.loads(Path(a.ablated).read_text(encoding="utf-8"))
    ablated_ids = ablated["ids"] if isinstance(ablated, dict) and "ids" in ablated else ablated
    res = dream_mod.density_score(
        items, ablated_ids,
        dream_mod._reply_map(a.base), dream_mod._reply_map(a.core), dream_mod._reply_map(a.dream),
        max_hallucination_increase=a.max_hallucination_increase,
        core_real_ppl=a.core_real_ppl, dream_real_ppl=a.dream_real_ppl,
        max_ppl_increase=a.max_ppl_increase,
    )
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "DENSITY.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Density ({res['ablated_items']} ablated items): base {res['arms']['base']['right_share']:.1%}, "
          f"core {res['arms']['core']['right_share']:.1%}, dream {res['arms']['dream']['right_share']:.1%} "
          f"(gain vs core {res['density_gain_vs_core']:+.1%}, densified={res['densified']}).")


def parser():
    ap = argparse.ArgumentParser(prog="python3 -m haeresiarch", description="A room where adapters train under gravity.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name, fn, *args):
        p = sub.add_parser(name)
        p.set_defaults(fn=fn)
        for flags, kw in args:
            p.add_argument(*flags, **kw)
        return p

    req = {"required": True}
    add("check", cmd_check, (("attempt",), {}))
    add("declare", cmd_declare, (("attempt",), {}), (("--mind",), req), (("--out",), req), (("--passport",), {}),
        (("--when",), {"default": "undated"}))
    add("weigh", cmd_weigh, (("--binding",), req), (("--lives",), {"nargs": "+", "required": True}),
        (("--before",), {"nargs": "+"}), (("--out",), req))
    add("score", cmd_score, (("plan",), {}), (("--out",), req), (("--arm",), {"choices": ("base", "resident")}))
    add("headroom", cmd_headroom, (("attempt",), {}), (("--scores",), {"nargs": "+", "required": True}), (("--out",), req))
    add("exam", cmd_exam, (("--binding",), req), (("--life",), req), (("--at",), req),
        (("--n",), {"type": int, "default": 40}), (("--seed",), {"type": int, "default": 1}), (("--out",), req))
    add("mark", cmd_mark, (("--exam",), req), (("--replies",), req), (("--out",), req),
        (("--arm",), {"choices": ("base", "resident")}), (("--trunk",), {}), (("--book",), {"choices": ("closed", "open")}))
    add("scout", cmd_scout, (("attempt",), {}), (("--scores",), {"nargs": "+", "required": True}), (("--passport",), req),
        (("--out",), req), (("--sealed",), {"action": "store_true"}), (("--when",), {"default": "undated"}), (("--head",), {}))
    add("note", cmd_note, (("passport",), {}), (("--kind",), {"required": True, "choices": ("word", "cycle")}),
        (("--who",), {}), (("--date",), {}), (("--allows",), {}), (("--attempt",), {}), (("--body",), {}),
        (("--when",), {"default": "undated"}))
    add("passport", cmd_passport, (("passport",), {}), (("--head",), {}))
    add("dream", cmd_dream, (("--binding",), req), (("--life",), req), (("--up-to",), {"type": int, "required": True}),
        (("--real",), {"nargs": "+", "required": True}), (("--real-heldout",), {"nargs": "+"}), (("--out",), req),
        (("--min-real-share",), {"type": float, "default": 0.50}), (("--heldout-share",), {"type": float, "default": 0.15}),
        (("--seed",), {"type": int, "default": 3407}), (("--no-reflections",), {"action": "store_true"}))
    add("density", cmd_density, (("--exam",), req), (("--ablated",), req), (("--base",), req), (("--core",), req),
        (("--dream",), req), (("--out",), req), (("--max-hallucination-increase",), {"type": float, "default": 0.05}),
        (("--core-real-ppl",), {"type": float}), (("--dream-real-ppl",), {"type": float}),
        (("--max-ppl-increase",), {"type": float, "default": 0.05}))
    return ap


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        args.fn(args)
    except core.AttemptError as e:
        print("haeresiarch: the attempt is not sound:", file=sys.stderr)
        for line in e.problems:
            print("  - " + line, file=sys.stderr)
        return 1
    except (Refusal, worlds.WorldError, core.RulingError, OSError, ValueError, TypeError, AttributeError, KeyError) as e:
        print(f"haeresiarch: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
