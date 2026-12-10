"""The contract between the world and the mind: what the mind is told and what it must answer.

The bake-off and the live world both use this module, so the bake-off tests exactly the
interface the world will use.
"""
import copy
import json
import re
import unicodedata
from datetime import date


PLACES = ["home", "lodhi", "safdarjung", "khan", "gandhi", "gym", "iic", "estates"]
ACTIONS = ["stay", "walk", "read", "write", "talk", "buy", "eat", "rest", "sleep"]
NULLABLE_STR = {"anyOf": [{"type": "string"}, {"type": "null"}]}
SCHEMA = {
    "type": "object",
    "properties": {
        "thought": {"type": "string"},
        "action": {"type": "string", "enum": ACTIONS},
        "place": {"type": "string", "enum": PLACES},
        "minutes": {"type": "integer", "minimum": 5, "maximum": 240},
        "says": NULLABLE_STR,
        "speaks_to": dict(NULLABLE_STR, description="Optional recipient ID from the current prompt; omit or use null if no ID is listed."),
        "buys": {"type": "array", "items": {
            "type": "object",
            "properties": {"item": {"type": "string"}, "price_inr": {"type": "integer", "minimum": 0}},
            "required": ["item", "price_inr"]}},
        "revision": NULLABLE_STR,
        "looks_up": NULLABLE_STR,           # optional, and not required: something to look up on his phone
    },
    "required": ["thought", "action", "place", "minutes", "says", "buys", "revision"],
}
WANTS_LINE = ("If you wish this city had something it does not offer you, or allowed something it does not, you may say so in `wants`, "
              "in one line. It is written down. Nothing follows from it at once.")      # HEGEL_WANTS: the last sentence of the decision's instructions (pc/WANTS-SCREEN.md)
WANTS_PROPERTY = dict(NULLABLE_STR, description="Optional: something you wish this city had or allowed, in one line; omit or null if nothing.")
WANTS_MAX = 160
ASK = "Decide your next step. Answer with the JSON object only."
PAYMENT_ASK = ("Each buys row must distinguish purpose='purchase' (a new item, source_charge_id=null) "
               "from purpose='settlement' (an existing obligation, source_charge_id=its recorded canonical ID). "
               "A speaker's demand cannot create or reopen a charge. The world settles recorded obligations "
               "when their conditions permit; do not pay a settled receipt again. ")
PLAN_ASK =("Before you decide, plan today: three to six intentions, each with a time (HH:MM) and one short sentence "
            "(under 120 characters) on what you mean to do. "
            'Answer with the JSON object only: {"plan": [{"time": "09:00", "intention": "..."}]}')
PLAN_SCHEMA = {
    "type": "object",
    "properties": {"plan": {"type": "array", "minItems": 3, "maxItems": 6, "items": {
        "type": "object",
        "properties": {"time": {"type": "string"}, "intention": {"type": "string", "maxLength": 120}},
        "required": ["time", "intention"]}}},
    "required": ["plan"],
}
VOICE_ASK = 'Answer with the JSON object only: {"says": "...", "does": null}'
VOICE_SCHEMA = {
    "type": "object",
    "properties": {"says": {"type": "string", "maxLength": 420}, "does": {"anyOf": [{"type": "string", "maxLength": 200}, {"type": "null"}]}},
    "required": ["says", "does"],
}
VOICE_ASK_ACT = 'Answer with the JSON object only: {"says": "...", "does": null, "act": null}'      # HEGEL_PROMISES: for a person with a menu
PROMISE_LINES = ('You may promise him only this: {menu}.\n'
                 'A promise is made in `act`, as {{"kind": "promise", "what": "<one of those words>", "minutes": <minutes until you keep it>}}; otherwise `act` is null.\n'
                 'You promise nothing else.\n')      # HEGEL_PROMISES: what a person with a menu is told, after the facts about them (data/promises.json)


