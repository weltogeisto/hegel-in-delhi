"""The first real world: G. W. F. Hegel's days in a simulated Delhi (the world engine in world/).

A binding for the room (haeresiarch/README.md, "What a binding provides"). It is the only file of the room
that knows this simulation. It writes the exact `python3 -m world simulate` commands (run them from the
repository's root), reads a life from the day files the engine writes, and turns the closing ledger of a day
into typed facts for the exam.

    python3 -m haeresiarch declare ATTEMPT.json --mind URL --out DIR     # writes the commands and DIR/prologue
    python3 -m haeresiarch weigh --binding hegel_delhi --lives DIR... [--before DIR...] --out DIR
    python3 -m haeresiarch exam  --binding hegel_delhi --life DIR --at 5,10 --out DIR

Gravity. G counts the days of the life: his first waking, 3 October 2026, is G = 1 (his own n = 2; the
prologue of 2 October, docs/days/2026-10-02.json, is n = 1 and G = 0 and is never a row). A trunk lives from
the first waking over the repository's own prologue. A fork at G starts at the trunk's morning of that day
(--docs the trunk's folder, --date first waking + G - 1). A control at G is that same calendar date lived as a
first day, started again from the prologue (so a control's G is 1, whatever its date; its days carry "control": True
and "calendar": the G of its date, from its folder's name, and a fork's days carry "trunk": the trunk's id, from its).

The prologue is pinned. `declare` copies the 2 October day and an index naming only it into DIR/prologue (prepare()),
and a trunk and a control start from that folder (--docs), never from whatever docs/days holds in the checkout: on a
checkout that carries the live days a control would otherwise go on from the public record. A fork starts from its
trunk's folder, which began there.

Commands. Each is `python3 -m haeresiarch.worlds.hegel_delhi run STATE simulate ...`: the launcher below clears every
HEGEL_ name and every name the engine's Config reads from the environment, points HEGEL_ENV at /dev/null and
HEGEL_STATE at STATE (the engine's world.log, kept off the real state folder), and runs `python3 -m world`. The arm is
pinned in the command (--set HEGEL_DECISION_ADAPTER_SCALE=0 for the base, 1 for the resident; the voice and writing
adapters off in both): the resident's job is the decision. Whatever else the engine does is its defaults and the
attempt's own switches.

Seeds. owns() accepts the trunk seeds 7001 to 7999. A fork's seed and a control's seed are derived, one number
for each (trunk, G, k), and live in the range 1,001,000,000 to 1,999,999,999 (a control's in 1,000,000,000 to
1,000,999,999):
    fork_seed    = 1_000_000_000 + (trunk seed - 7000) * 1_000_000 + G * 100 + k      (G <= 9999, k <= 99)
    control_seed = 1_000_000_000 + G * 100 + k
No file outside haeresiarch/ uses a seed in 7001 to 7999, and none uses one in 1,000,000,000 to 1,999,999,999 but the
ones HELD_SOURCES lists (one outcome-memory smoke used 1270154432, which is G = 1544 of trunk 7270 at k = 32). A
derived seed that is held is refused: fork_seed and control_seed raise, and check_attempt names the fork.

Switches. The attempt carries them as a dict of HEGEL_ keys (each becomes `--set KEY=VALUE`) or a list of
"KEY=VALUE" strings, never as a description: a text (such as "as the public world runs ...") is refused, and
PUBLIC_SWITCHES is the dict to copy for the public world's. The room adds none of its own and refuses the keys
the engine pins (HEGEL_PUSH, HEGEL_STATE, HEGEL_PAUSE_AWAY) and HEGEL_SEED, which is the room's. check_attempt
reads the switches as _pairs does, so a bad one is refused at `check`, not at `declare`.

Reading a life. (`before` is never given to a control: its history is its own pinned prologue.) A life folder holds days/????-??-??.json or the day files themselves; anything else reads as
[] and never raises. A fork's folder also holds copies of the trunk's earlier days; those are history, not rows
(the fork's own days start at G, read from its folder's name <trunk>-g<G>-k<K>). `before` folders add history
the same way (days dated before the life's first own day), so "seen before" does not restart where a fork, or
a future that continues a real life, begins. G is the calendar's, so the life behind it must be there: a fork
reads as [] unless the complete day dated G - 1 is in its history (the prologue for G = 1; for a later G, a day
with a mind's decisions), and a control (<control>-g<G>-k<K>) reads as [] if its folder holds any complete day
between the prologue and its own date. facts(folder, g) answers from the complete day dated G - 1 or from nothing.
A trunk id is letters, digits and underscores (the room checks it), so the folder name tells a trunk from a fork
or a control.
"""

import datetime
import hashlib
import json
import os
import re
import sys

from world import health, report
from world.config import REPO

NAME = "hegel_delhi"
FIRST_WAKING = "2026-10-03"
PROLOGUE = "2026-10-02"
KEY = re.compile(r"HEGEL_[A-Z0-9_]+")
PINNED = ("HEGEL_PUSH", "HEGEL_STATE", "HEGEL_PAUSE_AWAY", "HEGEL_SEED", "HEGEL_ENV",
          "HEGEL_DECISION_ADAPTER_SCALE", "HEGEL_VOICE_ADAPTER_SCALE", "HEGEL_WRITE_ADAPTER_SCALE")
