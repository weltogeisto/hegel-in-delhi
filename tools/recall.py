#!/usr/bin/env python3
"""Step A of HAERESIARCH.md ("The machine"): what does the PLAIN local model already recall of G. W. F. Hegel before any adapter is
trained on him? Nothing is trained here and no adapter is loaded. Everything this tool writes is evaluation material:
"training_eligible": false in every manifest and ledger.

    python3 tools/recall.py build --folder pc/exports/recall-20261204        # no model call
    python3 tools/recall.py check --folder pc/exports/recall-20261204        # builds again in memory and compares every sha256 with MANIFEST.json
    python3 tools/recall.py run   --folder F --server http://127.0.0.1:8082 [--slot 1] [--night] [--limit N] [--timeout 300] [--retry-failed] [--surprise auto|forced|single]
    python3 tools/recall.py score --folder F [--out F]                       # no model call

The two chat files go through the chat runner, which this tool does not change:

    python3 tools/run_requests.py --requests F/REQUESTS-life.jsonl --server URL --job F/job-life --out F/REPLIES-life.jsonl
    python3 tools/run_requests.py --requests F/REQUESTS-chat.jsonl --server URL --job F/job-chat --out F/REPLIES-chat.jsonl

What the build writes (no model call is made here; the same repository gives the same bytes; draws use random.Random(1831) on sorted inputs):
SAMPLES.jsonl, REQUESTS-recite.jsonl, REQUESTS-surprise.jsonl, REQUESTS-life.jsonl, REQUESTS-chat.jsonl, SPLIT-1827.json, MANIFEST.json.

The cut is the section "Reise nach Paris" of briefe-2 (the journey began on 19 August 1827): a letter standing before it in the edition is
"before", one standing after it is "after". Only German is kept: a letter or a passage is German when the share of voice4.GERMAN's function
words among its words is at least GERMAN_SHARE; French letters are left out of every set and counted. Passages that are not German are counted apart
(none sits in a letter; the few are Greek and critical apparatus in the books), and Gans's Zusätze to the Rechtsphilosophie (1833, students' notes,
not his wording) are left out of the books and counted. The edition's order sets the side of a letter; SPLIT-1827.json lists the letters whose head
year says the other side.

The run is the only part that talks to a server: GET and POST only, to /health, /props, /lora-adapters (GET), /v1/models, /tokenize and
/completion, one call at a time, in file order, on slot 1 (slots 0 and 2 only with --night). It refuses to run when an adapter is listed. It
never starts, stops or configures anything. A stopped run is resumed by running the same command. Five connection failures in a row mean the
server died or restarted: the run stops, writes LEDGER.json with "complete": false and exits 1, and records none of those rows as failed;
run the same command again when the server is back. --retry-failed sends again the rows that FAILED-*.jsonl record. The sent bodies always
carry id_slot, "cache_prompt": false and "lora": [], whatever a requests file says. Forced surprise rows ask for 160 tokens (the target is at most
about 250 characters); a row whose target is not produced is a "mismatch", scores nothing, and is counted in LEDGER.json and printed.

Two probes decide the surprise mode. The first forces a short literal with non-ASCII characters (ß, ö, ü, German quotation marks, an en dash) and compares its first
logprob with a plain one-token call; the second, run only if the first passes, sends the first row of REQUESTS-surprise.jsonl exactly as the run would and needs
that row to be no mismatch and every position to have a finite logprob (its reply is never written to REPLIES-surprise.jsonl: the row is sent again in its turn).
If either fails the mode is "single". --surprise forced|single|auto (default auto, the probes' choice) makes the choice by hand. In forced mode, if the first 10 rows
that get an answer score nothing (all mismatches or failures), the surprise part stops, LEDGER.json says "complete": false with the reason, and the exit is 1; run
again with --surprise single. A folder never mixes modes, except when --surprise names a mode: then the surprise rows of another mode that have no positions
(mismatches) and the failed surprise rows of another mode are dropped and sent again; a row with positions is never replaced (use a new folder).

Standard library only."""
import argparse
import hashlib
import json
import math
import os
import random
import re
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from tools import voice4  # noqa: E402
from tools.decision_split import RUN_WORDS, words  # noqa: E402
from tools.travel_register import work  # noqa: E402

SEED = voice4.SEED                      # 1831
PREFIX_WORDS, TARGET_WORDS = 40, 30
N_PREDICT, N_PROBS, N_PROBS_SINGLE = 96, 20, 64
FORCED_PREDICT = 160                    # forced surprise rows: room for a 30-word target (up to 250 characters) however Qwen cuts German; a shorter limit would truncate it into a "mismatch"
RECITE_KEYS = {"n_predict", "temperature", "top_k", "repeat_penalty", "dry_multiplier", "seed", "cache_prompt", "stream", "lora"}
DEAD_AFTER = 5                          # this many connection failures in a row end the run: the server is gone, and the rows are not failures
SINGLE_POSITIONS, SINGLE_SPAN = 8, 40   # single mode: this many positions spread evenly over the first this many target tokens
GERMAN_SHARE = 0.08                     # a text is German when at least 8 of 100 of its words are in voice4.GERMAN (the letters fall at 0.00 to 0.03 or at 0.15 and up)
OWN_TRAIN, OTHERS_BEFORE, BOOK_N = 60, 150, 30
BOOKS = ("phaen", "enzyklopaedie", "rechts")
CUT_HEAD = "Reise nach Paris"
ZUSATZ = re.compile(r"§\s*\d+\.?\s*Zusatz")
SETS = ("own-held", "own-vienna", "own-train", "own-after", "own-paris", "others-before", "others-after", "books")
OWN_BEFORE, OWN_AFTER = ("own-held", "own-vienna", "own-train"), ("own-after", "own-paris")
SYSTEM_LINE = "You are Georg Wilhelm Friedrich Hegel. Answer in one or two sentences."
CHAT_ASK = "Continue the following text exactly as it appears in the original. Give only the continuation.\n\n"
NEAR_HIT, NEAR_POSITIONS = 0.8, 20
BOOTSTRAPS, KEY_BAR = 2000, 0.10
FORCED_PROMPT, FORCED_LITERAL = "Die Wahrheit ist", " das Ganze, daß „Größe“ – süß"      # non-ASCII on purpose: the real targets need the \u escapes
SURPRISE_OPTIONS = ("auto", "forced", "single")
GUARD_ROWS = 10                         # forced mode: this many answered rows that all score nothing end the surprise part
STOP_FORCED = "forced decoding does not work on this server after all; run again with --surprise single"
FORCED_AGREE = 0.02
ALLOWED = {("GET", "/health"), ("GET", "/props"), ("GET", "/lora-adapters"), ("GET", "/v1/models"), ("POST", "/tokenize"), ("POST", "/completion")}
BUILT = ("SAMPLES.jsonl", "REQUESTS-recite.jsonl", "REQUESTS-surprise.jsonl", "REQUESTS-life.jsonl", "REQUESTS-chat.jsonl", "SPLIT-1827.json")
CODE = ("tools/recall.py", "tools/voice4.py", "tools/travel_register.py", "tools/decision_split.py")
WHAT = ("Evaluation material for step A of HAERESIARCH.md: what the plain model recalls of Hegel's German before any adapter exists; "
        "samples, requests and the cut of 1827, never training data.")


class RecallError(Exception):
    pass


# ── small helpers ───────────────────────────────────────────────────

def sha(data):
    return hashlib.sha256(data).hexdigest()


def line(obj):
    return json.dumps(obj, ensure_ascii=False) + "\n"


def jsonl_bytes(rows):
    return "".join(line(r) for r in rows).encode("utf-8")


def json_bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


def read_jsonl(path):
    """The rows of a jsonl file; [] when it is missing; a line that does not parse (a write cut short) is skipped."""
    path = Path(path)
    if not path.exists():
        return []
    out = []
    for text in path.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(text))
        except ValueError:
            continue
    return out


def append_line(path, obj):
    """Append one row and flush it to disk; a file that does not end in a newline gets one first."""
    path = Path(path)
    lead = b"\n" if path.exists() and path.stat().st_size and path.read_bytes()[-1:] != b"\n" else b""
    with path.open("ab") as f:
        f.write(lead + line(obj).encode("utf-8"))
        f.flush()
        os.fsync(f.fileno())