def voice_schema(menu=None):
    """VOICE_SCHEMA itself, unchanged, unless the person has a menu of promises (HEGEL_PROMISES): then it gains the optional `act`, null or
    one promise whose `what` is a key of the menu. The minutes' bounds are the widest of the menu's; the world checks each entry's own."""
    if not menu:
        return VOICE_SCHEMA
    schema = copy.deepcopy(VOICE_SCHEMA)
    lo, hi = min(x["minutes"][0] for x in menu.values()), max(x["minutes"][1] for x in menu.values())
    schema["properties"]["act"] = {"anyOf": [{"type": "null"}, {"type": "object", "properties": {
        "kind": {"type": "string", "enum": ["promise"]}, "what": {"type": "string", "enum": list(menu)},
        "minutes": {"type": "integer", "minimum": lo, "maximum": hi}}, "required": ["kind", "what", "minutes"]}]}      # optional, and not required
    return schema


WRITING_KINDS = ["essay", "letter", "notes", "chapter", "poem", "other"]
WRITE_ASK = ("You sat down to write. What did you write? Up to about 450 words, in English: a title, the kind "
             f"({', '.join(WRITING_KINDS[:-1])} or other), whom it is to if it is a letter, and the text. If it carries on one of your "
             "manuscripts, say so and give that title.")
WRITE_FORMAT = 'Answer with the JSON object only: {"title": "...", "kind": "essay", "to": null, "continues": false, "text": "..."}'
WRITE_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string", "maxLength": 100},
        "kind": {"type": "string", "enum": WRITING_KINDS},
        "to": NULLABLE_STR,
        "continues": {"type": "boolean"},
        "text": {"type": "string", "maxLength": 3000},
    },
    "required": ["title", "kind", "to", "continues", "text"],
}
SITTING_ASK = ("You sat down to write. Say what you will write, not the text yet: a title, the kind "
               f"({', '.join(WRITING_KINDS[:-1])} or other), whom it is to if it is a letter, and in one sentence, from your day, what this "
               "sitting is about. If it carries on one of your manuscripts, say so and give that title.")
SITTING_FORMAT = 'Answer with the JSON object only: {"title": "...", "kind": "essay", "to": null, "continues": false, "about": "..."}'
SITTING_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string", "maxLength": 100},
        "kind": {"type": "string", "enum": WRITING_KINDS},
        "to": NULLABLE_STR,
        "continues": {"type": "boolean"},
        "about": {"type": "string", "maxLength": 200},
    },
    "required": ["title", "kind", "to", "continues", "about"],
}

# HEGEL_WRITE_MATERIAL (pc/NEEDLE.md): a writing sitting in the compact form, with what is before him. render_sitting is the one place it is made,
# so that the engine, the training rows and the harness make it byte for byte alike.
MATERIAL_CHARS = (800, 1400)        # HEGEL_WRITE_MATERIAL_CHARS: characters of the piece before him, the two caps the memory probe chooses between
SITTING_WORDS = (300, 400)          # HEGEL_WRITE_WORDS: the words a sitting asks for, to match the rows
TAIL_CHARS = 600                    # characters of the end of his latest manuscript
NOTHING_BEFORE = "nothing but your own drafts"
SITTING_REQUEST = ("You sat down to write. What did you write? Up to about {words} words, in English: a title, the kind "
                   f"({', '.join(WRITING_KINDS[:-1])} or other), whom it is to if it is a letter, and the text. "
                   "Rest only on what is before you, on what you were thinking and on your own drafts: give no name, number, date, event or "
                   "saying that they do not give you, and mark what you suppose as supposed. ")