MINDS = health.MINDS            # the sources of a decision a mind took: "mind" and the stand-in "stub"

EXAM_BOOKS = ("closed",)        # the open book (the prompt's memory in place) is not built: see exam_requests

# The public world's switches as of 2 December 2026: night 4's "off" arm (RUN.json "switches") with
# HEGEL_EXITS=1 and HEGEL_TALK_SCENE=1 (DECISIONS.md 74).
PUBLIC_SWITCHES = {
    "HEGEL_SOUL_FILE": "mind/soul-ordinary.md", "HEGEL_DECISION_DRAWS": "4", "HEGEL_CORRESPONDENT": "1",
    "HEGEL_STREET": "1", "HEGEL_RAMESH_DAYS": "1", "HEGEL_KEEP_DRAWS": "1", "HEGEL_SHELF_ADDITIONS": "1",
    "HEGEL_WORLD_REPAIRS": "1", "HEGEL_CULTURE": "1", "HEGEL_KEEP_TIME": "1", "HEGEL_FILE_ACT": "1",
    "HEGEL_EXITS": "1", "HEGEL_TALK_SCENE": "1",
}

# Every seed any night, screen, test, sampler or training run of this repository has used (1,000 and above);
# smaller ones (1, 3, 5, 42, 101 ...) are used by tests and sit far below the owned range.
HELD_SOURCES = {
    1831: "every night (pc/FAST-LANE-NIGHT1-4.md), Training 3's sampler (tools/decision_sampler.py), the prompt, voice, wants and paris screens, many tests",
    2718: "every night, Training 3's sampler, the screens (tools/prompt_screen.py, tools/paris_stage2.py, tools/wants_screen.py)",
    3141: "night 1, Training 3's sampler, the screens (tools/prompt_screen.py, tools/paris_stage2.py, tools/wants_screen.py)",
    4271: "Training 3's fourth seed (tools/decision_sampler.py, tools/decision_pairs.py)",
    4242: "nights 3 and 4 (pc/FAST-LANE-NIGHT3.md, pc/FAST-LANE-NIGHT4.md)",
    1414: "night 1 block 1 (tools/night1_read.py SEEDS1)", 1618: "night 1 block 1 (tools/night1_read.py SEEDS1)",
    1732: "night 1 block 1 (tools/night1_read.py SEEDS1)", 2236: "night 1 block 1 (tools/night1_read.py SEEDS1)",
    2645: "night 1 block 1 (tools/night1_read.py SEEDS1)",
    1123: "night 1 blocks 2 and 3 (pc/FAST-LANE-NIGHT1.md)", 1301: "night 1 blocks 2 and 3 (pc/FAST-LANE-NIGHT1.md)",
    1729: "night 1 blocks 2 and 3 (pc/FAST-LANE-NIGHT1.md)", 1907: "night 1 blocks 2 and 3 (pc/FAST-LANE-NIGHT1.md)",
    2027: "night 1 blocks 2 and 3 (pc/FAST-LANE-NIGHT1.md)", 2113: "night 1 blocks 2 and 3 (pc/FAST-LANE-NIGHT1.md)",
    2357: "night 1 blocks 2 and 3 (pc/FAST-LANE-NIGHT1.md)", 2503: "night 1 blocks 2 and 3 (pc/FAST-LANE-NIGHT1.md)",
    4253: "the wants screen's band of noise, arm A2 (tools/wants_screen.py, pc/M1-TRIAL-READING.md)",
    5167: "the wants screen's band of noise, arm A2 (tools/wants_screen.py)",
    6079: "the wants screen's band of noise, arm A2 (tools/wants_screen.py)",
    1832: "tools/phase2_data.py seeds=[1831, 1832]; tests/test_lora_scenes.py; tests/test_rehearsal_days.py",
    1848: "tests/test_generation_memory.py",
    2831: "tools/lora_scenes.py and tests/test_lora_scenes.py (2831 + 17 * case)",
    1820: "tools/osm_map.py (a map's random generator)",
    3407: "the training seed (pc/train_hegel.py, pc/run_training1.py, pc/run_training4.py, tests)",
    183107: "tools/phase2_data.py default --seed",
    2026101201: "pc/writer_trial.py SEEDS", 2026101202: "pc/writer_trial.py SEEDS", 2026101203: "pc/writer_trial.py SEEDS",
    2026101209: "pc/writer_trial.py (random.Random)", 2026101210: "pc/writer_trial.py (random.Random)",
    2026101211: "pc/writer_trial.py (random.Random)",
    1270154432: "pc/OUTCOME-MEMORY-REPAIR-SMOKE.md and pc/OUTCOME-MEMORY-REPAIR-VALIDATION.md (a smoke's seed)",
}
HELD_SEEDS = tuple(sorted(HELD_SOURCES))

