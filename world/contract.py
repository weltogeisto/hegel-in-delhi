"""The contract between the world and the mind: what the mind is told and what it must answer.

The bake-off and the live world both use this module, so the bake-off tests exactly the
interface the world will use.
"""
import copy
import json
import re

from .clock import long_date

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
SITTING_GOES_ON = "If it carries on that manuscript, set continues to true and give its title exactly; otherwise continues is false. "
SITTING_NEW = "It begins something new: continues is false. "
INSTRUCTION = re.compile(r"^\W*(?:ignore\b|disregard\b|system\s*:|assistant\s*:|user\s*:|you are\b|###|answer with\b|respond (?:only|with)\b|"
                         r"(?:new )?instructions?\s*:)", re.I)      # a line or sentence of quoted text that is shaped like an instruction to him
TEMPLATE = re.compile(r"<\|[^|>]*\|>|</?think>|\[/?INST\]|<<SYS>>", re.I)          # a chat template's marks inside quoted text
QUOTED_END = re.compile(r"[.!?][\"'”’)\]]*(?=\s|$)")
SENTENCE_GAP = re.compile(r"(?:(?<=[.!?])|(?<=[.!?][\"'”’)\]]))\s+")      # the space after a sentence, a closing quote or bracket included


def quoted(text):
    """Text from the world (a piece of the papers) quoted as data: each line, and each sentence of a line, that is shaped like an instruction
    (it opens with "ignore", "system:", "assistant:", "you are", "###" and the like) or carries a chat template's marks is dropped."""
    lines = []
    for line in (text or "").splitlines():
        kept = [s for s in SENTENCE_GAP.split(" ".join(line.split())) if s and not INSTRUCTION.match(s) and not TEMPLATE.search(s)]
        if kept:
            lines.append(" ".join(kept))
    return "\n".join(lines)


def cut_material(text, n):
    """text in at most n characters, cut at the last sentence end that fits; at a word, with "…", only when no sentence ends in time."""
    if len(text) <= n:
        return text
    ends = [m.end() for m in QUOTED_END.finditer(text) if m.end() <= n]
    if ends:
        return text[:ends[-1]]
    return text[:n - 1].rsplit(" ", 1)[0].rstrip(" ,;:-—") + "…"


def manuscript_end(text, n=TAIL_CHARS):
    """The end of a manuscript in at most n characters: from the start of a sentence if that keeps at least half of them, else from the start
    of a word, after "…"."""
    text = (text or "").strip()
    if len(text) <= n:
        return text
    window = text[-n:]
    starts = [m.end() for m in QUOTED_END.finditer(window) if m.end() < len(window)]
    if starts and len(window) - starts[0] >= n // 2:
        return window[starts[0]:].strip()
    rest = window[1:]
    if not window[0].isspace():
        rest = re.sub(r"^\S*\s*", "", rest)
    return "…" + rest.strip()


def render_sitting(when, place, thought, material=None, manuscript=None, words=SITTING_WORDS[0], chars=MATERIAL_CHARS[0]):
    """The user message of a writing sitting in the compact form (HEGEL_WRITE_MATERIAL): the header (weekday, date, time, place); what he was
    thinking as he sat down; what is before him; the end of his latest manuscript, when there is one; and the request, with WRITE_FORMAT.

    when: a datetime; place: the place as he knows it (its short name); thought: his decision's thought; material: {title, source, text},
    the piece he read most recently today, uncut (its text is quoted as data and cut at a sentence end to `chars`), or None; manuscript:
    {title, text}, his latest manuscript with the text of its latest sitting (its end is shown, at most TAIL_CHARS), or None.
    It reads nothing and changes nothing: the same arguments give the same message."""
    parts = [f"{long_date(when)}, {when.strftime('%H:%M')} Delhi time. You are at: {place}."]
    if thought and thought.strip():
        parts.append("What you were thinking as you sat down: " + " ".join(thought.split()))
    if material:
        source, title = (" ".join((material.get(k) or "").split()) for k in ("source", "title"))
        head = ", ".join(x for x in (source, f"“{title}”" if title else "") if x)
        text = cut_material(quoted(material.get("text")), chars)
        parts.append("Before you:" + (f" {head}." if head else "") + ("\n" + text if text else ""))
    else:
        parts.append(f"Before you: {NOTHING_BEFORE}.")
    end = manuscript_end(manuscript.get("text")) if manuscript else ""
    if end:
        parts.append(f"The end of your manuscript “{' '.join(manuscript['title'].split())}”:\n{end}")
    parts.append(SITTING_REQUEST.format(words=words) + (SITTING_GOES_ON if end else SITTING_NEW) + WRITE_FORMAT)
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
