#!/usr/bin/env python3
"""NEEDLE's sets and arms (pc/NEEDLE.md, "The yardstick: HNW"): the briefs, the write decision every arm of a brief shares, and each
arm's requests, all made through the world's own functions. Evaluation only: nothing here trains, and no request, reply or ballot is
ever training data.

    python3 tools/needle_sets.py briefs    --ceiling C --papers P --days D --out A          # A/BRIEFS.json, A/SETS.json
    python3 tools/needle_sets.py decisions --folder A --days D --adapters 2                # A/decide/REQUESTS-decide-1..3.jsonl
    python3 tools/needle_sets.py arms      --folder A --days D --decisions R ... --sets SMOKE --arms L,W,X:0:1.0:t ... --stage S
    python3 tools/needle_sets.py sealed    --dev A --papers P --days D --seed-file F --out AS               # AS/BRIEFS.json, AS/SETS.json

**Briefs.** SMOKE (8, drawn by SEED) and DEV-C (the other 36) are the ceiling's 44 briefs that have a text (pc/exports/ceiling-20261124):
the headline and the Wikipedia introduction, as a piece he has read (source "Wikipedia", the article's title, the headline over the
introduction: the shape of Training 6b's objects). NEEDLE.md had them "shown as a look-up result", but the world cannot: he has no phone
on those mornings, and a sitting shows only a piece of the papers (Engine.material). DEV-P (40) sets the paper pieces collected on 10 and
11 December (tools/collect_papers.py --body: the body, else the summary) on ten wakings outside every frozen morning. BARE (12 asked; 10
on 11 December, all the free wakings) is those wakings with nothing read: a guard set only. SEALED (40, `sealed`) is built only for a
candidate that has passed DEV, in a folder of its own (DEV and SEALED are sheeted apart): the pieces collected on 12-13 December, less any
piece DEV already showed, on DEV-P's free wakings, paired in the order of a seed committed before the build (the seed record names the
papers it was drawn from, and the build refuses papers that differ). `decisions` and `arms` then run on that folder as on DEV's.

**A brief's moment** is the waking (tools/ceiling.py waking(), with the switches the Pi ran on 10 December), thirty minutes on, as the
papers path shows a piece he has just read: "At home you take up <source> and read: <title>." with the piece in the situation
(contract.render prints it; NEEDLE.md, "How a brief is built"). BARE is the waking itself. The waking's other lines stay as they were.

**The decision.** One call a brief to plain Qwen (every adapter at 0, thinking off, temperature 0.7, a seed of the brief's), his live
decision call on that moment, its schema holding the action to "write" and the place to where he is (so the sitting is where and when
he decided, with no walk before it). Every arm of the brief shares it, so the baseline is a live-shaped call with no line of the test in
it. The world's other checks of a decision (World.check) are not run: a decision is kept if it writes and has a thought.

**Arms.** Each request names every adapter the trial server serves, with its scale, and asks with the prompt cache off.
  L, L2, L3   his live writing call as of 10 December: the decision's conversation, his decision, the request with his manuscripts
              (mind/soul-ordinary.md, thinking 2,048, max_tokens 3,148); L2 and L3 move the seed by 1 and 2 (the nulls).
  W, Wn       W*: the compact sitting (contract.render_sitting, as Engine.sitting makes it: the decision's moment, place and thought, the
              piece, the end of his latest manuscript, the last letter to him) with mind/soul-write.md as served; Wn without thinking.
  X:i:s:t|n   W* with adapter i at scale s, thinking on (t) or off (n). Its name in the ids is X<i>-<s*100><t|n>, e.g. X1-100t.
Arms of one brief share its seed (L2 and L3 apart). Requests are spread over three files, one a slot, brief by brief."""
import argparse
import copy
import hashlib
import json
import os
import random
import shutil
import sys
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO), str(REPO / "tools")]

