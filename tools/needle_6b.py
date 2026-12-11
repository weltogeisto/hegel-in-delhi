"""Training 6b (pc/NEEDLE.md, decision 2(ii), Welt's yes of 11 Dec): Qwen4-35B-A3B's own drafts, chosen by code, as targets for an
argument adapter on his Qwen.

  events    Wikipedia's current-events pages, a day a page (one request at a time, with a pause), parsed into the news items they list.
  objects   about 400 of those items, as the piece before him: the item and the introduction of its article. Items that touch a
            ceiling brief (SMOKE and DEV-C) are dropped by code, and only days before 10 December are used, so DEV-P and SEALED
            (pieces collected 10-13 December) cannot be among them.
  requests  three drafts an object for Qwen4 at reasoning "low": the compact sitting with mind/soul-write.md, and below what is before
            him, three passages of his shelf on the object (world/shelf.py pick). The training rows leave the shelf out, so the
            adapter must carry what Qwen4 was given.
  select    one draft an object, by code only: a valid writing object, not cut off, a new piece (continues false), within the words,
            no name from after 1831 that the call has not met, no 12-word run from his books or from the object, and the fewest
            unsupported particulars, at most one. Neon never chooses.
  rows      the chosen drafts as training rows: the served writing call without the shelf, through the plain server's
            /apply-template with thinking off, and the draft as the target; rows longer than Training 5's proven length are dropped.

Standard library only (with the repository's world/ and tools/)."""
import argparse
import hashlib
import json
import random
import re
import sys
import time
import urllib.parse
from datetime import date, datetime, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO), str(REPO / "tools")]

WIKI = "https://en.wikipedia.org"
FIRST, LAST = date(2026, 10, 1), date(2026, 12, 9)   # DEV-P's pieces are collected 10-11 December and SEALED's 12-13 December
SEED = 1832
DRAFTS = 3
OBJECTS = 400
MIN_ITEM = 140             # characters of an item: shorter items ("X wins the election.") give him too little before him
INTRO = 700                # characters of the article's introduction kept (render_sitting cuts the whole piece to MATERIAL_CHARS)
DAY_CAP = 9                # items of one day at most, so the objects spread over the weeks
SKIP_CATEGORIES = {"Sports"}   # a result gives him little to argue from
SOURCE = "Wikipedia, current events"
TEMPERATURE = 0.7
MAX_TOKENS = 3148
SHELF_K = 3
REQUEST_WORDS = 200               # Qwen4 is asked for "up to about 200 words": asked for 450 on the ladder it wrote 423-735 (median 562)
MIN_WORDS, MAX_WORDS = 120, 280   # a target must fit Training 5's proven 1,416 tokens with the served call; rows drops what does not
BOX_OUT = "/home/ai/ladder/out"   # the sealed box's output: a stream that did not reply in full leaves no REPLIES file, only receipts
MAX_PARTICULARS = 1
HELD_SHARE, HELD_MIN = 0.1, 30
OVERLAP_WORDS = 4          # an item sharing this many content words with a ceiling brief's headline and object is dropped
THOUGHTS = ("What I read this morning has stayed with me, and I want to think it through.",
            "I want to understand what this news is turning into.",
            "Something in this report will not leave me alone.",
            "This is news to me, and I want to work out what it means.",
            "I read this and want to see what lies inside it.",
            "There is more in this report than the report says.")
STOP = set("""about after again against also among another because been before being between both could during each from have
having into more most other over said says same some such than that their them then there these they this those through under until
were what when where which while with would will your year years first second last new news report reports reported week weeks
month months today yesterday announces announced announce people government""".split())


def rows(path):
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


def put(path, items):
    data = "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in items)
    Path(path).write_text(data, encoding="utf-8", newline="\n")
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def write_json(path, obj):
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


# ── events ──────────────────────────────────────────────────────────

