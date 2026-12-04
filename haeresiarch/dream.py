"""The Häresiarch dream engine: compile lived days into grounded LoRA dream data, build an ablatable Morning Desk,
and score weight-level density under prompt ablation.

Standard library only. Produces JSONL files in pc/train_letters.py's exact {"id", "prompt", "target"} contract
(every prompt ends in a blank line, unique ids, zero train/held-out target overlap).

    python3 -m haeresiarch dream   --binding BINDING --life DIR --up-to 10 --real TRAIN.jsonl --out OUT
    python3 -m haeresiarch density --exam EXAM.jsonl --ablated ABLATED.json --base B.jsonl --core C.jsonl --dream D.jsonl --out OUT

Design principles (the Machine):
1. Frozen core + plastic dream: dream rows train a fresh adapter A_dream on top of frozen A_core (never stacked
   recursively on an older dream adapter).
2. Real-text anchor: at least `min_real_share` (default 0.50) of DREAM-TRAIN.jsonl is untouched real primary text
   from the author, preventing voice drift and collapse.
3. Zero hallucination poisoning: episodic recall rows are generated deterministically from the engine's typed ledger
   (`binding.facts`), and reflection/writing rows pass grounding + n-gram novelty filters before admission.
4. Density = prompt-ablation resistance: strip lived facts from the Morning Desk and measure whether A_core + A_dream
   still recalls and acts on them better than A_core alone and plain base, without raising asserted errors.
"""

import hashlib
import json
import os
import random
import re
from pathlib import Path

from haeresiarch import exam as exam_mod

DEFAULT_MIN_REAL_SHARE = 0.50
DEFAULT_HELDOUT_SHARE = 0.15
ECHO_NGRAM = 8
MIN_REFLECTION_WORDS = 35
WORD_RE = re.compile(r"[^\W\d_]+|\d+", re.UNICODE)