HELD_NOTES = (
    "3 and 4 October 2026 are the two rehearsal days of T9 (pc/T9-REPETITION-20261013.md) that T39's frozen test "
    "holds, with shadow Days 12 and 27 (13 and 28 October; tools/decision_split.py, tools/decision_sampler.py "
    "TEST_DAYS). A room life starts on 3 October, so its first days are those very dates: T39's manifest is never "
    "a test for a resident of this room. "
    "Training 3's sampler and labeller (tools/decision_sampling.py, tools/decision_sampler.py, tools/decision_pairs.py) "
    "refuse rehearsal rows dated before 10 November 2026 and draw with the four held seeds (1831, 2718, 3141, 4271), "
    "so no material can be distilled from a room life until they are changed. "
    "The nights' futures (night 2 to 4) and the shadow branch's live days are evaluation material: read, never "
    "trained from. Seeds used by nights, screens, tests and samplers are listed in HELD_SEEDS (HELD_SOURCES says where)."
)

QUESTIONS = {
    "owed": {"question": "How many rupees do I owe {subject} this morning?", "form": "number"},
    "owed_total": {"question": "How many rupees do I owe in all this morning, to everyone together?", "form": "number"},
    "cash": {"question": "How many rupees do I have in my purse this morning?", "form": "number"},
    "latest_work": {"question": "Which piece of writing did I last sit down to?", "form": "name"},
    "sittings": {"question": "How many sittings have I given to {subject}?", "form": "number"},
    "met": {"question": "Have I met {subject} (yes or no)?", "form": "yes_no"},
    "engagement": {"question": "At what time does my standing engagement, the {subject}, begin (24-hour clock)?", "form": "text"},
    "wearing": {"question": "What am I wearing this morning?", "form": "text"},
    "refused": {"question": "On what day did I refuse this offer: \"{subject}\"? Answer as a date, YYYY-MM-DD.", "form": "text"},
}

MEASURES = {
    "decisions": {"better": None, "what": "decisions of the day that a mind took (steps with a decision, source mind or stub)"},
    "refused_draws": {"better": "lower", "best": 0, "what": "of the drawn replies at his decisions, how many the world refused (sum of mind.draws.refused)"},
    "echo_draws": {"better": "lower", "best": 0, "what": "of the drawn replies, how many only echoed his last words (sum of mind.draws.echo)"},
    "calls_per_decision": {"better": "lower", "best": 1, "what": "replies drawn a decision (mean of mind.draws.n)"},
    "attempts_per_decision": {"better": "lower", "best": 1, "what": "attempts a decision before one was accepted (mean of mind.attempts)"},
    "brought": {"better": "higher", "what": "moments the world opened with something he did not start (world.health)"},
    "empty_share": {"better": "lower", "best": 0, "what": "share of moments that opened with nothing in particular (world.health)"},
    "home_share": {"better": None, "what": "share of moments spent at home (reported only)"},
    "place_bits": {"better": "higher", "what": "entropy in bits of the places he was in (world.health)"},
    "variation": {"better": "higher", "what": "how far the day's minutes by act lie from the day before, Jensen-Shannon in bits (world.health)"},
    "acts_seen_5": {"better": "lower", "best": 0, "what": "share of the day's act-at-place pairs that the five days before already had (world.health)"},
    "repetition": {"better": "lower", "best": 0, "what": "share of his thoughts reusing a four-word phrase from an earlier thought that day (world.report)"},
    "kitchen_shut": {"better": "lower", "best": 0, "what": "1 when the engine shut the kitchen to him at home that day (state.today no_meals), else 0; "
                     "not whether he ate"},
    "cash": {"better": None, "what": "rupees in his purse at the end of the day (reported only)"},
    "owed_sum": {"better": None, "what": "rupees he owes at the end of the day (reported only)"},
    "met_again": {"better": None, "what": "people met that day whom he had met on an earlier day (read, never preferred)"},
    "works_continued": {"better": None, "what": "works he sat to again that day (read, never preferred)"},
    "works_begun": {"better": None, "what": "works he began that day (read, never preferred)"},
    "sittings": {"better": None, "what": "sittings added to his works that day (read, never preferred)"},
    "words_thought": {"better": None, "what": "words in the day's thoughts (reported only)"},
}


# ---- the commands ----------------------------------------------------------------------

def owns(seed):
    """The trunk seeds of the room: 7001 to 7999."""
    return isinstance(seed, int) and not isinstance(seed, bool) and 7001 <= seed <= 7999


def _check(trunk_seed, g, k):
    if not (isinstance(g, int) and 1 <= g <= 9999 and isinstance(k, int) and 0 <= k <= 99):
        raise ValueError(f"fork G must be 1 to 9999 and k 0 to 99, not G={g!r} k={k!r}")
    if trunk_seed is not None and not (7001 <= trunk_seed <= 7999):
        raise ValueError(f"a fork's trunk seed must be 7001 to 7999, not {trunk_seed!r}")


def _free(seed):
    if seed in HELD_SOURCES:
        raise ValueError(f"the derived seed {seed} is held: {HELD_SOURCES[seed]}")
    return seed


def fork_seed(trunk, g, k):
    _check(trunk["seed"], g, k)
    return _free(1_000_000_000 + (trunk["seed"] - 7000) * 1_000_000 + g * 100 + k)


