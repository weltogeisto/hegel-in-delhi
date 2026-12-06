"""The first dream: rows that teach an adapter to write his own desk from memory, and a marker for what he writes.

    python3 -m haeresiarch.dream build --binding NAME --trunk FOLDER --from G1 --to G2 --out DIR --attempt ATTEMPT.json
                                       [--sibling FOLDER] [--seed N] [--exam-n 40] [--soul FILE] [--orders K] [--changes] [--ask N]
                                       [--recent N] [--end-marker] [--exam-qa]
    python3 -m haeresiarch.dream mark  --dir DIR --replies REPLIES.jsonl [--exam LABEL=FILE ...] [--out RESULT.json]
    python3 -m haeresiarch.dream probe --binding NAME --trunk FOLDER --at G1,G2,... --out DIR --attempt ATTEMPT.json
                                       [--from G] [--sibling FOLDER] [--seed N] [--end-marker]
    python3 -m haeresiarch.dream mark-probe --dir DIR --replies REPLIES.jsonl [--out RESULT.json]

Plain code, standard library only. It calls no model, reads no clock and draws only from seeds it is given: the same
input gives the same bytes. It trains nothing. Training from the folder it writes needs the owner's word.

What build writes into DIR
  TRAIN.jsonl              rows {id, prompt, target}, the shape pc/train_letters.py reads. For each morning from G1 to G2+1
                           (the dream after day G2 knows the closing state of day G2, which is the morning of G2+1): one row
                           with the desk's lines in the ledger's order and one with the lines shuffled. The prompt is the
                           binding's recollect_prompt: one raw text that ends in a blank line. The trainer takes one raw
                           prompt and no system message, so his soul file is not in it. The target is the desk.
                           Three options add rows; with none of them the folder is the first dream's, byte for byte.
                           --orders K (2 to 8, default 2): K orders of each morning's desk: the ledger's order (id ...|a) and K-1
                           shuffled ones (ids ...|b, ...|c, and so on), each different from the others of that morning.
                           --changes: for each morning from G1+1 to G2+1, one row that asks what is new on the desk since the
                           morning before, or changed (binding.changes_prompt), and answers with only those lines
                           (binding.changes_text), never a line that is gone. No row for a morning with nothing new. Id ...|new.
                           --ask N (default 0): for each morning from G1 to G2 (not the last, which is the exam's), up to N lines of
                           that desk drawn from the seed (only among lines whose prompt no other line of that desk shares), each asked for alone (binding.line_prompt) and answered with its line.
                           Id ...|ask|FACT-ID.
                           The order of TRAIN.jsonl: the desk rows morning by morning, then the change rows in date order, then the
                           ask rows in date order. The manifest then holds "rows" (the three settings) and the counts
                           train_desk_rows, train_change_rows and train_ask_rows; without the options it holds neither.
                           --recent N (a whole number, default 0 = off; otherwise 2 or more): weights the present. The desk rows of the
                           last N mornings are repeated word for word, so that the last morning (G2+1) is in the file N times, the
                           morning before it N-1 times, and so on down to the morning N-1 before the last, which is in the file once,
                           like every earlier morning. Every order of a morning (a, b, and the others of --orders) is repeated alike.
                           The id of copy number j (from 2) is the original id and *j: ...|a*2, ...|b*2, ...|a*3. In TRAIN.jsonl a
                           morning's rows come as before, then its copies grouped by copy number, then the next morning. Change rows
                           and ask rows are never repeated. HELDOUT.jsonl does not change. It adds no text, only weight. The manifest
                           then holds "rows" with "recent": N, the counts of the three options as above and train_repeat_rows (the rows
                           whose id holds *; they are counted in train_desk_rows too). With --recent off the folder is the same byte for byte.
                           Two more options change the text and nothing else; with neither of them, and without the three above,
                           the folder is unchanged byte for byte.
                           --end-marker: every desk target, train and held-out, closes with the binding's DESK_TAIL line, and the
                           manifest then holds that line under "end_marker". The binding must have a DESK_TAIL.
                           --exam-qa: in the exam's system message the answer section of his instructions is replaced by a plain
                           one-line instruction (the binding's QA_ANSWER_INSTRUCTION), and the manifest then holds "exam_qa": true.
                           The binding must have exam_requests.
  HELDOUT.jsonl            the same mornings, a third order of the same lines, for the trainer's held-out loss. No new fact.
  REQUESTS-recollect.jsonl the request that asks for the recollection on the morning of G2+1: a raw /completion request
                           with a per-request "lora" field, once at scale 1 and once at scale 0 (the plain model).
  REQUESTS-exam.jsonl      the room's closed-book exam for that morning, in the shape tools/run_requests.py runs. That
                           shape has no "lora" field, so the adapter is set on or off for the whole server before the file is run,
                           and the reply files are given to mark as --exam on=FILE --exam off=FILE.
  EXAM.jsonl               the exam's items with their answers (evaluation material: never a training row).
  TRUTH.json               the facts of the morning of G2+1; the facts of earlier mornings that have since changed or gone;
                           with --sibling, the facts true in the sibling life that morning and not in this one.
  MANIFEST.json            counts, sha256 of every file written and of the code files used, the new sentence forms, and a note.
                           The note says the targets are the engine's own ledger lines, made by code from its record, and which
                           words of them a model wrote (the binding's DESK_MODEL_WORDS, also kept apart as model_words).

What probe writes
  REQUESTS-probe.jsonl     the recollection request of each morning of --at, at each scale (1 and 0), as build writes it for one
                           morning. --end-marker closes the desk text of each request with the DESK_TAIL line, as build does.
  TRUTH-g<G>.json          the truth of each of those mornings, as build's TRUTH.json holds it for the morning of G, the facts of
                           earlier mornings counted from --from (default 1).
  MANIFEST.json            "probe": true, the mornings, the sibling, the scales, and the sha256 of every file written and of the code files.
  It trains nothing. It refuses what build refuses for the trunk, the sibling and the paths, a morning the trunk's complete days
  do not reach, --end-marker for a binding without DESK_TAIL, and an out folder that already holds a MANIFEST.json whose file
  hashes differ from what the probe would write (run again with the same arguments, it writes the same bytes).

What build refuses (a plain message, exit code 2)
  a trunk that the room does not record as a training trunk. The class of a life is declared in its attempt and is not in
  its folder, so --attempt is always needed: it must pass the room's check, name the binding, and name the trunk, by its
  folder's name, with class training. A folder whose days carry a fork's or a control's mark is refused too.
  a path (trunk, sibling or out) that resolves under pc/exports/fast-lane-night*, under docs/days, or to a fork or control folder;
  a sibling that the attempt does not name, by its folder's name, or names with any class but development: a sealed life
  is not opened for a dream, and a training life is no control. This is checked before the sibling's days are read.
  a binding that does not say, in DESK_MODEL_WORDS, which words of its desk lines a model wrote.
  a trunk or sibling that holds a link (a file or a folder) whose target is outside the folder.
  a morning (G2+1, or any from G1) that the trunk's complete days do not reach.
  an out folder that already holds a MANIFEST.json whose file hashes differ from what would be written.
  --end-marker for a binding without a DESK_TAIL, and --exam-qa for a binding without exam_requests.
  --recent 1 or a negative number (it must be 0 or from 2 up), and --recent N for N greater than the number of mornings of the build.

What mark reads and says
  A reply is read line by line (bullets and numbers are taken off). Each line is given to ONE fact at most: of the facts a line
  matches, the one whose own line is most like it (shared words), the earliest in the ledger on a tie; and a fact takes one line
  at most. So a bag of names and numbers, or one line that touches three facts, earns one fact and no more.
  For each recollection reply (a line {id, reply} of the replies file; "text" will do for "reply"), by scale:
    recalled   a line of the reply is given to the fact (binding.desk_match, which is world.page.match for the engine binding).
               It means the right thing is named (a debt by its creditor and sum, a work by its title), not that every detail is
               right. For a work the count of words or of sittings is looked at (binding.desk_states): see stale.
    missed     no line is given to it. An empty reply misses every fact. A reply that is absent, or null, is "missing", never a zero.
    stale      a fact whose own line is not in the reply, but a line of the reply is an earlier version of the same id (another
               sig); or a recalled fact whose line states the count of an earlier version and not the current one. A stale fact
               counts as missed.
    stale_gone a fact of an earlier morning whose id is no longer on the desk, and which a free line of the reply matches.
    foreign    a fact true only in the sibling life that a free line matches, that this life never had at any morning in the
               range, and, when this life has the same id now, that the current version does not match. A reply that holds the
               sibling's version and also the true one of the same id is not flagged: the true one is the answer.
    invented   a line that states an amount or a capitalised name that its fact does not hold. For a line given to a fact (or
               matching an earlier or a sibling fact) the amounts and names are judged against that fact's line, its needles and
               its earlier versions; for a line that matches no fact, against all the facts of this life at any morning. An amount is
               a number after a rupee sign or Rs, a number with comma groups (western or Indian), or a bare number of three digits or
               more that is not a year (1500 to 2100), once dates and clock times are taken out. A capitalised name is a capitalised
               word that does not open a sentence, is not a weekday or a month, and is not among the words allowed. This is a flag
               for reading, never a gate. It sees ordinary prose as invented now and then (a name outside the desk's words).
  Shares are by kind and overall, with their counts, for each scale apart, and overall without the kind met (a name alone is a
  weak fact). Beside them is precision: how many lines of the reply were given to a fact of this morning's desk (lines_desk, over
  all lines), and, apart, how many more match a fact of an earlier morning or of the sibling life (lines_elsewhere). The exam's replies are marked
  by haeresiarch.exam: those found in --replies itself, and, for each --exam LABEL=FILE (a label of letters, digits, - or _, given
  once), those of that file, under result["exams"][LABEL] with the ids marked right. RESULT.md has a section for each label. The exam, and the recollection itself, ask about the morning of G2+1, whose desk the rows teach: they test
  memory of trained rows, not a held-out morning. RESULT.md says so.
  Writes RESULT.json and a short RESULT.md.

What mark-probe says
  It reads the folder probe wrote (a folder whose manifest is not a probe's is refused) and a replies file with the ids of the
  probe's requests. For each morning it gives that morning's own marks, as mark gives them. It gives the same reply marked against
  the last probed morning, and the share of lines the reply has in common with the reply for the last probed morning (the
  overlap of the two sets of lines). It counts the repeated lines of each reply. It writes the JSON and a short table beside it.
"""