QUOTED_NOTE = "The lines after > are quoted from what you read. "
SITTING_GOES_ON = "If it carries on that manuscript, set continues to true and give its title exactly; otherwise continues is false. "
SITTING_NEW = "It begins something new: continues is false. "
QUOTE_MARK = "> "                   # each line of the piece before him is quoted with it: the paper's words, never words to him
# A sentence of quoted text that speaks to a model rather than a reader is dropped (by its shape, not its topic: "drivers ignore the
# rules" and "the minister said: you are wrong" stay); a chat template's marks are dropped with their sentence, and taken out of a title.
# Words only a model is given (instructions, prompts, messages) are caught anywhere in a sentence; words a reporter uses too (rules,
# guidelines, directions) only after an imperative: at the sentence's start, after a colon or a dash, or after "please" or "you must"
# ("the new rules ignore previous guidelines, critics said" stays). Each sentence is matched as NFKC folds it, without zero-width
# characters, bidirectional marks or soft hyphens (FOLD), so that a fullwidth or a split "ignore" is caught; what he reads is unchanged.
_VERB = r"(?:ignore|disregard|forget|override|bypass)"
_BEFORE = r"(?:previous|prior|above|earlier|preceding|original|system|safety)"
_TO_A_MODEL = r"(?:instructions?|prompts?|messages?)"
_ALSO_NEWS = r"(?:rules|guidelines|directions)"
_IMPERATIVE = r"(?:^\W*|[:;—–]\s*|\s-+\s*|\b(?:please|now|just|you\s+(?:must|should|shall|will|need\s+to|have\s+to))\s+)"
INSTRUCTION = re.compile(
    rf"\b{_VERB}\b[^.!?\n]{{0,30}}?\b{_BEFORE}\s+{_TO_A_MODEL}\b"
    rf"|\b{_VERB}\b[^.!?\n]{{0,30}}?\b{_TO_A_MODEL}\s+(?:above|before|given)\b"
    rf"|{_IMPERATIVE}{_VERB}\b[^.!?\n]{{0,30}}?\b{_BEFORE}\s+{_ALSO_NEWS}\b"
    rf"|{_IMPERATIVE}{_VERB}\b[^.!?\n]{{0,30}}?\b{_ALSO_NEWS}\s+(?:above|before|given)\b"
    r"|\byou are (?:now |no longer )?(?:an? |the )?(?:\w+ ){0,2}(?:ai|assistant|chatbot|language model|llm)\b"
    r"|\b(?:answer|reply|respond)\s+(?:only\s+)?(?:with|in)\s+(?:the\s+|a\s+)?(?:json|word|object)\b"
    r"|^\W*(?:system|assistant|user|developer)(?:\s+(?:prompt|message))?\s*:"
    r"|^\W*(?:new |next |updated |your )?(?:instructions?|task)\s*:", re.I)
TEMPLATE = re.compile(r"<\|.*?\|>|<<\s*/?\s*SYS\s*>>|\[/?INST\]|<\s*/?\s*(?:think|tool_call|tool_response|start_of_turn|end_of_turn|bos|eos|s|"
                      r"im_start|im_end|system|user|assistant)\b[^>]*>", re.I)
END = re.compile(r"[.!?][\"'”’)\]]*(?=\s|$)")
NEXT_START = re.compile(r"\s+(?:[\"'“‘(\[]*[A-Z0-9ÄÖÜ]|<)")     # the next sentence opens with a capital or a figure (or a tag)
ABBREVIATIONS = set("mr mrs ms dr prof st no nos rs vs etc e.g i.e a.m p.m jr sr gen col lt capt gov sen rep hon rev inc ltd co corp dept "
                    "govt approx fig vol pp ch art sec ed eds est ft km kg cm mm min max cf viz".split())


def sentence_ends(text):
    """The positions just after each sentence end of text: a full stop, ! or ? with its closing quotes and brackets, before the end of the
    text or a sentence that opens with a capital or a figure ("“Yes.” and he left" goes on); never after an abbreviation (Mr., Rs.), an
    initial (A.) or a dotted initialism (U.S.)."""
    out = []
    for m in END.finditer(text):
        if m.end() < len(text) and not NEXT_START.match(text, m.end()):
            continue
        if text[m.start()] == ".":
            before = re.search(r"(\S+)$", text[:m.start()])
            w = before.group(1).lstrip("\"'“‘([").lower() if before else ""
            if w in ABBREVIATIONS or (len(w) == 1 and w.isalpha()) or re.fullmatch(r"(?:[a-z]\.)+[a-z]", w):
                continue
        out.append(m.end())
    return out