LINK = re.compile(r"\[\[([^\[\]|]+)(?:\|([^\[\]]*))?\]\]")
EXTERNAL = re.compile(r"\[(?:https?:)?//[^\s\]]+(?:\s[^\]]*)?\]")
TEMPLATE = re.compile(r"\{\{[^{}]*\}\}")
REF = re.compile(r"<ref[^>/]*/>|<ref[^>]*>.*?</ref>|<!--.*?-->", re.S)
CATEGORY = re.compile(r"^'''(.+?)'''\s*$")
BULLET = re.compile(r"^(\*+)\s*(.*)$")


def page_title(day):
    return f"Portal:Current_events/{day.year}_{day.strftime('%B')}_{day.day}"


def plain(wikitext):
    """(text, links): a line of wikitext as plain text, and the articles it links to, in order."""
    s = REF.sub("", wikitext)
    for _ in range(3):
        s = TEMPLATE.sub("", s)
    s = EXTERNAL.sub("", s)
    links = []
    def link(m):
        target, shown = m.group(1).strip(), m.group(2)
        if re.match(r"(?i)(file|image|category):", target):
            return ""
        links.append(target.split("#")[0].strip())
        return (shown if shown is not None else target).strip()
    s = LINK.sub(link, s)
    s = s.replace("'''", "").replace("''", "")
    s = re.sub(r"<[^>]+>", "", s)
    return " ".join(s.split()).strip(), [l for l in links if l]


def parse_day(wikitext, day):
    """The news items of a day page: a bullet with a sentence of at least 8 words, under its category and the topics above it."""
    items, category, topics = [], None, {}
    for line in wikitext.splitlines():
        m = CATEGORY.match(line.strip())
        if m:
            category, topics = plain(m.group(1))[0], {}
            continue
        m = BULLET.match(line.strip())
        if not m or category is None:
            continue
        depth = len(m.group(1))
        text, links = plain(m.group(2))
        topics = {d: t for d, t in topics.items() if d < depth}
        if len(text.split()) >= 8 and re.search(r"[.!?]\W*$", text):
            path = [topics[d] for d in sorted(topics)]
            items.append({"id": f"ce|{day.isoformat()}|{len(items) + 1}", "date": day.isoformat(), "category": category,
                          "topics": [t["text"] for t in path], "topic_links": [l for t in path for l in t["links"]],
                          "text": text, "links": links})
        else:
            topics[depth] = {"text": text, "links": links}
    return items


def fetch_json(url, timeout=30, tries=5, sleep=time.sleep):
    """The JSON at url. A 429 (too many requests) or a 5xx waits as the server asks (Retry-After), else 30 s more each time."""
    import urllib.error
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "hegel-in-delhi-research/1.0 (local research; one request at a time)"})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if (e.code != 429 and e.code < 500) or i == tries - 1:
                raise
            wait = e.headers.get("Retry-After") if e.headers else None
            sleep(int(wait) if wait and wait.isdigit() else 30 * (i + 1))


def cmd_events(out, first=FIRST, last=LAST, fetch=fetch_json, pause=5.0):
    """EVENTS.jsonl in out: the items of every day page from first to last. Pages already fetched (out/pages) are not fetched again."""
    out = Path(out)
    (out / "pages").mkdir(parents=True, exist_ok=True)
    items, missing = [], []
    d = first
    while d <= last:
        cache = out / "pages" / f"{d.isoformat()}.wikitext"
        if not cache.exists():
            q = urllib.parse.urlencode({"action": "parse", "page": page_title(d), "prop": "wikitext", "format": "json", "formatversion": 2})
            try:
                got = fetch(f"{WIKI}/w/api.php?{q}")
            except OSError as e:
                got = {}
                print(f"{d}: {e}", file=sys.stderr)
            text = ((got or {}).get("parse") or {}).get("wikitext")
            if text:
                cache.write_text(text, encoding="utf-8", newline="\n")
            if pause:
                time.sleep(pause)
        if cache.exists():
            items += parse_day(cache.read_text(encoding="utf-8"), d)
        else:
            missing.append(d.isoformat())
        d += timedelta(days=1)
    report = {"days": (last - first).days + 1, "missing": missing, "items": len(items), "EVENTS": put(out / "EVENTS.jsonl", items)}
    write_json(out / "EVENTS.json", report)
    return report


