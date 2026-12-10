#!/usr/bin/env python3
"""Training 5's reading of the adapter on the development work (pc/TRAINING-5.md, "The instrument" and "The bars"): blind pairs
of his real essay passage against P0's and the adapter's, the particulars they invent, copying of the training passages, and the
verdict on the bars. Training 4's tools do the shared work (tools/voice4.py, tools/voice4_train.py). No model call is made here.

    python3 tools/essay5_read.py sheets --folder F --work reformbill --keys K --out S      # two sheets (both ways round) for each arm that has English; EVEN-COUNTS.json, PACKET.json
    python3 tools/essay5_read.py packet --sheets S --keys K --out P [--arms P0,T5@0.5,T5@1]  # each sheet as a reader folder r1..rN; PACKET-KEY.json in K
    python3 tools/essay5_read.py seal --out S BALLOT...                                    # each ballot file's hash into S/SEALS.json
    python3 tools/essay5_read.py score --out S --keys K --family NAME B... [--family NAME B...]   # S/PAIRS-SCORE.json, after the seals
    python3 tools/essay5_read.py particulars --folder F --work reformbill --out S          # PARTICULARS.jsonl, PARTICULARS.json
    python3 tools/essay5_read.py copies --folder F --work reformbill --out S               # COPIES.json: runs of 12 words shared with a training target
    python3 tools/essay5_read.py verdict --out S                                           # VERDICT.json: the bars, and the dose

- **Sheets:** the real passage's English and the arm's, each through even_form, so form tells no reader which is which. The salt
  lives in the keys folder, which must be outside the repository; nothing in the sheets shows which text is real.
- **Voice bar:** per family and adapter arm, d = accuracy on P0 minus accuracy on the arm, with its 95% interval by Newcombe's
  hybrid score method (method 10, two Wilson intervals). The bar: d >= 0.15 and the interval's lower end above zero. Every family
  that read must agree.
- **Facts bar:** invented particulars a passage, against the card's lines with the passage's title and head, no more than P0's plus 0.25.
- **Copying bar:** no run of 12 words (voice4_train.LEAK_RUN) shared with any training target.
- **The dose:** the smaller scale that meets all the bars, or none."""
import argparse
import hashlib
import json
import math
import random
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

from tools import essay5_train as e5t  # noqa: E402
from tools import voice4  # noqa: E402
from tools import voice4_train as v4t  # noqa: E402

ARMS = ("P0", "T5@0.5", "T5@1")
VOICE_D = 0.15                                  # points under P0's accuracy the adapter must reach
FACTS_MARGIN = 0.25                             # particulars a passage the adapter may have over P0

OLD_TEXTS = ("one text is a passage of a letter that G. W. F. Hegel wrote home from a journey in the 1820s. The other was written by a "
             "language model that was given a list of the same facts.")
NEW_TEXTS = ("one text is a passage of an essay that G. W. F. Hegel published in 1831. The other was written by a language model that "
             "was given a list of the material the passage works on: its occasion, and the claims, facts and names it reports.")
assert OLD_TEXTS in voice4.READER
READER = voice4.READER.replace(OLD_TEXTS, NEW_TEXTS)


def read_json(path, default=None):
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def write_json(path, obj):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def scale_of(arm):
    return float(arm.split("@")[1])


# ── the English ─────────────────────────────────────────────────────

def english(folder, work):
    """({pid: his real English}, {arm: {pid: English}}) for the measured passages of `work`; an arm without a file or rows is absent."""
    folder = Path(folder)
    pids = {p["id"] for p, _ in e5t.work_passages(folder, work)}
    real, made = {}, {}
    f = folder / f"REPLIES-instrument-{work}.jsonl"
    if f.exists():
        real = {r["id"].split("|", 1)[1]: r["reply"] for r in voice4.rows(f) if r["id"].startswith("real|")}
    files = [folder / f"REPLIES-translate-P0-{work}.jsonl"] + sorted(folder.glob(f"REPLIES-translate-adapter*-{work}.jsonl"))
    for f in files:
        if f.exists():
            for r in voice4.rows(f):
                _, arm, pid = r["id"].split("|")
                if pid in pids:
                    made.setdefault(arm, {})[pid] = r["reply"]
    return {k: v for k, v in real.items() if k in pids}, {a: made[a] for a in ARMS if made.get(a)}


# ── the even form ───────────────────────────────────────────────────

RULES = ("join", "markdown", "heading", "brackets", "quotes", "cut", "capital")
ENDS = re.compile(r"[.!?][\"'”’»)\]]*$")
END = re.compile(r"[.!?][\"'”’»)\]]*(?=\s|$)")
QUOTES = (("“", "”"), ("„", "“"), ("«", "»"), ('"', '"'), ("‘", "’"), ("'", "'"))