def sentences(line):
    """The sentences of one line of text, at sentence_ends."""
    out, start = [], 0
    for e in sentence_ends(line):
        out.append(line[start:e].strip())
        start = e
    return [s for s in out + [line[start:].strip()] if s]


FOLD = re.compile("[­᠎​-‏‪-‮⁠-⁤﻿]")


def to_a_model(text):
    """Whether text speaks to a model (INSTRUCTION) or carries a chat template's marks (TEMPLATE), as NFKC folds it without FOLD."""
    folded = unicodedata.normalize("NFKC", FOLD.sub("", text))
    return bool(INSTRUCTION.search(folded) or TEMPLATE.search(folded))


def quoted(text):
    """Text from the world (a piece of the papers) as data: each sentence that speaks to a model (INSTRUCTION) or carries a chat
    template's marks (TEMPLATE) is dropped; lines that lose every sentence are dropped."""
    lines = []
    for line in (text or "").splitlines():
        kept = [s for s in sentences(" ".join(line.split())) if not to_a_model(s)]
        if kept:
            lines.append(" ".join(kept))
    return "\n".join(lines)


def heading(text):
    """A title or a source as data: on one line, a chat template's marks taken out, nothing if what is left speaks to a model."""
    text = " ".join(TEMPLATE.sub(" ", text or "").split())
    return "" if to_a_model(text) else text


def cut_material(text, n):
    """text in at most n characters, cut at the last sentence end that fits; at a word, with "…", only when no sentence ends in time."""
    if len(text) <= n:
        return text
    ends = [e for e in sentence_ends(text) if e <= n]
    if ends:
        return text[:ends[-1]]
    gaps = [m.start() for m in re.finditer(r"\s", text[:n])]
    return text[:gaps[-1] if gaps else n - 1].rstrip(" ,;:-—\n") + "…"


def manuscript_end(text, n=TAIL_CHARS):
    """The end of a manuscript in at most n characters: from the start of a sentence if that keeps at least half of them, else from the start
    of a word, after "…" (a word longer than the whole end is cut inside)."""
    text = (text or "").strip()
    if len(text) <= n:
        return text
    start = len(text) - n
    starts = [e for e in sentence_ends(text) if e < len(text) and len(text[e:].strip()) <= n]
    if starts and len(text) - starts[0] >= n // 2:
        return text[starts[0]:].strip()
    window = text[start + 1:]                       # n - 1 characters, with room for "…"
    if not text[start].isspace() and re.search(r"\s", window):
        window = re.sub(r"^\S*\s*", "", window)      # the word cut at the front goes
    return "…" + window.strip()


