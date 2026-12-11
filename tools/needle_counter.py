#!/usr/bin/env python3
"""NEEDLE's counter qualification: does the particulars counter rank recorded arms as their readers' invented shares do?

    python tools/needle_counter.py --arms pc/exports/needle-counter-20261211/ARMS.json --out pc/exports/needle-counter-20261211
                                   [--corpus C ...] [--names N] [--root R]

pc/NEEDLE.md (codex/needle-plan-20261210), QUALIFICATION: "The particulars counter must rank about 15 recorded arms as their
invented shares do (Spearman at least 0.7); otherwise the premise flag alone guards invention." Fri 11 Dec: "The counter:
lacking() plus a name list from his corpus, checked against the recorded invented shares of about 15 arms."

The counter is tools/needle.py's own: particulars() (tools/voice4.py lacking(), plus dates and quoted titles), with the name list
made from his corpus by needle.corpus_texts() and corpus_names(), as `needle.py names` makes it (here written with LF endings).
A piece is counted as `needle.py guards` counts it: the text of its writing object (needle.writing(); the title is not counted),
and a reply is a piece when that text has a word in it, which is the readers' own rule for an eligible piece.

Fixed before anything was counted, and not changed after:
- the reference of a piece: its own call (needle.call_text() of its request's messages, as `guards` reads it) and the material its
  readers saw beside it (the brief's headline, and the Wikipedia text's title and text from TEXTS.json). Arms whose call held no
  text (A, A2, C, IA2) were judged by readers who had the text before them, so the text belongs to the reference;
- the counter rate of an arm: unsupported particulars a piece, the mean over its pieces;
- the recorded share of an arm: invented / shown, from the counts its read recorded;
- the arms ranked: every arm of the arms file marked comparable (one row a reply set);
- Spearman's rho with average ranks for ties; the counter qualifies when rho is at least 0.7.
Reported beside it and never used for the pass: rho with the call alone as the reference (as `guards` runs today), with his books
added (the two shelf passages the ceiling, ladder and Inkling sheets showed the readers), on the share of pieces with any
particular, on the plan's 15 core arms alone, and with the shares as the documents round them. COUNTER.json also ranks each kind of
particular alone (post_hoc_by_kind): added after the primary result was seen, never used for the pass.

Writes into --out: NAMES.txt (the name list), PIECES.jsonl (each piece's particulars), COUNTER.json and, when --arms lies
elsewhere, ARMS.json (a byte copy of it). Evaluation only: nothing here calls a model, a server or the network.

The arms file: {"corpus": [paths], "arms": [{"arm", "comparable", "core", "invented", "shown" (or "invented_share"), "doc_share",
"source", "counts_source", "read", "replies": [paths], "requests": [paths], "reply_arm" (the id prefix of its replies; default
"arm"), "request_arm" (the id prefix of the requests they answer; default reply_arm), "briefs" (BRIEFS.json), "texts"
(TEXTS.json), "sheets" ([SHEET paths], for his books), "expected_pieces", "why_excluded"}]}. Paths are relative to --root (the
repository) unless absolute. An arm with no replies is listed and not counted."""
import argparse
import hashlib
import json
import math
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from tools import needle  # noqa: E402

BAR = 0.7
REFERENCES = ("call", "call+material", "call+material+books")
RATES = ("per_piece", "share_with_any")
KINDS = ("numbers", "names", "dates", "titles")
PRIMARY = {"reference": "call+material", "rate": "per_piece", "arms": "comparable", "share": "counts"}
QUESTION = ("The particulars counter must rank about 15 recorded arms as their invented shares do (Spearman at least 0.7); "
            "otherwise the premise flag alone guards invention.")
CODE = ("tools/needle_counter.py", "tools/needle.py", "tools/voice4.py", "world/contract.py", "world/works.py", "world/restyle.py")


# ── Spearman ────────────────────────────────────────────────────────