# ── objects ─────────────────────────────────────────────────────────

def words_of(text):
    return {w for w in re.findall(r"[a-z]{4,}", (text or "").casefold()) if w not in STOP}


def ceiling_guard(briefs):
    """(titles, word sets) of the ceiling's briefs: their articles, and the content words of each headline with its object."""
    titles = {t.casefold() for b in briefs for t in (b.get("wiki"), b.get("alt")) if t}
    return titles, [words_of(f"{b.get('headline', '')} {b.get('object', '')}") for b in briefs]


def touches(item, guard):
    titles, sets = guard
    if any(l.casefold() in titles for l in item["links"] + item["topic_links"]):
        return "links a ceiling brief's article"
    w = words_of(item["text"] + " " + " ".join(item["topics"]))
    if any(len(w & s) >= OVERLAP_WORDS for s in sets):
        return "shares words with a ceiling brief"
    return None


def article_of(item):
    """The article to look up for an item: the most specific topic above it, else the item's longest-named link."""
    if item["topic_links"]:
        return item["topic_links"][-1]
    return max(item["links"], key=len) if item["links"] else None


def choose(items, guard, n=OBJECTS, seed=SEED):
    """(chosen, report): n items, spread over the categories in turn and at most DAY_CAP a day, by the seed."""
    rng = random.Random(seed)
    report, by_cat = {"items": len(items), "dropped": {}}, {}
    def drop(why):
        report["dropped"][why] = report["dropped"].get(why, 0) + 1
    seen = set()
    for it in items:
        key = " ".join(it["text"].casefold().split())
        if not FIRST.isoformat() <= it["date"] <= LAST.isoformat():
            drop("outside the days")
        elif it["category"] in SKIP_CATEGORIES:
            drop("sports")
        elif len(it["text"]) < MIN_ITEM:
            drop("item too short")
        elif key in seen:
            drop("repeated item")
        elif not article_of(it):
            drop("no article")
        elif touches(it, guard):
            drop(touches(it, guard))
        else:
            seen.add(key)
            by_cat.setdefault(it["category"], []).append(it)
    for v in by_cat.values():
        rng.shuffle(v)
    cats = sorted(by_cat)
    rng.shuffle(cats)
    chosen, per_day = [], {}
    while len(chosen) < n and any(by_cat[c] for c in cats):
        for c in cats:
            while by_cat[c]:
                it = by_cat[c].pop()
                if per_day.get(it["date"], 0) < DAY_CAP:
                    per_day[it["date"]] = per_day.get(it["date"], 0) + 1
                    chosen.append(it)
                    break
                drop("day full")
            if len(chosen) >= n:
                break
    report["chosen"] = len(chosen)
    report["categories"] = {c: sum(x["category"] == c for x in chosen) for c in sorted({x["category"] for x in chosen})}
    return chosen, report


BATCH = 20                 # titles a request: the API gives plain introductions for at most 20 pages at once (exlimit)


def introductions(titles, fetch=fetch_json):
    """{asked title: {title, text, url} or None}: the introductions of English Wikipedia articles, in one request for up to BATCH titles,
    following the API's normalisations and redirects back to the title asked."""
    q = urllib.parse.urlencode({"action": "query", "prop": "extracts", "exintro": 1, "explaintext": 1, "redirects": 1, "exlimit": BATCH,
                                "format": "json", "formatversion": 2, "titles": "|".join(titles)})
    data = (fetch(f"{WIKI}/w/api.php?{q}") or {}).get("query") or {}
    alias = {}
    for k in ("normalized", "redirects"):
        for m in data.get(k) or []:
            alias[m["from"]] = m["to"]
    pages = {p.get("title"): p for p in data.get("pages") or []}
    out = {}
    for t in titles:
        name = t
        for _ in range(3):
            name = alias.get(name, name)
        p = pages.get(name)
        text = " ".join(str((p or {}).get("extract") or "").split())
        out[t] = {"title": name, "text": text, "url": f"{WIKI}/wiki/{urllib.parse.quote(name.replace(' ', '_'))}"} if text else None
    return out