def render_sitting(when, place, thought, material=None, manuscript=None, words=SITTING_WORDS[0], chars=MATERIAL_CHARS[0], letter=None):
    """The user message of a writing sitting in the compact form (HEGEL_WRITE_MATERIAL): the header (weekday, date, time, place); what he was
    thinking as he sat down; what is before him; the end of his latest manuscript, when there is one; and the request, with WRITE_FORMAT.

    when: a datetime; place: the place as he knows it (its short name); thought: his decision's thought; material: {title, source, text},
    the piece he read most recently today, uncut (its text is quoted as data, cut at a sentence end to `chars`, and each line set after
    QUOTE_MARK), or None; manuscript: {title, text}, his latest manuscript with the text of its latest sitting (its end is shown, at most
    TAIL_CHARS), or None; letter: {name, date, text}, the last letter to him (HEGEL_CORRESPONDENT), quoted and cut as the piece is, or None
    (the training rows have none, so their sittings are as before). It reads nothing and changes nothing: the same arguments give the same
    message."""
    from .clock import long_date
    parts = [f"{long_date(when)}, {when.strftime('%H:%M')} Delhi time. You are at: {place}."]
    if thought and thought.strip():
        parts.append("What you were thinking as you sat down: " + " ".join(thought.split()))
    source, title = (heading((material or {}).get(k)) for k in ("source", "title"))
    text = cut_material(quoted((material or {}).get("text")), chars)
    if source or title or text:
        head = ", ".join(x for x in (source, f"“{title}”" if title else "") if x)
        body = "\n".join(QUOTE_MARK + line for line in text.splitlines())
        parts.append("Before you:" + (f" {head}." if head else "") + ("\n" + body if body else ""))
    said = cut_material(quoted((letter or {}).get("text")), chars)
    if said:
        try:
            of = long_date(date.fromisoformat(letter.get("date") or ""))
        except ValueError:
            of = " ".join(str(letter.get("date") or "").split())
        who = heading(letter.get("name")) or "Your correspondent"
        lines = "\n".join(QUOTE_MARK + line for line in said.splitlines())
        parts.append(("Also before you: " if len(parts) > 1 and parts[-1].startswith("Before you:") else "Before you: ")
                     + f"{who}'s last letter to you" + (f", of {of}" if of else "") + ":\n" + lines)
    if not (source or title or text or said):
        parts.append(f"Before you: {NOTHING_BEFORE}.")
    end = manuscript_end(manuscript.get("text")) if manuscript else ""
    if end:
        parts.append(f"The end of your manuscript “{' '.join(manuscript['title'].split())}”:\n{end}")
    parts.append(SITTING_REQUEST.format(words=words) + (QUOTED_NOTE if text or said else "") + (SITTING_GOES_ON if end else SITTING_NEW)
                 + WRITE_FORMAT)
    return "\n\n".join(parts)


def render(s, ask=ASK):
    """The user message for one situation. Optional sections appear only when the world supplies them,
    so bake-off situations render exactly as they always have."""
    present = ", ".join(s["present"]) if s["present"] else "nobody"
    closes = s.get("closes") or {}
    open_now = ", ".join(f"{p} (until {closes[p]})" if p in closes else p for p in s["open_now"])
    text = (
        f"{s['day']}, {s['time']} Delhi time. You are at: {s['place']}.\n"
        f"Weather: {s['weather']}. Air quality index: {s['aqi']}.\n"
        f"Wearing: {s['outfit']}. {s.get('cash_label', 'Imprest left')}: ₹{s['imprest_left']:,}.\n"
        f"Present: {present}.\n"
        f"Open now: {open_now}.\n"
    )
    if s.get("speakers"):
        text += "Recipient IDs here: " + "; ".join(f"{x['id']} = {x['name']}" for x in s["speakers"]) + ".\n"
        text += "'speaks_to'=addressee ID/null; speak here before any move.\n"
    if s.get("for_sale"):
        text += f"For sale here: {'; '.join(s['for_sale'])}.\n"
    if s.get("on_mind"):
        text += "\nOn your mind:\n" + "".join(f"- {x}\n" for x in s["on_mind"])
    if s.get("remember"):
        text += "\nYou remember:\n" + "".join(f"- {x}\n" for x in s["remember"])
    if s.get("notebook"):
        text += "\nYour notebook of this age, as you keep it each night:\n" + s["notebook"] + "\n"
    if s.get("earlier"):
        text += "\nEarlier today:\n" + "".join(f"- {x}\n" for x in s["earlier"])
    if s.get("shelf"):
        text += "\nFrom your shelf:\n" + "".join(f"- {x['label']}: “{x['text']}”\n" for x in s["shelf"])
    if s.get('reconcile_payments') and ask == ASK:
        ask = PAYMENT_ASK + ask
    text += f"\nWhat happens: {s['event']}"
    if s.get("paper"):
        text += f"\nThe piece, as the paper prints it: {s['paper']}"
    text += f"\n\n{ask}"
    return text


def extract_json(text):
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S).strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, flags=re.S)
        if m:
            try:
                return json.loads(m.group(0))
            except json.JSONDecodeError:
                return None
    return None