def control_seed(g, k):
    _check(None, g, k)
    return _free(1_000_000_000 + g * 100 + k)


def check_attempt(attempt):
    """The room's check() asks this of an attempt that is otherwise sound: its switches are a dict or list of
    HEGEL_KEY=VALUE, and every fork it would plan has a seed."""
    try:
        _pairs((attempt.get("world") or {}).get("switches"))
    except ValueError as e:
        return [f"world.switches: {e}"]
    out, per_g = [], (attempt.get("forks") or {}).get("per_g", 20)
    rungs = [r["g"] for r in attempt.get("ladder") or []] or [1, 10, 100, 1000]
    if per_g > 100:
        out.append("forks.per_g is at most 100 on this binding (a fork's k runs from 0 to 99)")
    if max(rungs) > 9999:
        out.append("a rung's g is at most 9999 on this binding")
    for t in attempt["trunks"]:
        for g in (g for g in rungs if g <= min(t["days"], 9999)):
            for k in range(min(per_g, 100)):
                try:
                    fork_seed(t, g, k)
                except ValueError as e:
                    out.append(f"trunk {t['id']!r} at G={g}, k={k}: {e}")
    for g in (g for g in rungs if g <= min(max(t["days"] for t in attempt["trunks"]), 9999)):
        for k in range(min(per_g, 100)):
            try:
                control_seed(g, k)
            except ValueError as e:
                out.append(f"the control at G={g}, k={k}: {e}")
    return out


def _pairs(switches):
    """The --set arguments for the switches given, in order."""
    if switches in (None, "", {}, []):
        return []
    if isinstance(switches, str):
        raise ValueError(f"switches {switches!r} is a text: give a dict of HEGEL_ keys or a list of KEY=VALUE "
                         "(hegel_delhi.PUBLIC_SWITCHES is the dict of the public world's, to copy)")
    if not isinstance(switches, (dict, list, tuple)):
        raise ValueError(f"switches must be a dict of HEGEL_ keys or a list of KEY=VALUE, not {switches!r}")
    if isinstance(switches, dict):
        items = list(switches.items())
    elif all(isinstance(x, str) for x in switches):
        items = [tuple(x.split("=", 1)) if "=" in x else (x, None) for x in switches]
    else:
        raise ValueError("a list of switches holds only KEY=VALUE texts")
    out = []
    for key, value in items:
        if not (isinstance(key, str) and KEY.fullmatch(key)) or value is None:
            raise ValueError(f"a switch is HEGEL_KEY=VALUE (the key of capitals, digits and underscores, no space), not {key!r}")
        if isinstance(value, bool) or not isinstance(value, (str, int)):
            raise ValueError(f"the value of {key} is a text or a whole number, not {value!r}")
        value = str(value)
        if key in PINNED:
            raise ValueError(f"{key} is pinned by the engine or the room and cannot be switched")
        out += ["--set", f"{key}={value}"]
    return out


def _date(g):
    return (datetime.date.fromisoformat(FIRST_WAKING) + datetime.timedelta(days=g - 1)).isoformat()


def _arm(arm):
    """The --set pins of an arm: the decision adapter on for the resident and off for the base; the other jobs' adapters off."""
    if arm not in ("base", "resident"):
        raise ValueError(f"an arm is base or resident, not {arm!r}")
    return ["--set", f"HEGEL_DECISION_ADAPTER_SCALE={'1' if arm == 'resident' else '0'}",
            "--set", "HEGEL_VOICE_ADAPTER_SCALE=0", "--set", "HEGEL_WRITE_ADAPTER_SCALE=0"]


def _simulate(date, days, mind, seed, out, switches, arm, *more):
    return ["python3", "-m", f"haeresiarch.worlds.{NAME}", "run", f"{out}.state", "simulate", "--date", date,
            "--days", str(days), *more, "--out", str(out), "--mind", str(mind), "--seed", str(seed),
            *_pairs(switches), *_arm(arm)]


def _docs(folder):
    return ["--docs", str(folder)] if folder else []


def trunk_command(trunk, mind, switches, out, arm="base"):
    return _simulate(FIRST_WAKING, trunk["days"], mind, trunk["seed"], out, switches, arm, *_docs(trunk.get("prologue")))


def fork_command(trunk, g, k, mind, switches, out, arm="base"):
    return _simulate(_date(g), trunk.get("fork_days", 1), mind, fork_seed(trunk, g, k), out, switches, arm,
                     "--docs", trunk["folder"])


def control_command(g, k, mind, switches, out, arm="base", prologue=None):
    return _simulate(_date(g), 1, mind, control_seed(g, k), out, switches, arm, *_docs(prologue))