def strip_marks(line):
    line = re.sub(r"^\s*#+\s*", "", line)
    line = re.sub(r"^\s*[-•]\s+", "", line)
    line = re.sub(r"\*\*(.+?)\*\*", r"\1", line)
    line = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"\1", line)
    line = re.sub(r"(?<![\w_])_(?!\s)(.+?)(?<!\s)_(?![\w_])", r"\1", line)
    return line


def unwrap(text):
    """The text without quotation marks that wrap the whole of it (a pair that closes inside the text does not wrap it)."""
    t = text.strip()
    for o, c in QUOTES:
        if len(t) > 2 and t[0] == o and t[-1] == c:
            inner = t[1:-1]
            if (o == c and o not in inner) or (o != c and c not in inner and o not in inner):
                return inner.strip()
    return text


def even_steps(text):
    """(the text with the form a cut passage has, the rules that changed it)."""
    changed = set()
    lines = [x.strip() for x in (text or "").strip().splitlines() if x.strip()]
    if len(lines) > 1:
        changed.add("join")
    marked = [strip_marks(x) for x in lines]
    if marked != lines:
        changed.add("markdown")
    lines = marked
    if len(lines) > 1 and len(lines[0].split()) <= 12 and not ENDS.search(lines[0]):
        lines.pop(0)
        changed.add("heading")
    out = " ".join(lines)
    gone = re.sub(r"\[([^\]]*)\]", lambda m: "" if len(m[1].split()) <= 8 else m[0], out)
    if gone != out:
        out = re.sub(r"\s+([.,;:!?])", r"\1", re.sub(r"\s{2,}", " ", gone)).strip()
        changed.add("brackets")
    bare = unwrap(out)
    if bare != out:
        out, changed = bare, changed | {"quotes"}
    if out and not ENDS.search(out):
        ends = list(END.finditer(out))
        if ends:
            out = out[:ends[-1].end()]
            changed.add("cut")
    first = next((i for i, ch in enumerate(out) if ch.isalpha()), None)
    if first is not None and out[first].islower():
        out = out[:first] + out[first].upper() + out[first + 1:]
        changed.add("capital")
    return out, changed


def even_form(text):
    return even_steps(text)[0]


# ── sheets ──────────────────────────────────────────────────────────

def outside_repo(path):
    p = Path(path).resolve()
    if p == REPO or REPO in p.parents:
        raise ValueError(f"{path} is inside the repository: the keys are kept outside it")


def count_rules(texts):
    res = {"texts": len(texts), **{r: 0 for r in RULES}, "any": 0}
    for t in texts:
        ch = even_steps(t)[1]
        for r in ch:
            res[r] += 1
        res["any"] += bool(ch)
    return res


def cmd_sheets(folder, work, keys, out):
    """Two sheets, one each way round, for each arm that has English; the key of each in `keys`; PACKET.json and EVEN-COUNTS.json in `out`."""
    folder, keys, out = Path(folder), Path(keys), Path(out)
    outside_repo(keys)
    real, made = english(folder, work)
    pids = [p["id"] for p, _ in e5t.work_passages(folder, work)]
    salt = voice4.salt_of(keys)
    packet, counts, skipped = {}, {}, []
    for arm, texts in made.items():
        if any(pid not in texts or pid not in real for pid in pids):
            raise ValueError(f"{arm}: English for {len(texts)} of {len(pids)} passages (real: {len(real)}); a sheet needs all of them")
        ev_real, ev_arm = {k: even_form(real[k]) for k in pids}, {k: even_form(texts[k]) for k in pids}
        counts[arm] = {"real": count_rules([real[k] for k in pids]), "arm": count_rules([texts[k] for k in pids])}
        for mirror in (False, True):
            rng = random.Random(f"{salt}|sheet|{arm}")
            rows, key = [], {}
            for pid in pids:
                x_real = (rng.random() < 0.5) != mirror
                name = hashlib.sha256(f"{salt}|{arm}|{pid}|{mirror}".encode()).hexdigest()[:10]
                sim = ev_arm[pid]
                rows.append({"pair": name, "X": ev_real[pid] if x_real else sim, "Y": sim if x_real else ev_real[pid]})
                key[name] = {"card": pid, "real": "X" if x_real else "Y", "arm": arm, "mirror": mirror}
            random.Random(f"{salt}|order|{arm}|{mirror}").shuffle(rows)
            sheet = voice4.sheet_name(arm, mirror, True)
            res = voice4.put(out / f"SHEET-{sheet}.jsonl", rows)
            k = json.dumps(key, indent=1, sort_keys=True).encode()
            (keys / f"KEY-{sheet}.json").write_bytes(k)
            packet[sheet] = {"pairs": res["rows"], "sheet_sha256": res["sha256"], "key_sha256": sha(k)}
    write_json(out / "PACKET.json", {"work": work, "sheets": packet})
    write_json(out / "EVEN-COUNTS.json", counts)
    return {"arms": sorted(made), "sheets": sorted(packet), "pairs_a_sheet": len(pids)}