SEED = 1211
SMOKE_N = 8
DEV_P_N, DEV_P_WAKINGS, BARE_N = 40, 10, 12
PAPER_DAYS = ("2026-12-10", "2026-12-11")      # DEV-P's pieces
SEALED_N, SEALED_DAYS = 40, ("2026-12-12", "2026-12-13")    # SEALED's pieces (pc/NEEDLE.md); 12 December was never collected
READ_MINUTES = 30                               # the moment of a brief: the waking, this much later
SHARDS = 3
TEMPERATURE = 0.7
DECIDE_TOKENS = 700                             # Mind.chat_decision's
WRITE_TOKENS, THINKING = 1100, 2048             # Engine.write_chat's, and HEGEL_WRITE_REASONING_TOKENS on the Pi (10 December)
LIVE10 = {"HEGEL_SOUL_FILE": "mind/soul-ordinary.md", "HEGEL_CORRESPONDENT": "1", "HEGEL_CULTURE": "1", "HEGEL_DECISION_DRAWS": "4",
          "HEGEL_EXITS": "1", "HEGEL_FILE_ACT": "1", "HEGEL_KEEP_DRAWS": "1", "HEGEL_KEEP_TIME": "1", "HEGEL_PAUSE_AWAY": "1",
          "HEGEL_RAMESH_DAYS": "1", "HEGEL_SHELF_ADDITIONS": "1", "HEGEL_STREET": "1", "HEGEL_TALK_SCENE": "1",
          "HEGEL_WORLD_REPAIRS": "1", "HEGEL_WRITE_REASONING_TOKENS": "2048"}
# The Pi's world switches on 10 December (~/.config/hegel/env, read 11 December; HEGEL_PORT, HEGEL_PUSH, HEGEL_BRANCH and the clock
# shift are the service's, not the prompt's). No HEGEL_PAPERS: L's piece is set where the papers path would set it.
WRITE_SWITCHES = {"HEGEL_WRITE_MATERIAL": "1", "HEGEL_WRITE_WORDS": "300", "HEGEL_WRITE_MATERIAL_CHARS": "800"}   # W*'s, as the rows were made


def day_n(n):
    return (date(2026, 10, 1) + timedelta(days=n)).isoformat()          # Day 12 is Tue 13 October


FROZEN = {day_n(n) for n in (12, 27, 44, 45, 46, 47, 48, 49, 70, 71)}
# T39's days 12 and 27, W7/W8's Days 44-49 and the fork night's Days 70 and 71; the ceiling's (and so the ladder's) mornings are added
# from its briefs. A DEV-P or BARE waking is none of these.


def rows(path):
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


def put(path, items):
    data = "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in items).encode("utf-8")
    Path(path).write_bytes(data)
    return {"rows": len(items), "sha256": hashlib.sha256(data).hexdigest()}


def write_json(path, obj):
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def seed_of(brief_id):
    return int(hashlib.sha256(f"needle|{brief_id}".encode()).hexdigest(), 16) % (2 ** 31 - 2)


# ── briefs ──────────────────────────────────────────────────────────

def pieces_of(papers, days=PAPER_DAYS):
    """[{source, title, text, date, i}]: the pieces kept on those days that have a text to read (the body, else the summary)."""
    out = []
    for d in days:
        p = Path(papers) / "feeds" / f"papers-{d}.json"
        for i, x in enumerate(json.loads(p.read_text(encoding="utf-8")) if p.exists() else []):
            text = next((t for t in (x.get("body"), x.get("summary")) if t and t.strip()), "")
            if text and x.get("title"):
                out.append({"source": x.get("source") or "", "title": x["title"], "text": text, "date": d, "i": i})
    return out


