"""The commands of the room; each is a thin wrapper over core, exam and a binding.

    python3 -m haeresiarch check    ATTEMPT.json
    python3 -m haeresiarch declare  ATTEMPT.json --mind URL --out FOLDER [--passport PASSPORT.json] [--when DATE]
    python3 -m haeresiarch weigh    --binding NAME --lives FOLDER [FOLDER ...] [--before FOLDER ...] --out FOLDER
    python3 -m haeresiarch exam     --binding NAME --life FOLDER --at G[,G ...] --n 40 --seed 1 --out FOLDER
    python3 -m haeresiarch mark     --exam EXAM.jsonl --replies REPLIES.jsonl --out FOLDER
    python3 -m haeresiarch scout    ATTEMPT.json --scores SCORES.jsonl --passport PASSPORT.json --out FOLDER
                                    [--sealed] [--when DATE] [--head SHA256]
    python3 -m haeresiarch passport PASSPORT.json [--head SHA256]

JSON is written for programs and Markdown tables for people. Every command exits non-zero with
a plain sentence on bad input. The passport's chain cannot tell a cut tail or a rewrite from any line
on: scout and passport print its head, and --head checks a head you kept elsewhere against the file.
"""

import argparse
import hashlib
import json
import os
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
    text += "\nA trunk and a training fork are lived by the sampler arm; a development or sealed fork is run twice, once "
    text += "for each arm (the resident's in resident/forks).\n"
    text += "\n## Order\n\n"
    for s in p["order"]:
        if "trunks" in s:
            text += f"{s['step']}. {s['do']} ({', '.join(s['trunks'])}); {s['note']}.\n"
        else:
            text += (f"{s['step']}. {s['do']}: {len(s['material'])} for material, {len(s['development'])} development, "
                     f"{len(s['sealed'])} sealed, {len(s['controls'])} controls.\n")
    return text + "\nThe fork and control commands are in PLAN.json.\n"


def cmd_declare(a):
    attempt, binding = bound_attempt(a.attempt)
    p = core.plan(attempt, binding, a.mind, a.out)
    prepare = getattr(binding, "prepare", None)
    if prepare:
        prepare(a.out)
    j = write_json(a.out, "PLAN.json", p)
    m = write(a.out, "PLAN.md", plan_md(p))
    print(f"Wrote {j} and {m}.")
    if a.passport:
        kind = core.introduce(core.Passport(a.passport), attempt, a.when)
        print(f"The passport {'was born with' if kind == 'birth' else 'was given' if kind else 'already knows'} "
              f"this attempt ({p['attempt_sha256'][:12]}). Head {core.Passport(a.passport).head()}.")


def read_lives(binding, folders, before=None):
    extra = {"before": list(before)} if before else {}
    days = []
    for folder in folders:
        if not os.path.isdir(folder):
            raise Refusal(f"{folder} is not a folder")
        life = binding.read_life(folder, **extra)
        if life:
            days += life
            continue
        for sub in sorted(os.listdir(folder)):
            path = os.path.join(folder, sub)
            if os.path.isdir(path):
                days += binding.read_life(path, **extra)
    return days


def cmd_weigh(a):
    binding = worlds.load(a.binding)
    days = read_lives(binding, a.lives, a.before)
    if not days:
        raise Refusal("no lives were found in those folders")
    names = list(binding.MEASURES)
    c, t = core.curve(days, names, core.record_names(days)), core.tails(days, names)
    write_json(a.out, "CURVE.json", c)
    write_json(a.out, "TAILS.json", t)
    md = "# Curve\n\n"
    for m, rows in c["measures"].items():
        md += f"## {m} ({binding.MEASURES[m]['better']} is better)\n\n"
        md += table(["G", "lives", "days", "median", "q1", "q3", "median of lives"],
                    [[r["bucket"], r["lives"], r["days"], r["median"], r["q1"], r["q3"], r["median_of_life_medians"]]
                     for r in rows])
        if c["drift"][m]:
            md += "\nFirst third against last third of each long life:\n\n"
            md += table(["life", "days", "first", "last", "change"],
                        [[d["life"], d["days"], d["first_third"], d["last_third"], d["change"]] for d in c["drift"][m]])
        md += "\n"
    for m, rows in c["record"].items():
        md += f"## record: {m}\n\n"
        md += table(["G", "lives", "days", "median", "q1", "q3", "median of lives"],
                    [[r["bucket"], r["lives"], r["days"], r["median"], r["q1"], r["q3"], r["median_of_life_medians"]]
                     for r in rows])
        md += "\n"
    write(a.out, "CURVE.md", md)
    md = "# Tails\n\n" + (t["why"] + "\n" if t["why"] else table(
        ["life", "days", "furthest on", "max |z|"], [[r["life"], r["days"], r["measure"], r["max_abs_z"]] for r in t["tails"]]))
    write(a.out, "TAILS.md", md)
    print(f"Read {len(days)} days; wrote CURVE and TAILS in {a.out}.")