def cmd_packet(folder, keys, out, arms=None):
    """Each sheet in `folder` as a reader folder r1..rN named by the salt's draw; the reader's instructions are the essay version."""
    folder = Path(folder)
    if arms is None:
        sheets = (read_json(folder / "PACKET.json") or {}).get("sheets", {})
        arms = tuple(a for a in ARMS if f"{a}-even" in sheets)
    old = voice4.READER
    voice4.READER = READER
    try:
        res = voice4.cmd_packet(folder, keys, out, even=True, arms=tuple(arms))
    finally:
        voice4.READER = old
    return res


# ── ballots ─────────────────────────────────────────────────────────

def cmd_seal(out, ballots):
    """Each ballot file's hash into SEALS.json; a hash already sealed is not changed."""
    path = Path(out) / "SEALS.json"
    seals = read_json(path, {})
    for b in ballots:
        name, h = Path(b).name, sha(Path(b).read_bytes())
        if seals.get(name, h) != h:
            raise ValueError(f"{name} was sealed with another hash: a sealed ballot is not changed")
        seals[name] = h
    write_json(path, seals)
    return seals


def wilson_bounds(k, n, z=1.96):
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def newcombe(k1, n1, k2, n2, z=1.96):
    """(d, lower, upper) for p1 - p2 of independent proportions, by Newcombe's hybrid score method (1998, method 10):
    L = d - sqrt((p1 - l1)^2 + (u2 - p2)^2), U = d + sqrt((u1 - p1)^2 + (p2 - l2)^2), l and u the Wilson limits."""
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = wilson_bounds(k1, n1, z)
    l2, u2 = wilson_bounds(k2, n2, z)
    d = p1 - p2
    return d, d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)


def cmd_score(out, keys, families):
    """voice4.cmd_pairs_score (ballots read only if sealed), then for each adapter arm the difference from P0 and the voice bar."""
    out = Path(out)
    res = voice4.cmd_pairs_score(out, keys, families)
    for fam in res.values():
        arms = fam["arms"]
        fam["voice"] = {}
        if "P0" not in arms:
            continue
        p0 = arms["P0"]
        for arm, a in arms.items():
            if arm == "P0":
                continue
            d, lo, hi = newcombe(p0["right"], p0["judgments"], a["right"], a["judgments"])
            fam["voice"][arm] = {"d": round(d, 4), "interval": [round(lo, 4), round(hi, 4)], "method": "Newcombe 1998, method 10",
                                 "passes": bool(d >= VOICE_D - 1e-12 and lo > 0)}
    write_json(out / "PAIRS-SCORE.json", res)
    return res


# ── particulars ─────────────────────────────────────────────────────

def cmd_particulars(folder, work, out):
    """The numbers and names each passage's English has that its reference (the card's lines, title and head) lacks."""
    real, made = english(folder, work)
    sides = [("real", real)] + list(made.items())
    rows, table = [], {}
    for side, texts in sides:
        counts = []
        for p, lines in e5t.work_passages(folder, work):
            if p["id"] not in texts:
                continue
            lack = voice4.lacking(texts[p["id"]], "\n".join(lines) + "\n" + p["title"] + "\n" + p["head"])
            n = len(lack["numbers"]) + len(lack["names"])
            counts.append(n)
            rows.append({"side": side, "passage": p["id"], "count": n, **lack})
        table[side] = {"passages": len(counts), "per_passage": round(sum(counts) / len(counts), 3) if counts else None,
                       "with_any": sum(1 for n in counts if n)}
    voice4.put(Path(out) / "PARTICULARS.jsonl", rows)
    bar = {}
    p0 = table.get("P0")
    for arm in table:
        if arm in ("real", "P0"):
            continue
        if p0 and p0["per_passage"] is not None and table[arm]["per_passage"] is not None:
            limit = p0["per_passage"] + FACTS_MARGIN
            bar[arm] = {"per_passage": table[arm]["per_passage"], "limit": round(limit, 3), "passes": bool(table[arm]["per_passage"] <= limit + 1e-12)}
    table["facts_bar"] = bar
    write_json(Path(out) / "PARTICULARS.json", table)
    return table


# ── copying ─────────────────────────────────────────────────────────