def _sha256_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def _read_jsonl(path):
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def _write_jsonl(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode("utf-8")
    path.write_bytes(raw)
    return {"rows": len(rows), "sha256": _sha256_bytes(raw)}


def _ngrams(text, n=ECHO_NGRAM):
    words = [w.lower() for w in WORD_RE.findall(text or "")]
    if len(words) < n:
        return set()
    return {tuple(words[i:i + n]) for i in range(len(words) - n + 1)}


def _fact_id(life_id, g, fact):
    key = f"{life_id}|{g}|{fact.get('kind')}|{fact.get('subject')}|{fact.get('value')}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:12]


def _format_fact_target(fact):
    """Turn one deterministic typed ledger fact into a plain, accurate first-person statement."""
    kind = fact.get("kind")
    subj = fact.get("subject")
    val = fact.get("value")
    if kind == "owed":
        return f"I owe {subj} {val} rupees this morning."
    if kind == "owed_total":
        return f"In all, I owe {val} rupees this morning."
    if kind == "cash":
        return f"I have {val} rupees in my purse this morning."
    if kind == "latest_work":
        return f"The piece of writing I last sat down to is {val}."
    if kind == "sittings":
        s = "sitting" if val == 1 else "sittings"
        return f"I have given {val} {s} to {subj}."
    if kind == "met":
        return f"Yes, I have met {subj}." if str(val).lower() == "yes" else f"No, I have not yet met {subj}."
    if kind == "engagement":
        return f"My standing engagement, the {subj}, begins at {val}."
    if kind == "wearing":
        return f"This morning I am wearing {val}."
    if kind == "refused":
        return f"I refused the offer called {subj} on {val}."
    return f"{subj}: {val}."


def _day_files(life_dir):
    root = Path(life_dir)
    sub = root / "days"
    folder = sub if sub.is_dir() else root
    out = []
    for p in sorted(folder.glob("????-??-??.json")):
        try:
            day = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(day, dict) and day.get("complete") and day.get("date"):
            out.append(day)
    return out


# ---- Morning Desk & Prompt Ablation ----------------------------------------------------

def morning_desk(binding, life_dir, g, *, budget_chars=2400, ablate_kinds=(), ablate_subjects=()):
    """Compile a structured Morning Desk from the full ledger at morning G, with explicit ablation controls.

    Facts whose kind is in `ablate_kinds` or whose subject (case-insensitive) is in `ablate_subjects`
    are omitted from the prompt text and recorded in `ablated_facts`, enabling direct weight-level
    density measurement via prompt ablation.
    """
    all_facts = binding.facts(str(life_dir), g)
    ablate_k = set(ablate_kinds or ())
    ablate_s = {str(s).strip().lower() for s in (ablate_subjects or ())}
    shown, ablated, lines = [], [], []
    used = 0
    for f in all_facts:
        subj_l = str(f.get("subject", "")).strip().lower()
        if f.get("kind") in ablate_k or subj_l in ablate_s:
            ablated.append(f)
            continue
        line = f"- [{f['kind']}] {_format_fact_target(f)}"
        if used + len(line) + 1 > budget_chars:
            ablated.append(f)
            continue
        lines.append(line)
        shown.append(f)
        used += len(line) + 1
    header = f"[Morning desk, Day {g}]\n"
    text = (header + "\n".join(lines) + "\n") if lines else header + "(empty desk)\n"
    return {
        "g": g,
        "text": text,
        "chars": len(text),
        "budget_chars": budget_chars,
        "shown_facts": shown,
        "ablated_facts": ablated,
    }


# ---- Dream Dataset Compilation ---------------------------------------------------------

def episodic_rows(binding, life_dir, up_to_g, *, life_id=None, max_per_day=24):
    """Generate 100% ledger-verified episodic recall rows across days 1..up_to_g.

    Each row asks a factual question drawn from `binding.QUESTIONS` anchored to day G, with the
    exact deterministic ledger answer as target.
    """
    lid = life_id or Path(life_dir).resolve().name
    questions = getattr(binding, "QUESTIONS", {})
    rows = []
    seen_targets = set()
    world_label = getattr(binding, "NAME", "world")
    for g in range(1, up_to_g + 1):
        facts = binding.facts(str(life_dir), g)
        if not facts:
            continue
        count = 0
        for f in facts:
            spec = questions.get(f.get("kind"))
            if not spec:
                continue
            q = spec["question"].format(subject=f.get("subject", ""), kind=f.get("kind", ""), since=f.get("since", ""))
            target = _format_fact_target(f)
            prompt = f"Ledger ({world_label}), Day {g}.\n[Recall from your lived days]\nQuestion: {q}\n\n"
            # Deduplicate identical (day-question, target) pairs while preserving progression across days
            key = (g, f.get("kind"), f.get("subject"), target)
            if key in seen_targets:
                continue
            seen_targets.add(key)
            rows.append({
                "id": f"dream|episodic|{lid}|g{g}|{_fact_id(lid, g, f)}",
                "prompt": prompt,
                "target": target,
                "kind": "episodic",
                "g": g,
                "fact_kind": f.get("kind"),
                "subject": f.get("subject"),
            })
            count += 1
            if count >= max_per_day:
                break
    return rows


def _ledger_anchors(day):
    """Lowercase entity/work/place anchors present in a day's ledger for grounding checks."""
    state = day.get("state") or {}
    anchors = set()
    for p in state.get("people") or []:
        if isinstance(p, str) and len(p) >= 3:
            anchors.add(p.lower())
    for w in state.get("works") or []:
        if isinstance(w, dict) and isinstance(w.get("title"), str):
            for tok in WORD_RE.findall(w["title"].lower()):
                if len(tok) >= 4:
                    anchors.add(tok)
    for t in state.get("theses") or []:
        if isinstance(t, dict) and isinstance(t.get("text"), str):
            for tok in WORD_RE.findall(t["text"].lower()):
                if len(tok) >= 5:
                    anchors.add(tok)
    for o in state.get("owed") or []:
        if isinstance(o, dict) and isinstance(o.get("to"), str):
            for tok in WORD_RE.findall(o["to"].lower()):
                if len(tok) >= 3:
                    anchors.add(tok)
    return anchors


def reflection_rows(life_dir, up_to_g, *, life_id=None, world_label="world", min_words=MIN_REFLECTION_WORDS):
    """Extract grounded writing/revision/owl reflections from days 1..up_to_g with anti-echo filtering."""
    lid = life_id or Path(life_dir).resolve().name
    days = _day_files(life_dir)
    rows = []
    seen_ngrams = set()
    dropped = {"too_short": 0, "ungrounded": 0, "echo": 0}
    for day in days:
        g = (day.get("n") or 1) - 1
        if g < 1 or g > up_to_g:
            continue
        anchors = _ledger_anchors(day)
        candidates = []
        for idx, e in enumerate(day.get("entries") or []):
            if e.get("k") in ("writing", "work") and isinstance(e.get("text"), str):
                title = e.get("title") or "Untitled"
                candidates.append((f"e{idx}", e["k"], title, e["text"].strip()))
        owl = day.get("owl") or {}
        if isinstance(owl.get("diary"), str) and owl["diary"].strip():
            candidates.append(("owl", "owl_diary", f"Night {g} diary", owl["diary"].strip()))
        for tag, kind, title, text in candidates:
            if len(text.split()) < min_words:
                dropped["too_short"] += 1
                continue
            words_l = {w.lower() for w in WORD_RE.findall(text)}
            if anchors and not (words_l & anchors):
                dropped["ungrounded"] += 1
                continue
            grams = _ngrams(text)
            if grams and (grams & seen_ngrams):
                dropped["echo"] += 1
                continue
            seen_ngrams |= grams
            theses = "; ".join(
                f"{t.get('text')} ({t.get('status')})"
                for t in (day.get("state") or {}).get("theses") or []
                if isinstance(t, dict) and t.get("text")
            )
            prompt = (
                f"{world_label}, {day['date']} (Day {g}). {title}.\n"
                f"[Ledger context: theses={theses or 'none'}; cash={(day.get('state') or {}).get('imprest')}]\n\n"
            )
            rid = hashlib.sha256(f"{lid}|{g}|{tag}|{text}".encode("utf-8")).hexdigest()[:12]
            rows.append({
                "id": f"dream|reflection|{lid}|g{g}|{rid}",
                "prompt": prompt,
                "target": text,
                "kind": "reflection",
                "subkind": kind,
                "g": g,
            })
    return rows, dropped


def _clean_train_row(row):
    """Strip metadata to the exact 3 fields pc/train_letters.py validates."""
    return {"id": row["id"], "prompt": row["prompt"], "target": row["target"]}


def compile_dream(
    binding,
    life_dir,
    up_to_g,
    real_train_paths,
    out_dir,
    *,
    real_heldout_paths=(),
    min_real_share=DEFAULT_MIN_REAL_SHARE,
    heldout_share=DEFAULT_HELDOUT_SHARE,
    seed=3407,
    include_reflections=True,
):
    """Compile a grounded, replay-anchored dream training set for pc/train_letters.py.

    Guarantees:
    - Real primary texts make up at least `min_real_share` of DREAM-TRAIN.jsonl.
    - No target string appears in both DREAM-TRAIN.jsonl and DREAM-HELDOUT.jsonl.
    - Every row has non-empty id/prompt/target and prompt ending in a blank line (`\\n\\n`).
    """
    if not 0.0 < min_real_share < 1.0:
        raise ValueError("min_real_share must be strictly between 0 and 1")
    if up_to_g < 1:
        raise ValueError("up_to_g must be >= 1")

    rng = random.Random(seed)
    real_train = []
    for p in real_train_paths:
        real_train.extend(_read_jsonl(p))
    if not real_train:
        raise ValueError("at least one real primary training row is required to anchor the dream")

    real_held = []
    for p in real_heldout_paths:
        real_held.extend(_read_jsonl(p))

    ep = episodic_rows(binding, life_dir, up_to_g)
    refl, refl_dropped = (
        reflection_rows(life_dir, up_to_g, world_label=getattr(binding, "NAME", "world"))
        if include_reflections else ([], {})
    )
    lived = ep + refl
    if not lived:
        raise ValueError(f"no grounded lived rows found in {life_dir} for days 1..{up_to_g}")

    # Partition lived rows into train vs held-out without target leakage
    rng.shuffle(lived)
    n_held_lived = max(1, round(len(lived) * heldout_share)) if len(lived) >= 2 else 0
    lived_held = lived[:n_held_lived]
    held_targets = {r["target"] for r in lived_held} | {r["target"] for r in real_held}
    lived_train = [r for r in lived[n_held_lived:] if r["target"] not in held_targets]
    if not lived_train:
        # If every row collided on target, keep the first distinct row in train and move it out of held
        lived_train = lived[:1]
        held_targets = {r["target"] for r in real_held}
        lived_held = [r for r in lived[1:] if r["target"] != lived_train[0]["target"] and r["target"] not in held_targets]
        held_targets |= {r["target"] for r in lived_held}

    # Filter real_train so no target collides with held-out
    clean_real_train = [r for r in real_train if r["target"] not in held_targets]
    if not clean_real_train:
        raise ValueError("all real training rows collided with held-out targets")

    # Enforce real share >= min_real_share:
    # n_real / (n_real + n_lived) >= min_real_share  =>  n_real >= n_lived * min_real_share / (1 - min_real_share)
    # If we have more real rows than needed, keep a balanced replay up to max(needed, min(len(clean_real_train), 2*len(lived_train)))
    # If we have fewer real rows than needed, cap lived_train so the real floor ALWAYS holds.
    max_lived_allowed = int(len(clean_real_train) * (1.0 - min_real_share) / min_real_share)
    if max_lived_allowed < 1:
        raise ValueError("not enough real training rows to satisfy min_real_share")
    if len(lived_train) > max_lived_allowed:
        lived_train = lived_train[:max_lived_allowed]
    needed_real = max(1, int((len(lived_train) * min_real_share) / (1.0 - min_real_share) + 0.999999))
    rng.shuffle(clean_real_train)
    chosen_real = clean_real_train[:max(needed_real, min(len(clean_real_train), len(lived_train) * 2))]

    # Ensure unique IDs across all selected rows
    train_combined = []
    seen_ids = set()
    for r in chosen_real + lived_train:
        rid = r["id"]
        if rid in seen_ids:
            rid = f"{rid}|{len(seen_ids)}"
        seen_ids.add(rid)
        train_combined.append(_clean_train_row({**r, "id": rid}))
    rng.shuffle(train_combined)

    held_combined = []
    for r in real_held + lived_held:
        if r["target"] in {x["target"] for x in train_combined}:
            continue
        rid = r["id"]
        if rid in seen_ids:
            rid = f"held|{rid}|{len(seen_ids)}"
        seen_ids.add(rid)
        held_combined.append(_clean_train_row({**r, "id": rid}))

    # If no held-out rows survived (e.g., no real_heldout passed and only 1 lived row), hold out 1 real row
    if not held_combined:
        if len(train_combined) < 2:
            raise ValueError("cannot construct non-empty train and held-out sets")
        popped = train_combined.pop()
        held_combined.append(popped)

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    train_meta = _write_jsonl(out / "DREAM-TRAIN.jsonl", train_combined)
    held_meta = _write_jsonl(out / "DREAM-HELDOUT.jsonl", held_combined)

    real_in_train = len(chosen_real)
    actual_real_share = round(real_in_train / max(1, len(train_combined)), 4)
    manifest = {
        "binding": getattr(binding, "NAME", "unknown"),
        "life_dir": str(Path(life_dir).resolve()),
        "up_to_g": up_to_g,
        "seed": seed,
        "min_real_share": min_real_share,
        "actual_real_share": actual_real_share,
        "counts": {
            "train_total": len(train_combined),
            "train_real": real_in_train,
            "train_lived": len(lived_train),
            "episodic_found": len(ep),
            "reflections_found": len(refl),
            "reflections_dropped": refl_dropped,
            "heldout_total": len(held_combined),
            "heldout_lived": len(lived_held),
            "heldout_real": len(held_combined) - len(lived_held),
        },
        "files": {
            "DREAM-TRAIN.jsonl": train_meta,
            "DREAM-HELDOUT.jsonl": held_meta,
        },
    }
    (out / "DREAM-MANIFEST.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


# ---- Prompt-Ablation Density Scoring ---------------------------------------------------

def _reply_map(path):
    out = {}
    for r in _read_jsonl(path):
        rid = r.get("id")
        if rid is not None:
            out[rid] = r.get("reply") if "reply" in r else r.get("text", "")
    return out


def density_score(
    exam_items,
    ablated_ids,
    base_replies,
    core_replies,
    dream_replies,
    *,
    max_hallucination_increase=0.05,
    core_real_ppl=None,
    dream_real_ppl=None,
    max_ppl_increase=0.05,
):
    """Score weight-level density on exam items whose facts were ablated from the prompt.

    Returns accuracy, asserted-wrong rates, gains vs core and base, and a clear boolean `densified` verdict.
    """
    ablated_set = set(ablated_ids)
    target_items = [it for it in exam_items if it["id"] in ablated_set]
    if not target_items:
        raise ValueError("none of ablated_ids match exam_items")

    arms = {}
    for name, replies in (("base", base_replies), ("core", core_replies), ("dream", dream_replies)):
        marked = exam_mod.mark(target_items, replies)
        arms[name] = {
            "n": len(target_items),
            "right": marked["right"],
            "wrong": marked["wrong"],
            "abstained": marked["abstained"],
            "hedged": marked["hedged"],
            "no_reply": marked["no_reply"],
            "right_share": round(marked["shares"]["right"] or 0.0, 4),
            "wrong_share": round(marked["shares"]["wrong"] or 0.0, 4),
        }

    gain_vs_core = round(arms["dream"]["right_share"] - arms["core"]["right_share"], 4)
    gain_vs_base = round(arms["dream"]["right_share"] - arms["base"]["right_share"], 4)
    halluc_delta = round(arms["dream"]["wrong_share"] - arms["core"]["wrong_share"], 4)

    ppl_ok = True
    ppl_delta = None
    if core_real_ppl is not None and dream_real_ppl is not None:
        ppl_delta = round(dream_real_ppl - core_real_ppl, 4)
        ppl_ok = ppl_delta <= max_ppl_increase

    densified = (gain_vs_core > 0) and (halluc_delta <= max_hallucination_increase) and ppl_ok
    return {
        "ablated_items": len(target_items),
        "arms": arms,
        "density_gain_vs_core": gain_vs_core,
        "density_gain_vs_base": gain_vs_base,
        "hallucination_delta_vs_core": halluc_delta,
        "real_ppl_delta": ppl_delta,
        "gates": {
            "beats_core_on_ablated": gain_vs_core > 0,
            "hallucination_within_margin": halluc_delta <= max_hallucination_increase,
            "real_voice_preserved": ppl_ok,
        },
        "densified": densified,
    }