import argparse
import hashlib
import json
import math
import os
import random
import re
import sys
from pathlib import Path

from haeresiarch import core, exam, worlds

REPO = Path(__file__).resolve().parents[1]
HOOKS = ("desk_facts", "recollect_prompt", "desk_text", "desk_match", "desk_differs", "desk_new_forms")
SCALES = (1, 0)
FILES = ("TRAIN.jsonl", "HELDOUT.jsonl", "REQUESTS-recollect.jsonl", "REQUESTS-exam.jsonl", "EXAM.jsonl", "TRUTH.json")
FORK_NAME = re.compile(r"-g\d+-k\d+$")
CONTROL_NAME = re.compile(r"^control-g\d+-k\d+$")
LIKE_FRAGMENT = 15            # a piece of an exam question this long, found in a row, is a leak
TRAINER_SEQ = 1536            # the trainer's sequence limit, in tokens (pc/train_letters.py)
REPEAT_ID = re.compile(r"\|[a-z]\*\d+$")   # a desk row's copy: ...|a*2
CHARS_PER_TOKEN = 3           # a cautious estimate: there is no tokenizer here
WARN_FRACTION = 0.8


class Refusal(Exception):
    pass


# ---- small things --------------------------------------------------------------------------

def _dumps(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False)


def _jsonl(rows):
    return "".join(_dumps(r) + "\n" for r in rows).encode("utf-8")