def cmd_copies(folder, work, out):
    """For each adapter arm, the passages whose German shares a run of LEAK_RUN words with any training target. Ids and counts only."""
    folder = Path(folder)
    train = set()
    for r in voice4.rows(folder / "TRAIN.jsonl"):
        train |= v4t.grams(r["target"])
    pids = {p["id"] for p, _ in e5t.work_passages(folder, work)}
    found, seen = {}, {}
    f = folder / f"REPLIES-adapter-{work}.jsonl"
    for r in (voice4.rows(f) if f.exists() else []):
        _, arm, pid = r["id"].split("|")
        if pid not in pids:
            continue
        seen[arm] = seen.get(arm, 0) + 1
        if v4t.grams(r["reply"]) & train:
            found.setdefault(arm, []).append(pid)
    res = {arm: {"passages": seen[arm], "with_shared_run": len(found.get(arm, [])), "ids": sorted(found.get(arm, [])),
                 "run": v4t.LEAK_RUN, "passes": not found.get(arm)} for arm in sorted(seen)}
    write_json(Path(out) / "COPIES.json", res)
    return res


# ── the verdict ─────────────────────────────────────────────────────

def cmd_verdict(out):
    """Each adapter arm's three bars, and the dose: the smaller scale that meets all of them, or none."""
    out = Path(out)
    pairs, parts, copies = (read_json(out / n, {}) for n in ("PAIRS-SCORE.json", "PARTICULARS.json", "COPIES.json"))
    arms = sorted({a for f in pairs.values() for a in f.get("voice", {})} | set(parts.get("facts_bar", {})) | set(copies), key=scale_of)
    res = {}
    for arm in arms:
        reads = {fam: f["voice"][arm]["passes"] for fam, f in pairs.items() if arm in f.get("voice", {})}
        voice = (all(reads.values()) and len(reads) == len(pairs)) if reads else None
        facts = parts.get("facts_bar", {}).get(arm, {}).get("passes")
        copying = copies.get(arm, {}).get("passes")
        bars = {"voice": voice, "facts": facts, "copying": copying}
        meets = all(v is True for v in bars.values())
        say = [f"voice: {'met' if voice else 'not met' if voice is False else 'not read'}" + (f" ({', '.join(f'{k} {v}' for k, v in sorted(reads.items()))})" if reads else ""),
               f"facts: {'met' if facts else 'not met' if facts is False else 'not measured'}",
               f"copying: {'met' if copying else 'not met' if copying is False else 'not measured'}"]
        res[arm] = {"bars": bars, "meets_all": meets, "statements": say}
    met = [a for a in arms if res[a]["meets_all"]]
    dose = min(met, key=scale_of) if met else None
    verdict = {"arms": res, "dose": dose,
               "statement": f"The dose is {dose}." if dose else "No scale meets all the bars: the adapter stays off."}
    write_json(out / "VERDICT.json", verdict)
    return verdict


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sheets")
    s.add_argument("--folder", required=True)
    s.add_argument("--work", required=True, choices=e5t.DEV_WORKS)
    s.add_argument("--keys", required=True)
    s.add_argument("--out", required=True)
    k = sub.add_parser("packet")
    k.add_argument("--sheets", required=True)
    k.add_argument("--keys", required=True)
    k.add_argument("--out", required=True)
    k.add_argument("--arms", default="")
    q = sub.add_parser("seal")
    q.add_argument("--out", required=True)
    q.add_argument("ballots", nargs="+")
    c = sub.add_parser("score")
    c.add_argument("--out", required=True)
    c.add_argument("--keys", required=True)
    c.add_argument("--family", nargs="+", action="append", required=True, metavar=("NAME", "BALLOTS"))
    for name in ("particulars", "copies"):
        p = sub.add_parser(name)
        p.add_argument("--folder", required=True)
        p.add_argument("--work", required=True, choices=e5t.DEV_WORKS)
        p.add_argument("--out", required=True)
    sub.add_parser("verdict").add_argument("--out", required=True)
    a = ap.parse_args(argv)
    res = (cmd_sheets(a.folder, a.work, a.keys, a.out) if a.cmd == "sheets"
           else cmd_packet(a.sheets, a.keys, a.out, tuple(a.arms.split(",")) if a.arms else None) if a.cmd == "packet"
           else cmd_seal(a.out, a.ballots) if a.cmd == "seal"
           else cmd_score(a.out, a.keys, {f[0]: f[1:] for f in a.family}) if a.cmd == "score"
           else cmd_particulars(a.folder, a.work, a.out) if a.cmd == "particulars"
           else cmd_copies(a.folder, a.work, a.out) if a.cmd == "copies" else cmd_verdict(a.out))
    print(json.dumps(res, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