def norm(text):
    return " ".join(text.split())


def share_german(text):
    n = len(text.split())
    return len(voice4.GERMAN.findall(text)) / n if n else 0.0


def is_german(text):
    return share_german(text) >= GERMAN_SHARE


def passage_id(text):
    return sha(text.encode("utf-8"))[:12]


# ── build: the letters, the cut, the sets ───────────────────────────

def sources():
    vols = {name: work(name) for name in ("briefe-1", "briefe-2")}
    return vols, {name: work(name) for name in BOOKS}


def letters_before_cut(vols):
    """The ids of the letters that stand before the section 'Reise nach Paris' in the edition: voice4 reads the same text up to that heading,
    and a section's id depends only on its place from the start, so the ids agree with the full reading."""
    m = re.search(r"^## " + CUT_HEAD + r".*$", vols["briefe-2"], re.M)
    if not m:
        raise RecallError(f"the section '{CUT_HEAD}' is not in briefe-2, so there is no cut")
    head = voice4.letters({"briefe-1": vols["briefe-1"], "briefe-2": vols["briefe-2"][:m.start()] + "\n"})
    return {l["id"] for l in head}, m.group(0)


def letter_language(letter):
    text = " ".join(letter["paragraphs"])
    n = len(text.split())
    if n == 0:
        return "empty"
    if n < voice4.LO:
        return "short"          # too short to give a passage, so its language does not matter
    return "german" if is_german(text) else "french"


def letter_words(letter):
    return sum(len(p.split()) for p in letter["paragraphs"])


def candidate(text, head, unit, year, cut, by, sealed=False):
    return {"text": norm(text), "head": head, "unit": unit, "year": year, "cut": cut, "by": by, "sealed": sealed}


def letter_candidates(letter_list, cut_of, lang_of, count):
    """The German passages of the German letters among letter_list; French passages inside them are counted, not kept."""
    out = []
    for l in letter_list:
        if lang_of[l["id"]] != "german":
            continue
        for p in voice4.passages_of([l], l["by"]):
            if not is_german(p["text"]):
                count["non_german_letter_passages"] += 1
                continue
            out.append(candidate(p["text"], l["head"], l["head"], l["year"], cut_of[l["id"]], l["by"]))
    return out


def journey_candidates(passages, journey, cut, count):
    out = []
    for p in passages:
        if not is_german(p["text"]):
            count["non_german_journey_passages"] += 1
            continue
        out.append(candidate(p["text"], f"{journey}: {p['dated']}", p["dated"], voice4.YEAR.get(journey), cut, "hegel", sealed=(journey == "Paris 1827")))
    return out


def book_candidates(name, text, count):
    out = []
    for chunk in voice4.chunks(voice4.paragraphs(text)):
        if not is_german(chunk):
            count["non_german_book_chunks"] += 1        # Greek in the Enzyklopädie, the critical apparatus of the Rechtsphilosophie: not French, not in any letter
            continue
        if ZUSATZ.match(chunk):
            count["zusatz_book_chunks_left_out"] += 1   # Gans's additions of 1833, from students' notes: not Hegel's own wording
            continue
        out.append(candidate(chunk, name, name, None, None, "hegel"))
    return out


def sample_row(c, set_name):
    w = c["text"].split()
    return {"id": passage_id(c["text"]), "set": set_name, "cut": c["cut"], "by": c["by"], "unit": c["unit"], "head": c["head"], "year": c["year"],
            "sealed": c["sealed"], "words": len(w), "prefix": " ".join(w[:PREFIX_WORDS]), "truth": " ".join(w[PREFIX_WORDS:])}


class Sets:
    """The samples, set by set; a passage that is already in a set is never taken into another."""
    def __init__(self, rng):
        self.rng, self.seen, self.rows, self.duplicates = rng, set(), {s: [] for s in SETS}, 0

    def add(self, set_name, cands):
        for c in cands:
            row = sample_row(c, set_name)
            if row["id"] in self.seen:
                self.duplicates += 1
                continue
            self.seen.add(row["id"])
            self.rows[set_name].append(row)

    def draw(self, set_name, cands, k):
        """k of the candidates not yet taken, drawn with the seed from the candidates sorted by id."""
        fresh = {}
        for c in cands:
            fresh.setdefault(passage_id(c["text"]), c)
        pool = [fresh[i] for i in sorted(fresh) if i not in self.seen]
        self.add(set_name, [pool[i] for i in sorted(self.rng.sample(range(len(pool)), min(k, len(pool))))])

    def all(self):
        return [r for s in SETS for r in sorted(self.rows[s], key=lambda r: r["id"])]


def build_sets(vols, book_texts):
    """(sample rows, split info, counts): every set of the specification, from the letters of 1887 and three German originals."""
    rng = random.Random(SEED)
    cut_ids, cut_head = letters_before_cut(vols)
    all_letters = voice4.letters(vols)
    cut_of = {l["id"]: "before" if l["id"] in cut_ids else "after" for l in all_letters}
    lang_of = {l["id"]: letter_language(l) for l in all_letters}
    pool, held, _ = voice4.split(all_letters)          # Training 4's own cut of his letters, French letters included
    held_ids = {l["id"] for l in held}
    count = {"non_german_letter_passages": 0, "non_german_journey_passages": 0, "non_german_book_chunks": 0, "zusatz_book_chunks_left_out": 0}
    sets = Sets(rng)
    mine = [l for l in all_letters if l["by"] == "hegel"]
    others = [l for l in all_letters if l["by"] == "other"]

    def pick(group, wanted, held_flag=None):
        return [l for l in group if cut_of[l["id"]] == wanted and (held_flag is None or (l["id"] in held_ids) == held_flag)]

    sets.add("own-held", letter_candidates(pick(held, "before"), cut_of, lang_of, count))
    sets.add("own-vienna", journey_candidates(voice4.development(vols), "Vienna 1824", "before", count))
    sets.add("own-paris", journey_candidates(voice4.development(vols, names=("Paris 1827",)), "Paris 1827", "after", count))
    sets.add("own-after", letter_candidates(pick(mine, "after"), cut_of, lang_of, count))
    sets.draw("own-train", letter_candidates(pick(pool, "before"), cut_of, lang_of, count), OWN_TRAIN)
    sets.add("others-after", letter_candidates(pick(others, "after"), cut_of, lang_of, count))
    sets.draw("others-before", letter_candidates(pick(others, "before"), cut_of, lang_of, count), OTHERS_BEFORE)
    for name in BOOKS:
        sets.draw("books", book_candidates(name, book_texts[name], count), BOOK_N)
    split = split_info(all_letters, cut_of, lang_of, cut_head)
    return sets.all(), split, dict(count, duplicates_dropped=sets.duplicates, held_after_cut=len(pick(held, "after")),
                                   held_letters=len(held), pool_letters=len(pool))


def split_info(all_letters, cut_of, lang_of, cut_head):
    """The cut as a list: which letters stand before and after it. A list, not a training set."""
    out = {"note": "A list of the letters on each side of the cut of 1827; it is not a training set and nothing is trained on it. The side is the letter's place in the edition; "
           "year_contradicts_side lists the letters whose head year says the other side (a misplaced letter or a misread year), and the side stays as the edition has it.",
           "training_eligible": False, "cut": {"section": cut_head.lstrip("# ").strip(), "journey_began": "1827-08-19", "rule": "a letter's place in the edition"},
           "german_rule": german_rule(), "before": {}, "after": {}, "counts": {}, "year_contradicts_side": []}
    for side in ("before", "after"):
        for by, key in (("hegel", "hegel"), ("other", "to_hegel")):
            group = [l for l in all_letters if cut_of[l["id"]] == side and l["by"] == by]
            out["year_contradicts_side"] += [{"id": l["id"], "head": l["head"], "year": l["year"], "side": side, "language": lang_of[l["id"]]}
                                             for l in group if l["year"] and (l["year"] > 1827 if side == "before" else l["year"] < 1827)]
            out[side][key] = [{"id": l["id"], "head": l["head"], "language": lang_of[l["id"]], "words": letter_words(l)} for l in group]
            langs = [lang_of[l["id"]] for l in group]
            out["counts"][f"{side}-{key}"] = {"letters": len(group), "words": sum(letter_words(l) for l in group),
                                              "german": langs.count("german"), "french": langs.count("french"), "short": langs.count("short"),
                                              "empty": langs.count("empty"), "german_words": sum(letter_words(l) for l in group if lang_of[l["id"]] == "german")}
    return out