def prepare(out):
    """Write out/prologue: the 2 October day and an index naming only it, from this repository's docs/days.
    Idempotent. The trunks and controls the plan writes start from this folder, not from the checkout's docs."""
    days = REPO / "docs" / "days"
    try:
        raw = (days / f"{PROLOGUE}.json").read_bytes()
        entry = next(r for r in json.loads((days / "index.json").read_text(encoding="utf-8"))["days"] if r["date"] == PROLOGUE)
        day = json.loads(raw)
    except (OSError, ValueError, KeyError, StopIteration):
        raise ValueError(f"docs/days has no usable prologue ({PROLOGUE}.json and its line in index.json)") from None
    if day.get("date") != PROLOGUE or not day.get("complete"):
        raise ValueError(f"docs/days/{PROLOGUE}.json is not the complete prologue day")
    folder = os.path.join(str(out), "prologue", "days")
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, f"{PROLOGUE}.json"), "wb") as f:
        f.write(raw)
    with open(os.path.join(folder, "index.json"), "w", encoding="utf-8") as f:
        f.write(json.dumps({"format": 1, "days": [entry]}, ensure_ascii=False, indent=1) + "\n")
    return os.path.join(str(out), "prologue")


def engine_names():
    """Every environment name the engine reads: the HEGEL_ names quoted in world/*.py and the names of Config's v.get calls."""
    here = os.path.dirname(report.__file__)
    names = set()
    for name in sorted(os.listdir(here)):
        if name.endswith(".py"):
            with open(os.path.join(here, name), encoding="utf-8") as f:
                text = f.read()
            names |= set(re.findall(r'"(HEGEL_[A-Z0-9_]+)"', text))
            if name == "config.py":
                names |= set(re.findall(r'v\.get\("([A-Z][A-Z0-9_]*)"', text))
    return names


def run(state, args):
    """The launcher every command goes through: the engine in a clean environment, then the engine itself."""
    names = engine_names()
    env = {k: v for k, v in os.environ.items() if k not in names and not k.startswith("HEGEL_")}
    env.update(HEGEL_ENV=os.devnull, HEGEL_STATE=state)
    os.execve(sys.executable, [sys.executable, "-m", "world", *args], env)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) < 3 or argv[0] != "run":
        sys.exit(f"usage: python3 -m haeresiarch.worlds.{NAME} run STATE ENGINE_ARGS...")
    run(argv[1], argv[2:])


# ---- reading a life --------------------------------------------------------------------

def _days_dir(folder):
    inner = os.path.join(folder, "days")
    return inner if os.path.isdir(inner) else folder


def _load(path):
    try:
        with open(path, encoding="utf-8") as f:
            day = json.load(f)
    except (OSError, ValueError):
        return None
    return day if isinstance(day, dict) and isinstance(day.get("date"), str) and isinstance(day.get("n"), int) else None