def cmd_objects(events, ceiling, out, n=OBJECTS, fetch=fetch_json, pause=5.0):
    """OBJECTS.jsonl: the chosen items, each with the introduction of its article (Wikipedia, CC BY-SA 4.0) and its material.
    Choosing takes 1.25 n items, since some articles have no introduction."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    guard = ceiling_guard(json.loads(Path(ceiling).read_text(encoding="utf-8")))
    pool, report = choose(rows(events), guard, n=round(n * 1.25))
    cache_path = out / "INTROS.json"
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    todo = sorted({article_of(it) for it in pool} - set(cache))
    for i in range(0, len(todo), BATCH):
        try:
            cache.update(introductions(todo[i:i + BATCH], fetch))
        except OSError as e:
            print(f"introductions {i}: {e}", file=sys.stderr)
        write_json(cache_path, cache)
        if pause:
            time.sleep(pause)
    objects = []
    for it in pool:
        if len(objects) >= n:
            break
        title = article_of(it)
        got = cache.get(title)
        intro = cut(got["text"], INTRO) if got else ""
        if len(intro) < 200:
            report["dropped"]["no introduction"] = report["dropped"].get("no introduction", 0) + 1
            continue
        material = {"source": SOURCE, "title": got["title"], "text": it["text"] + "\n" + intro}
        objects.append(dict(it, article=got["title"], url=got["url"], licence="CC BY-SA 4.0", material=material))
    report.update(objects=len(objects), OBJECTS=put(out / "OBJECTS.jsonl", objects), events_sha256=sha(events))
    write_json(out / "OBJECTS.json", report)
    return report


def cut(text, n):
    from world import contract
    return contract.cut_material(" ".join(text.split()), n)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ── requests ────────────────────────────────────────────────────────

def sitting_of(obj, seed=SEED):
    """(when, place, thought) of an object's sitting, by its id: its own day, between 07:00 and 21:50, one of his places."""
    from needle_rows import PLACE_SHORTS
    h = int(hashlib.sha256(f"{seed}|{obj['id']}".encode()).hexdigest(), 16)
    rng = random.Random(h)
    d = date.fromisoformat(obj["date"])
    when = datetime(d.year, d.month, d.day, rng.randrange(7, 22), rng.choice((0, 10, 20, 30, 40, 50)))
    return when, rng.choice(PLACE_SHORTS), THOUGHTS[h % len(THOUGHTS)]


def user_of(obj, seed=SEED, words=None):
    """The sitting of an object, as the world renders it. The rows use the served words (render_sitting's default); Qwen4's
    requests ask for REQUEST_WORDS."""
    from world import contract
    when, place, thought = sitting_of(obj, seed)
    more = {"words": words} if words else {}
    return contract.render_sitting(when, place, thought, obj["material"], **more)


def with_shelf(user, items):
    """The sitting with "From your shelf" (as contract.render prints it) set before the request."""
    from world import contract
    if not items:
        return user
    block = "From your shelf:\n" + "".join(f"- {x['label']}: “{x['text']}”\n" for x in items)
    at = user.rfind("\n\n" + contract.SITTING_REQUEST[:24])
    if at < 0:
        raise ValueError("the sitting has no request")
    return user[:at] + "\n\n" + block.rstrip("\n") + user[at:]


def shelf_for(obj, books):
    parts = [(obj["text"], 1.0), (" ".join(obj["topics"]), 0.6), (obj.get("article") or "", 0.5)]
    return books.pick(parts, k=SHELF_K)