def pair(wakings, pieces, n=DEV_P_N, seed=SEED):
    """n (waking, piece) pairs: the pieces in a seeded order, used in turn; the wakings n // len(wakings) briefs each, in a block, so
    that no waking meets the same piece twice while there are at least n / len(wakings) pieces."""
    if not wakings or not pieces:
        raise ValueError("DEV-P needs wakings and pieces")
    order = list(pieces)
    random.Random(seed).shuffle(order)
    per = -(-n // len(wakings))
    out = [(wakings[i // per], order[i % len(order)]) for i in range(n)]
    if len(set((w, p["date"], p["i"]) for w, p in out)) != n:
        raise ValueError("a waking would meet the same piece twice")
    return out


def cmd_briefs(ceiling, papers, days, out, seed=SEED):
    import ceiling as ce
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    cb = json.loads((Path(ceiling) / "BRIEFS.json").read_text(encoding="utf-8"))
    texts = json.loads((Path(ceiling) / "TEXTS.json").read_text(encoding="utf-8"))
    used = [b for b in cb if b["id"] in texts]
    for b in used:
        day = ce.usable(days, b["date"])
        if not day or b["headline"] not in ce.headlines(day):
            raise ValueError(f"{b['id']}: {b['date']} has no such morning or headline")
    smoke = set(random.Random(seed).sample(sorted(b["id"] for b in used), SMOKE_N))
    briefs = []
    for b in used:
        t = texts[b["id"]]
        briefs.append({"id": f"c-{b['id']}", "set": "SMOKE" if b["id"] in smoke else "DEV-C", "morning": b["date"], "how": "paper",
                       "material": {"headline": b["headline"], "source": "Wikipedia", "title": t["title"],
                                    "text": b["headline"] + "\n" + t["text"]}})
    frozen = FROZEN | {b["date"] for b in used}          # the ceiling's four briefs without a text were never asked
    free = [p.stem for p in sorted(Path(days).glob("????-??-??.json"))
            if p.stem not in frozen and p.stem < PAPER_DAYS[0] and ce.usable(days, p.stem)]
    if len(free) < DEV_P_WAKINGS:
        raise ValueError(f"only {len(free)} wakings outside the frozen mornings: {free}")
    bare = sorted(random.Random(seed + 1).sample(free, min(BARE_N, len(free))))    # 10 on 11 December: BARE is a guard set only
    wakings = sorted(random.Random(seed + 2).sample(bare, DEV_P_WAKINGS))
    pieces = pieces_of(papers)
    for k, (w, p) in enumerate(pair(wakings, pieces, seed=seed + 3), 1):
        briefs.append({"id": f"p{k:02d}", "set": "DEV-P", "morning": w, "how": "paper", "piece": [p["date"], p["i"]],
                       "material": {"source": p["source"], "title": p["title"], "text": p["text"]}})
    for k, w in enumerate(bare, 1):
        briefs.append({"id": f"z{k:02d}", "set": "BARE", "morning": w, "how": "bare", "material": None})
    write_json(out / "BRIEFS.json", briefs)
    report = {"briefs": len(briefs), "sets": {s: sum(b["set"] == s for b in briefs) for s in ("SMOKE", "DEV-C", "DEV-P", "BARE")},
              "smoke": sorted(smoke), "wakings_free": free, "bare": bare, "dev_p_wakings": wakings, "pieces": len(pieces),
              "frozen": sorted(frozen), "seed": seed, "BRIEFS_sha256": sha(out / "BRIEFS.json"),
              "sources_sha256": {"ceiling BRIEFS.json": sha(Path(ceiling) / "BRIEFS.json"), "ceiling TEXTS.json": sha(Path(ceiling) / "TEXTS.json"),
                                 **{f"papers-{d}.json": sha(Path(papers) / "feeds" / f"papers-{d}.json") for d in PAPER_DAYS
                                    if (Path(papers) / "feeds" / f"papers-{d}.json").exists()}},
              "training_eligible": False}
    write_json(out / "SETS.json", report)
    return report


# ── SEALED ──────────────────────────────────────────────────────────

def seed_checked(record, papers):
    """SEALED's committed seed, after checking that the record names exactly the papers files of SEALED_DAYS in `papers`, by hash."""
    if record.get("set") != "SEALED" or not isinstance(record.get("seed"), int):
        raise ValueError("not a SEALED seed record")
    named = {k: v for k, v in record.items() if k.startswith("papers-") and k.endswith(".json")}
    there = {f"papers-{d}.json": sha(Path(papers) / "feeds" / f"papers-{d}.json") for d in SEALED_DAYS
             if (Path(papers) / "feeds" / f"papers-{d}.json").exists()}
    if not there or named != there:
        raise ValueError(f"the seed was drawn from other papers: the record names {sorted(named)}, the folder holds {sorted(there)}"
                         if set(named) != set(there) else "a papers file changed since the seed was drawn")
    return record["seed"]


def seen_keys(papers, days):
    """The links and titles (case and spacing ignored) of every piece kept on those days."""
    keys = set()
    for d in days:
        p = Path(papers) / "feeds" / f"papers-{d}.json"
        for x in json.loads(p.read_text(encoding="utf-8")) if p.exists() else []:
            keys |= {k for k in (x.get("link") or "", " ".join((x.get("title") or "").split()).casefold()) if k}
    return keys


def sealed_briefs(free, pieces, seed, seen=frozenset()):
    """(SEALED's briefs s01.., the wakings, the pieces kept, how many were left out as already shown): pieces whose title DEV showed
    are left out; ten of the free wakings drawn by the seed; then pair() in the seed's order, as DEV-P."""
    fresh = [p for p in pieces if " ".join(p["title"].split()).casefold() not in seen and (p.get("link") or "") not in seen]
    if len(free) < DEV_P_WAKINGS:
        raise ValueError(f"only {len(free)} free wakings")
    wakings = sorted(random.Random(seed).sample(sorted(free), DEV_P_WAKINGS))
    briefs = [{"id": f"s{k:02d}", "set": "SEALED", "morning": w, "how": "paper", "piece": [p["date"], p["i"]],
               "material": {"source": p["source"], "title": p["title"], "text": p["text"]}}
              for k, (w, p) in enumerate(pair(wakings, fresh, n=SEALED_N, seed=seed + 1), 1)]
    return briefs, wakings, fresh, len(pieces) - len(fresh)


def cmd_sealed(dev, papers, days, seed_file, out):
    import ceiling as ce
    dev, out = Path(dev), Path(out)
    if (out / "BRIEFS.json").exists():
        raise ValueError(f"{out} already holds briefs: SEALED is drawn once")
    seed = seed_checked(json.loads(Path(seed_file).read_text(encoding="utf-8")), papers)
    sets = json.loads((dev / "SETS.json").read_text(encoding="utf-8"))
    free = [w for w in sets["wakings_free"] if w not in sets["frozen"] and ce.usable(days, w)]
    if free != sets["wakings_free"]:
        raise ValueError("DEV's free wakings are no longer all usable")
    pieces = pieces_of(papers, SEALED_DAYS)
    for p in pieces:
        p["link"] = (json.loads((Path(papers) / "feeds" / f"papers-{p['date']}.json").read_text(encoding="utf-8"))[p["i"]].get("link")
                     or "")
    seen = seen_keys(papers, PAPER_DAYS) | {" ".join(b["material"]["title"].split()).casefold()
                                            for b in json.loads((dev / "BRIEFS.json").read_text(encoding="utf-8")) if b.get("material")}
    briefs, wakings, fresh, dropped = sealed_briefs(free, pieces, seed, seen)
    out.mkdir(parents=True, exist_ok=True)
    write_json(out / "BRIEFS.json", briefs)
    report = {"briefs": len(briefs), "sets": {"SEALED": len(briefs)}, "seed": seed, "seed_file_sha256": sha(seed_file),
              "wakings": wakings, "pieces": len(pieces), "pieces_kept": len(fresh), "left_out_as_shown_on_dev": dropped,
              "days": [d for d in SEALED_DAYS if (Path(papers) / "feeds" / f"papers-{d}.json").exists()],
              "BRIEFS_sha256": sha(out / "BRIEFS.json"),
              "sources_sha256": {"DEV SETS.json": sha(dev / "SETS.json"), "DEV BRIEFS.json": sha(dev / "BRIEFS.json"),
                                 **{f"papers-{d}.json": sha(Path(papers) / "feeds" / f"papers-{d}.json") for d in SEALED_DAYS + PAPER_DAYS
                                    if (Path(papers) / "feeds" / f"papers-{d}.json").exists()}},
              "training_eligible": False}
    write_json(out / "SETS.json", report)
    return report


# ── a morning, rebuilt ──────────────────────────────────────────────

def morning(days, d, scratch):
    """tools/ceiling.py waking() with the switches of 10 December: (the situation of d's waking, the state he woke in, his manuscripts
    as a sitting is shown them, the engine, the day)."""
    import ceiling as ce
    saved = ce.LIVE
    ce.LIVE = dict(LIVE10)
    try:
        holder = {}
        real = ce.Engine

        class Keep(real):
            def __init__(self, *a, **k):
                super().__init__(*a, **k)
                holder["engine"] = self

            def new_day(self, *a, **k):
                holder["day"] = super().new_day(*a, **k)
                return holder["day"]
        ce.Engine = Keep
        try:
            sit, woke, manuscripts, _ = ce.waking(days, d, scratch)
        finally:
            ce.Engine = real
    finally:
        ce.LIVE = saved
    return sit, woke, manuscripts, holder["engine"], holder["day"]


def moment(sit, brief):
    """The situation the brief's decision is asked in."""
    s = copy.deepcopy(sit)
    if brief["how"] == "bare":
        return s
    hh, mm = map(int, s["time"].split(":"))
    m = hh * 60 + mm + READ_MINUTES
    s["time"] = f"{m // 60:02d}:{m % 60:02d}"
    s["id"] = s["id"].split("T")[0] + "T" + s["time"]
    mat = brief["material"]
    if brief["how"] == "paper":
        if s["place"] != "home":
            raise ValueError(f"{brief['id']}: a paper piece is read at home, and this waking is at {s['place']}")
        s["event"] = f"At home you take up {mat['source']} and read: {mat['title']}."
        s["paper"] = mat["text"]
    else:
        raise ValueError(f"{brief['id']}: unknown way of reading {brief['how']!r}")
    return s


def write_only(schema, place):
    """The decision schema with the action held to "write" and the place to where he is."""
    s = copy.deepcopy(schema)
    s["properties"]["action"] = dict(s["properties"]["action"], enum=["write"])
    if place not in s["properties"]["place"]["enum"]:
        raise ValueError(f"{place!r} is not a place of the decision")
    s["properties"]["place"] = dict(s["properties"]["place"], enum=[place])
    return s


def soul():
    return (REPO / LIVE10["HEGEL_SOUL_FILE"]).read_text(encoding="utf-8")


def decision_messages(s, plain=False):
    """Engine.step's decision call; plain: as Engine.plain gives it to the writing call (without the sentence about `wants`)."""
    from world import contract
    system = soul() + "\n\n" + contract.WANTS_LINE if s.get("wants") and not plain else soul()
    return [{"role": "system", "content": system}, {"role": "user", "content": contract.render(s)}]


def lora(n, which=None, scale=0.0):
    return [{"id": i, "scale": float(scale) if i == which else 0.0} for i in range(n)]


def shard(items, key):
    """SHARDS lists: whole briefs, in turn."""
    out, order = [[] for _ in range(SHARDS)], []
    for r in items:
        if key(r) not in order:
            order.append(key(r))
    for r in items:
        out[order.index(key(r)) % SHARDS].append(r)
    return out


def mornings_of(briefs, days, scratch):
    """{morning: morning()}, each rebuilt in a scratch folder of its own: its engine keeps reading the days before it from there."""
    got = {}
    for b in briefs:
        if b["morning"] not in got:
            got[b["morning"]] = morning(days, b["morning"], Path(scratch) / b["morning"])
    return got


def cmd_decisions(folder, days, n_adapters, scratch=None):
    from world import contract
    folder = Path(folder)
    briefs = json.loads((folder / "BRIEFS.json").read_text(encoding="utf-8"))
    own = scratch is None
    scratch = Path(scratch or tempfile.mkdtemp(prefix="needle-sets-"))
    reqs = []
    try:
        wake = mornings_of(briefs, days, scratch)
        for b in briefs:
            s = moment(wake[b["morning"]][0], b)
            reqs.append({"id": f"D|{b['id']}", "schema": write_only(contract.decision_schema(s), s["place"]), "messages": decision_messages(s),
                         "params": {"seed": seed_of(b["id"]), "temperature": TEMPERATURE, "max_tokens": DECIDE_TOKENS,
                                    "template_kwargs": {"enable_thinking": False}},
                         "lora": lora(n_adapters), "cache_prompt": False})
    finally:
        if own:
            shutil.rmtree(scratch, ignore_errors=True)
    out = folder / "decide"                    # apart from the arms: the harness reads every REPLIES file of the arms folder as pieces
    out.mkdir(exist_ok=True)
    files = {f"REQUESTS-decide-{k}.jsonl": put(out / f"REQUESTS-decide-{k}.jsonl", part)
             for k, part in enumerate(shard(reqs, lambda r: r["id"]), 1)}
    report = {"requests": len(reqs), "files": files, "BRIEFS_sha256": sha(folder / "BRIEFS.json"), "switches": LIVE10,
              "soul_sha256": hashlib.sha256(soul().encode("utf-8")).hexdigest(), "adapters": n_adapters, "training_eligible": False}
    write_json(out / "DECIDE.json", report)
    return report


# ── arms ────────────────────────────────────────────────────────────

def parse_arm(spec):
    """(name, kind, adapter, scale, thinking) from L, L2, L3, W, Wn or X:<adapter>:<scale>:<t|n>."""
    if spec in ("L", "L2", "L3"):
        return spec, "L", None, 0.0, True
    if spec in ("W", "Wn"):
        return spec, "W", None, 0.0, spec == "W"
    parts = spec.split(":")
    if len(parts) == 4 and parts[0] == "X" and parts[1].isdigit() and parts[3] in ("t", "n"):
        scale = float(parts[2])
        if not 0 < scale <= 2:
            raise ValueError(f"{spec}: a scale above 0 and at most 2")
        return f"X{parts[1]}-{round(scale * 100):03d}{parts[3]}", "X", int(parts[1]), scale, parts[3] == "t"
    raise ValueError(f"unknown arm {spec!r}")


def decided(replies):
    """{brief id: (raw reply, the decision)} for every decision reply that is a write decision with a thought; and the others' ids."""
    from world import contract
    got, bad = {}, []
    for path in replies:
        for r in rows(path):
            brief = r["id"].split("|", 1)[1]
            ans = contract.extract_json(r.get("reply") or "")
            if r.get("finish_reason") == "length" or not isinstance(ans, dict) or ans.get("action") != "write" \
                    or not str(ans.get("thought") or "").strip():
                bad.append(brief)
                continue
            got[brief] = (r["reply"].strip(), ans)              # HTTPMind.chat strips the content
    return got, bad


def sitting_of(engine, day, woke, s, ans, material):
    """W*'s user message: Engine.sitting's, at the decision's moment and place."""
    from world import contract, post
    dest = ans.get("place") or s["place"]
    place = (engine.world.places.get(dest) or {}).get("short") or dest
    manuscript = engine.latest_manuscript(dict(day, entries=[]), woke)     # not the stand-in mind's step of waking()
    letter = post.last_letter_of(woke, engine.post_card()) if woke.get("post") else None
    d = date.fromisoformat(s["id"].split("T")[0])
    hh, mm = map(int, s["time"].split(":"))
    return contract.render_sitting(datetime(d.year, d.month, d.day, hh, mm), place, ans.get("thought"), material, manuscript,
                                   words=int(WRITE_SWITCHES["HEGEL_WRITE_WORDS"]), chars=int(WRITE_SWITCHES["HEGEL_WRITE_MATERIAL_CHARS"]),
                                   letter=letter)


def params(seed, thinking):
    p = {"seed": seed, "temperature": TEMPERATURE, "max_tokens": WRITE_TOKENS + (THINKING if thinking else 0),
         "template_kwargs": {"enable_thinking": thinking}}
    if thinking:
        p["reasoning_budget_tokens"] = THINKING
    return p


def arm_requests(spec, b, wake, decision, n_adapters):
    """One arm's request for one brief."""
    from needle_rows import served
    from world import contract, post, works
    from world.task_prompt import for_task
    name, kind, adapter, scale, thinking = parse_arm(spec)
    if adapter is not None and adapter >= n_adapters:
        raise ValueError(f"{spec}: the server serves {n_adapters} adapters")
    sit, woke, manuscripts, engine, day = wake
    s = moment(sit, b)
    raw, ans = decision
    seed = seed_of(b["id"]) + {"L2": 1, "L3": 2}.get(name, 0)
    if kind == "L":                         # Engine.step for a write decision, then Engine.write_request (no records, no letter register)
        letter = post.last_letter(woke, engine.post_card()) if woke.get("post") else None
        if letter:
            manuscripts = ((manuscripts or "") + "\n\n" + letter).strip()
        ask = works.ask(woke, date.fromisoformat(b["morning"]))
        if manuscripts:
            ask += "\n\n" + manuscripts
        msgs = for_task(decision_messages(s, plain=True) + [{"role": "assistant", "content": raw}, {"role": "user", "content": ask}],
                        "writing")
    else:
        msgs = [{"role": "system", "content": served()}, {"role": "user", "content": sitting_of(engine, day, woke, s, ans, b["material"])}]
    return {"id": f"{name}|{b['id']}", "schema": contract.WRITE_SCHEMA, "messages": msgs, "params": params(seed, thinking),
            "lora": lora(n_adapters, adapter, scale), "cache_prompt": False}


def cmd_arms(folder, days, decisions, sets, arms, stage, n_adapters, scratch=None):
    folder = Path(folder)
    briefs = [b for b in json.loads((folder / "BRIEFS.json").read_text(encoding="utf-8")) if b["set"] in sets]
    got, bad = decided(decisions)
    names = [parse_arm(a)[0] for a in arms]
    if len(set(names)) != len(names):
        raise ValueError("an arm is named twice")
    own = scratch is None
    scratch = Path(scratch or tempfile.mkdtemp(prefix="needle-sets-"))
    reqs, left = [], []
    try:
        wake = mornings_of([b for b in briefs if b["id"] in got], days, scratch)
        for b in briefs:
            if b["id"] not in got:
                left.append(b["id"])
                continue
            for a in arms:
                reqs.append(arm_requests(a, b, wake[b["morning"]], got[b["id"]], n_adapters))
    finally:
        if own:
            shutil.rmtree(scratch, ignore_errors=True)
    files = {f"REQUESTS-{stage}-{k}.jsonl": put(folder / f"REQUESTS-{stage}-{k}.jsonl", part)
             for k, part in enumerate(shard(reqs, lambda r: r["id"].split("|", 1)[1]), 1)}
    report = {"stage": stage, "sets": sorted(sets), "arms": dict(zip(names, arms)), "requests": len(reqs), "files": files,
              "left_out_no_write_decision": left, "decisions_not_usable": sorted(set(bad) & {b["id"] for b in briefs}),
              "decisions_sha256": {Path(p).name: sha(p) for p in decisions}, "BRIEFS_sha256": sha(folder / "BRIEFS.json"),
              "write_switches": WRITE_SWITCHES, "thinking_tokens": THINKING, "adapters": n_adapters, "training_eligible": False}
    write_json(folder / f"ARMS-{stage}.json", report)
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("briefs")
    b.add_argument("--ceiling", required=True)
    b.add_argument("--papers", required=True)
    b.add_argument("--days", required=True)
    b.add_argument("--out", required=True)
    d = sub.add_parser("decisions")
    d.add_argument("--folder", required=True)
    d.add_argument("--days", required=True)
    d.add_argument("--adapters", type=int, required=True, help="how many adapters the trial server serves")
    a = sub.add_parser("arms")
    a.add_argument("--folder", required=True)
    a.add_argument("--days", required=True)
    a.add_argument("--decisions", nargs="+", required=True)
    a.add_argument("--sets", required=True, help="comma-separated: SMOKE, DEV-C, DEV-P, BARE, SEALED")
    a.add_argument("--arms", required=True, help="comma-separated: L, L2, L3, W, Wn, X:<adapter>:<scale>:<t|n>")
    a.add_argument("--stage", required=True)
    a.add_argument("--adapters", type=int, required=True)
    z = sub.add_parser("sealed")
    z.add_argument("--dev", required=True, help="DEV's folder: SETS.json (the free wakings) and BRIEFS.json")
    z.add_argument("--papers", required=True)
    z.add_argument("--days", required=True)
    z.add_argument("--seed-file", required=True, help="the seed record committed before the build")
    z.add_argument("--out", required=True)
    x = ap.parse_args(argv)
    if x.cmd == "briefs":
        res = cmd_briefs(x.ceiling, x.papers, x.days, x.out)
    elif x.cmd == "decisions":
        res = cmd_decisions(x.folder, x.days, x.adapters)
    elif x.cmd == "arms":
        res = cmd_arms(x.folder, x.days, x.decisions, set(x.sets.split(",")), x.arms.split(","), x.stage, x.adapters)
    else:
        res = cmd_sealed(x.dev, x.papers, x.days, x.seed_file, x.out)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