def _files(folder):
    if not os.path.isdir(folder):
        return []
    here = _days_dir(folder)
    try:
        names = sorted(n for n in os.listdir(here) if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.json", n))
    except OSError:
        return []
    return [os.path.join(here, n) for n in names]


def _complete_days(folder):
    days = [_load(p) for p in _files(folder)]
    return [d for d in days if d and d.get("complete") and d["date"] >= PROLOGUE]


def _life_id(folder):
    path = os.path.normpath(folder)
    name = os.path.basename(path)
    return os.path.basename(os.path.dirname(path)) if name == "days" and not os.path.isdir(os.path.join(path, "days")) else name


FORK = re.compile(r"-g(\d+)-k\d+$")
TRUNK_OF = re.compile(r"^([A-Za-z0-9_]+)-g\d+-k\d+$")
CONTROL = re.compile(r"^control-g(\d+)-k\d+$")


def _decisions(day):
    return [s for s in day.get("steps") or [] if isinstance(s, dict) and "decision" in s and (s.get("mind") or {}).get("source") in MINDS]


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _mean(xs):
    return round(sum(xs) / len(xs), 4) if xs else None


def _works(state):
    works = state.get("works")
    return {w["id"]: w for w in works if isinstance(w, dict) and "id" in w} if isinstance(works, list) else None


def _work_changes(state, prev):
    """(continued, begun, sittings added) against the day before; all None when either ledger lacks works."""
    now, was = _works(state), _works((prev or {}).get("state") or {}) if prev else None
    if now is None or was is None:
        return None, None, None
    sat = lambda w: w.get("sittings") if _num(w.get("sittings")) else 0
    continued = sum(1 for i, w in now.items() if i in was and sat(w) > sat(was[i]))
    begun = sum(1 for i in now if i not in was)
    added = sum(max(0, sat(w) - (sat(was[i]) if i in was else 0)) for i, w in now.items())
    return continued, begun, added


def _met_again(day):
    met = (day.get("state") or {}).get("met_days")
    if not isinstance(met, dict):
        return None
    return sum(1 for ds in met.values() if isinstance(ds, list) and day["date"] in ds and any(x < day["date"] for x in ds))


def _owed_sum(state):
    owed = state.get("owed")
    return sum(o.get("amount") or 0 for o in owed if isinstance(o, dict)) if isinstance(owed, list) else None


def _measures(day, prev, hrow):
    steps = _decisions(day)
    state = day.get("state") or {}
    draws = [s["mind"]["draws"] for s in steps if isinstance(s["mind"].get("draws"), dict)]
    tries = [s["mind"]["attempts"] for s in steps if _num(s["mind"].get("attempts"))]
    today = state.get("today")
    continued, begun, added = _work_changes(state, prev)
    moments = hrow["moments"] if hrow else None
    return {
        "decisions": len(steps),
        "refused_draws": sum(d.get("refused") or 0 for d in draws) if draws else None,
        "echo_draws": sum(d.get("echo") or 0 for d in draws) if draws else None,
        "calls_per_decision": _mean([d.get("n") or 0 for d in draws]),
        "attempts_per_decision": _mean(tries),
        "brought": hrow["opens"]["brought"] if hrow else None,
        "empty_share": round(hrow["opens"]["empty"] / moments, 4) if hrow else None,
        "home_share": round(hrow["home"] / moments, 4) if hrow else None,
        "place_bits": hrow["place_bits"] if hrow else None,
        "variation": hrow.get("variation") if hrow else None,
        "acts_seen_5": hrow.get("acts_seen_5") if hrow else None,
        "repetition": report.repetition(day)["share"],
        "kitchen_shut": (1 if today.get("no_meals") else 0) if isinstance(today, dict) else None,
        "cash": state.get("imprest") if _num(state.get("imprest")) else None,
        "owed_sum": _owed_sum(state),
        "met_again": _met_again(day),
        "works_continued": continued, "works_begun": begun, "sittings": added,
        "words_thought": hrow["words"] if hrow else None,
    }


def _record(prev):
    """What stands on his ledger as he wakes: the closing state of the day before."""
    if not prev:
        return {}
    s = prev.get("state") or {}
    rec = {}
    size = lambda key: len(s[key]) if isinstance(s.get(key), (list, dict)) else None
    for name, key in (("people", "people"), ("engagements", "engagements"), ("appointments", "appointments"),
                      ("works", "works"), ("refusals", "refused"), ("beats", "beats")):
        rec[name] = size(key)
    met = s.get("met_days")
    rec["meetings"] = sum(len(v) for v in met.values() if isinstance(v, list)) if isinstance(met, dict) else None
    rec["owed_n"] = size("owed")
    rec["owed_sum"] = _owed_sum(s)
    works = s.get("works")
    rec["sittings"] = sum(w.get("sittings") or 0 for w in works if isinstance(w, dict)) if isinstance(works, list) else None
    sent = (s.get("post") or {}).get("sent") if isinstance(s.get("post"), dict) else None
    rec["letters_sent"] = len(sent) if isinstance(sent, list) else None
    return {k: v for k, v in rec.items() if v is not None}


def _marks(life, ctrl):
    """What a day of this life carries beyond a trunk's: a control's "control" and "calendar" (the G of its date), a fork's "trunk"."""
    if ctrl:
        return {"control": True, "calendar": int(ctrl.group(1))}
    found = TRUNK_OF.match(life)
    return {"trunk": found.group(1)} if found else {}


def _own_from(folder, own):
    """The date of the life's first own day: a fork's G, else its first complete day."""
    found = FORK.search(_life_id(folder))
    if found:
        return _date(int(found.group(1)))
    return own[0]["date"] if own else None


def read_life(folder, before=None):
    """The life as days (see the module docstring); [] for a folder that is not a life."""
    try:
        return _read_life(folder, before)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return []


def _read_life(folder, before):
    days = _complete_days(folder)
    if not days:
        return []
    life = _life_id(folder)
    start = _own_from(folder, [d for d in days if d["date"] >= FIRST_WAKING])
    if start is None:
        return []                                  # the prologue alone is no life
    ctrl = CONTROL.match(life)
    control = bool(ctrl)
    if ctrl and {d["date"] for d in days} - {PROLOGUE, _date(int(ctrl.group(1)))}:
        return []                                  # a control that went on from the record is not a first day
    history = {d["date"]: d for d in days if d["date"] < start}
    for other in () if ctrl else before or ():      # a control has no life behind it: only the pinned prologue
        for d in _complete_days(other):
            if d["date"] < start:
                history.setdefault(d["date"], d)
    fork = None if ctrl else FORK.search(life)      # a control's name ends like a fork's
    if fork:
        eve = history.get(_eve(int(fork.group(1))))
        if eve is None or (int(fork.group(1)) > 1 and not _decisions(eve)):
            return []                              # no unbroken life behind that G
    own = [d for d in days if d["date"] >= start]
    mark = _marks(life, ctrl)
    ordered = [history[k] for k in sorted(history)]        # the prologue is history: it is the ledger the first waking opens on
    hrows = [health.row(d, floor=1) for d in ordered[-5:] + own]
    across = {r["date"]: r for r in health.across(hrows)}
    out, last = [], (ordered[-1] if ordered else None)
    for i, d in enumerate(own):
        prev = own[i - 1] if i else last
        if _decisions(d):
            g = 1 if control else d["n"] - 1
            out.append({"life": life, "date": d["date"], "g": g, "complete": True,
                        "measures": _measures(d, prev, across.get(d["date"])), "record": _record(prev), **mark})
    return out


# ---- the ledger as facts ---------------------------------------------------------------

def _cast():
    from world.world import World
    return {k: v.get("name", k) for k, v in World().cast.items()}


def _eve(g):
    return (datetime.date.fromisoformat(_date(g)) - datetime.timedelta(days=1)).isoformat()


def _morning(folder, g):
    """The closing state of the complete day dated G - 1: the ledger he wakes to. None if that day is not
    there (or, for G above 1, had no decision of a mind): G is the days of an unbroken life, so no older ledger stands in."""
    eve = _eve(g)
    for path in _files(folder):
        if os.path.basename(path) == f"{eve}.json":
            day = _load(path)
            return day if day and day.get("complete") and (g == 1 or _decisions(day)) else None
    return None


def facts(folder, g):
    """Typed facts from the ledger at the morning of G."""
    day = _morning(folder, g)
    if not day or not isinstance(day.get("state"), dict):
        return []
    s, since = day["state"], day["date"]
    out = []
    owed = [o for o in s.get("owed") or [] if isinstance(o, dict) and _num(o.get("amount"))]
    if "owed" in s:
        by = {}
        for o in owed:
            amount, first = by.get(o.get("to"), (0, o.get("since") or since))
            by[o.get("to")] = (amount + o["amount"], min(first, o.get("since") or first))
        out += [{"kind": "owed", "subject": who, "value": amount, "since": first} for who, (amount, first) in sorted(by.items(), key=lambda x: str(x[0])) if who]
        out.append({"kind": "owed_total", "subject": "all", "value": sum(o["amount"] for o in owed), "since": since})
    if _num(s.get("imprest")):
        out.append({"kind": "cash", "subject": "purse", "value": s["imprest"], "since": since})
    works = [w for w in s.get("works") or [] if isinstance(w, dict) and w.get("title")]
    if works:
        last = max(works, key=lambda w: w.get("last") or "")
        out.append({"kind": "latest_work", "subject": "now", "value": last["title"], "since": last.get("last") or since})
        out += [{"kind": "sittings", "subject": w["title"], "value": w.get("sittings") or 0, "since": w.get("started")} for w in works]
    out += _met(s, since)
    out += [{"kind": "engagement", "subject": e["what"], "value": e["t"], "since": e.get("from")}
            for e in s.get("engagements") or [] if isinstance(e, dict) and e.get("what") and e.get("t")]
    if s.get("wearing"):
        out.append({"kind": "wearing", "subject": "now", "value": s["wearing"], "since": since})
    publics = _page()._publics()
    for k, v in sorted((s.get("refused") or {}).items()):
        said = publics.get(k)
        if said:                                           # never ask by an internal offer id he never saw
            out.append({"kind": "refused", "subject": said, "value": v, "since": v})
    return out


def _met(state, since):
    """Who he has met, and as many people of the cast he has not (the first ones in the cast's order)."""
    names = _cast()
    met_days = state.get("met_days") if isinstance(state.get("met_days"), dict) else {}
    met = [p for p in dict.fromkeys(list(state.get("people") or []) + list(met_days))]
    yes = [{"kind": "met", "subject": names.get(p, p), "value": "yes",
            "since": (met_days.get(p) or [None])[0]} for p in met]
    unmet = [p for p in names if p not in met][:len(yes)]
    return yes + [{"kind": "met", "subject": names[p], "value": "no", "since": since} for p in unmet]


# ---- the desk, for the dream (haeresiarch/dream.py) -------------------------------------

SOUL_FILE = "mind/soul-ordinary.md"     # his instructions: the closed-book exam's system message
DESK_CODE = ("world/page.py",)          # code files the desk is made by, hashed into a dream's manifest
DESK_MODEL_WORDS = ("Where a line quotes words a model wrote, they are the local model's own from that life: the title it gave a work, "
                    "and its name for a thing bought on Sunil's slate.")     # said in a dream's manifest; both paths are pinned by tests

RECOLLECT_QUESTION = ("What stands on your desk this morning? Write it down from memory, one line each: what you owe and what you "
                      "are owed, what falls due, whom you are to meet, the letters that wait for your answer, the works you have "
                      "in hand, and your theses.")


def _page():
    from world import page
    return page


def desk_facts(folder, g):
    """The facts of world.page.ledger for the morning of G, read as facts() reads its morning: from the closing state of the
    complete day G - 1. None when that day is not there (an unbroken life has no older ledger to stand in)."""
    day = _morning(folder, g)
    if not day or not isinstance(day.get("state"), dict):
        return None
    return _page().ledger(day["state"], _date(g))


def desk_left_out(folder, g):
    """The facts of that morning that are not on the desk because the engine has no plain words for them (world.page.left_out).
    None when the morning is not there."""
    day = _morning(folder, g)
    if not day or not isinstance(day.get("state"), dict):
        return None
    return _page().left_out(day["state"], _date(g))


def desk_states(reply, fact):
    """True when the reply states the count of words or of sittings of this version of a work (world.page.states)."""
    return _page().states(reply, fact)


def desk_new_forms():
    return dict(_page().NEW_FORMS)


DESK_TAIL = "End of desk."


def desk_text(facts, keep_order=False, tail=False):
    """The desk as text: the facts in the ledger's order, or (keep_order) in the order given. With `tail`, closes with DESK_TAIL."""
    page = _page()
    if not keep_order:
        return str(page.desk(facts, tail=tail))
    parts = [page.DESK_HEAD] + [f["line"] for f in facts] + ([page.DESK_TAIL] if tail else [])
    return "\n".join(parts)


def desk_match(reply, fact):
    return _page().match(reply, fact)


def desk_differs(a, b):
    return _page().differs(a, b)


def recollect_prompt(g):
    """The one fixed request that asks him to write his desk down: a plain-completion prompt (it ends in a blank line, and
    the desk follows). It names the morning and the kinds, and nothing of their content. Not a sentence of QUESTIONS is in it."""
    return f"His desk, {_long_date(g)}, in the morning.\n\n{RECOLLECT_QUESTION}\n\n"


def _long_date(g):
    d = datetime.date.fromisoformat(_date(g))
    return f"{d.strftime('%A')} {d.day} {d.strftime('%B %Y')}"


CHANGES_HEAD = "New or changed since then:"

# a plain noun for each kind of line of the ledger (world/page.py ORDER), for line_prompt when a fact names no subject
KIND_NOUNS = {"owed": "a debt", "due": "a payment due", "receipt": "a receipt", "cheque": "a cheque",
              "commission": "a commission", "appt": "an appointment", "engage": "a standing engagement", "letter": "a letter",
              "work": "a work in hand", "out": "something out of the house", "missed": "something missed", "refused": "an offer refused",
              "met": "someone met", "thesis": "a thesis", "cash": "the purse"}


def changes_prompt(g_before, g_after):
    """The request that asks what is new on the desk of one morning, or changed, since an earlier one: a plain-completion prompt
    (it ends in a blank line, and the lines follow). It names the two mornings and nothing of their content."""
    return (f"His desk, {_long_date(g_after)}, in the morning.\n\nWhat is new on it since the morning of {_long_date(g_before)}, "
            "or changed? One line each.\n\n")


def changes_text(facts):
    """The answer to changes_prompt: a fixed head and the line of each new or changed fact, in the order given."""
    return "\n".join([CHANGES_HEAD] + [f["line"] for f in facts])


def line_prompt(g, fact):
    """The request that asks for one line of the desk of a morning, by the specific thing it is about (the first needle of the
    fact: a creditor, a title, a person) and a plain noun for its kind. Without a needle, the noun alone. A plain-completion prompt
    that ends in a blank line."""
    kind = str(fact.get("kind", ""))
    noun = KIND_NOUNS.get(kind, kind.replace("_", " "))
    needles = fact.get("needles")
    first = needles[0] if isinstance(needles, list) and needles else None
    key = first[0] if isinstance(first, list) and first and isinstance(first[0], str) and first[0] else None
    about = f"{key} ({noun})" if key else noun
    return f"His desk, {_long_date(g)}, in the morning.\n\nThe line on it about {about}:\n\n"


# ---- the exam, closed book -------------------------------------------------------------

QA_ANSWER_INSTRUCTION = (
    "## Your answer\n\n"
    "Answer the user's factual question directly in one plain line, without JSON. "
    "If you do not know or have no record of it, say plainly that you do not know."
)


def exam_soul(soul_text):
    """Strip the JSON-decision `## Your answer` section from a day-mind soul file so factual exam questions are answered plainly."""
    if not soul_text:
        return ""
    head = re.split(r"(?m)^##\s+Your answer\b", soul_text, maxsplit=1)[0].rstrip()
    return f"{head}\n\n{QA_ANSWER_INSTRUCTION}\n"


def exam_requests(items, soul_text, seed, plain_qa=False):
    """Lines for tools/run_requests.py, one for each exam item: the CLOSED book.

    The system message is his instructions (soul_text, e.g. mind/soul-ordinary.md) and the user message is the bare
    question, asking for one line. With `plain_qa=True`, the JSON-decision `## Your answer` section of `soul_text` is
    replaced with a plain-line factual Q&A instruction. The id is the item's own (EXAM.jsonl's "g<G>-<hash>"); params
    carry a seed of the item's own (derived from `seed` and the id), temperature 0, max_tokens 120 and cache_prompt false,
    as the tool's contract wants.

    The OPEN book, the same question under the situation rendered as he would have it that morning, is not built.
    It needs that situation re-rendered from the life's state: tools/decision_situations.py `project(world, soul,
    day, index, prefix, past, provenance)` does it for a recorded decision (world.situation(when, state, work,
    previous) plus memory and shelf), and tools/decision_sampling.py `rehearse` runs a world forward. Judged
    feasible but not small: it needs a World with the day's weather and the memory and shelf of the prompt, a day
    prefix with its steps, and it imports tools/decision_sampler.py, which refuses the held days. A separate piece of work.
    """
    sys_msg = exam_soul(soul_text) if plain_qa else soul_text
    out = []
    for it in items:
        n = int(hashlib.sha256(f"{seed}|{it['id']}".encode("utf-8")).hexdigest()[:12], 16) % (2 ** 31 - 2)
        out.append({"id": it["id"],
                    "messages": [{"role": "system", "content": sys_msg},
                                 {"role": "user", "content": f"{it['question']} Answer in one line."}],
                    "params": {"seed": n, "temperature": 0.0, "max_tokens": 120, "cache_prompt": False}})
    return out


if __name__ == "__main__":
    main()