def cmd_exam(a):
    binding = worlds.load(a.binding)
    items = []
    for g in [int(x) for x in a.at.split(",") if x.strip()]:
        facts = binding.facts(a.life, g)
        if not facts:
            raise Refusal(f"the life in {a.life} holds no ledger at the morning of G={g} (the day before it is not there): "
                          "nothing is drawn from an older ledger")
        for it in exam.draw(facts, binding.QUESTIONS, a.n, a.seed):
            items.append({**it, "id": f"g{g}-{it['id']}", "g": g})
    if not items:
        raise Refusal("the ledger of that life holds no facts to ask about at those G")
    write_jsonl(a.out, "EXAM.jsonl", items)
    write_jsonl(a.out, "ASK.jsonl", [{"id": i["id"], "g": i["g"], "question": i["question"]} for i in items])
    kinds = sorted({i["kind"] for i in items})
    write(a.out, "EXAM.md", "# Exam\n\n" + table(["kind", "items"], [[k, sum(1 for i in items if i["kind"] == k)] for k in kinds]))
    print(f"Drew {len(items)} items; EXAM.jsonl holds the answers, ASK.jsonl only the questions.")


def cmd_mark(a):
    items = read_jsonl(a.exam)
    replies = {}
    for r in read_jsonl(a.replies):
        replies[r.get("id")] = r.get("reply", r.get("text"))
    m = exam.mark(items, replies)
    write_json(a.out, "MARKS.json", m)
    head = ["kind", "n", "right", "wrong", "abstained", "hedged", "no reply"]
    rows = [["all", m["n"], m["right"], m["wrong"], m["abstained"], m["hedged"], m["no_reply"]]] + [
        [k, v["n"], v["right"], v["wrong"], v["abstained"], v["hedged"], v["no_reply"]] for k, v in m["by_kind"].items()]
    write(a.out, "MARKS.md", "# Marks\n\n" + table(head, rows)
          + f"\nShare of misses that were asserted, not abstained: {fmt(m['asserted_wrong_share'])}\n")
    print(f"Marked {m['n']}: {m['right']} right, {m['wrong']} wrong, {m['abstained']} abstained, "
          f"{m['hedged']} hedged (right, but not sure), {m['no_reply']} without a reply.")


def ruling_md(r):
    rows = [[u["rank"], u["g"], c["measure"], c["kind"], c["trunks"], c.get("base_mean"), c.get("resident_mean"),
             c.get("relative_gain"), c.get("interval") and f"{c['interval'][0]:.3g}..{c['interval'][1]:.3g}", c["status"]]
            for u in r["rungs"] for c in u["cells"]]
    text = f"# Ruling\n\nDensity: {fmt(r['density'])}. Rank: {r['rank'] or 'none'}.\n\n"
    text += table(["rung", "G", "measure", "kind", "trunks", "base", "resident", "relative gain", "interval", "status"], rows)
    text += "\n" + table(["rung", "G", "status"], [[u["rank"], u["g"], u["status"]] for u in r["rungs"]])
    return text


def scouting_body(ruling, path, sealed):
    with open(path, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    cells = [{"g": c["g"], "measure": c["measure"], "trunks": c["trunks"], "base": c.get("base_mean"),
              "resident": c.get("resident_mean")} for u in ruling["rungs"] for c in u["cells"]]
    return {"scores_sha256": sha, "sealed": sealed, "rows": ruling["rows"], "measures": cells}


def cmd_scout(a):
    attempt, binding = bound_attempt(a.attempt)
    scores = read_jsonl(a.scores, objects=True)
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
    ruling = core.standing(attempt, binding, scores, sealed=a.sealed)
    if not entries:
        core.introduce(passport, attempt, a.when)
    passport.add("scouting", scouting_body(ruling, a.scores, a.sealed), a.when)
    passport.add("ruling", ruling, a.when)
    head = passport.head()
    write_json(a.out, "RULING.json", {**ruling, "passport": {"head": head, "entries": len(passport.entries())}})
    write(a.out, "RULING.md", ruling_md(ruling) + f"\nPassport head: `{head}`. Keep it outside the file.\n")
    print(f"Density: {fmt(ruling['density'])} (rank {ruling['rank'] or 'none'}). Wrote RULING in {a.out}. Passport head {head}.")


def cmd_passport(a):
    p = core.Passport(a.passport)
    try:
        entries = p.entries()
    except (OSError, ValueError) as e:
        raise Refusal(f"cannot read the passport: {e}") from None
    if not entries:
        raise Refusal(f"{a.passport} holds no entries")
    for e in entries:
        print(f"{e['n']:>3}  {e['kind']:<9} {e['when']}  {e['sha256'][:12]}")
    problems = p.verify() + p.pinned(a.head)
    for line in problems:
        print("BROKEN: " + line)
    name, g = p.rank()
    print(f"Density: {fmt(g)} (rank {name or 'none'}). Head: {p.head()}. "
          f"Chain: {'broken' if problems else 'intact' + ('' if a.head else ', head not pinned')}.")
    if problems:
        raise Refusal("the passport's chain is broken")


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
    add("exam", cmd_exam, (("--binding",), req), (("--life",), req), (("--at",), req),
        (("--n",), {"type": int, "default": 40}), (("--seed",), {"type": int, "default": 1}), (("--out",), req))
    add("mark", cmd_mark, (("--exam",), req), (("--replies",), req), (("--out",), req))
    add("scout", cmd_scout, (("attempt",), {}), (("--scores",), req), (("--passport",), req), (("--out",), req),
        (("--sealed",), {"action": "store_true"}), (("--when",), {"default": "undated"}), (("--head",), {}))
    add("passport", cmd_passport, (("passport",), {}), (("--head",), {}))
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