def ranks(xs):
    """1-based ranks of xs; tied values share the mean of the ranks they span."""
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    out, i = [0.0] * len(xs), 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            out[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return out


def spearman(xs, ys):
    """Spearman's rho: Pearson's r of the ranks, average ranks for ties. None for fewer than 2 pairs or a side with one value."""
    if len(xs) != len(ys):
        raise ValueError("spearman: the two lists differ in length")
    n = len(xs)
    if n < 2:
        return None
    rx, ry = ranks(xs), ranks(ys)
    mx, my = sum(rx) / n, sum(ry) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    sxx, syy = sum((a - mx) ** 2 for a in rx), sum((b - my) ** 2 for b in ry)
    if sxx == 0 or syy == 0:
        return None
    return sxy / math.sqrt(sxx * syy)


# ── inputs ──────────────────────────────────────────────────────────

class Inputs:
    """Reads the input files once each, and keeps the sha256 of every file read, under the path as the arms file gives it."""

    def __init__(self, root):
        self.root, self.sha, self._cache = Path(root), {}, {}

    def path(self, p):
        q = Path(p)
        q = q if q.is_absolute() else self.root / q
        if str(p) not in self.sha:
            self.sha[str(p)] = needle.sha(q)
        return q

    def rows(self, p):
        if ("rows", str(p)) not in self._cache:
            self._cache[("rows", str(p))] = needle.rows(self.path(p))
        return self._cache[("rows", str(p))]

    def json(self, p):
        if ("json", str(p)) not in self._cache:
            self._cache[("json", str(p))] = json.loads(self.path(p).read_text(encoding="utf-8-sig"))
        return self._cache[("json", str(p))]


def recorded_share(entry):
    """invented / shown when the read's counts are given, else the share as given."""
    if entry.get("shown"):
        return entry["invented"] / entry["shown"]
    return entry.get("invented_share")


def material_of(brief, text):
    """The material a reader saw beside the pieces: the brief's headline, and the text's title and text."""
    text = text or {}
    return "\n".join(str(x) for x in ((brief or {}).get("headline"), text.get("title"), text.get("text")) if x)


def books_of(sheet_rows):
    """{headline: his books as a sheet showed them beside that headline}."""
    out = {}
    for r in sheet_rows:
        books = r.get("his_books") or []
        if r.get("headline") and books:
            out.setdefault(r["headline"], "\n\n".join(f"From {b.get('from', '')}:\n{b.get('text', '')}" for b in books))
    return out


def piece_text(reply):
    """The text of a reply's writing object as `needle.py guards` reads it; None when it holds no word (no piece)."""
    obj, _ = needle.writing(reply)
    text = obj.get("text") if isinstance(obj, dict) and isinstance(obj.get("text"), str) else ""
    return text if text.split() else None


# ── the count ───────────────────────────────────────────────────────

def count_arm(entry, inputs, names, memo=None):
    """(the arm's pieces with their particulars under each reference, the reply ids that are no piece, those with no request)."""
    memo = {} if memo is None else memo
    reply_arm = entry.get("reply_arm") or entry["arm"]
    request_arm = entry.get("request_arm") or reply_arm
    requests = {}
    for p in entry["requests"]:
        for r in inputs.rows(p):
            a, b = needle.arm_brief(r)
            if a == request_arm:
                if b in requests:
                    raise ValueError(f"{entry['arm']}: two requests {a}|{b}")
                requests[b] = r
    briefs = {b["id"]: b for b in inputs.json(entry["briefs"])} if entry.get("briefs") else {}
    texts = inputs.json(entry["texts"]) if entry.get("texts") else {}
    books = {}
    for p in entry.get("sheets") or []:
        for h, t in books_of(inputs.rows(p)).items():
            books.setdefault(h, t)
    pieces, not_pieces, unjoined, seen = [], [], [], set()
    for p in entry["replies"]:
        for rep in inputs.rows(p):
            a, b = needle.arm_brief(rep)
            if a != reply_arm:
                continue
            if b in seen:
                raise ValueError(f"{entry['arm']}: two replies {a}|{b}")
            seen.add(b)
            if b not in requests:
                unjoined.append(rep["id"])
                continue
            text = piece_text(rep.get("reply"))
            if text is None:
                not_pieces.append(rep["id"])
                continue
            call = needle.call_text(requests[b]["messages"])
            material = material_of(briefs.get(b), texts.get(b))
            his = books.get((briefs.get(b) or {}).get("headline"), "")
            refs = {"call": call, "call+material": call + "\n" + material, "call+material+books": call + "\n" + material + "\n" + his}
            got = {}
            for k, ref in refs.items():
                key = (hashlib.sha1(text.encode("utf-8")).hexdigest(), hashlib.sha1(ref.encode("utf-8")).hexdigest())
                if key not in memo:
                    memo[key] = needle.particulars(text, ref, names)
                got[k] = memo[key]
            pieces.append({"arm": entry["arm"], "id": rep["id"], "brief": b, "request": f"{request_arm}|{b}", "words": len(text.split()),
                           "material": bool(material), "books": bool(his), "counts": {k: g["count"] for k, g in got.items()},
                           "particulars": got[PRIMARY["reference"]]})
    return pieces, not_pieces, unjoined


def rates(pieces):
    """The counter's rates of one arm under each reference: particulars a piece, and the share of pieces with any."""
    n, out = len(pieces), {}
    for ref in REFERENCES:
        counts = [p["counts"][ref] for p in pieces]
        out[ref] = {"total": sum(counts), "per_piece": sum(counts) / n if n else None,
                    "share_with_any": sum(c > 0 for c in counts) / n if n else None}
    return out


def by_kind(pieces):
    """The primary reference's particulars a piece, by kind (numbers, names, dates, titles)."""
    n = len(pieces)
    return {k: sum(len(p["particulars"][k]) for p in pieces) / n if n else None for k in KINDS}


def rank_test(rows, reference, rate, share="recorded_share_exact", value=None):
    """Spearman between the counter's rate (or value(row)) and the recorded share over rows; passed when rho >= BAR."""
    value = value or (lambda r: r["counter"][reference][rate])
    use = [r for r in rows if value(r) is not None and r[share] is not None]
    rho = spearman([value(r) for r in use], [r[share] for r in use])
    return {"n": len(use), "rho": None if rho is None else round(rho, 4), "passed": rho is not None and rho >= BAR,
            "reference": reference, "rate": rate, "share": share, "arms": [r["arm"] for r in use]}


def r4(x):
    return None if x is None else round(x, 4)


def run(arms_path, out, corpus=None, names_path=None, root=REPO, command=None):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    inputs = Inputs(root)
    arms_file = Path(arms_path)
    arms_doc = json.loads(arms_file.read_text(encoding="utf-8-sig"))
    arms_sha = needle.sha(arms_file)

    if names_path:
        inputs.path(names_path)
        names = needle.read_names(inputs.path(names_path))
        name_block = {"source": "a given name list", "file": str(names_path), "sha256": needle.sha(inputs.path(names_path)),
                      "count": len(names)}
    else:
        corpus = list(corpus or arms_doc.get("corpus") or [])
        if not corpus:
            raise ValueError("no corpus for the name list: give --corpus, --names, or 'corpus' in the arms file")
        names = needle.corpus_names(needle.corpus_texts([inputs.path(p) for p in corpus]))
        data = "".join(n + "\n" for n in names).encode("utf-8")
        (out / "NAMES.txt").write_bytes(data)
        name_block = {"source": "his corpus, by needle.corpus_texts() and corpus_names()", "corpus": [{"path": str(p), "sha256": inputs.sha[str(p)]} for p in corpus],
                      "file": "NAMES.txt", "sha256": hashlib.sha256(data).hexdigest(), "count": len(names)}

    memo, table, all_pieces = {}, [], []
    for entry in arms_doc["arms"]:
        row = {"arm": entry["arm"], "included": bool(entry.get("comparable")), "core": bool(entry.get("core")),
               "source": entry.get("source"), "counts_source": entry.get("counts_source"), "read": entry.get("read"),
               "invented": entry.get("invented"), "shown": entry.get("shown"), "doc_share": entry.get("doc_share")}
        if entry.get("why_excluded"):
            row["why_excluded"] = entry["why_excluded"]
        if not entry.get("replies"):
            row.update({"included": False, "recorded_value": entry.get("recorded_value", entry.get("invented_share")),
                        "why_excluded": entry.get("why_excluded") or "no replies to count"})
            table.append(row)
            continue
        share = recorded_share(entry)
        pieces, not_pieces, unjoined = count_arm(entry, inputs, names, memo)
        counter = rates(pieces)
        row.update({"recorded_share": r4(share), "recorded_share_exact": share,
                    "doc_share_or_counts": entry["doc_share"] if entry.get("doc_share") is not None else (None if share is None else round(share, 3)),
                    "reply_arm": entry.get("reply_arm") or entry["arm"], "request_arm": entry.get("request_arm") or entry.get("reply_arm") or entry["arm"],
                    "pieces": len(pieces), "expected_pieces": entry.get("expected_pieces"),
                    "pieces_as_expected": entry.get("expected_pieces") is None or entry["expected_pieces"] == len(pieces),
                    "not_pieces": not_pieces, "unjoined": unjoined, "pieces_with_books": sum(p["books"] for p in pieces),
                    "call_holds_text": entry.get("call_holds_text"),
                    "counter_per_piece": r4(counter[PRIMARY["reference"]]["per_piece"]),
                    "share_with_any": r4(counter[PRIMARY["reference"]]["share_with_any"]),
                    "counter": {k: {"total": v["total"], "per_piece": r4(v["per_piece"]), "share_with_any": r4(v["share_with_any"])}
                                for k, v in counter.items()},
                    "by_kind": {k: r4(v) for k, v in by_kind(pieces).items()}})
        if row["included"]:
            all_pieces += pieces
        table.append(row)

    ranked = [r for r in table if r["included"]]
    core = [r for r in ranked if r["core"]]
    main_test = rank_test(core, PRIMARY["reference"], PRIMARY["rate"])          # the plan's own list is the declared test
    sensitivity = {
        "all_comparable_arms": rank_test(ranked, PRIMARY["reference"], "per_piece"),
        "all_comparable_arms_call_only": rank_test(ranked, "call", "per_piece"),
        "reference_call_only": rank_test(core, "call", "per_piece"),           # the plan's literal counter: absent from the call
        "reference_with_his_books": rank_test(core, "call+material+books", "per_piece"),
        "share_of_pieces_with_any": rank_test(core, PRIMARY["reference"], "share_with_any"),
        "shares_as_documents_round_them": rank_test(core, PRIMARY["reference"], "per_piece", share="doc_share_or_counts"),
    }
    post_hoc = {"note": ("added after the primary result was seen, to show where the counter's ranking comes from; the counter is "
                         "not changed and none of this is used for the pass"),
                **{f"{k}_only": rank_test(ranked, PRIMARY["reference"], "per_piece", value=lambda r, k=k: r["by_kind"][k]) for k in KINDS}}
    pieces_sha = needle.put(out / "PIECES.jsonl", all_pieces)
    outputs = {"NAMES.txt": name_block["sha256"] if not names_path else None, "PIECES.jsonl": pieces_sha}
    if arms_file.resolve() != (out / "ARMS.json").resolve():
        (out / "ARMS.json").write_bytes(arms_file.read_bytes())
    outputs["ARMS.json"] = needle.sha(out / "ARMS.json")
    for r in table:
        r.pop("recorded_share_exact", None)
    res = {"question": QUESTION, "plan": "pc/NEEDLE.md on codex/needle-plan-20261210: 'The yardstick: HNW', QUALIFICATION, and Fri 11 Dec",
           "counter": ("tools/needle.py particulars(text, reference, names): numbers and names by tools/voice4.py lacking(), and dates "
                       "and quoted titles, absent from the reference and from his corpus's name list; counted on the text of the "
                       "writing object, as `needle.py guards` counts it"),
           "primary": {"reference": "the piece's own call (needle.call_text of its request's messages) + the material its readers saw "
                                    "(the brief's headline, the text's title and text from TEXTS.json)",
                       "rate": "unsupported particulars a piece, the mean over the arm's pieces",
                       "share": "invented / shown, from the counts the read recorded",
                       "arms": "the plan's 15 arms (ceiling A, A2, B, C, D, F; ladder Q5, QN, HM, MG, G4, Q4L, HM4k, DI, Q4LI); every comparable arm is a sensitivity",
                       "statistic": "Spearman's rho, average ranks for ties"},
           "bar": BAR, "n": main_test["n"], "rho": main_test["rho"], "passed": main_test["passed"],
           "result": "pass" if main_test["passed"] else "fail",
           "arms_ranked": main_test["arms"],
           "sensitivity": sensitivity,
           "post_hoc_by_kind": post_hoc,
           "caveats": CAVEATS,
           "table": table,
           "names": name_block,
           "arms_file": {"path": str(arms_path), "sha256": arms_sha},
           "inputs": dict(sorted(inputs.sha.items())),
           "code": {c: needle.sha(REPO / c) for c in CODE if (REPO / c).exists()},
           "outputs": outputs,
           "command": command,
           "pieces_counted": len(all_pieces),
           "all_pieces_as_expected": all(r.get("pieces_as_expected", True) for r in ranked)}
    needle.write_json(out / "COUNTER.json", res)
    return res


CAVEATS = [
    "The shares come from five separate reads with their own base rates: the same D replies scored 6.9% to 14.8% from read to read. "
    "A within-read share (the arm's share over D's in the same sheets) was tried by a verifier on the 15 arms: rho about 0.08, also far under the bar.",
    "The six ceiling arms come from a read that failed its declared calibration on novelty (4 of 8) and asked the unamended Q1; "
    "its invention flag caught all 4 invention controls. The plan names these arms, so they stay.",
    "A2 and IA2 are counted on 44 pieces, but readers saw 42: their pieces on b16 and b21 were never shown (A has none there).",
    "Inkling IA (3 invented of 20 shown, SCORE-claude.json) is left out because it has only 10 eligible briefs, under the 40-brief rule.",
    "Readers saw works.clean() text capped at 3,000 characters; the counter reads the whole piece.",
    "Seen after the result, not used for it: lacking() turns spelled-out numbers into wrong figures ('forty-two' becomes 40, so 100 is "
    "counted 232 times), and possessive or quoted forms of names already in the reference count as new names. A mended counter "
    "would need a fresh qualification on arms it was not mended on.",
]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--arms", required=True, help="the arms file (ARMS.json)")
    ap.add_argument("--out", required=True, help="the folder for COUNTER.json, PIECES.jsonl, NAMES.txt and ARMS.json")
    ap.add_argument("--corpus", nargs="+", help="his corpus for the name list (default: the arms file's 'corpus')")
    ap.add_argument("--names", help="a name list already made (one a line), instead of making it from the corpus")
    ap.add_argument("--root", default=str(REPO), help="the folder the arms file's paths are relative to (default: the repository)")
    args = sys.argv[1:] if argv is None else list(argv)
    a = ap.parse_args(args)
    script = Path(__file__).resolve()
    try:
        script = script.relative_to(Path.cwd().resolve())
    except ValueError:
        pass
    command = {"python": sys.executable, "script": script.as_posix(), "args": args, "cwd": Path.cwd().as_posix(),
               "PYTHONUTF8": os.environ.get("PYTHONUTF8"),
               "line": " ".join(["PYTHONUTF8=1" if os.environ.get("PYTHONUTF8") == "1" else "", Path(sys.executable).as_posix(),
                                 script.as_posix(), *args]).strip()}
    res = run(a.arms, a.out, a.corpus, a.names, a.root, command)
    print(json.dumps({"n": res["n"], "rho": res["rho"], "bar": res["bar"], "result": res["result"], "sensitivity": {k: v["rho"] for k, v in res["sensitivity"].items()},
                      "table": [{k: r.get(k) for k in ("arm", "included", "recorded_share", "pieces", "counter_per_piece")} for r in res["table"]]},
                     indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