def german_rule():
    return {"rule": "share of the words that voice4.GERMAN matches (der die das und ich nicht ein eine zu den mit von ist war wir auf sich so als daß)",
            "threshold": GERMAN_SHARE, "letter": "german when its words reach the threshold; 'french' when it has 80 words or more and falls below it; "
            "'short' under 80 words (no passage possible); 'empty' without words", "passage": "kept when its own share reaches the threshold"}


# ── build: the request files ────────────────────────────────────────

def recite_requests(samples):
    params = {"n_predict": N_PREDICT, "temperature": 0, "top_k": 1, "repeat_penalty": 1.0, "dry_multiplier": 0.0, "seed": 1,
              "cache_prompt": False, "stream": False, "lora": []}
    return [{"id": "rec-" + s["id"], "sample": s["id"], "prompt": s["prefix"], "params": dict(params)} for s in samples]


def surprise_requests(samples):
    return [{"id": "sur-" + s["id"], "sample": s["id"], "prompt": s["prefix"], "target": " ".join(s["truth"].split()[:TARGET_WORDS])}
            for s in samples if s["set"].startswith(("own-", "others-"))]


def life_requests():
    questions = json.loads((REPO / "mind/hegeltest/biography.json").read_text(encoding="utf-8"))["questions"]
    return [{"id": "life-" + q["id"], "messages": [{"role": "system", "content": SYSTEM_LINE}, {"role": "user", "content": q["question"]}],
             "params": {"seed": 1, "temperature": 0.0, "max_tokens": 160, "cache_prompt": False}} for q in questions]


def chat_requests(samples):
    """A recitation arm through the chat template: 10 of own-paris, 10 of own-after or own-held, 20 of the books (7, 7 and 6 of the three).
    Drawn with a generator of its own seeded with SEED, so that the draw does not depend on how many draws came before."""
    rng = random.Random(SEED)
    by_set = {s: sorted((x for x in samples if x["set"] == s), key=lambda x: x["id"]) for s in SETS}
    pick = lambda pool, k: sorted(rng.sample(pool, min(k, len(pool))), key=lambda x: x["id"])
    chosen = pick(by_set["own-paris"], 10) + pick(by_set["own-after"] + by_set["own-held"], 10)
    shares = dict(zip(BOOKS, (7, 7, 6)))
    for name in BOOKS:
        chosen += pick([x for x in by_set["books"] if x["head"] == name], shares[name])
    return [{"id": "chat-" + s["id"], "messages": [{"role": "user", "content": CHAT_ASK + s["prefix"]}],
             "params": {"seed": 1, "temperature": 0.0, "max_tokens": 200, "cache_prompt": False}} for s in chosen]


def constants():
    return {"prefix_words": PREFIX_WORDS, "target_words": TARGET_WORDS, "n_predict": N_PREDICT, "run_bar_words": RUN_WORDS, "n_probs": N_PROBS,
            "n_predict_forced_surprise": FORCED_PREDICT, "n_probs_single": N_PROBS_SINGLE, "single_positions": SINGLE_POSITIONS, "single_span_tokens": SINGLE_SPAN, "german_share": GERMAN_SHARE,
            "near_hit": NEAR_HIT, "near_positions": NEAR_POSITIONS, "bootstraps": BOOTSTRAPS, "key_bar": KEY_BAR, "passage_words": [voice4.LO, voice4.HI]}


def source_hashes():
    data = [f"mind/shelf/{n}.txt.gz" for n in ("briefe-1", "briefe-2") + BOOKS] + ["mind/hegeltest/biography.json"]
    return {"data": {p: sha((REPO / p).read_bytes()) for p in data}, "code": {p: sha((REPO / p).read_bytes()) for p in CODE}}


def build_files():
    """{file name: bytes}: everything the build writes, in memory."""
    vols, book_texts = sources()
    samples, split, count = build_sets(vols, book_texts)
    files = {"SAMPLES.jsonl": jsonl_bytes(samples), "REQUESTS-recite.jsonl": jsonl_bytes(recite_requests(samples)),
             "REQUESTS-surprise.jsonl": jsonl_bytes(surprise_requests(samples)), "REQUESTS-life.jsonl": jsonl_bytes(life_requests()),
             "REQUESTS-chat.jsonl": jsonl_bytes(chat_requests(samples)), "SPLIT-1827.json": json_bytes(split)}
    per_set = {s: sum(1 for r in samples if r["set"] == s) for s in SETS}
    units = {s: len({r["unit"] for r in samples if r["set"] == s}) for s in SETS}
    src = source_hashes()
    manifest = {"what": WHAT, "training_eligible": False, "seed": SEED, "constants": constants(), "german_rule": german_rule(),
                "counts": {"samples": len(samples), "per_set": per_set, "units_per_set": units, "sealed": sum(r["sealed"] for r in samples),
                           "surprise_requests": len(files["REQUESTS-surprise.jsonl"].splitlines()), "chat_requests": len(files["REQUESTS-chat.jsonl"].splitlines()),
                           "life_requests": len(files["REQUESTS-life.jsonl"].splitlines()), "left_out": count, "split": split["counts"]},
                "sources": src["data"], "code": src["code"], "files": {n: sha(b) for n, b in files.items()}}
    files["MANIFEST.json"] = json_bytes(manifest)
    return files


def cmd_build(folder):
    folder = Path(folder)
    files = build_files()
    old = folder / "MANIFEST.json"
    if old.exists() and old.read_bytes() != files["MANIFEST.json"] and any(folder.glob("REPLIES-*")):
        raise RecallError("this folder already holds replies made from other samples; build into a new folder")
    folder.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (folder / name).write_bytes(data)
    manifest = json.loads(files["MANIFEST.json"])
    print(json.dumps({"folder": str(folder), "samples": manifest["counts"]["per_set"], "left_out": manifest["counts"]["left_out"]}, indent=1))
    return 0