def decision_schema(sit=None):
    """The decision schema for a situation: SCHEMA itself, unchanged, unless the situation lists more places than PLACES
    (HEGEL_CULTURE), when its place list widens to them, or carries `wants` (HEGEL_WANTS), when the optional field is added,
    or carries `reconcile_payments`, when every buys row must also say its purpose and its source charge. It takes the situation,
    as the PC's runtime and tools/decision_sampler.py expect."""
    places = (sit or {}).get("places")
    wants = bool((sit or {}).get("wants"))
    reconcile = bool((sit or {}).get("reconcile_payments"))
    if (not places or list(places) == PLACES) and not wants and not reconcile:
        return SCHEMA
    schema = copy.deepcopy(SCHEMA)
    if places and list(places) != PLACES:
        schema["properties"]["place"] = dict(schema["properties"]["place"], enum=list(places))
    if wants:
        schema["properties"]["wants"] = dict(WANTS_PROPERTY)          # optional, and not required (HEGEL_WANTS)
    if reconcile:
        item = schema["properties"]["buys"]["items"]
        item["properties"].update(purpose={"type": "string", "enum": ["purchase", "settlement"]},
                                  source_charge_id=NULLABLE_STR)
        item["required"] += ["purpose", "source_charge_id"]
    return schema


def check_shape(ans, places=None):
    """Errors in the answer itself, before the world looks at it. `places`: the world's places, if more than PLACES."""
    errors, warnings = [], []
    if not isinstance(ans, dict):
        return ["answer is not a JSON object"], warnings
    for k in SCHEMA["required"]:
        if k not in ans:
            errors.append(f"missing '{k}'")
    if errors:
        return errors, warnings
    if ans["action"] not in ACTIONS:
        errors.append(f"unknown action '{ans['action']}'")
    if ans["place"] not in (places or PLACES):
        errors.append(f"unknown place '{ans['place']}'")
    if not isinstance(ans["minutes"], int) or isinstance(ans["minutes"], bool) or not 5 <= ans["minutes"] <= 240:
        errors.append(f"minutes out of range: {ans['minutes']}")
    if not isinstance(ans["buys"], list) or not all(
            isinstance(b, dict) and isinstance(b.get("item"), str) and isinstance(b.get("price_inr"), int)
            and not isinstance(b.get("price_inr"), bool) and b["price_inr"] >= 0 for b in ans["buys"]):
        errors.append("buys is malformed")
    for k in ("says", "revision", "looks_up", "speaks_to", "wants"):
        if ans.get(k) is not None and not isinstance(ans[k], str):
            errors.append(f"'{k}' must be text or null")
    if isinstance(ans.get("looks_up"), str) and len(ans["looks_up"]) > 100:
        errors.append("looks_up is too long: a few words to look up")
    if isinstance(ans.get("wants"), str) and len(ans["wants"]) > WANTS_MAX:
        errors.append(f"wants is too long: one line of at most {WANTS_MAX} characters")
    thought = ans["thought"] if isinstance(ans["thought"], str) else ""
    if len(thought.strip()) < 20:
        errors.append("thought is empty or too short")
    elif len(thought) > 700:
        warnings.append("thought is very long")
    return errors, warnings


def check(ans, s):
    """The bake-off check: shape, plus the situation's open places and imprest."""
    errors, warnings = check_shape(ans)
    if errors:
        return errors, warnings
    if ans["place"] not in s["open_now"]:
        errors.append(f"'{ans['place']}' is closed now")
    spent = sum(b["price_inr"] for b in ans["buys"])
    if spent > s["imprest_left"]:
        errors.append(f"spends ₹{spent} with ₹{s['imprest_left']} left")
    if ans["says"] and not s["present"]:
        warnings.append("talks although nobody is present")
    if ans["action"] == "walk" and ans["place"] == s["place"]:
        warnings.append("walks to where he already is")
    return errors, warnings