def _json(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except OSError as e:
        raise Refusal(f"cannot read {path}: {e.strerror}") from None
    except ValueError as e:
        raise Refusal(f"{path} is not valid JSON ({e})") from None


def _read_jsonl(path):
    rows = []
    try:
        with open(path, encoding="utf-8") as f:
            for n, line in enumerate(f, 1):
                if line.strip():
                    try:
                        row = json.loads(line)
                    except ValueError as e:
                        raise Refusal(f"{path} line {n} is not valid JSON ({e})") from None
                    if not isinstance(row, dict):
                        raise Refusal(f"{path} line {n} is not a JSON object")
                    rows.append(row)
    except OSError as e:
        raise Refusal(f"cannot read {path}: {e.strerror}") from None
    return rows


def note(binding):
    """The sentence of the manifest: what the targets are, and which of their words a model wrote."""
    return ("Targets are the engine's own ledger lines, each made by code from its record. " + binding.DESK_MODEL_WORDS
            + " Training from this folder needs the owner's word.")


def load_binding(name):
    try:
        binding = worlds.load(name)
    except worlds.WorldError as e:
        raise Refusal(str(e)) from None
    lacking = [h for h in HOOKS if not callable(getattr(binding, h, None))]
    if lacking:
        raise Refusal(f"binding {name!r} has no desk: it lacks " + ", ".join(lacking))
    words = getattr(binding, "DESK_MODEL_WORDS", None)
    if not isinstance(words, str) or not words.strip():
        raise Refusal(f"the binding {name!r} does not say which words of its desk lines a model wrote (DESK_MODEL_WORDS, one sentence): "
                      "a dream is not built without it")
    return binding


# ---- what a path may be ---------------------------------------------------------------------

def _life_name(real):
    parts = Path(real).parts
    return parts[-2] if parts and parts[-1] == "days" and len(parts) > 1 else (parts[-1] if parts else "")


def _has_run(parts, run):
    return any(tuple(parts[i:i + len(run)]) == run for i in range(len(parts) - len(run) + 1))


def forbidden(path):
    """Why a path may not be used by a dream, or None. The path is resolved first (symbolic links followed)."""
    real = os.path.realpath(path)
    parts = Path(real).parts
    for i in range(len(parts) - 2):
        if parts[i] == "pc" and parts[i + 1] == "exports" and parts[i + 2].startswith("fast-lane-night"):
            return f"{path} is under pc/exports/{parts[i + 2]}, the fast-lane nights, which are evaluation only"
    if _has_run(parts, ("docs", "days")) or real == os.path.realpath(REPO / "docs" / "days") or \
            real.startswith(os.path.realpath(REPO / "docs" / "days") + os.sep):
        return f"{path} is under docs/days, his live record, which is evaluation only"
    name = _life_name(real)
    if FORK_NAME.search(name) or CONTROL_NAME.match(name):
        return f"{path} is a fork or a control folder ({name}), which is evaluation only"
    return None


def _check_paths(**paths):
    for label, path in paths.items():
        if path:
            why = forbidden(path)
            if why:
                raise Refusal(f"--{label}: {why}")


def _check_tree(label, path):
    """A folder that is read must hold nothing that points out of it: a link to his live record, to a fast-lane night or to a fork
    would let a forbidden life in under a harmless folder name."""
    root = os.path.realpath(path)
    for here, dirs, files in os.walk(path):
        for name in sorted(dirs + files):
            p = os.path.join(here, name)
            if os.path.islink(p):
                real = os.path.realpath(p)
                if real != root and not real.startswith(root + os.sep):
                    why = forbidden(real)
                    raise Refusal(f"--{label}: {p} is a link that leaves the folder (to {real})" + (f"; {why}" if why else ""))


def _trunk_id(path):
    return _life_name(os.path.realpath(path)) if os.path.basename(os.path.normpath(path)) == "days" \
        else os.path.basename(os.path.normpath(path))


def check_training_trunk(binding, trunk, attempt_path):
    """The trunk's id. Refuses unless the attempt (which the room checks) names this trunk as a training trunk."""
    if not attempt_path:
        raise Refusal("the class of a life is declared in its attempt and cannot be read from its folder: "
                      "give --attempt FILE, which must name this trunk as a training trunk")
    try:
        attempt = core.load_attempt(attempt_path, binding)
    except core.AttemptError as e:
        raise Refusal(f"the attempt {attempt_path} is not sound: " + "; ".join(e.problems)) from None
    named = (attempt.get("world") or {}).get("binding")
    if named != binding.NAME:
        raise Refusal(f"the attempt is for binding {named!r}, not {binding.NAME!r}")
    tid = _trunk_id(trunk)
    mine = [t for t in attempt["trunks"] if t.get("id") == tid]
    if not mine:
        raise Refusal(f"the attempt does not name a trunk {tid!r} (the trunk is named by its folder's name)")
    if mine[0].get("class") != "training":
        raise Refusal(f"trunk {tid!r} is of class {mine[0].get('class')!r} in the attempt, not training: "
                      "only a training trunk yields material")
    days = binding.read_life(trunk)
    if not days:
        raise Refusal(f"{trunk} holds no life the binding can read")
    if any(d.get("control") or d.get("trunk") for d in days):
        raise Refusal(f"{trunk} holds a fork or a control (its days carry a mark of one), not a trunk")
    return tid, attempt


# ---- the rows ---------------------------------------------------------------------------------

def _shuffled(facts, seed, trunk, m, tag):
    """Orders of the facts, one after another, each from the seed, the row and a counter: the caller takes the first it can use."""
    for k in range(60):
        rows = list(facts)
        random.Random(f"{seed}|dream|{trunk}|g{m}|{tag}|{k}").shuffle(rows)
        yield rows


def question_pieces(questions):
    pieces = []
    for q in questions.values():
        for part in re.split(r"\{[a-z_]+\}", q["question"]):
            part = part.strip()
            if len(part) >= LIKE_FRAGMENT:
                pieces.append(part.casefold())
    return pieces


def _desk_text(binding, facts, keep_order=False, tail=False):
    if not tail:
        return binding.desk_text(facts, keep_order=keep_order) if keep_order else binding.desk_text(facts)
    return binding.desk_text(facts, keep_order=keep_order, tail=True)


def build_rows(binding, trunk_id, mornings, seed, orders=2, changes=False, ask=0, end_marker=False, recent=0):
    """(train rows, held-out rows, held-out mornings left out). `mornings` is [(m, facts)] in order.

    The train rows come in a fixed order: the desk rows morning by morning (the ledger's order, then orders-1 shuffled ones), then
    the change rows in date order, then the ask rows in date order. With `end_marker=True`, every desk target closes with the
    binding's DESK_TAIL line so shuffled orderings retain an explicit EOS anchor. With `recent` of 2 or more, the desk rows of the
    last `recent` mornings are repeated (weight max(1, recent - (last - m))): after a morning's rows, its copies, grouped by copy
    number, with ids ending in *2, *3, and so on."""
    train, targets = [], set()
    last = mornings[-1][0] if mornings else 0
    for m, facts in mornings:
        first = len(train)
        prompt = binding.recollect_prompt(m)
        a = _desk_text(binding, facts, tail=end_marker)
        train.append({"id": f"dream|{trunk_id}|g{m}|a", "prompt": prompt, "target": a})
        targets.add(a)
        used = {a}
        for k in range(1, orders):
            tag = chr(ord("a") + k)
            for rows in _shuffled(facts, seed, trunk_id, m, tag):
                b = _desk_text(binding, rows, keep_order=True, tail=end_marker)
                if b not in used:
                    train.append({"id": f"dream|{trunk_id}|g{m}|{tag}", "prompt": prompt, "target": b})
                    targets.add(b)
                    used.add(b)
                    break
        own = train[first:]
        for j in range(2, (max(1, recent - (last - m)) if recent >= 2 else 1) + 1):
            train.extend({"id": f"{r['id']}*{j}", "prompt": r["prompt"], "target": r["target"]} for r in own)
    if changes:
        for (_, before), (m, facts) in zip(mornings, mornings[1:]):
            new = binding.desk_differs(facts, before)
            if new:
                train.append({"id": f"dream|{trunk_id}|g{m}|new", "prompt": binding.changes_prompt(m - 1, m),
                              "target": binding.changes_text(new)})
    if ask:
        for m, facts in mornings[:-1]:
            prompts = [(f, binding.line_prompt(m, f)) for f in facts]
            count = {}
            for _, p in prompts:
                count[p] = count.get(p, 0) + 1
            alone = [(f, p) for f, p in prompts if count[p] == 1]       # a prompt two facts share has no one answer: never asked
            for f, p in random.Random(f"{seed}|dream|{trunk_id}|g{m}|ask").sample(alone, min(ask, len(alone))):
                train.append({"id": f"dream|{trunk_id}|g{m}|ask|{f['id']}", "prompt": p, "target": f["line"]})
    held, left = [], []
    for m, facts in mornings:
        for rows in _shuffled(facts, seed, trunk_id, m, "h"):
            h = _desk_text(binding, rows, keep_order=True, tail=end_marker)
            if h not in targets:
                held.append({"id": f"dream|{trunk_id}|g{m}|h", "prompt": binding.recollect_prompt(m), "target": h})
                targets.add(h)
                break
        else:
            left.append(m)
    return train, held, left


def guard_questions(binding, rows):
    pieces = question_pieces(binding.QUESTIONS)
    for r in rows:
        text = (r["prompt"] + "\n" + r["target"]).casefold()
        for p in pieces:
            if p in text:
                raise Refusal(f"row {r['id']} holds a wording of the exam's questions ({p!r}): the exam is never training data")


# ---- the requests ------------------------------------------------------------------------------

def recollect_requests(binding, trunk_id, m, text, seed):
    n = int(math.ceil((len(text) // 2 + 200) / 50.0) * 50)
    prompt = binding.recollect_prompt(m)
    return [{"id": f"recollect|D@{s:g}|g{m}", "prompt": prompt,
             "params": {"seed": seed, "temperature": 0, "n_predict": n, "lora": [{"id": 0, "scale": s}], "cache_prompt": False}}
            for s in SCALES]


def exam_items(binding, folder, trunk_id, m, n, seed):
    facts = binding.facts(folder, m)
    if not facts:
        raise Refusal(f"the trunk holds no ledger for the exam at the morning of G={m}")
    return [{**it, "id": f"g{m}-{it['id']}", "g": m, "trunk": trunk_id} for it in exam.draw(facts, binding.QUESTIONS, n, seed)]


def exam_requests(binding, items, soul_text, seed, plain_qa=False):
    if callable(getattr(binding, "exam_requests", None)):
        return binding.exam_requests(items, soul_text, seed, plain_qa=plain_qa) if plain_qa else binding.exam_requests(items, soul_text, seed)
    out = []
    for it in items:
        n = int(hashlib.sha256(f"{seed}|{it['id']}".encode("utf-8")).hexdigest()[:12], 16) % (2 ** 31 - 2)
        msgs = ([{"role": "system", "content": soul_text}] if soul_text else []) + [
            {"role": "user", "content": f"{it['question']} Answer in one line."}]
        out.append({"id": it["id"], "messages": msgs, "params": {"seed": n, "temperature": 0.0, "max_tokens": 120, "cache_prompt": False}})
    return out


# ---- build -------------------------------------------------------------------------------------

def _code_hashes(binding):
    paths = ["haeresiarch/dream.py", "haeresiarch/exam.py", os.path.relpath(binding.__file__, REPO)] + list(getattr(binding, "DESK_CODE", ()))
    return {p: _sha((REPO / p).read_bytes()) for p in sorted(set(paths))}


def _truth_for(binding, trunk_id, mornings_all, m, frm, sibling_id=None, sib_facts=None, left_out=None):
    """The truth of morning `m` from `mornings_all` (list of (g, facts) covering frm..m): the one definition build and probe share."""
    by_g = dict(mornings_all)
    now = by_g[m]
    ids = {f["id"] for f in now}
    seen, earlier = {}, []
    for g, facts in mornings_all:
        if g >= m:
            break
        for f in binding.desk_differs(facts, now):
            key = (f["id"], f["sig"])
            if key not in seen:
                seen[key] = {**f, "mornings": [], "gone": f["id"] not in ids}
                earlier.append(seen[key])
            seen[key]["mornings"].append(g)
    return {"trunk": trunk_id, "morning": m, "from": frm, "facts": now, "earlier": earlier, "left_out": left_out or [],
            "sibling": None if sib_facts is None else {"id": sibling_id, "facts": [
                {**f, "id_in_life": f["id"] in ids} for f in binding.desk_differs(sib_facts, now)]}}


def _tail_of(binding):
    """The binding's DESK_TAIL when it is a non-empty text, else None."""
    t = getattr(binding, "DESK_TAIL", None)
    return t if isinstance(t, str) and t.strip() else None


def build(a):
    if a.frm < 1 or a.to < a.frm:
        raise Refusal("--from must be at least 1 and --to at least --from")
    binding = load_binding(a.binding)
    _check_paths(trunk=a.trunk, sibling=a.sibling, out=a.out)
    if not os.path.isdir(a.trunk):
        raise Refusal(f"--trunk {a.trunk} is not a folder")
    _check_tree("trunk", a.trunk)
    tid, attempt = check_training_trunk(binding, a.trunk, a.attempt)
    last = a.to + 1
    mornings = []
    for m in range(a.frm, last + 1):
        facts = binding.desk_facts(a.trunk, m)
        if facts is None:
            raise Refusal(f"the morning of G={m} is beyond the last complete day of the trunk"
                          + ("" if m == last else f" (the dream after day {a.to} needs the morning of G={last})"))
        mornings.append((m, facts))
    now = mornings[-1][1]
    sib = None
    if a.sibling:
        if not os.path.isdir(a.sibling):
            raise Refusal(f"--sibling {a.sibling} is not a folder")
        _check_tree("sibling", a.sibling)
        sid = _trunk_id(a.sibling)
        mine = [t for t in attempt["trunks"] if t.get("id") == sid]
        if not mine:
            raise Refusal(f"the attempt does not name a trunk {sid!r} (the sibling is named by its folder's name)")
        if mine[0].get("class") != "development":
            raise Refusal(f"sibling {sid!r} is of class {mine[0].get('class')!r} in the attempt: a sibling must be a development trunk, "
                          "for a sealed life is not opened for a dream and a training life is no control")
        sib = binding.desk_facts(a.sibling, last)
        if sib is None:
            raise Refusal(f"the sibling holds no morning of G={last}")

    orders, changes, ask = a.orders, a.changes, a.ask
    recent = getattr(a, "recent", 0)
    if recent < 0 or recent == 1:
        raise Refusal("--recent must be 0 or from 2 up")
    if recent > len(mornings):
        raise Refusal(f"--recent {recent} is more than the {len(mornings)} mornings of the build")
    end_marker, exam_qa = getattr(a, "end_marker", False), getattr(a, "exam_qa", False)
    if not 2 <= orders <= 8:
        raise Refusal("--orders must be from 2 to 8")
    if ask < 0:
        raise Refusal("--ask must not be negative")
    for flag, on, hooks in (("--changes", changes, ("changes_prompt", "changes_text")), ("--ask", ask, ("line_prompt",))):
        lacking = [h for h in hooks if not callable(getattr(binding, h, None))] if on else []
        if lacking:
            raise Refusal(f"{flag} needs the binding to have " + ", ".join(lacking))
    if end_marker and not _tail_of(binding):
        raise Refusal("--end-marker needs the binding to have DESK_TAIL")
    if exam_qa and not callable(getattr(binding, "exam_requests", None)):
        raise Refusal("--exam-qa needs the binding to have exam_requests")
    train, held, left = build_rows(binding, tid, mornings, a.seed, orders, changes, ask, end_marker=end_marker, recent=recent)
    guard_questions(binding, train + held)
    text = _desk_text(binding, now, tail=end_marker)
    soul_path = a.soul or (str(REPO / binding.SOUL_FILE) if getattr(binding, "SOUL_FILE", None) else None)
    soul = ""
    if soul_path:
        try:
            soul = Path(soul_path).read_text(encoding="utf-8")
        except OSError as e:
            raise Refusal(f"cannot read the soul file {soul_path}: {e.strerror}") from None
    items = exam_items(binding, a.trunk, tid, last, a.exam_n, a.seed)
    leaving = getattr(binding, "desk_left_out", None)
    left_out = {m: (leaving(a.trunk, m) or []) if leaving else [] for m, _ in mornings}
    truth = _truth_for(binding, tid, mornings, last, a.frm, None if sib is None else _trunk_id(a.sibling), sib, left_out[last])
    earlier = truth["earlier"]
    files = {"TRAIN.jsonl": _jsonl(train), "HELDOUT.jsonl": _jsonl(held),
             "REQUESTS-recollect.jsonl": _jsonl(recollect_requests(binding, tid, last, text, a.seed)),
             "REQUESTS-exam.jsonl": _jsonl(exam_requests(binding, items, soul, a.seed, plain_qa=exam_qa)),
             "EXAM.jsonl": _jsonl(items), "TRUTH.json": _json(truth)}
    sizes = [len(binding.desk_facts(a.trunk, m)) for m, _ in mornings]
    tokens = max((len(r["prompt"]) + len(r["target"])) // CHARS_PER_TOKEN + 1 for r in train)
    warnings = []
    if tokens > WARN_FRACTION * TRAINER_SEQ:
        warnings.append(f"the longest row is about {tokens} tokens (at {CHARS_PER_TOKEN} characters to a token); the trainer's limit is "
                        f"{TRAINER_SEQ} and it leaves a longer row out whole, and the longest rows are the latest mornings")
    for w in warnings:
        print(f"warning: {w}", file=sys.stderr)
    manifest = {
        "binding": binding.NAME, "trunk": tid, "from": a.frm, "to": a.to, "morning": last, "seed": a.seed,
        "sibling": None if sib is None else _trunk_id(a.sibling),
        "attempt_sha256": _sha(Path(a.attempt).read_bytes()),
        "counts": {"mornings": len(mornings), "train_rows": len(train), "heldout_rows": len(held), "heldout_left_out": len(left),
                   "facts_on_last_morning": len(now), "facts_least": min(sizes), "facts_most": max(sizes),
                   "earlier_changed_or_gone": len(earlier), "sibling_only": 0 if sib is None else len(truth["sibling"]["facts"]),
                   "requests_recollect": len(SCALES), "requests_exam": len(items),
                   "longest_target_chars": max(len(r["target"]) for r in train), "longest_row_tokens_estimate": tokens,
                   "left_out_last_morning": len(left_out[last]), "left_out_most": max(len(v) for v in left_out.values()),
                   "left_out_kinds_last_morning": {k: sum(1 for x in left_out[last] if x["kind"] == k) for k in sorted({x["kind"] for x in left_out[last]})}},
        "warnings": warnings,
        "launch": "Train without the trainer's --goldfish flag: the dream must recall its lines verbatim.",
        "exam_morning_is_trained": True,
        "scales": list(SCALES),
        "files": {k: _sha(v) for k, v in sorted(files.items())},
        "code": _code_hashes(binding),
        "soul_sha256": _sha(soul.encode("utf-8")) if soul else None,
        "new_forms": binding.desk_new_forms(),
        "model_words": binding.DESK_MODEL_WORDS,
        "note": note(binding),
    }
    if (orders, changes, ask, recent) != (2, False, 0, 0):         # only a build that asks for more says so: the default manifest is as before
        manifest["rows"] = {"orders": orders, "changes": changes, "ask": ask}
        manifest["counts"].update({"train_desk_rows": sum(1 for r in train if "|ask|" not in r["id"] and not r["id"].endswith("|new")),
                                   "train_change_rows": sum(1 for r in train if r["id"].endswith("|new")),
                                   "train_ask_rows": sum(1 for r in train if "|ask|" in r["id"])})
        if recent:
            manifest["rows"]["recent"] = recent
            manifest["counts"]["train_repeat_rows"] = sum(1 for r in train if REPEAT_ID.search(r["id"]))
    if end_marker:
        manifest["end_marker"] = binding.DESK_TAIL
    if exam_qa:
        manifest["exam_qa"] = True
    mpath = Path(a.out) / "MANIFEST.json"
    if mpath.exists():
        old = _read_json(mpath)
        if not isinstance(old, dict) or old.get("files") != manifest["files"]:
            raise Refusal(f"{a.out} already holds a MANIFEST.json whose hashes differ from what this build would write; "
                          "use another folder")
    os.makedirs(a.out, exist_ok=True)
    for name, raw in files.items():
        (Path(a.out) / name).write_bytes(raw)
    mpath.write_bytes(_json(manifest))
    print(f"Wrote {len(train)} train rows, {len(held)} held-out rows, {len(items)} exam requests and the truth of the morning of "
          f"G={last} ({len(now)} facts) into {a.out}.")


# ---- mark --------------------------------------------------------------------------------------

MONTHS = "january february march april may june july august september october november december".split()
DAYS = "monday tuesday wednesday thursday friday saturday sunday".split()
NOT_NAMES = set(MONTHS) | {m[:3] for m in MONTHS} | set(DAYS) | {d[:3] for d in DAYS} | {"i", "rs", "inr", "rupee", "rupees"}
WORD = re.compile(r"[A-Za-z][A-Za-z'’-]*")
TIME = re.compile(r"\b\d{1,2}:\d{2}\b")
AMOUNT = re.compile(r"₹\s*(\d[\d,]*)|(?:\brs\.?|\brupees?)\s*(\d[\d,]*)|(?<![\w.,])(\d{1,3}(?:,\d{2,3})+)(?![\w])|(?<![\w.,])(\d{3,})(?![\w,])",
                    re.I)
BULLET = re.compile(r"^\s*(?:[-*•]+|\d+[.)])\s+")


def amounts(line):
    """The amounts a line states, as whole numbers, once dates and clock times are taken out. A bare year (1500 to 2100) is none."""
    out = set()
    for m in AMOUNT.finditer(TIME.sub(" ", exam.DATES.sub(" ", line))):
        digits = (m.group(1) or m.group(2) or m.group(3) or m.group(4)).rstrip(",")
        n = int(digits.replace(",", ""))
        if m.group(4) and len(digits) == 4 and 1500 <= n <= 2100:
            continue
        out.add(n)
    return out


def states_amount(line):
    return bool(amounts(line))


def unknown_names(line, vocab):
    out = []
    for m in WORD.finditer(line):
        w = m.group(0)
        if not w[0].isupper() or len(w) < 2:
            continue
        before = line[:m.start()].rstrip()
        if not before or before[-1] in ".!?:;":
            continue                                    # a word that opens a sentence
        if w.casefold() in NOT_NAMES or w.casefold() in vocab:
            continue
        out.append(w)
    return out


def _vocab(facts):
    return {w.casefold() for f in facts for w in WORD.findall(f["line"])}


def _allowed(facts):
    """The amounts and the words a line may hold when it speaks of these facts: those of their lines and of their needles."""
    nums, words = set(), set()
    for f in facts:
        nums |= amounts(f["line"])
        words |= {w.casefold() for w in WORD.findall(f["line"])}
        for alt in f["needles"]:
            for n in alt:
                words |= {w.casefold() for w in WORD.findall(n)}
                nums |= amounts(n)
    return nums, words


def _shares(rows):
    n = len(rows)
    count = lambda v: sum(1 for r in rows if r["result"] == v or (v == "missed" and r["result"] == "stale"))
    return {"n": n, "recalled": count("recalled"), "missed": count("missed"), "stale": sum(1 for r in rows if r["result"] == "stale"),
            "recalled_share": (count("recalled") / n if n else None)}


def _like(line, fact):
    """How much a reply line is like a fact's own line: the share of their words in common."""
    a, b = set(re.findall(r"\w+", line.casefold())), set(re.findall(r"\w+", fact["line"].casefold()))
    return len(a & b) / len(a | b) if a | b else 0.0


NEAR = 0.9            # a fact of another morning or life takes a line from the desk's facts only if the line is nearly its own


def assign(binding, lines, facts, own=None):
    """{fact index: line index}, each line to one fact and each fact one line, the likest pairs first, ledger order on a tie.
    Of the facts after the first `own`, only those whose line the reply line nearly repeats can take it."""
    own = len(facts) if own is None else own
    exact = {}
    for j, f in enumerate(facts):
        exact.setdefault(f["line"].strip(), set()).add(j)
    pairs = sorted((-_like(l, f), i, j) for i, l in enumerate(lines) for j, f in enumerate(facts)
                   if binding.desk_match(l, f) and (j < own or _like(l, f) >= NEAR)
                   and (l not in exact or j in exact[l]))      # a line that is word for word a fact's own line is that fact's alone
    given, used = {}, set()
    for _, i, j in pairs:
        if j not in given and i not in used:
            given[j] = i
            used.add(i)
    return given


def sibling_of(truth):
    return (truth.get("sibling") or {}).get("facts") or []


def mark_one(binding, truth, reply):
    """The marks of one reply that is there (a text, possibly empty)."""
    now, earlier = truth["facts"], truth["earlier"]
    head = binding.desk_text([]).strip().casefold()
    tail = (_tail_of(binding) or "").strip().casefold() or None
    lines, repeated, seen = [], 0, set()
    for x in (BULLET.sub("", r).strip() for r in str(reply).splitlines()):
        if not x or x.casefold() == head or x.casefold() == tail:
            continue
        if x in seen:
            repeated += 1                                 # a line word for word as an earlier one is counted once
            continue
        seen.add(x)
        lines.append(x)
    others = earlier + sibling_of(truth)
    both = assign(binding, lines, now + others, len(now))    # a line goes to the likest fact; an old or foreign one must be nearly its own
    given = {j: i for j, i in both.items() if j < len(now)}
    taken = set(given.values())
    free = [l for i, l in enumerate(lines) if i not in taken]
    states = getattr(binding, "desk_states", None)
    rows, recalled = [], set()
    for j, f in enumerate(now):
        older = [e for e in earlier if e["id"] == f["id"]]
        if j in given:
            res = "recalled"
            recalled.add(f["id"])
            if states and any(states(lines[given[j]], e) for e in older) and not states(lines[given[j]], f):
                res = "stale"                             # the title is his, the count is an older one
        elif any(binding.desk_match(l, e) for l in free for e in older):
            res = "stale"
        else:
            res = "missed"
        rows.append({"id": f["id"], "kind": f["kind"], "result": res})
    stale_gone = [e["id"] for e in earlier if e["gone"] and any(binding.desk_match(l, e) for l in free)]
    known = now + earlier
    have = {(f["id"], f["sig"]) for f in known}
    sibling = sibling_of(truth)
    written = recalled | {r["id"] for r in rows if r["result"] == "stale"}      # a fact written in an older version is written too
    foreign = [s["id"] for s in sibling if (s["id"], s["sig"]) not in have and s["id"] not in written
               and any(binding.desk_match(l, s) for l in free)]
    vocab, invented, elsewhere = _vocab(known), [], 0
    by_line = {i: j for j, i in given.items()}
    for i, line in enumerate(lines):
        if i in by_line:
            f = now[by_line[i]]
            nums, words = _allowed([f] + [e for e in earlier if e["id"] == f["id"]])
        else:
            near = sorted(((-_like(line, g), k) for k, g in enumerate(others) if binding.desk_match(line, g)))
            if near:
                g = others[near[0][1]]
                elsewhere += 1
                nums, words = _allowed([g] + [e for e in earlier if e["id"] == g["id"]])
            else:
                nums, words = None, vocab
        if nums is None:
            bad = bool(amounts(line)) or bool(unknown_names(line, words))
        else:
            bad = bool(amounts(line) - nums) or bool(unknown_names(line, words))
        if bad:
            invented.append(line)
    kinds = sorted({r["kind"] for r in rows})
    return {"status": "marked", "facts": rows, "overall": _shares(rows), "without_met": _shares([r for r in rows if r["kind"] != "met"]),
            "by_kind": {k: _shares([r for r in rows if r["kind"] == k]) for k in kinds},
            "stale_gone": sorted(set(stale_gone)), "foreign": sorted(set(foreign)), "invented": invented, "lines": len(lines),
            "lines_desk": len(taken), "lines_elsewhere": elsewhere, "repeated_lines": repeated}


def _reply_of(row):
    return row.get("reply", row.get("text"))


LABEL = re.compile(r"[A-Za-z0-9_-]+")


def exam_args(args):
    """[(label, file)] from the --exam arguments. Refuses an argument without =, an empty or odd label, or a label given twice."""
    out, seen = [], set()
    for arg in args or []:
        label, eq, path = arg.partition("=")
        if not eq:
            raise Refusal(f"--exam {arg!r} needs the form LABEL=FILE")
        if not label:
            raise Refusal(f"--exam {arg!r} has an empty label")
        if not LABEL.fullmatch(label):
            raise Refusal(f"--exam label {label!r} may hold only letters, digits, - and _")
        if label in seen:
            raise Refusal(f"--exam label {label!r} is given twice")
        if not path:
            raise Refusal(f"--exam {arg!r} names no file")
        seen.add(label)
        out.append((label, path))
    return out


def mark(a):
    labelled = exam_args(getattr(a, "exam", None))
    folder = Path(a.dir)
    manifest, truth = _read_json(folder / "MANIFEST.json"), _read_json(folder / "TRUTH.json")
    binding = load_binding(manifest["binding"])
    replies = {}
    for n, r in enumerate(_read_jsonl(a.replies), 1):
        if not isinstance(r.get("id"), str):
            raise Refusal(f"{a.replies} line {n} needs an id that is text")
        replies[r["id"]] = _reply_of(r)
    result = {"binding": manifest["binding"], "trunk": manifest["trunk"], "morning": manifest["morning"], "scales": {}}
    for req in _read_jsonl(folder / "REQUESTS-recollect.jsonl"):
        scale = req["params"]["lora"][0]["scale"]
        reply = replies.get(req["id"])
        entry = {"request": req["id"], "scale": scale}
        entry.update({"status": "missing"} if not isinstance(reply, str) else mark_one(binding, truth, reply))
        result["scales"][f"{scale:g}"] = entry
    items = _read_jsonl(folder / "EXAM.jsonl")
    given = sum(1 for it in items if isinstance(replies.get(it["id"]), str))
    result["exam"] = ({"status": "missing", "asked": len(items)} if not given else
                      {"status": "marked", "asked": len(items), "replies": given, **{k: v for k, v in exam.mark(items, replies).items()}})
    result["exams"] = {}
    for label, path in labelled:
        got = {}
        for n, r in enumerate(_read_jsonl(path), 1):
            if not isinstance(r.get("id"), str):
                raise Refusal(f"{path} line {n} needs an id that is text")
            got[r["id"]] = _reply_of(r)
        have = sum(1 for it in items if isinstance(got.get(it["id"]), str))
        if not have:
            result["exams"][label] = {"status": "missing", "asked": len(items)}
        else:
            marked = exam.mark(items, got)
            result["exams"][label] = {"status": "marked", "asked": len(items), "replies": have, **marked,
                                      "right_ids": sorted(r["id"] for r in marked["items"] if r["result"] == "right")}
    out = Path(a.out) if a.out else folder / "RESULT.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(_json(result))
    out.with_suffix(".md").write_text(result_md(result), encoding="utf-8")
    for s, e in result["scales"].items():
        say = "missing" if e["status"] == "missing" else f"{e['overall']['recalled']} of {e['overall']['n']} recalled"
        print(f"Scale {s}: {say}.")


def _pct(x):
    return "-" if x is None else f"{100 * x:.0f}%"


def result_md(r):
    text = (f"# The recollection of the morning of G={r['morning']} ({r['trunk']})\n\n"
            "Each fact of the desk is recalled or missed. Stale, foreign and invented are flags for reading, never a gate.\n\n"
            "The rows teach this very morning's desk in two orders, so this is a test of memory of trained rows, not of a held-out "
            "morning. The same holds for the closed-book exam below, whose items are drawn from the same morning.\n\n")
    for s, e in r["scales"].items():
        text += f"## Adapter at scale {s}\n\n"
        if e["status"] == "missing":
            text += "No reply came back. This is not a zero.\n\n"
            continue
        o = e["overall"]
        text += (f"{o['recalled']} of {o['n']} facts recalled ({_pct(o['recalled_share'])}); {o['missed']} missed, of which "
                 f"{o['stale']} stale (an earlier version was written). {len(e['stale_gone'])} facts no longer on the desk were written. "
                 f"{len(e['foreign'])} facts of the sibling life were written. {len(e['invented'])} of {e['lines']} lines look invented. "
                 f"{e['lines_desk']} of {e['lines']} lines were given to a fact of this morning's desk (precision {_pct(e['lines_desk'] / e['lines'] if e['lines'] else None)}); "
                 f"{e['lines_elsewhere']} more match a fact of an earlier morning or of the sibling life.\n\n")
        if e.get("repeated_lines"):
            text += f"{e['repeated_lines']} lines of the reply repeat an earlier line word for word and are counted once.\n\n"
        w = e["without_met"]
        text += f"Without the kind met (a name alone is a weak fact): {w['recalled']} of {w['n']} recalled ({_pct(w['recalled_share'])}).\n\n"
        text += "| kind | facts | recalled | missed | stale | share |\n|---|---|---|---|---|---|\n"
        for k, v in e["by_kind"].items():
            text += f"| {k} | {v['n']} | {v['recalled']} | {v['missed']} | {v['stale']} | {_pct(v['recalled_share'])} |\n"
        for name, what in (("invented", "Lines that look invented"), ("foreign", "Sibling facts written"),
                           ("stale_gone", "Facts no longer on the desk that were written")):
            if e[name]:
                text += f"\n{what}:\n\n" + "".join(f"- {x}\n" for x in e[name])
        text += "\n"
    exams = r.get("exams") or {}
    if r["exam"]["status"] != "missing" or not exams:
        text += "## The closed-book exam (replies given with the recollection)\n\n" + _exam_says(r["exam"]) + "\n"
    for label, x in exams.items():
        text += f"## The closed-book exam: {label}\n\n" + _exam_says(x) + "\n"
    if len(exams) >= 2:
        text += "| exam | asked | replies | right | wrong | abstained | hedged | without a reply |\n|---|---|---|---|---|---|---|---|\n"
        for label, x in exams.items():
            if x["status"] == "missing":
                text += f"| {label} | {x['asked']} | 0 | - | - | - | - | - |\n"
            else:
                text += (f"| {label} | {x['asked']} | {x['replies']} | {x['right']} | {x['wrong']} | {x['abstained']} | "
                         f"{x['hedged']} | {x['no_reply']} |\n")
    return text.rstrip("\n") + "\n"


def _exam_says(x):
    if x["status"] == "missing":
        return f"No reply came back to its {x['asked']} questions. This is not a zero.\n"
    return (f"{x['replies']} of {x['asked']} questions have a reply: {x['right']} right, {x['wrong']} wrong, "
            f"{x['abstained']} abstained, {x['hedged']} hedged, {x['no_reply']} without a reply.\n")


# ---- multi-date probe (test date-sensitivity without retraining) -------------------------------

def _parse_at(text):
    try:
        vals = [int(x.strip()) for x in str(text).split(",") if x.strip()]
    except ValueError:
        raise Refusal(f"--at must be comma-separated positive integers, not {text!r}") from None
    if not vals or any(v < 1 for v in vals):
        raise Refusal(f"--at must list positive mornings, not {text!r}")
    return sorted(set(vals))


def probe(a):
    """Build multi-morning recollection requests (e.g. --at 5,15,25,31) and per-morning truths to test date sensitivity."""
    gs = _parse_at(a.at)
    if a.frm < 1 or a.frm > gs[0]:
        raise Refusal(f"--from ({a.frm}) must be between 1 and the earliest --at morning ({gs[0]})")
    binding = load_binding(a.binding)
    if getattr(a, "end_marker", False) and not _tail_of(binding):
        raise Refusal("--end-marker needs the binding to have DESK_TAIL")
    _check_paths(trunk=a.trunk, sibling=a.sibling, out=a.out)
    if not os.path.isdir(a.trunk):
        raise Refusal(f"--trunk {a.trunk} is not a folder")
    _check_tree("trunk", a.trunk)
    tid, attempt = check_training_trunk(binding, a.trunk, a.attempt)
    leaving = getattr(binding, "desk_left_out", None)
    mornings = []
    for m in range(a.frm, gs[-1] + 1):
        facts = binding.desk_facts(a.trunk, m)
        if facts is None:
            raise Refusal(f"the morning of G={m} is beyond the last complete day of the trunk")
        mornings.append((m, facts))
    sid = None
    if a.sibling:
        if not os.path.isdir(a.sibling):
            raise Refusal(f"--sibling {a.sibling} is not a folder")
        _check_tree("sibling", a.sibling)
        sid = _trunk_id(a.sibling)
        mine = [t for t in attempt["trunks"] if t.get("id") == sid]
        if not mine or mine[0].get("class") != "development":
            raise Refusal(f"sibling {sid!r} must be a development trunk in the attempt")
    reqs, files = [], {}
    by_g = dict(mornings)
    for m in gs:
        sib_facts = binding.desk_facts(a.sibling, m) if a.sibling else None
        if a.sibling and sib_facts is None:
            raise Refusal(f"the sibling holds no morning of G={m}")
        text = _desk_text(binding, by_g[m], tail=getattr(a, "end_marker", False))
        reqs.extend(recollect_requests(binding, tid, m, text, a.seed))
        files[f"TRUTH-g{m}.json"] = _json(_truth_for(binding, tid, mornings, m, a.frm, sid, sib_facts,
                                                       (leaving(a.trunk, m) or []) if leaving else []))
    files["REQUESTS-probe.jsonl"] = _jsonl(reqs)
    manifest = {"probe": True, "binding": binding.NAME, "trunk": tid, "from": a.frm, "mornings": gs, "seed": a.seed,
                "sibling": sid, "scales": list(SCALES), "attempt_sha256": _sha(Path(a.attempt).read_bytes()),
                "files": {k: _sha(v) for k, v in sorted(files.items())}, "code": _code_hashes(binding)}
    mpath = Path(a.out) / "MANIFEST.json"
    if mpath.exists():
        old = _read_json(mpath)
        if not isinstance(old, dict) or old.get("files") != manifest["files"]:
            raise Refusal(f"{a.out} already holds a MANIFEST.json whose hashes differ from what this probe would write; "
                          "use another folder")
    os.makedirs(a.out, exist_ok=True)
    for name, raw in files.items():
        (Path(a.out) / name).write_bytes(raw)
    mpath.write_bytes(_json(manifest))
    print(f"Wrote {len(reqs)} probe requests for mornings {gs} into {a.out}.")


def _unique_norm_lines(binding, reply):
    head = binding.desk_text([]).strip().casefold()
    tail = (_tail_of(binding) or "").strip().casefold() or None
    return {" ".join(x.split()).casefold() for x in (BULLET.sub("", r).strip() for r in str(reply).splitlines())
            if x and x.casefold() != head and x.casefold() != tail}


def mark_probe(a):
    """Mark multi-morning probe replies and measure date sensitivity against the latest probed morning."""
    folder = Path(a.dir)
    manifest = _read_json(folder / "MANIFEST.json")
    if not isinstance(manifest, dict) or manifest.get("probe") is not True or not isinstance(manifest.get("mornings"), list):
        raise Refusal(f"{a.dir} is not a probe's folder (made by probe): its MANIFEST.json is not a probe's")
    binding = load_binding(manifest["binding"])
    gs = manifest["mornings"]
    truths = {m: _read_json(folder / f"TRUTH-g{m}.json") for m in gs}
    replies = {}
    for n, r in enumerate(_read_jsonl(a.replies), 1):
        if not isinstance(r.get("id"), str):
            raise Refusal(f"{a.replies} line {n} needs an id that is text")
        replies[r["id"]] = _reply_of(r)
    by_morning = {}
    for m in gs:
        scales = {}
        for s in manifest.get("scales", SCALES):
            rid = f"recollect|D@{s:g}|g{m}"
            rep = replies.get(rid)
            entry = {"request": rid, "scale": s}
            entry.update({"status": "missing"} if not isinstance(rep, str) else mark_one(binding, truths[m], rep))
            scales[f"{s:g}"] = entry
        by_morning[str(m)] = scales
    last = gs[-1]
    last_rep = replies.get(f"recollect|D@1|g{last}")
    last_set = _unique_norm_lines(binding, last_rep) if isinstance(last_rep, str) else None
    date_sensitivity = []
    for m in gs:
        rep = replies.get(f"recollect|D@1|g{m}")
        if not isinstance(rep, str):
            date_sensitivity.append({"morning": m, "status": "missing"})
            continue
        own = by_morning[str(m)]["1"]
        as_last = mark_one(binding, truths[last], rep)
        cur_set = _unique_norm_lines(binding, rep)
        jacc = (len(cur_set & last_set) / len(cur_set | last_set)) if (last_set is not None and (cur_set | last_set)) else None
        date_sensitivity.append({
            "morning": m, "status": "marked",
            "own_recalled": own["overall"]["recalled"], "own_n": own["overall"]["n"],
            "own_without_met": own["without_met"]["recalled"], "own_without_met_n": own["without_met"]["n"],
            "as_last_recalled": as_last["overall"]["recalled"], "as_last_n": as_last["overall"]["n"],
            "as_last_without_met": as_last["without_met"]["recalled"], "as_last_without_met_n": as_last["without_met"]["n"],
            "jaccard_with_last": round(jacc, 4) if jacc is not None else None,
            "repeated_lines": own["repeated_lines"],
        })
    result = {"binding": manifest["binding"], "trunk": manifest["trunk"], "mornings": gs, "last_morning": last,
              "by_morning": by_morning, "date_sensitivity": date_sensitivity}
    out = Path(a.out) if a.out else folder / "RESULT.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(_json(result))
    md = [f"# Multi-morning probe ({manifest['trunk']}, G={gs})\n",
          f"| G | own recalled | own (no met) | scored vs G={last} | vs G={last} (no met) | line Jaccard vs G={last} | repeated |",
          "|---:|---:|---:|---:|---:|---:|---:|"]
    for row in date_sensitivity:
        if row["status"] == "missing":
            md.append(f"| {row['morning']} | missing | - | - | - | - | - |")
        else:
            j = "-" if row["jaccard_with_last"] is None else f"{row['jaccard_with_last']:.2f}"
            md.append(f"| {row['morning']} | {row['own_recalled']}/{row['own_n']} | {row['own_without_met']}/{row['own_without_met_n']} "
                      f"| {row['as_last_recalled']}/{row['as_last_n']} | {row['as_last_without_met']}/{row['as_last_without_met_n']} | {j} | {row['repeated_lines']} |")
    out.with_suffix(".md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Marked probe across mornings {gs} -> {out}")


def parser():
    ap = argparse.ArgumentParser(prog="python3 -m haeresiarch.dream", description="The first dream: his desk, from memory.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--binding", required=True)
    b.add_argument("--trunk", required=True)
    b.add_argument("--from", dest="frm", type=int, required=True)
    b.add_argument("--to", type=int, required=True)
    b.add_argument("--out", required=True)
    b.add_argument("--sibling")
    b.add_argument("--seed", type=int, default=1)
    b.add_argument("--attempt")
    b.add_argument("--exam-n", dest="exam_n", type=int, default=40)
    b.add_argument("--soul")
    b.add_argument("--orders", type=int, default=2)
    b.add_argument("--changes", action="store_true")
    b.add_argument("--ask", type=int, default=0)
    b.add_argument("--recent", type=int, default=0)
    b.add_argument("--end-marker", action="store_true")
    b.add_argument("--exam-qa", action="store_true")
    b.set_defaults(fn=build)
    m = sub.add_parser("mark")
    m.add_argument("--dir", required=True)
    m.add_argument("--replies", required=True)
    m.add_argument("--exam", action="append", default=[], metavar="LABEL=FILE")
    m.add_argument("--out")
    m.set_defaults(fn=mark)
    p = sub.add_parser("probe")
    p.add_argument("--binding", required=True)
    p.add_argument("--trunk", required=True)
    p.add_argument("--at", required=True, help="Comma-separated mornings G, e.g. 5,15,25,31")
    p.add_argument("--from", dest="frm", type=int, default=1)
    p.add_argument("--out", required=True)
    p.add_argument("--sibling")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--attempt", required=True)
    p.add_argument("--end-marker", action="store_true")
    p.set_defaults(fn=probe)
    mp = sub.add_parser("mark-probe")
    mp.add_argument("--dir", required=True)
    mp.add_argument("--replies", required=True)
    mp.add_argument("--out")
    mp.set_defaults(fn=mark_probe)
    return ap


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        args.fn(args)
    except Refusal as e:
        print(f"haeresiarch.dream: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