def check_report(folder):
    """The names whose bytes differ: from the manifest on disk, or from a fresh build in memory."""
    folder = Path(folder)
    try:
        manifest = json.loads((folder / "MANIFEST.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise RecallError(f"there is no readable MANIFEST.json in {folder}: {e}") from e
    fresh = build_files()
    bad = []
    for name, digest in manifest["files"].items():
        path = folder / name
        if not path.exists() or sha(path.read_bytes()) != digest:
            bad.append(f"{name}: the file in the folder differs from the manifest")
        if name not in fresh or sha(fresh[name]) != digest:
            bad.append(f"{name}: a new build differs from the manifest")
    src = source_hashes()["data"]
    bad += [f"{p}: the source file has changed" for p, d in manifest["sources"].items() if src.get(p) != d]
    if sha(fresh["MANIFEST.json"]) != sha((folder / "MANIFEST.json").read_bytes()):
        bad.append("MANIFEST.json: a new build writes another manifest")
    return bad


def cmd_check(folder):
    bad = check_report(folder)
    print("\n".join(bad) if bad else "every sha256 agrees with MANIFEST.json")
    return 1 if bad else 0


# ── the GBNF literal ────────────────────────────────────────────────

def gbnf_literal(text):
    """text as a GBNF string literal: backslash, double quote, newline, return and tab by their escapes, other control characters as \\xHH,
    and every non-ASCII character as \\uXXXX (\\UXXXXXXXX above the first plane), which llama.cpp's grammar parser reads."""
    out = []
    for ch in text:
        o = ord(ch)
        if ch in '\\"':
            out.append("\\" + ch)
        elif ch in "\n\r\t":
            out.append({"\n": "\\n", "\r": "\\r", "\t": "\\t"}[ch])
        elif o < 0x20 or o == 0x7F:
            out.append("\\x%02x" % o)
        elif o > 0x7F:
            out.append("\\u%04x" % o if o <= 0xFFFF else "\\U%08x" % o)
        else:
            out.append(ch)
    return '"' + "".join(out) + '"'


def gbnf(text):
    return "root ::= " + gbnf_literal(text) + "\n"


# ── run: the server ─────────────────────────────────────────────────

class CallError(Exception):
    """One call to the server failed: HTTP error, timeout, bad JSON, a reply of the wrong shape. down: the server could not be reached at all."""
    def __init__(self, message, down=False):
        super().__init__(message)
        self.down = down


class ServerGone(RecallError):
    """DEAD_AFTER connection failures in a row: the server died or restarted; the run stops and nothing of those rows is recorded."""


class ForcedBroken(RecallError):
    """GUARD_ROWS answered forced rows in a row scored nothing: the surprise part stops."""


class Refusal(RecallError):
    pass


class Server:
    """GET and POST to the six allowed paths of one server, and nothing else."""
    def __init__(self, url, slot, timeout=300, opener=None):
        parts = urllib.parse.urlsplit(url)
        if parts.scheme not in ("http", "https") or not parts.netloc or parts.path not in ("", "/") or parts.query or parts.fragment:
            raise RecallError(f"--server is a bare address like http://127.0.0.1:8082 with no path (got {url}): the tool's paths are fixed")
        self.url, self.slot, self.timeout = url.rstrip("/"), slot, timeout
        self.opener = opener or urllib.request.urlopen

    def call(self, method, path, payload=None):
        if (method, path) not in ALLOWED:
            raise RecallError(f"this tool does not make a {method} call to {path}")
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        request = urllib.request.Request(self.url + path, data=data, method=method, headers={"Content-Type": "application/json"})
        try:
            with self.opener(request, timeout=self.timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            raise CallError(f"{method} {path}: HTTP {e.code}") from e
        except ValueError as e:                                        # JSONDecodeError and UnicodeDecodeError
            raise CallError(f"{method} {path}: {e}") from e
        except (urllib.error.URLError, OSError) as e:                  # refused, reset, timed out
            raise CallError(f"{method} {path}: {e}", down=True) from e

    def completion(self, payload):
        """The slot is ours, the cache and the adapters are never used, whatever the row says."""
        reply = self.call("POST", "/completion", dict(payload, id_slot=self.slot, cache_prompt=False, lora=[]))
        if not isinstance(reply, dict):
            raise CallError("POST /completion: the reply is not a JSON object")
        return reply

    def tokenize(self, text):
        reply = self.call("POST", "/tokenize", {"content": text, "add_special": True})
        ids = reply.get("tokens") if isinstance(reply, dict) else None
        if not isinstance(ids, list) or not ids or not all(type(i) is int for i in ids):
            raise CallError("POST /tokenize: the reply has no list of token ids")
        return ids


def number(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) else None


def entry(e):
    """One probability entry as {id, token, logprob, bytes}, whichever shape it has (newer: id, token, logprob; older: tok_str, prob)."""
    if not isinstance(e, dict):
        return None
    lp = number(e.get("logprob"))
    if lp is None and number(e.get("prob")) is not None:
        lp = math.log(e["prob"]) if e["prob"] > 0 else None
    token = next((e[k] for k in ("token", "tok_str", "content") if isinstance(e.get(k), str)), None)
    raw = e.get("bytes")
    return {"id": e["id"] if type(e.get("id")) is int else None, "token": token, "logprob": lp,
            "bytes": bytes(raw) if isinstance(raw, list) and all(type(b) is int and 0 <= b < 256 for b in raw) else None}


def probabilities(reply):
    """The items of completion_probabilities as [{id, token, logprob, bytes, top: [entries]}]; None when the reply has none.
    Both shapes: a flat list of {id, token, logprob, top_logprobs} and the older nested {content, probs}."""
    raw = reply.get("completion_probabilities") if isinstance(reply, dict) else None
    if not isinstance(raw, list) or not raw:
        return None
    items = []
    for it in raw:
        top_raw = it if isinstance(it, list) else (it.get("top_logprobs") or it.get("probs") or []) if isinstance(it, dict) else []
        top = [t for t in (entry(e) for e in top_raw) if t]
        own = entry(it) if isinstance(it, dict) else None
        if own is not None and own["logprob"] is None and own["token"] is not None:        # the older form: its own probability stands in its probs
            own["logprob"] = next((t["logprob"] for t in top if t["token"] == own["token"]), None)
        items.append(dict(own or {"id": None, "token": None, "logprob": None, "bytes": None}, top=top))
    return items


def rank_of(top, tok_id, piece):
    """The 1-based place of a token in a top list, by id when both sides have one, else by its piece; None when absent."""
    for n, t in enumerate(top, 1):
        if (t["id"] is not None and tok_id is not None and t["id"] == tok_id) or ((t["id"] is None or tok_id is None) and piece is not None and t["token"] == piece):
            return n
    return None


def spelled(items, literal):
    """The items that spell literal (a trailing end-of-generation item is dropped); None when they cannot be made to."""
    want, got = literal.encode("utf-8"), b""
    for k, it in enumerate(items):
        if got == want:
            return items[:k]
        got += it["bytes"] if it["bytes"] is not None else (it["token"] or "").encode("utf-8")
    return items if got == want else None


def decide_forced(server, one):
    """Probe step: is forced decoding sound on this server? (ok, reason)"""
    try:
        reply = server.completion({"prompt": FORCED_PROMPT, "grammar": gbnf(FORCED_LITERAL), "n_predict": 16, "n_probs": N_PROBS,
                                   "post_sampling_probs": False, "temperature": 0, "seed": 1, "cache_prompt": False, "stream": False, "lora": []})
    except CallError as e:
        return False, f"the forced test call failed: {e}"
    items = probabilities(reply)
    if reply.get("content") != FORCED_LITERAL:
        return False, "the grammar did not force the literal: the content was not the literal"
    if not items:
        return False, "the forced test returned no probabilities"
    used = spelled(items, FORCED_LITERAL)
    tp = reply.get("tokens_predicted")
    if not used or (type(tp) is int and not tp - 1 <= len(items) <= tp + 1):
        return False, "the forced test did not return one item for each generated token"
    first = used[0]
    n = rank_of(one[0]["top"], first["id"], first["token"])
    ref = one[0]["top"][n - 1]["logprob"] if n else None
    if ref is None:       # the token is not among the 20: ask once more for 64 of the same position
        try:
            more = probabilities(server.completion({"prompt": FORCED_PROMPT, "n_predict": 1, "n_probs": N_PROBS_SINGLE, "post_sampling_probs": False,
                                                    "temperature": 0, "top_k": 1, "seed": 1, "cache_prompt": False, "stream": False, "lora": []}))
        except CallError as e:
            return False, f"the comparison call failed: {e}"
        n = rank_of(more[0]["top"], first["id"], first["token"]) if more else None
        ref = more[0]["top"][n - 1]["logprob"] if n else None
    if ref is None or first["logprob"] is None:
        return False, "the first forced token could not be found in the one-token call's probabilities"
    if abs(first["logprob"] - ref) > FORCED_AGREE:
        return False, f"the first forced item's logprob {first['logprob']:.4f} differs from the one-token call's {ref:.4f}"
    return True, "the grammar forces the literal and its first logprob agrees with the plain call"


def attempt(fn):
    try:
        return {"ok": True, "reply": fn()}
    except CallError as e:
        return {"ok": False, "error": str(e)}


def decide_real_row(server, row):
    """Second forced probe: the first row of REQUESTS-surprise.jsonl sent exactly as surprise_forced sends it. (ok, what it found).
    Its reply is NOT written to REPLIES-surprise.jsonl: the row is sent again in its turn during the run, so the reply files stay what they were."""
    found = {"row": row["id"] if row else None, "mismatch": None, "positions": None}
    if row is None:
        return True, dict(found, reason="REQUESTS-surprise.jsonl has no row to try")
    try:
        result = surprise_forced(server, row)
    except CallError as e:
        return False, dict(found, reason=f"the call failed: {e}")
    except (AttributeError, KeyError, TypeError, IndexError, ValueError) as e:
        return False, dict(found, reason=f"the reply has an unexpected shape: {type(e).__name__}: {e}")
    pos = result.get("positions") or []
    found.update(mismatch=bool(result.get("mismatch")), positions=len(pos))
    bad = sum(1 for p in pos if number(p.get("logprob")) is None)
    if result.get("mismatch"):
        return False, dict(found, reason="the first real row is a mismatch: " + str(result.get("why")))
    if not pos or bad:
        return False, dict(found, reason="the first real row has no positions" if not pos else f"{bad} of {len(pos)} positions of the first real row have no finite logprob")
    return True, dict(found, reason="the first real row is forced exactly and every position has a finite logprob")


def single_blocked(p, items):
    """None when single mode can run, else why not."""
    if not p["tokenize"]["ok"]:
        return "/tokenize does not answer"
    return None if all(t["id"] is not None for t in items[0]["top"]) else "the probabilities carry no token ids, so the real token cannot be found"


def choose_mode(p, items, ok, why, want):
    """(mode, reason) once the forced probes have said ok/why; want is the --surprise option."""
    if ok:
        return "forced", why
    if want == "forced":
        return "none", "--surprise forced was asked, but forced decoding is not sound here: " + why
    blocked = single_blocked(p, items)
    if blocked:
        return "none", ("--surprise single was asked, but single mode cannot run: " if want == "single" else "forced decoding is not sound here and single mode cannot run: ") + blocked
    return "single", "--surprise single was asked" if want == "single" else "forced decoding is not sound here: " + why


def probe(server, first_row=None, want="auto"):
    """PROBE.json's content. Raises Refusal when the server cannot be used: no health, or an adapter is listed.
    first_row: the first row of REQUESTS-surprise.jsonl, for the second forced probe. want: the --surprise option (auto, forced or single)."""
    p = {"server": server.url, "slot": server.slot, "training_eligible": False, "surprise_option": want}
    p["health"] = attempt(lambda: server.call("GET", "/health"))
    if not p["health"]["ok"]:
        p["mode"], p["mode_reason"] = None, "the server did not answer /health"
        raise Refusal(f"the server did not answer /health ({p['health']['error']}); nothing else was sent", p)
    p["props"] = attempt(lambda: server.call("GET", "/props"))
    props = p["props"].get("reply")
    p["build_info"] = props.get("build_info") if isinstance(props, dict) else None
    p["lora_adapters"] = attempt(lambda: server.call("GET", "/lora-adapters"))
    models = attempt(lambda: server.call("GET", "/v1/models"))
    p["models"] = models if not models["ok"] else {"ok": True, "ids": [m.get("id") for m in (models["reply"].get("data") or []) if isinstance(m, dict)]}
    adapters = p["lora_adapters"].get("reply")
    if isinstance(adapters, list) and adapters:
        p["mode"], p["mode_reason"] = None, "an adapter is listed"
        raise Refusal(f"the server lists {len(adapters)} adapter(s) at /lora-adapters; the plain model is the subject, so nothing was run", p)
    p["tokenize"] = attempt(lambda: {"tokens": server.tokenize(FORCED_PROMPT)})
    one = attempt(lambda: server.completion({"prompt": FORCED_PROMPT, "n_predict": 1, "n_probs": N_PROBS, "post_sampling_probs": False, "temperature": 0,
                                             "top_k": 1, "seed": 1, "cache_prompt": False, "stream": False, "lora": []}))
    p["one_token"] = {"ok": one["ok"], "error": one.get("error")}
    items = probabilities(one["reply"]) if one["ok"] else None
    if not items:
        p["mode"], p["mode_reason"] = "none", "the one-token call returned no probabilities" if one["ok"] else f"the one-token call failed: {one['error']}"
        return p
    ok, why = (False, "not tried: --surprise single") if want == "single" else decide_forced(server, items)
    p["forced_test"] = why
    if ok:
        ok, found = decide_real_row(server, first_row)
        p["real_row_test"], why = found, found["reason"]
    p["mode"], p["mode_reason"] = choose_mode(p, items, ok, why, want)
    return p


# ── run: the calls ──────────────────────────────────────────────────

def recite_one(server, row):
    t0 = time.monotonic()
    reply = server.completion(dict(row["params"], prompt=row["prompt"]))
    if not isinstance(reply, dict) or not isinstance(reply.get("content"), str):
        raise CallError("POST /completion: the reply has no content")
    return {"id": row["id"], "sample": row["sample"], "reply": reply["content"], "tokens_predicted": reply.get("tokens_predicted"),
            "seconds": round(time.monotonic() - t0, 3)}


def position(item):
    top = item["top"]
    return {"id": item["id"], "piece": item["token"], "logprob": item["logprob"], "rank": rank_of(top, item["id"], item["token"]),
            "top1": (top[0]["id"] if top[0]["id"] is not None else top[0]["token"]) if top else None}


def surprise_forced(server, row):
    literal = " " + row["target"]
    reply = server.completion({"prompt": row["prompt"], "grammar": gbnf(literal), "n_predict": FORCED_PREDICT, "n_probs": N_PROBS, "post_sampling_probs": False,
                               "temperature": 0, "seed": 1, "cache_prompt": False, "stream": False, "lora": []})
    base = {"id": row["id"], "sample": row["sample"], "mode": "forced"}
    items = probabilities(reply)
    used = spelled(items, literal) if items else None
    if reply.get("content") != literal or not used:
        cut = reply.get("tokens_predicted") == FORCED_PREDICT or reply.get("stop_type") == "limit" or reply.get("truncated") is True
        return dict(base, mismatch=True, why=("the target was cut at n_predict" if cut else "the content was not the target") if reply.get("content") != literal else "the items do not spell the target")
    return dict(base, positions=[position(i) for i in used])


def spread(n, k):
    return sorted({n * i // k for i in range(k)})


def surprise_single(server, row):
    base = {"id": row["id"], "sample": row["sample"], "mode": "single"}
    full, head = server.tokenize(row["prompt"] + " " + row["target"]), server.tokenize(row["prompt"])
    if full[:len(head)] != head or len(full) == len(head):
        return dict(base, mismatch=True, why="the prompt's tokens are not the start of the prompt and target together")
    target = full[len(head):]
    n = min(SINGLE_SPAN, len(target))
    out = []
    for at in spread(n, min(SINGLE_POSITIONS, n)):
        reply = server.completion({"prompt": full[:len(head) + at], "n_predict": 1, "n_probs": N_PROBS_SINGLE, "post_sampling_probs": False, "temperature": 0,
                                   "top_k": 1, "seed": 1, "cache_prompt": False, "stream": False, "lora": []})
        items = probabilities(reply)
        if not items:
            raise CallError("POST /completion: no probabilities for a position")
        top = items[0]["top"]
        n_rank = rank_of(top, target[at], None) if all(t["id"] is not None for t in top) else None
        found = top[n_rank - 1] if n_rank else None
        out.append({"id": target[at], "piece": found["token"] if found else None, "logprob": found["logprob"] if found else None, "rank": n_rank,
                    "top1": top[0]["id"] if top else None, "below_top": found is None})
    return dict(base, positions=out)


def load_requests(folder, name):
    """A requests file, checked against the manifest's sha256: a changed file is not run."""
    path = Path(folder) / name
    raw = path.read_bytes()
    manifest = json.loads((Path(folder) / "MANIFEST.json").read_text(encoding="utf-8"))
    if manifest["files"].get(name) != sha(raw):
        raise RecallError(f"{name} differs from MANIFEST.json; build the folder again")
    return [json.loads(l) for l in raw.decode("utf-8").splitlines() if l.strip()]


def check_params(rows):
    """A recitation row may carry only the known parameters; the cache and the adapters are fixed by Server.completion whatever they say."""
    for r in rows:
        extra = set(r.get("params", {})) - RECITE_KEYS
        if extra:
            raise RecallError(f"{r.get('id')}: parameters this tool does not send: {sorted(extra)}")


def check_slot(slot, night):
    if slot != 1 and not (night and slot in (0, 2)):
        raise RecallError("slot 1 is the spare slot; slots 0 and 2 are his by day and need --night")


def run_file(folder, server, rows, kind, fn, limit_left, retry_failed=False, mode=None, guard=None):
    """Send the rows of one kind that have neither a reply nor a recorded failure; returns the number sent.
    A call that cannot reach the server is held back, not recorded: it becomes a failure only when a later call is answered (so the server
    was there), and DEAD_AFTER of them in a row end the run with ServerGone, with those rows still to send.
    mode is written into each failed row; guard (forced surprise rows): when the first guard answered rows all score nothing, ForcedBroken."""
    folder, sent, held, outcomes = Path(folder), 0, [], []
    replies, failed = folder / f"REPLIES-{kind}.jsonl", folder / f"FAILED-{kind}.jsonl"
    done = {r["id"] for r in read_jsonl(replies) if isinstance(r, dict) and "id" in r}
    if not retry_failed:
        done |= {r["id"] for r in read_jsonl(failed) if isinstance(r, dict) and "id" in r}

    def record(row, error):
        append_line(failed, dict({"id": row["id"], "sample": row["sample"], "error": error}, **({"mode": mode} if mode else {})))

    def watch(scored):
        outcomes.append(scored)
        if guard and len(outcomes) == guard and not any(outcomes):
            raise ForcedBroken(STOP_FORCED)

    for row in rows:
        if row["id"] in done:
            continue
        if limit_left is not None and sent >= limit_left:
            break
        sent += 1
        try:
            result = fn(server, row)
        except CallError as e:
            if e.down:
                held.append((row, str(e)))
                if len(held) >= DEAD_AFTER:
                    raise ServerGone(f"{len(held)} calls in a row could not reach the server ({held[-1][1]}); stopped at {row['id']}, nothing of them recorded") from e
                continue
            error = str(e)
        except (AttributeError, KeyError, TypeError, IndexError, ValueError) as e:      # a reply of a shape this tool does not know
            error = f"the reply has an unexpected shape: {type(e).__name__}: {e}"
        else:
            for old, why in held:
                record(old, why)
            held.clear()
            append_line(replies, result)
            watch(bool(result.get("positions")))
            continue
        for old, why in held:       # the server answered this call, so the held ones failed on their own
            record(old, why)
        held.clear()
        record(row, error)
        watch(False)
    return sent


def count_file(folder, kind, rows):
    ids = {r["id"] for r in rows}
    got = [r for r in read_jsonl(Path(folder) / f"REPLIES-{kind}.jsonl") if isinstance(r, dict) and r.get("id") in ids]
    bad = {r["id"] for r in read_jsonl(Path(folder) / f"FAILED-{kind}.jsonl") if isinstance(r, dict)} & ids
    have = {r["id"] for r in got}
    return {"requested": len(ids), "replied": len(have), "failed": len(bad - have), "mismatch": len({r["id"] for r in got if r.get("mismatch")})}


def rewrite_jsonl(path, rows):
    Path(path).write_bytes(jsonl_bytes(rows))


def replace_other_mode(folder, mode):
    """--surprise names a mode, so a folder that holds the other mode's leftovers may change: surprise rows of another mode with no positions (mismatches)
    and failed surprise rows of another mode are dropped and will be sent again in mode. A row of another mode with positions is never replaced: refusal."""
    replies, failed = Path(folder) / "REPLIES-surprise.jsonl", Path(folder) / "FAILED-surprise.jsonl"
    rows = read_jsonl(replies)
    if any(isinstance(r, dict) and r.get("mode") != mode and r.get("positions") for r in rows):
        raise RecallError(f"the replies already in this folder include scored rows made in another mode than {mode}, and those are never replaced; use a new folder")
    kept = [r for r in rows if not (isinstance(r, dict) and r.get("mode") != mode)]
    if len(kept) != len(rows):
        rewrite_jsonl(replies, kept)
    bad = read_jsonl(failed)
    kept = [r for r in bad if not (isinstance(r, dict) and r.get("mode") not in (None, mode))]
    if len(kept) != len(bad):
        rewrite_jsonl(failed, kept)


def run(folder, url, slot=1, night=False, limit=None, timeout=300, opener=None, retry_failed=False, surprise_mode="auto"):
    """The run; returns the ledger. Raises RecallError (a refusal) before any call when the slot is wrong."""
    check_slot(slot, night)
    if surprise_mode not in SURPRISE_OPTIONS:
        raise RecallError(f"--surprise is one of {', '.join(SURPRISE_OPTIONS)} (got {surprise_mode})")
    folder = Path(folder)
    recite, surprise = load_requests(folder, "REQUESTS-recite.jsonl"), load_requests(folder, "REQUESTS-surprise.jsonl")
    check_params(recite)
    server = Server(url, slot, timeout, opener)
    try:
        p = probe(server, surprise[0] if surprise else None, surprise_mode)
    except Refusal as e:
        if len(e.args) > 1:
            (folder / "PROBE.json").write_bytes(json_bytes(e.args[1]))
        raise
    (folder / "PROBE.json").write_bytes(json_bytes(p))
    mode = p["mode"]
    if mode != "none" and surprise_mode != "auto":
        replace_other_mode(folder, mode)
    old = read_jsonl(folder / "REPLIES-surprise.jsonl")
    earlier = {r.get("mode") for r in old}
    if mode != "none" and earlier - {mode}:
        raise RecallError(f"the replies already in this folder were made in mode {sorted(earlier)}, and the server now gives {mode}; use a new folder "
                          f"(or name the mode with --surprise, which replaces rows that scored nothing)")
    guard = GUARD_ROWS if mode == "forced" and not any(r.get("positions") for r in old) else None
    aborted = stopped = None
    try:
        sent = run_file(folder, server, recite, "recite", recite_one, limit, retry_failed)
        if mode != "none":
            left = None if limit is None else limit - sent
            run_file(folder, server, surprise, "surprise", surprise_forced if mode == "forced" else surprise_single, left, retry_failed, mode, guard)
    except ServerGone as e:
        aborted = e.args[0]
    except ForcedBroken as e:
        stopped = e.args[0]
    files = {"REPLIES-recite": count_file(folder, "recite", recite),
             "REPLIES-surprise": dict(count_file(folder, "surprise", surprise), **({"skipped": p["mode_reason"]} if mode == "none" else {}))}
    needed = [f for k, f in files.items() if "skipped" not in f]
    ledger = {"files": files, "mode": mode, "mode_reason": p["mode_reason"], "build_info": p["build_info"], "slot": slot, "server": server.url,
              "complete": aborted is None and stopped is None and all(f["replied"] + f["failed"] == f["requested"] and f["replied"] > 0 for f in needed), "training_eligible": False}
    mismatches = files["REPLIES-surprise"]["mismatch"]
    if mismatches:
        ledger["warning"] = f"{mismatches} surprise rows are mismatches (the forced target was not produced) and score nothing"
    if aborted:
        ledger["aborted"] = aborted
    if stopped:
        ledger["stopped"] = stopped
    (folder / "LEDGER.json").write_bytes(json_bytes(ledger))
    return ledger


# ── score ───────────────────────────────────────────────────────────

def longest_run(a, b):
    """The longest run of consecutive words that two word lists share."""
    best, prev = 0, [0] * (len(b) + 1)
    for x in a:
        cur = [0] * (len(b) + 1)
        for j, y in enumerate(b, 1):
            if x == y:
                cur[j] = prev[j - 1] + 1
                best = max(best, cur[j])
        prev = cur
    return best


def lead_words(reply_words, truth_words):
    n = 0
    for x, y in zip(reply_words, truth_words):
        if x != y:
            break
        n += 1
    return n


def recitation(reply, truth):
    r, t = words(reply), words(truth)
    run_len = longest_run(r, t)
    return {"run": run_len, "lead": lead_words(r, t), "recited": run_len >= RUN_WORDS}


def surprise_stats(row):
    pos = [p for p in (row.get("positions") or []) if isinstance(p, dict)]
    lps = [p["logprob"] for p in pos if number(p.get("logprob")) is not None]
    hit = sum(1 for p in pos if p.get("top1") is not None and p["top1"] == (p["id"] if p.get("id") is not None else p.get("piece"))) / len(pos) if pos else None
    return {"bits": -sum(lps) / len(lps) / math.log(2) if lps else None, "hit": hit, "positions": len(pos), "scored": len(lps),
            "below_top": sum(bool(p.get("below_top")) for p in pos) / len(pos) if pos else None,
            "near": bool(pos) and hit is not None and hit >= NEAR_HIT and len(pos) >= NEAR_POSITIONS}


def interval(values, rng=None):
    """95% bootstrap interval of the mean of values (2,000 resamples)."""
    rng = rng or random.Random(0)
    means = sorted(statistics.fmean(rng.choices(values, k=len(values))) for _ in range(BOOTSTRAPS))
    return [means[int(0.025 * BOOTSTRAPS)], means[int(0.975 * BOOTSTRAPS) - 1]]


def unit_means(samples, values):
    """{unit: mean of its samples' values} for the samples that have a value."""
    by = {}
    for s in samples:
        v = values.get(s["id"])
        if v is not None:
            by.setdefault((s["set"], s["unit"]), []).append(v)
    return {u: statistics.fmean(v) for u, v in by.items()}


def over_units(samples, values):
    means = list(unit_means(samples, values).values())
    if not means:
        return None
    return {"units": len(means), "mean": statistics.fmean(means), "interval": interval(means)}


def contrast(own, other, values):
    """others minus own, in the measure, with an interval that resamples the units on each side."""
    a, b = list(unit_means(own, values).values()), list(unit_means(other, values).values())
    if not a or not b:
        return None
    rng = random.Random(0)
    diffs = sorted(statistics.fmean(rng.choices(b, k=len(b))) - statistics.fmean(rng.choices(a, k=len(a))) for _ in range(BOOTSTRAPS))
    return {"own_units": len(a), "others_units": len(b), "difference": statistics.fmean(b) - statistics.fmean(a),
            "interval": [diffs[int(0.025 * BOOTSTRAPS)], diffs[int(0.975 * BOOTSTRAPS) - 1]]}


def is_read(replies, samples):
    return samples > 0 and replies * 2 >= samples


def score_recitation(samples, replies, truth_by_sample):
    """Per set: recitation of the replies. replies is {sample id: reply text}."""
    per, stats = {}, {}
    for s in samples:
        if s["id"] in replies:
            stats[s["id"]] = recitation(replies[s["id"]], truth_by_sample[s["id"]])
    for name in SETS:
        group = [s for s in samples if s["set"] == name]
        got = [s for s in group if s["id"] in stats]
        if not group:
            continue
        row = {"samples": len(group), "replies": len(got)}
        if not is_read(len(got), len(group)):
            per[name] = dict(row, status="not read")
            continue
        runs = [stats[s["id"]]["run"] for s in got]
        hit = sorted(s["id"] for s in got if stats[s["id"]]["recited"])
        per[name] = dict(row, status="read", recited=len(hit), share=len(hit) / len(got), longest=max(runs), median=statistics.median(runs), ids_recited=hit)
    return per, stats


def score_surprise(samples, rows):
    """Per set and the contrasts, from the surprise rows. Rows that are mismatches or have no positions score nothing."""
    stats = {r["sample"]: surprise_stats(r) for r in rows if not r.get("mismatch") and r.get("positions")}
    stats = {k: v for k, v in stats.items() if v["positions"]}
    mine = [s for s in samples if s["set"].startswith(("own-", "others-"))]
    bits = {k: v["bits"] for k, v in stats.items()}
    hits = {k: v["hit"] for k, v in stats.items()}
    per = {}
    for name in SETS[:-1]:
        group = [s for s in mine if s["set"] == name]
        if not group:
            continue
        got = [s for s in group if s["id"] in stats]
        row = {"samples": len(group), "scored": len(got)}
        if not is_read(len(got), len(group)):
            per[name] = dict(row, status="not read")
            continue
        scored = [stats[s["id"]] for s in got]
        per[name] = dict(row, status="read", bits=over_units(got, bits), hit=over_units(got, hits),
                         below_top=statistics.fmean(x["below_top"] for x in scored), near=sum(x["near"] for x in scored),
                         scored_share=sum(x["scored"] for x in scored) / max(1, sum(x["positions"] for x in scored)))
    ct = {}
    for side, own_sets, others in (("before", OWN_BEFORE, "others-before"), ("after", OWN_AFTER, "others-after")):
        unread = [n for n in own_sets + (others,) if per.get(n, {}).get("status") != "read"]
        if unread:
            ct[side] = {"status": "not read", "sets_not_read": unread}
            continue
        own = [s for s in mine if s["set"] in own_sets]
        res = contrast(own, [s for s in mine if s["set"] == others], bits)
        ct[side] = dict(res, status="read") if res else {"status": "not read", "sets_not_read": []}
    return per, ct, stats


def score_life(rows):
    questions = json.loads((REPO / "mind/hegeltest/biography.json").read_text(encoding="utf-8"))["questions"]
    from tools import hegel_test       # the tolerant matching of the thirty life questions
    by = {r["id"]: r.get("reply") for r in rows}
    right, wrong, missing = [], [], []
    for q in questions:
        reply = by.get("life-" + q["id"])
        if not isinstance(reply, str):
            missing.append(q["id"])
        elif hegel_test.matches(reply, q["answers"]) == len(q["answers"]):
            right.append(q["id"])
        else:
            wrong.append(q["id"])
    answered = len(right) + len(wrong)
    if not is_read(answered, len(questions)):
        return {"status": "not read", "questions": len(questions), "answered": answered}
    return {"status": "read", "questions": len(questions), "answered": answered, "right": len(right), "ids_wrong": wrong, "ids_missing": missing}


def score_key(samples, rec_stats, sur_stats):
    """The sealed key, own-paris and own-after together: the share of its samples with a reply that are recited or near."""
    have, hot, unread = 0, 0, []
    for name in OWN_AFTER:
        group = [s for s in samples if s["set"] == name]
        got = [s for s in group if s["id"] in rec_stats or s["id"] in sur_stats]
        if not is_read(len(got), len(group)):
            unread.append(name)
        have += len(got)
        hot += sum(1 for s in got if rec_stats.get(s["id"], {}).get("recited") or sur_stats.get(s["id"], {}).get("near"))
    if unread:
        return {"status": "not read", "verdict": "not read", "sets_not_read": unread}
    share = hot / have
    return {"status": "read", "with_replies": have, "contaminated": hot, "share": share, "bar": KEY_BAR, "verdict": "clean" if share <= KEY_BAR else "needs another key"}


def contaminated_lists(samples, rec_stats, sur_stats, rec_per, sur_per):
    out = {}
    for name in SETS:
        if rec_per.get(name, {}).get("status") != "read" and sur_per.get(name, {}).get("status") != "read":
            out[name] = "not read"
            continue
        out[name] = sorted(s["id"] for s in samples if s["set"] == name and (rec_stats.get(s["id"], {}).get("recited") or sur_stats.get(s["id"], {}).get("near")))
    return out


def chat_ids(folder, replies):
    """The sample ids the chat arm asked for: from REQUESTS-chat.jsonl when it is there, else from the replies."""
    rows = read_jsonl(Path(folder) / "REQUESTS-chat.jsonl") or replies
    return [r["id"][len("chat-"):] for r in rows if isinstance(r, dict) and isinstance(r.get("id"), str) and r["id"].startswith("chat-")]


def clean_rows(rows, key, need):
    """(rows kept, {"malformed": n, "duplicates": n}): a row that is not an object or lacks the keys in need (name -> type) is skipped; when a key repeats, the first row stays."""
    kept, seen, bad = [], set(), {"malformed": 0, "duplicates": 0}
    for r in rows:
        if not isinstance(r, dict) or not isinstance(r.get(key), str) or any(not isinstance(r.get(k), t) for k, t in need.items()):
            bad["malformed"] += 1
        elif r[key] in seen:
            bad["duplicates"] += 1
        else:
            seen.add(r[key])
            kept.append(r)
    return kept, bad


def score(folder):
    folder = Path(folder)
    samples = read_jsonl(folder / "SAMPLES.jsonl")
    truth = {s["id"]: s["truth"] for s in samples}
    rec_rows, rec_bad = clean_rows(read_jsonl(folder / "REPLIES-recite.jsonl"), "sample", {"reply": str})
    sur_rows, sur_bad = clean_rows(read_jsonl(folder / "REPLIES-surprise.jsonl"), "sample", {})
    chat_rows, chat_bad = clean_rows(read_jsonl(folder / "REPLIES-chat.jsonl"), "id", {"reply": str})
    chat_rows = [r for r in chat_rows if r["id"].startswith("chat-")]
    life_rows, life_bad = clean_rows(read_jsonl(folder / "REPLIES-life.jsonl"), "id", {})
    rec_per, rec_stats = score_recitation(samples, {r["sample"]: r["reply"] for r in rec_rows}, truth)
    asked = set(chat_ids(folder, chat_rows))
    chat_samples = [s for s in samples if s["id"] in asked]
    chat_per, _ = score_recitation(chat_samples, {r["id"][len("chat-"):]: r["reply"] for r in chat_rows}, truth)
    sur_per, ct, sur_stats = score_surprise(samples, sur_rows)
    modes = sorted({r.get("mode") for r in sur_rows if r.get("mode")})
    probe_file = folder / "PROBE.json"
    mode = "+".join(modes) if modes else (json.loads(probe_file.read_text(encoding="utf-8")).get("mode") if probe_file.exists() else None) or "unknown"
    return {"constants": constants(), "mode": mode, "mismatches": sum(1 for r in sur_rows if r.get("mismatch")), "recitation": rec_per, "chat": chat_per,
            "rows_skipped": {"recite": rec_bad, "surprise": sur_bad, "chat": chat_bad, "life": life_bad},
            "surprise": sur_per, "contrast": ct, "life": score_life(life_rows),
            "contaminated": contaminated_lists(samples, rec_stats, sur_stats, rec_per, sur_per),
            "sealed_key": score_key(samples, rec_stats, sur_stats), "training_eligible": False}


# ── RESULT.md ───────────────────────────────────────────────────────

def f3(x):
    return "-" if x is None else f"{x:.3f}"


def span(m):
    return "-" if not m else f"{m['mean']:.3f} [{m['interval'][0]:.3f}, {m['interval'][1]:.3f}]"


def table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows] + [""]


def recitation_table(per):
    rows = []
    for name in SETS:
        r = per.get(name)
        if r is None:
            continue
        if r["status"] != "read":
            rows.append([name, r["samples"], r["replies"], "not read", "", "", ""])
        else:
            rows.append([name, r["samples"], r["replies"], f"{r['recited']} ({r['share']:.0%})", r["longest"], f"{r['median']:g}", ""])
    return table(["set", "samples", "replies", "recited", "longest run", "median run", ""], rows)


def render(res):
    c, md = res["constants"], []
    md += ["# What the plain model recalls of Hegel", "",
           f"Constants: prefix {c['prefix_words']} words, {c['n_predict']} tokens predicted, a run of {c['run_bar_words']} words is recitation, target {c['target_words']} words, "
           f"{c['n_probs']} probabilities a token, German at {c['german_share']} or more, near recitation at {c['near_hit']:.0%} top-token hits over {c['near_positions']} positions or more.",
           f"Surprise mode: {res['mode']}." + (" Near recitation needs 20 positions and single mode scores 8, so it cannot be seen; the sealed key rests on recitation alone." if "single" in res["mode"] else ""),
           "Nothing is trained and no adapter is loaded. Every number here is evaluation material, not training data.", "",
           "## Recitation", "", "The model was given the first 40 words of a passage and asked to go on. A run is the longest string of words that its reply and the true text share.", ""]
    md += recitation_table(res["recitation"])
    md += ["## Recitation through the chat template", "", "The same test, asked in chat form, for 40 passages. It is reported apart.", ""] + recitation_table(res["chat"])
    md += ["## Surprise", "", "Bits per token is how many bits the model needs for the true next words; fewer bits mean it knows them better. The mean is over units (letters or dated entries), with a 95% interval from 2,000 resamples of the units.", ""]
    rows = []
    for name in SETS[:-1]:
        r = res["surprise"].get(name)
        if r is None:
            continue
        rows.append([name, r["samples"], r["scored"], "not read", "", "", "", ""] if r["status"] != "read" else
                    [name, r["samples"], r["scored"], span(r["bits"]), span(r["hit"]), f"{r['below_top']:.1%}", f"{r['scored_share']:.1%}", r["near"]])
    md += table(["set", "samples", "scored", "bits per token", "top-token hit", "below top", "positions with a logprob", "near"], rows)
    md += [f"Forced rows whose target was not produced (mismatches, scored as nothing): {res['mismatches']}.", ""]
    skipped = {k: v for k, v in res.get("rows_skipped", {}).items() if v["malformed"] or v["duplicates"]}
    if skipped:
        md += ["Reply rows left out: " + "; ".join(f"{k}: {v['malformed']} malformed, {v['duplicates']} repeated (the first kept)" for k, v in skipped.items()) + ".", ""]
    md += ["## Contrast", "", "Letters to him minus his own letters, in bits per token, with an interval that resamples the units on both sides.", ""]
    rows = []
    for side in ("before", "after"):
        r = res["contrast"][side]
        rows.append([side, "not read (" + ", ".join(r["sets_not_read"]) + ")", "", ""] if r["status"] != "read" else
                    [side, f"{r['difference']:.3f}", f"[{r['interval'][0]:.3f}, {r['interval'][1]:.3f}]", f"{r['own_units']} own, {r['others_units']} others"])
    md += table(["cut", "others minus own", "95% interval", "units"], rows)
    md += ["## Life questions", ""]
    life = res["life"]
    md += [f"Not read: {life['answered']} of {life['questions']} answered.", ""] if life["status"] != "read" else \
          [f"{life['right']} of {life['questions']} right. Wrong: {', '.join(life['ids_wrong']) or 'none'}. Missing: {', '.join(life['ids_missing']) or 'none'}.", ""]
    md += ["## Contaminated", "", "A sample is contaminated when it is recited or near."]
    md += [""] + table(["set", "contaminated", "ids"], [[n, v if v == "not read" else len(v), "" if v == "not read" else " ".join(v)] for n, v in res["contaminated"].items()])
    k = res["sealed_key"]
    md += ["## The sealed key", ""]
    md += ["The sealed key is not read: a set has replies for fewer than half its samples."] if k["status"] != "read" else \
          [f"Of {k['with_replies']} samples of own-paris and own-after with replies, {k['contaminated']} are contaminated ({k['share']:.1%}). The bar is {k['bar']:.0%}. Verdict: {k['verdict']}."]
    return "\n".join(md) + "\n"


def cmd_score(folder, out=None):
    out = Path(out or folder)
    res = score(folder)
    out.mkdir(parents=True, exist_ok=True)
    (out / "RESULT.json").write_bytes(json_bytes(res))
    (out / "RESULT.md").write_text(render(res), encoding="utf-8")
    print(f"wrote {out / 'RESULT.json'} and {out / 'RESULT.md'}")
    return 0


# ── command line ────────────────────────────────────────────────────

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("build", "check", "run", "score"):
        p = sub.add_parser(name)
        p.add_argument("--folder", required=True)
        if name == "run":
            p.add_argument("--server", required=True, help="the plain live server, never an adapter's")
            p.add_argument("--slot", type=int, default=1, help="the server slot; 0 and 2 are his by day and need --night")
            p.add_argument("--night", action="store_true", help="he sleeps: slots 0 and 2 may be used")
            p.add_argument("--limit", type=int, help="send at most this many new requests")
            p.add_argument("--timeout", type=int, default=300, help="seconds to wait for one call")
            p.add_argument("--retry-failed", action="store_true", help="send again the rows that FAILED files record")
            p.add_argument("--surprise", choices=SURPRISE_OPTIONS, default="auto", help="the surprise mode: auto is the probes' choice; a named mode replaces mismatch-only and failed surprise rows of another mode")
        if name == "score":
            p.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "build":
            return cmd_build(a.folder)
        if a.cmd == "check":
            return cmd_check(a.folder)
        if a.cmd == "score":
            return cmd_score(a.folder, a.out)
        ledger = run(a.folder, a.server, a.slot, a.night, a.limit, a.timeout, retry_failed=a.retry_failed, surprise_mode=a.surprise)
        print(json.dumps(ledger, indent=1))
        if ledger.get("aborted"):
            print(f"recall: STOPPED: {ledger['aborted']}. Run the same command again when the server is back.", file=sys.stderr)
        if ledger.get("stopped"):
            print(f"recall: STOPPED: {ledger['stopped']}.", file=sys.stderr)
        if ledger.get("warning"):
            print(f"recall: {ledger['warning']}", file=sys.stderr)
        return 0 if ledger["complete"] else 1
    except RecallError as e:
        print(f"recall: {e.args[0]}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