def build_requests(objects, books, system, seed=SEED, drafts=DRAFTS):
    from world import contract
    reqs, meta = [], []
    for obj in objects:
        items = shelf_for(obj, books)
        if not items:
            continue
        user = with_shelf(user_of(obj, seed, REQUEST_WORDS), items)
        for k in range(drafts):
            s = int(hashlib.sha256(f"{seed}|{obj['id']}|{k}".encode()).hexdigest()[:8], 16)
            reqs.append({"id": f"6b|{obj['id']}|d{k}", "schema": contract.WRITE_SCHEMA,
                         "params": {"seed": s, "temperature": TEMPERATURE, "max_tokens": MAX_TOKENS, "cache_prompt": False,
                                    "template_kwargs": {"enable_thinking": True, "reasoning_effort": "low"}},
                         "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]})
        meta.append({"id": obj["id"], "shelf": [{k: x[k] for k in ("id", "label", "text")} for x in items]})
    return reqs, meta


def cmd_requests(objects, out, seed=SEED, drafts=DRAFTS):
    from needle_rows import served
    from world import shelf
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    books = shelf.load()
    if books is None:
        raise SystemExit("no shelf index (mind/shelf/index.json.gz)")
    system = served()
    reqs, meta = build_requests(rows(objects), books, system, seed, drafts)
    report = {"objects": len(rows(objects)), "with_shelf": len(meta), "requests": len(reqs), "drafts": drafts, "seed": seed,
              "system_sha256": hashlib.sha256(system.encode("utf-8")).hexdigest(), "objects_sha256": sha(objects),
              "REQUESTS": put(out / "REQUESTS-6b.jsonl", reqs), "SHELF": put(out / "SHELF-6b.jsonl", meta)}
    write_json(out / "REQUESTS.json", report)
    return report


# ── select ──────────────────────────────────────────────────────────

class Copies:
    """12-word runs of his books (world/restyle.py ShelfGuard, the live guard) and of one call's object."""
    def __init__(self, books):
        from world import restyle
        self.restyle = restyle
        if books is None:
            raise ValueError("no shelf: the copy guard cannot run")
        self.guard = restyle.ShelfGuard.from_shelf(books)

    def runs(self, text, obj_text):
        found = list(self.guard.matches(text)) if self.guard else []
        mine = self.restyle.runs_of(obj_text, 12)
        if mine:
            words = self.restyle.folded_words(text)
            for i in range(len(words) - 11):
                if tuple(words[i:i + 12]) in mine:
                    found.append(" ".join(words[i:i + 12]))
        return found


def tidy(w):
    """A writing object as a target: title and text stripped, an empty "to" as null."""
    to = w.get("to")
    to = to.strip() if isinstance(to, str) else to
    return {"title": " ".join(w["title"].split()), "kind": w["kind"], "to": to or None, "continues": bool(w.get("continues")),
            "text": w["text"].strip()}


def judge_draft(req, reply, obj, names, copies, finish=None):
    """The code's view of one draft: (ok, reasons, particulars count, the tidied writing object). A reply cut off (finish "length")
    is refused; so is one addressed to someone (the sitting names no one). The title goes through the gate for names from after
    1831 with the text."""
    import needle
    if finish == "length":
        return False, ["cut off"], None, None
    if "</think>" in reply:
        reply = reply.rsplit("</think>", 1)[1]
    obj_w, errs = needle.writing(reply)
    if errs:
        return False, ["invalid: " + "; ".join(errs)], None, None
    obj_w = tidy(obj_w)
    text, title = obj_w["text"], obj_w["title"]
    reasons = []
    n = len(text.split())
    if not MIN_WORDS <= n <= MAX_WORDS:
        reasons.append(f"words {n}")
    if obj_w["continues"]:
        reasons.append("continues a manuscript it was not given")
    if obj_w["to"] is not None:
        reasons.append("addressed to someone the sitting does not name")
    known = needle.met(req["messages"], None)
    hits = needle.gate(title + "\n" + text, known)
    if hits:
        reasons.append("after 1831: " + ", ".join(sorted(hits)[:5]))
    runs = copies.runs(text, obj["material"]["text"])
    if runs:
        reasons.append(f"copies {len(runs)} run(s)")
    p = needle.particulars(text, needle.call_text(req["messages"]), names)   # the text only: the counter takes capitals for names,
                                                                             # and titles are in title case
    if p["count"] > MAX_PARTICULARS:
        reasons.append(f"particulars {p['count']}")
    return not reasons, reasons, p["count"], obj_w


def select(requests, replies, objects, names, copies):
    by_id = {r["id"]: r for r in replies}
    objs = {o["id"]: o for o in objects}
    groups = {}
    for req in requests:
        groups.setdefault(req["id"].split("|", 1)[1].rsplit("|", 1)[0], []).append(req)
    chosen, report = [], {"objects": len(groups), "drafts": len(requests), "replied": 0, "reasons": {}, "chosen": 0,
                          "particulars_chosen": {}}
    for oid in sorted(groups):
        best = None
        for req in sorted(groups[oid], key=lambda r: r["id"]):
            rep = by_id.get(req["id"])
            if rep is None or not isinstance(rep.get("reply"), str):
                continue
            report["replied"] += 1
            ok, reasons, count, w = judge_draft(req, rep["reply"], objs[oid], names, copies, rep.get("finish_reason"))
            for r in reasons:
                k = r.split(":")[0].split(" ")[0]
                report["reasons"][k] = report["reasons"].get(k, 0) + 1
            if ok and (best is None or count < best[0]):
                best = (count, req["id"], w)
        if best:
            count, rid, w = best
            chosen.append({"id": oid, "draft": rid, "particulars": count,
                           "writing": dict(w, continues=False)})
            report["particulars_chosen"][str(count)] = report["particulars_chosen"].get(str(count), 0) + 1
    report["chosen"] = len(chosen)
    return chosen, report


STREAM = re.compile(r"^REPLIES-(.+)-(\d+)\.jsonl$")


def from_receipts(folder):
    """[{id, reply, finish_reason}] from a box job's receipts: every call that ended with HTTP 200 and no error."""
    out = []
    for b in sorted(Path(folder).glob("*.begin.json")):
        stem = str(b)[:-len(".begin.json")]
        try:
            done = json.loads(Path(stem + ".done.json").read_text(encoding="utf-8"))
            if done.get("error") or done.get("http_status") != 200:
                continue
            choice = json.loads(Path(stem + ".response.bin").read_bytes())["choices"][0]
            text = choice["message"]["content"]
            rid = json.loads(b.read_text(encoding="utf-8"))["request_id"]
        except (OSError, ValueError, KeyError, IndexError, TypeError):
            continue
        if isinstance(text, str):
            out.append({"id": rid, "reply": text, "finish_reason": choice.get("finish_reason")})
    return out


def read_replies(paths, box_out=BOX_OUT):
    """(replies, sources): each REPLIES file that exists; for one that does not (its stream did not reply in full), the receipts
    of its box job, box_out/STEM/job-STEM-N/receipts."""
    reps, sources = [], {}
    for f in paths:
        f = Path(f)
        if f.exists():
            got = rows(f)
            sources[str(f)] = {"file": sha(f), "replies": len(got)}
        else:
            m = STREAM.match(f.name)
            folder = Path(box_out) / m.group(1) / f"job-{m.group(1)}-{m.group(2)}" / "receipts" if m else None
            got = from_receipts(folder) if folder is not None and folder.is_dir() else []
            sources[str(f)] = {"receipts": str(folder) if folder is not None else None, "replies": len(got)}
        reps += got
    return reps, sources


def cmd_select(requests, replies, objects, names, out, box_out=BOX_OUT):
    import needle
    from world import shelf
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    reps, sources = read_replies(replies, box_out)
    chosen, report = select(rows(requests), reps, rows(objects), needle.read_names(names), Copies(shelf.load()))
    report.update(sources=sources, inputs={str(x): sha(x) for x in [requests, objects, names]},
                  CHOSEN=put(out / "CHOSEN-6b.jsonl", chosen))
    write_json(out / "SELECT.json", report)
    return report


# ── rows ────────────────────────────────────────────────────────────

def build_rows(chosen, objects, server, system, seed=SEED):
    from needle_rows import PROVEN_TOKENS, SEQ, SEQ_MARGIN
    objs = {o["id"]: o for o in objects}
    ids = sorted(c["id"] for c in chosen)
    rng = random.Random(seed)
    rng.shuffle(ids)
    held = set(ids[:max(HELD_MIN, round(HELD_SHARE * len(ids)))])
    train, heldout, report = [], [], {"chosen": len(chosen), "dropped": {}}
    for c in sorted(chosen, key=lambda c: c["id"]):
        user = user_of(objs[c["id"]], seed)
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        prompt = server.prompt(messages)
        w = c["writing"]
        target = json.dumps({"title": w["title"], "kind": w["kind"], "to": w["to"], "continues": False, "text": w["text"]}, ensure_ascii=False)
        n = server.tokens(prompt) + server.tokens(target) + 1
        if n > min(SEQ - SEQ_MARGIN, PROVEN_TOKENS):
            report["dropped"]["over the proven length"] = report["dropped"].get("over the proven length", 0) + 1
            continue
        row = {"id": f"t6b|{c['id']}", "prompt": prompt, "target": target, "kind": w["kind"], "tokens": n, "draft": c["draft"],
               "particulars": c["particulars"], "messages": messages}
        (heldout if c["id"] in held else train).append(row)
    report.update(train=len(train), heldout=len(heldout), tokens_max=max((r["tokens"] for r in train + heldout), default=0),
                  kinds={k: sum(r["kind"] == k for r in train + heldout) for k in sorted({r["kind"] for r in train + heldout})},
                  words=sum(len(json.loads(r["target"])["text"].split()) for r in train))
    return train, heldout, report


def cmd_rows(chosen, objects, out, server_url):
    from needle_rows import PROVEN_TOKENS, SEQ, Server, served
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    system = served()
    train, heldout, report = build_rows(rows(chosen), rows(objects), Server(server_url), system)
    report.update(seq=SEQ, proven_tokens=PROVEN_TOKENS, seed=SEED, template_server=server_url,
                  system_sha256=hashlib.sha256(system.encode("utf-8")).hexdigest(),
                  inputs={str(x): sha(x) for x in [chosen, objects]},
                  TRAIN=put(out / "TRAIN.jsonl", train), HELDOUT=put(out / "HELDOUT.jsonl", heldout))
    write_json(out / "ROWS.json", report)
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("events")
    e.add_argument("--out", required=True)
    o = sub.add_parser("objects")
    o.add_argument("--events", required=True)
    o.add_argument("--ceiling", required=True, help="the ceiling's BRIEFS.json (SMOKE and DEV-C), whose topics are left out")
    o.add_argument("--out", required=True)
    o.add_argument("--n", type=int, default=OBJECTS)
    q = sub.add_parser("requests")
    q.add_argument("--objects", required=True)
    q.add_argument("--out", required=True)
    s = sub.add_parser("select")
    s.add_argument("--requests", required=True)
    s.add_argument("--replies", nargs="+", required=True)
    s.add_argument("--objects", required=True)
    s.add_argument("--names", required=True, help="his corpus's name list (pc/exports/needle-counter-20261211/NAMES.txt)")
    s.add_argument("--out", required=True)
    w = sub.add_parser("rows")
    w.add_argument("--chosen", required=True)
    w.add_argument("--objects", required=True)
    w.add_argument("--out", required=True)
    w.add_argument("--template-server", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "events":
        r = cmd_events(a.out)
    elif a.cmd == "objects":
        r = cmd_objects(a.events, a.ceiling, a.out, a.n)
    elif a.cmd == "requests":
        r = cmd_requests(a.objects, a.out)
    elif a.cmd == "select":
        r = cmd_select(a.requests, a.replies, a.objects, a.names, a.out)
    else:
        r = cmd_rows(a.chosen, a.objects, a.out, a.template_server)
    print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main()
