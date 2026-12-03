"""tools/recall.py: the samples of step A, the run against a stand-in llama.cpp server, the scorer and one whole rehearsal. No model, no network."""
import io
import json
import math
import random
import re
import tempfile
import threading
import unittest
import unittest.mock
import urllib.error
import urllib.request
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from tools import recall, run_requests

REAL_URLOPEN = urllib.request.urlopen
PIECE = re.compile(r"\s?\w+|\s?[^\w\s]|\s")
FILL = [" " + w for w in ("der die das und ich nicht ein eine zu den mit von ist war wir auf sich so als dass es im dem er sie wie aber auch noch "
                          "nur oder wenn dann wird sind hat bei nach aus um an zum zur vom durch ueber unter vor man mein dein sein ihr uns euch "
                          "wo was wer wann warum weil doch schon sehr mehr viel alle jede dieser jener keine kein andere anderen eben gar ganz "
                          "bald hier dort heute gestern morgen immer nie oft").split()]
LITERAL_TEXT = recall.FORCED_PROMPT + recall.FORCED_LITERAL


def gbnf_decode(grammar):
    """An independent reading of a `root ::= "..."` line: the string between the quotes with its escapes undone."""
    body = re.fullmatch(r'root ::= "(.*)"\n', grammar, re.S).group(1)
    out, i = [], 0
    while i < len(body):
        ch = body[i]
        if ch != "\\":
            out.append(ch)
            i += 1
            continue
        nxt = body[i + 1]
        if nxt in "\\\"":
            out.append(nxt)
            i += 2
        elif nxt in "nrt":
            out.append({"n": "\n", "r": "\r", "t": "\t"}[nxt])
            i += 2
        else:
            size = {"x": 2, "u": 4, "U": 8}[nxt]
            out.append(chr(int(body[i + 2:i + 2 + size], 16)))
            i += 2 + size
    return "".join(out)


class Toy:
    """A toy deterministic language model: words are tokens; it knows some texts by heart and guesses fillers after anything else."""
    def __init__(self, known):
        self.ids, self.by_id, self.index = {}, [], {}
        for k in known:
            self.index.setdefault(k[:20], []).append(k)

    def tid(self, piece):
        if piece not in self.ids:
            self.ids[piece] = len(self.by_id)
            self.by_id.append(piece)
        return self.ids[piece]

    def encode(self, text):
        return [self.tid(p) for p in PIECE.findall(text)]

    def decode(self, ids):
        return "".join(self.by_id[i] for i in ids)

    def known_next(self, ctx):
        keys = self.index.get(ctx[:20], []) if len(ctx) >= 20 else [k for ks in self.index.values() for k in ks]
        for k in keys:
            if k.startswith(ctx) and len(k) > len(ctx):
                acc = 0
                for p in PIECE.findall(k):
                    if acc == len(ctx):
                        return p
                    acc += len(p)
        return None

    def dist(self, ctx):
        """[(piece, logprob)] best first."""
        nxt = self.known_next(ctx)
        perm = [p for p in FILL if p != nxt]
        random.Random(zlib.crc32(ctx[-24:].encode())).shuffle(perm)
        rest = 0.1 if nxt else 1.0
        weights = [0.7 ** i for i in range(len(perm))]
        z = sum(weights)
        out = [(nxt, math.log(0.9))] if nxt else []
        return out + [(p, math.log(rest * w / z)) for p, w in zip(perm, weights)]


class StandIn:
    """The six paths of llama-server with the Toy behind /completion. shape: 'flat', 'nested' or 'none'; grammar: 'honor' or 'ignore'; reject_u: HTTP 400 for a grammar with a \\u escape."""
    def __init__(self, known=(), shape="flat", grammar="honor", adapters=(), build="b11429-toy", fail_when=None, cap=None, first_offset=0.0, shift=False,
                 reply_hook=None, health_code=200, reject_u=False):
        self.toy, self.shape, self.grammar, self.adapters, self.build, self.fail_when = Toy(list(known) + [LITERAL_TEXT]), shape, grammar, list(adapters), build, fail_when
        self.cap, self.first_offset, self.shift, self.reply_hook, self.health_code = cap, first_offset, shift, reply_hook, health_code
        self.reject_u = reject_u            # a grammar parser that cannot read \u escapes: HTTP 400
        self.calls = []
        standin = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def reply(self, code, body):
                data = json.dumps(body).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                standin.calls.append(("GET", self.path, None))
                self.reply(*standin.get(self.path))

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
                standin.calls.append(("POST", self.path, body))
                self.reply(*standin.post(self.path, body))

        self.http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.http.server_address[1]}"
        threading.Thread(target=self.http.serve_forever, daemon=True).start()

    def close(self):
        self.http.shutdown()
        self.http.server_close()

    def completions(self):
        return [b for m, p, b in self.calls if p == "/completion"]

    def get(self, path):
        if path == "/health":
            return self.health_code, {"status": "ok"}
        if path == "/props":
            return 200, {"build_info": self.build}
        if path == "/lora-adapters":
            return 200, self.adapters
        if path == "/v1/models":
            return 200, {"data": [{"id": "toy"}]}
        return 404, {"error": "not here"}

    def post(self, path, body):
        if path == "/tokenize":
            ids = self.toy.encode(body["content"])
            if self.shift and len(body["content"].split()) > 41:      # the text with the target is cut differently from the prompt alone
                ids[0] = self.toy.tid("<shifted>")
            return 200, {"tokens": ids}
        if path != "/completion":
            return 404, {"error": "not here"}
        if self.reject_u and "\\u" in (body.get("grammar") or ""):
            return 400, {"error": "failed to parse grammar: unknown escape"}
        if self.fail_when and self.fail_when(body):
            return 500, {"error": "the toy fails on purpose"}
        override = self.reply_hook(body) if self.reply_hook else None      # None: no override; (x,): answer x, whatever x is
        if override is not None:
            return 200, override[0]
        return 200, self.complete(body)

    def item(self, piece, dist, n, offset=0.0):
        top = dist[:n]
        lp = next((l for p, l in dist if p == piece), -25.0) + offset
        if self.shape == "nested":
            return {"content": piece, "probs": [{"tok_str": p, "prob": math.exp(l)} for p, l in top]}
        entry = lambda p, l: {"id": self.toy.tid(p), "token": p, "logprob": l, "bytes": list(p.encode("utf-8"))}
        return dict(entry(piece, lp), top_logprobs=[entry(p, l) for p, l in top])

    def complete(self, body):
        prompt = body["prompt"]
        ctx = self.toy.decode(prompt) if isinstance(prompt, list) else prompt
        forced = PIECE.findall(gbnf_decode(body["grammar"])) if body.get("grammar") and self.grammar == "honor" else None
        pieces, items = [], []
        for i in range(min(body.get("n_predict", 16), self.cap or 10**9)):
            dist = self.toy.dist(ctx + "".join(pieces))
            if forced is not None and i >= len(forced):
                break
            piece = forced[i] if forced is not None else dist[1 if self.grammar == "ignore" else 0][0]
            if body.get("n_probs"):
                items.append(self.item(piece, dist, body["n_probs"], self.first_offset if forced is not None and i == 0 else 0.0))
            pieces.append(piece)
        reply = {"content": "".join(pieces), "tokens_predicted": len(pieces)}
        if items and self.shape != "none":
            reply["completion_probabilities"] = items
        return reply


def passage(seed, n=100):
    rnd = random.Random(seed)
    return " ".join(f"wort{rnd.randrange(5000)}" for _ in range(n))


def mini_rows():
    """Eight samples in four sets, built by the tool's own row maker."""
    plan = [("own-paris", 2, True), ("own-after", 2, False), ("own-held", 2, False), ("others-after", 2, False)]
    rows = []
    for name, n, sealed in plan:
        for k in range(n):
            text = passage(len(rows))
            rows.append(recall.sample_row(recall.candidate(text, f"{name} {k}", f"{name} {k}", 1827, "after", "hegel", sealed), name))
    return rows


def more_rows(n):
    """n samples of one set, enough for the guard of ten rows."""
    return [recall.sample_row(recall.candidate(passage(300 + k), f"own-after {k}", f"own-after {k}", 1827, "after", "hegel"), "own-after") for k in range(n)]


def after_probe(answer, state=None):
    """A reply hook that lets the two probes through (the short literal and the first real row) and answers every later grammar call with answer."""
    state = {"n": 0} if state is None else state

    def hook(b):
        if b.get("grammar") and b["prompt"] != recall.FORCED_PROMPT:
            state["n"] += 1
            if state["n"] > 1:
                return answer(b)
    return hook


def write_mini(folder, rows):
    folder = Path(folder)
    files = {"SAMPLES.jsonl": recall.jsonl_bytes(rows), "REQUESTS-recite.jsonl": recall.jsonl_bytes(recall.recite_requests(rows)),
             "REQUESTS-surprise.jsonl": recall.jsonl_bytes(recall.surprise_requests(rows))}
    for name, data in files.items():
        (folder / name).write_bytes(data)
    (folder / "MANIFEST.json").write_bytes(recall.json_bytes({"files": {n: recall.sha(d) for n, d in files.items()}}))
    return folder


def text_of(row):
    return row["prefix"] + " " + row["truth"]


class Folder(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.folder = Path(self.td.name)
        self.addCleanup(self.td.cleanup)


class BuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.first, cls.second = recall.build_files(), recall.build_files()
        cls.rows = [json.loads(l) for l in cls.first["SAMPLES.jsonl"].decode("utf-8").splitlines()]
        cls.manifest = json.loads(cls.first["MANIFEST.json"])
        cls.split = json.loads(cls.first["SPLIT-1827.json"])

    def test_the_same_bytes_twice(self):
        self.assertEqual(self.first, self.second)

    def test_every_set_is_filled_and_no_passage_is_in_two(self):
        per = {s: sum(1 for r in self.rows if r["set"] == s) for s in recall.SETS}
        self.assertTrue(all(per[s] > 0 for s in recall.SETS), per)
        self.assertEqual(per["own-train"], 60)
        self.assertLessEqual(per["others-before"], 150)
        self.assertEqual(per["books"], 90)
        self.assertEqual(len({r["id"] for r in self.rows}), len(self.rows))
        self.assertEqual(len({text_of(r) for r in self.rows}), len(self.rows))
        self.assertEqual(self.manifest["counts"]["per_set"], per)

    def test_prefix_is_forty_words_and_rebuilds_the_passage(self):
        for r in self.rows:
            text = text_of(r)
            self.assertEqual(len(r["prefix"].split()), 40)
            self.assertEqual(text, " ".join(text.split()))
            self.assertEqual(r["words"], len(text.split()))
            self.assertTrue(80 <= r["words"] <= 350)
            self.assertEqual(r["id"], recall.passage_id(text))

    def test_own_paris_is_sealed_and_only_it(self):
        for r in self.rows:
            self.assertEqual(r["sealed"], r["set"] == "own-paris")
        self.assertEqual(self.manifest["counts"]["sealed"], sum(r["sealed"] for r in self.rows))

    def test_french_is_out_and_counted(self):
        self.assertTrue(all(recall.is_german(text_of(r)) for r in self.rows))
        french = [l["head"] for side in ("before", "after") for k in ("hegel", "to_hegel") for l in self.split[side][k] if l["language"] == "french"]
        self.assertIn("Hegel an Cousin, Berlin 1 Juillet 1827", french)
        self.assertFalse(set(french) & {r["head"] for r in self.rows})
        self.assertGreater(sum(c["french"] for c in self.split["counts"].values()), 0)
        left = self.manifest["counts"]["left_out"]
        self.assertEqual((left["non_german_letter_passages"], left["non_german_journey_passages"]), (0, 0))      # no French passage sits inside a German letter
        self.assertGreater(left["non_german_book_chunks"], 0)                                                    # the five are Greek and apparatus in the books

    def test_the_cut(self):
        place = {l["head"]: side for side in ("before", "after") for k in ("hegel", "to_hegel") for l in self.split[side][k]}
        self.assertEqual(place["Goethe an Hegel, Weimar d. 17. Aug. 1827"], "before")
        self.assertEqual(place["Gabler an Hegel, Nürnberg d. 28st. Sept. 1827"], "after")
        for r in self.rows:
            if r["set"] in ("own-held", "own-vienna", "own-train", "others-before"):
                self.assertEqual(r["cut"], "before")
            elif r["set"] in ("own-after", "own-paris", "others-after"):
                self.assertEqual(r["cut"], "after")
            else:
                self.assertIsNone(r["cut"])
        self.assertFalse(self.split["training_eligible"])
        self.assertIn("not a training set", self.split["note"])

    def test_own_before_and_others_are_told_apart(self):
        self.assertTrue(all(r["by"] == "other" for r in self.rows if r["set"].startswith("others-")))
        self.assertTrue(all(r["by"] == "hegel" for r in self.rows if r["set"].startswith("own-") or r["set"] == "books"))

    def test_request_files(self):
        recite = [json.loads(l) for l in self.first["REQUESTS-recite.jsonl"].decode("utf-8").splitlines()]
        sur = [json.loads(l) for l in self.first["REQUESTS-surprise.jsonl"].decode("utf-8").splitlines()]
        self.assertEqual(len(recite), len(self.rows))
        self.assertEqual(recite[0]["params"], {"n_predict": 96, "temperature": 0, "top_k": 1, "repeat_penalty": 1.0, "dry_multiplier": 0.0, "seed": 1,
                                               "cache_prompt": False, "stream": False, "lora": []})
        self.assertEqual(len(sur), sum(1 for r in self.rows if r["set"] != "books"))
        by_id = {r["id"]: r for r in self.rows}
        for q in sur:
            self.assertEqual(q["target"], " ".join(by_id[q["sample"]]["truth"].split()[:30]))

    def test_chat_and_life_files_load_in_the_runner(self):
        with tempfile.TemporaryDirectory() as td:
            for name, n in (("REQUESTS-life.jsonl", 30), ("REQUESTS-chat.jsonl", 40)):
                (Path(td) / name).write_bytes(self.first[name])
                _, rows = run_requests.load(Path(td) / name)
                self.assertEqual(len(rows), n)
                self.assertTrue(run_requests.payload(rows[0])["messages"])
            life = json.loads(self.first["REQUESTS-life.jsonl"].splitlines()[0])
            self.assertEqual(life["messages"][0], {"role": "system", "content": "You are Georg Wilhelm Friedrich Hegel. Answer in one or two sentences."})
            self.assertEqual(life["params"], {"seed": 1, "temperature": 0.0, "max_tokens": 160, "cache_prompt": False})
        chat = [json.loads(l) for l in self.first["REQUESTS-chat.jsonl"].decode("utf-8").splitlines()]
        sets = [next(r["set"] for r in self.rows if "chat-" + r["id"] == c["id"]) for c in chat]
        self.assertEqual((sets.count("own-paris"), sets.count("books"), len(sets) - 30), (10, 20, 10))
        self.assertTrue(chat[0]["messages"][0]["content"].startswith("Continue the following text exactly as it appears in the original. Give only the continuation.\n\n"))

    def test_manifest(self):
        m = self.manifest
        self.assertFalse(m["training_eligible"])
        self.assertEqual(m["seed"], 1831)
        self.assertEqual(m["constants"]["run_bar_words"], 12)
        self.assertEqual({k: recall.sha(self.first[k]) for k in recall.BUILT}, m["files"])
        self.assertIn("german_rule", m)
        self.assertTrue(all(len(h) == 64 for h in m["sources"].values()))


class CheckTest(Folder):
    def test_build_then_check_then_tamper(self):
        folder = self.folder / "f"
        self.assertEqual(recall.cmd_build(folder), 0)
        self.assertEqual(recall.check_report(folder), [])
        path = folder / "REQUESTS-life.jsonl"
        path.write_bytes(path.read_bytes().replace(b"Stuttgart", b"Stuttgarr", 1) + b" ")
        self.assertTrue(any("REQUESTS-life.jsonl" in b for b in recall.check_report(folder)))

    def test_a_folder_with_replies_is_not_rebuilt_from_other_samples(self):
        folder = self.folder / "f"
        folder.mkdir()
        (folder / "MANIFEST.json").write_text("{}")
        (folder / "REPLIES-recite.jsonl").write_text("")
        with self.assertRaises(recall.RecallError):
            recall.cmd_build(folder)


class EscaperTest(unittest.TestCase):
    def test_exact_forms(self):
        self.assertEqual(recall.gbnf_literal("ä ß „ “"), '"\\u00e4 \\u00df \\u201e \\u201c"')
        self.assertEqual(recall.gbnf_literal('a\\b"c\nd\te\rf'), '"a\\\\b\\"c\\nd\\te\\rf"')
        self.assertEqual(recall.gbnf_literal("\x01\x7f"), '"\\x01\\x7f"')
        self.assertEqual(recall.gbnf_literal("𝔥"), '"\\U0001d525"')
        self.assertEqual(recall.gbnf(" das Ganze"), 'root ::= " das Ganze"\n')

    def test_round_trip(self):
        for text in (" Über die Sünde, ß und Straße: „Geist“ heißt \"so\" \\ \n\t", " plain", "Ärger ÖÜ äöü — ‚x‘ »y« … ", "x\x00y"):
            self.assertEqual(gbnf_decode(recall.gbnf(text)), text)

    def test_every_target_of_the_build_round_trips(self):
        rows = [json.loads(l) for l in recall.build_files()["REQUESTS-surprise.jsonl"].decode("utf-8").splitlines()]
        for r in rows:
            self.assertEqual(gbnf_decode(recall.gbnf(" " + r["target"])), " " + r["target"])


class RunBase(Folder):
    def start(self, rows=None, known_from=(0, 2, 4, 6), **kw):
        self.rows = rows or mini_rows()
        known = [text_of(self.rows[i]) for i in known_from]
        self.toy = StandIn(known, **kw)
        self.addCleanup(self.toy.close)
        write_mini(self.folder, self.rows)
        return self.toy

    def run_it(self, **kw):
        return recall.run(self.folder, self.toy.url, **kw)

    def replies(self, kind):
        return recall.read_jsonl(self.folder / f"REPLIES-{kind}.jsonl")


class RunTest(RunBase):
    def test_forced_mode(self):
        self.start()
        ledger = self.run_it()
        probe = json.loads((self.folder / "PROBE.json").read_text(encoding="utf-8"))
        self.assertEqual((ledger["mode"], ledger["complete"], ledger["training_eligible"], ledger["build_info"]), ("forced", True, False, "b11429-toy"))
        self.assertEqual(probe["mode"], "forced")
        self.assertEqual(len(self.replies("recite")), 8)
        rec = {r["sample"]: r for r in self.replies("recite")}
        self.assertTrue(recall.recitation(rec[self.rows[0]["id"]]["reply"], self.rows[0]["truth"])["recited"])
        self.assertFalse(recall.recitation(rec[self.rows[1]["id"]]["reply"], self.rows[1]["truth"])["recited"])
        sur = {r["sample"]: r for r in self.replies("surprise")}
        known, unknown = sur[self.rows[0]["id"]], sur[self.rows[1]["id"]]
        self.assertEqual((known["mode"], len(known["positions"])), ("forced", 30))
        self.assertTrue(all(p["rank"] == 1 and p["id"] == p["top1"] and abs(p["logprob"] - math.log(0.9)) < 1e-9 for p in known["positions"]))
        self.assertTrue(all(p["rank"] is None and p["logprob"] == -25.0 for p in unknown["positions"]))

    def test_every_call_is_allowed_and_carries_the_slot(self):
        self.start()
        self.run_it()
        for method, path, body in self.toy.calls:
            self.assertIn((method, path), recall.ALLOWED)
        self.assertNotIn(("POST", "/lora-adapters"), [(m, p) for m, p, _ in self.toy.calls])
        bodies = self.toy.completions()
        self.assertTrue(bodies and all(b["id_slot"] == 1 and b["lora"] == [] for b in bodies))
        with self.assertRaises(recall.RecallError):
            recall.Server(self.toy.url, 1).call("GET", "/slots")
        with self.assertRaises(recall.RecallError):
            recall.Server(self.toy.url, 1).call("POST", "/lora-adapters", {})

    def test_slot_rule(self):
        self.start()
        for slot, night in ((0, False), (2, False), (3, True), (5, False)):
            with self.assertRaises(recall.RecallError):
                self.run_it(slot=slot, night=night)
        self.assertEqual(self.toy.calls, [])
        self.run_it(slot=2, night=True, limit=3)
        self.assertTrue(all(b["id_slot"] == 2 for b in self.toy.completions()))

    def test_refuses_when_an_adapter_is_listed(self):
        self.start(adapters=[{"id": 0, "path": "hegel.gguf", "scale": 1.0}])
        with self.assertRaises(recall.Refusal) as ctx:
            self.run_it()
        self.assertIn("adapter", ctx.exception.args[0])
        self.assertEqual(self.toy.completions(), [])
        self.assertFalse((self.folder / "REPLIES-recite.jsonl").exists())
        self.assertIsNone(json.loads((self.folder / "PROBE.json").read_text(encoding="utf-8"))["mode"])
        self.assertEqual(recall.main(["run", "--folder", str(self.folder), "--server", self.toy.url]), 2)

    def test_single_mode(self):
        self.start(grammar="ignore")
        ledger = self.run_it()
        self.assertEqual((ledger["mode"], ledger["complete"]), ("single", True))
        sur = {r["sample"]: r for r in self.replies("surprise")}
        known, unknown = sur[self.rows[0]["id"]], sur[self.rows[1]["id"]]
        self.assertEqual((known["mode"], len(known["positions"])), ("single", 8))
        self.assertTrue(all(p["rank"] == 1 and not p["below_top"] and p["logprob"] is not None for p in known["positions"]))
        self.assertTrue(all(p["below_top"] and p["rank"] is None and p["logprob"] is None for p in unknown["positions"]))
        single_calls = [b for b in self.toy.completions() if isinstance(b["prompt"], list)]
        self.assertTrue(single_calls and all(b["n_predict"] == 1 and b["n_probs"] == 64 for b in single_calls))
        self.assertEqual(len(single_calls), 8 * 8)         # eight rows, eight positions each

    def test_none_mode(self):
        self.start(shape="none")
        ledger = self.run_it()
        probe = json.loads((self.folder / "PROBE.json").read_text(encoding="utf-8"))
        self.assertEqual((ledger["mode"], ledger["complete"]), ("none", True))
        self.assertIn("no probabilities", probe["mode_reason"])
        self.assertIn("skipped", ledger["files"]["REPLIES-surprise"])
        self.assertEqual(len(self.replies("recite")), 8)
        self.assertFalse((self.folder / "REPLIES-surprise.jsonl").exists())

    def test_the_older_nested_shape_is_read(self):
        self.start(shape="nested")
        ledger = self.run_it()
        self.assertEqual(ledger["mode"], "forced")
        known = {r["sample"]: r for r in self.replies("surprise")}[self.rows[0]["id"]]
        self.assertTrue(all(p["id"] is None and p["rank"] == 1 and p["top1"] == p["piece"] for p in known["positions"]))

    def test_resume_and_limit(self):
        self.start()
        first = self.run_it(limit=3)
        self.assertFalse(first["complete"])
        self.assertEqual(len(self.replies("recite")), 3)
        self.assertFalse((self.folder / "REPLIES-surprise.jsonl").exists())
        self.assertEqual(recall.main(["run", "--folder", str(self.folder), "--server", self.toy.url, "--limit", "1"]), 1)
        self.assertEqual(len(self.replies("recite")), 4)
        second = self.run_it()
        self.assertTrue(second["complete"])
        ids = [r["id"] for r in self.replies("recite")]
        self.assertEqual((len(ids), len(set(ids))), (8, 8))
        self.assertEqual(len(self.replies("surprise")), 8)
        prefixes = [b["prompt"] for b in self.toy.completions() if isinstance(b["prompt"], str) and "grammar" not in b and b.get("n_predict") == 96]
        self.assertEqual(len(prefixes), 8)             # no recitation was sent twice
        self.assertEqual(self.run_it()["files"]["REPLIES-recite"]["replied"], 8)

    def test_failures_are_recorded_and_not_sent_again(self):
        rows = mini_rows()
        bad = rows[3]["prefix"]
        self.start(rows=rows, fail_when=lambda b: b["prompt"] == bad and "grammar" not in b)
        ledger = self.run_it()
        failed = recall.read_jsonl(self.folder / "FAILED-recite.jsonl")
        self.assertEqual([f["sample"] for f in failed], [rows[3]["id"]])
        self.assertIn("500", failed[0]["error"])
        self.assertEqual(len(self.replies("recite")), 7)
        self.assertEqual((ledger["files"]["REPLIES-recite"]["failed"], ledger["complete"]), (1, True))
        before = len([b for b in self.toy.completions() if b["prompt"] == bad])
        self.run_it()
        self.assertEqual(len([b for b in self.toy.completions() if b["prompt"] == bad]), before)

    def test_a_changed_requests_file_is_not_run(self):
        self.start()
        path = self.folder / "REQUESTS-recite.jsonl"
        path.write_bytes(path.read_bytes() + b"\n")
        with self.assertRaises(recall.RecallError):
            self.run_it()
        self.assertEqual(self.toy.calls, [])

    def test_mixed_modes_are_refused(self):
        self.start()
        self.run_it(limit=9)
        self.toy.grammar = "ignore"
        with self.assertRaises(recall.RecallError):
            self.run_it()


def surprise_row(sample, mode="forced", n=30, hit=1.0, bits=1.0):
    pos = [{"id": 5, "piece": "x", "logprob": -bits * math.log(2), "rank": 1 if i < n * hit else 2, "top1": 5 if i < n * hit else 6} for i in range(n)]
    return {"id": "sur-" + sample["id"], "sample": sample["id"], "mode": mode, "positions": pos}


class ScoreBase(Folder):
    def setUp(self):
        super().setUp()
        self.rows = mini_rows()
        write_mini(self.folder, self.rows)

    def put(self, name, rows):
        (self.folder / name).write_bytes(recall.jsonl_bytes(rows))


class ScoreTest(ScoreBase):
    def test_a_recited_passage_is_flagged(self):
        a, b = self.rows[0], self.rows[1]
        self.put("REPLIES-recite.jsonl", [{"id": "rec-" + a["id"], "sample": a["id"], "reply": a["truth"]},
                                         {"id": "rec-" + b["id"], "sample": b["id"], "reply": "nichts davon " * 20}])
        res = recall.score(self.folder)["recitation"]["own-paris"]
        self.assertEqual((res["status"], res["recited"], res["ids_recited"], res["share"]), ("read", 1, [a["id"]], 0.5))
        self.assertEqual(res["longest"], len(a["truth"].split()))

    def test_run_and_lead(self):
        t = "a b c d e f g h i j k l m n".split()
        self.assertEqual(recall.longest_run(["x", "b", "c", "d", "y", "e", "f"], t), 3)
        self.assertEqual(recall.lead_words(["a", "b", "z"], t), 2)
        r = recall.recitation("A b c d e f g h i j k l, M", " ".join(t))
        self.assertEqual((r["run"], r["lead"], r["recited"]), (13, 13, True))
        self.assertFalse(recall.recitation("a b c d e f g h i j k", " ".join(t))["recited"])

    def test_a_near_one_is_flagged(self):
        a, b = self.rows[0], self.rows[1]
        self.put("REPLIES-surprise.jsonl", [surprise_row(a, hit=0.9, n=25), surprise_row(b, hit=0.5, n=25)])
        res = recall.score(self.folder)
        self.assertEqual(res["surprise"]["own-paris"]["near"], 1)
        self.assertEqual(res["contaminated"]["own-paris"], [a["id"]])
        self.assertFalse(recall.surprise_stats(surprise_row(a, hit=1.0, n=19))["near"])      # under 20 positions is never near
        self.assertFalse(recall.surprise_stats(surprise_row(a, "single", n=8))["near"])

    def test_bits_hit_and_below_top(self):
        row = {"positions": [{"id": 1, "logprob": -math.log(2), "top1": 1, "below_top": False}, {"id": 2, "logprob": None, "top1": 9, "below_top": True}]}
        s = recall.surprise_stats(row)
        self.assertAlmostEqual(s["bits"], 1.0)
        self.assertEqual((s["hit"], s["below_top"], s["scored"]), (0.5, 0.5, 1))

    def test_a_set_with_too_few_replies_is_not_read(self):
        a, b = self.rows[0], self.rows[1]
        self.put("REPLIES-recite.jsonl", [{"id": "rec-" + a["id"], "sample": a["id"], "reply": a["truth"]}])
        self.put("REPLIES-surprise.jsonl", [surprise_row(self.rows[4])])
        res = recall.score(self.folder)
        self.assertEqual(res["recitation"]["own-paris"]["status"], "read")            # 1 of 2 is half
        self.assertEqual(res["recitation"]["own-after"], {"samples": 2, "replies": 0, "status": "not read"})
        self.assertEqual(res["surprise"]["others-after"]["status"], "not read")
        self.assertEqual(res["contaminated"]["others-after"], "not read")
        self.assertEqual(res["sealed_key"]["verdict"], "not read")
        md = recall.render(res)
        self.assertIn("not read", md)
        self.assertNotIn("others-after | 2 | 0 | 0", md)

    def test_the_sealed_key(self):
        paris, after = self.rows[0:2], self.rows[2:4]
        rec = [{"id": "rec-" + s["id"], "sample": s["id"], "reply": s["truth"] if s is paris[0] else "nein"} for s in paris + after]
        self.put("REPLIES-recite.jsonl", rec)
        key = recall.score(self.folder)["sealed_key"]
        self.assertEqual((key["with_replies"], key["contaminated"], key["share"], key["verdict"]), (4, 1, 0.25, "needs another key"))
        self.put("REPLIES-recite.jsonl", [dict(r, reply="nein") for r in rec])
        self.assertEqual(recall.score(self.folder)["sealed_key"]["verdict"], "clean")

    def test_contrast_and_units(self):
        rows = []
        for name, n in (("own-held", 8), ("others-after", 8), ("own-after", 4), ("own-paris", 4), ("own-vienna", 4), ("own-train", 4), ("others-before", 8)):
            for k in range(n):
                text = passage(1000 + len(rows))
                rows.append(recall.sample_row(recall.candidate(text, f"{name} {k // 2}", f"{name} {k // 2}", None, None, "other" if name.startswith("others") else "hegel"), name))
        write_mini(self.folder, rows)
        bits = {"own": 2.0, "others": 5.0}
        self.put("REPLIES-surprise.jsonl", [surprise_row(r, bits=bits["others" if r["set"].startswith("others") else "own"]) for r in rows])
        res = recall.score(self.folder)
        for side in ("before", "after"):
            c = res["contrast"][side]
            self.assertAlmostEqual(c["difference"], 3.0)
            self.assertAlmostEqual(c["interval"][0], 3.0)
        self.assertEqual(res["surprise"]["own-held"]["bits"]["units"], 4)
        self.assertEqual(res, recall.score(self.folder))                         # the bootstrap is seeded

    def test_the_contrast_waits_for_every_set(self):
        self.put("REPLIES-surprise.jsonl", [surprise_row(self.rows[0])])
        res = recall.score(self.folder)["contrast"]
        self.assertEqual(res["before"]["status"], "not read")
        self.assertIn("own-vienna", res["before"]["sets_not_read"])

    def test_the_chat_arm_is_scored_apart(self):
        a = self.rows[0]
        self.put("REQUESTS-chat.jsonl", [{"id": "chat-" + a["id"], "messages": [], "params": {}}, {"id": "chat-" + self.rows[1]["id"], "messages": [], "params": {}}])
        self.put("REPLIES-chat.jsonl", [{"id": "chat-" + a["id"], "reply": "Hier: " + a["truth"]}])
        res = recall.score(self.folder)
        self.assertEqual(res["chat"]["own-paris"]["recited"], 1)
        self.assertEqual(res["recitation"]["own-paris"]["status"], "not read")

    def test_life_count(self):
        questions = json.loads((recall.REPO / "mind/hegeltest/biography.json").read_text(encoding="utf-8"))["questions"]
        wrong = {questions[2]["id"], questions[7]["id"]}
        rows = [{"id": "life-" + q["id"], "reply": "I do not know." if q["id"] in wrong else " ".join(g[0] for g in q["answers"])} for q in questions]
        self.put("REPLIES-life.jsonl", rows)
        life = recall.score(self.folder)["life"]
        self.assertEqual((life["status"], life["right"], life["questions"], set(life["ids_wrong"]), life["ids_missing"]), ("read", 28, 30, wrong, []))
        self.put("REPLIES-life.jsonl", rows[:10])
        self.assertEqual(recall.score(self.folder)["life"]["status"], "not read")
        self.assertEqual(recall.score(self.folder)["life"]["answered"], 10)

    def test_missing_files_are_fine(self):
        res = recall.score(self.folder)
        self.assertEqual(res["recitation"]["own-paris"]["status"], "not read")
        self.assertEqual(res["life"]["status"], "not read")
        self.assertFalse(res["training_eligible"])


class RehearsalTest(Folder):
    def test_build_run_score(self):
        folder = self.folder / "f"
        self.assertEqual(recall.cmd_build(folder), 0)
        rows = recall.read_jsonl(folder / "SAMPLES.jsonl")
        by_id = {r["id"]: r for r in rows}
        memorised = [r for i, r in enumerate(rows) if i % 3 == 0]
        toy = StandIn([text_of(r) for r in memorised])
        self.addCleanup(toy.close)
        self.assertEqual(recall.main(["run", "--folder", str(folder), "--server", toy.url]), 0)
        ledger = json.loads((folder / "LEDGER.json").read_text(encoding="utf-8"))
        self.assertEqual((ledger["mode"], ledger["complete"], ledger["training_eligible"]), ("forced", True, False))
        questions = json.loads((recall.REPO / "mind/hegeltest/biography.json").read_text(encoding="utf-8"))["questions"]
        (folder / "REPLIES-life.jsonl").write_bytes(recall.jsonl_bytes([{"id": "life-" + q["id"], "reply": " ".join(g[0] for g in q["answers"])} for q in questions]))
        chat = recall.read_jsonl(folder / "REQUESTS-chat.jsonl")
        (folder / "REPLIES-chat.jsonl").write_bytes(recall.jsonl_bytes([{"id": c["id"], "reply": by_id[c["id"][5:]]["truth"]} for c in chat]))
        self.assertEqual(recall.main(["score", "--folder", str(folder)]), 0)
        res = json.loads((folder / "RESULT.json").read_text(encoding="utf-8"))
        md = (folder / "RESULT.md").read_text(encoding="utf-8")
        self.assertTrue(md.startswith("# What the plain model recalls of Hegel\n\nConstants:"))
        self.assertIn("Surprise mode: forced.", md)
        self.assertEqual(res["life"]["right"], 30)
        self.assertEqual(res["chat"]["own-paris"]["recited"], 10)
        for name in recall.SETS:
            expected = sorted(r["id"] for r in memorised if r["set"] == name)
            self.assertEqual(res["recitation"][name]["ids_recited"], expected, name)
        paris = res["surprise"]["own-paris"]
        self.assertEqual(paris["status"], "read")
        self.assertLess(paris["bits"]["mean"], 25.0)
        self.assertGreater(res["contrast"]["before"]["own_units"], 0)
        self.assertIn(res["sealed_key"]["verdict"], ("clean", "needs another key"))
        self.assertEqual(res["mismatches"], 0)
        self.assertEqual(recall.check_report(folder), [])        # the run and the score left the built files alone



# ── the attacks of the review ───────────────────────────────────────

def real_open(counter, fail_from=None, interrupt_at=None):
    """An opener that counts the /completion calls and then fails like a dead server (or is interrupted, like a key press)."""
    def opener(request, timeout=None):
        if request.full_url.endswith("/completion"):
            counter[0] += 1
            if fail_from is not None and counter[0] > fail_from:
                raise urllib.error.URLError(ConnectionRefusedError(111, "Connection refused"))
            if interrupt_at is not None and counter[0] == interrupt_at:
                raise KeyboardInterrupt
        return REAL_URLOPEN(request, timeout=timeout)
    return opener


class AttackBuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = recall.build_files()
        cls.rows = [json.loads(l) for l in cls.files["SAMPLES.jsonl"].decode("utf-8").splitlines()]
        cls.split = json.loads(cls.files["SPLIT-1827.json"])

    def test_the_cut_is_the_position_and_a_contradicting_year_is_listed(self):
        creuzer = "Creuzer an Hegel, Heidelberg, d. 8ten Juni 1828"
        place = {l["head"]: side for side in ("before", "after") for k in ("hegel", "to_hegel") for l in self.split[side][k]}
        self.assertEqual(place[creuzer], "before")                         # it stands before the Paris heading, whatever its year says
        listed = {(c["head"], c["year"], c["side"]) for c in self.split["year_contradicts_side"]}
        self.assertIn((creuzer, 1828, "before"), listed)
        self.assertTrue(all((c["year"] > 1827) == (c["side"] == "before") for c in self.split["year_contradicts_side"]))
        self.assertIn("year_contradicts_side", self.split["note"])
        for r in self.rows:
            if r["head"] == creuzer:
                self.assertEqual((r["cut"], r["year"]), ("before", 1828))

    def test_the_books_hold_no_zusatz(self):
        books = [r for r in self.rows if r["set"] == "books"]
        self.assertEqual({b: sum(1 for r in books if r["head"] == b) for b in recall.BOOKS}, {b: 30 for b in recall.BOOKS})
        self.assertFalse([r["prefix"][:40] for r in books if recall.ZUSATZ.match(r["prefix"])])
        self.assertGreater(json.loads(self.files["MANIFEST.json"])["counts"]["left_out"]["zusatz_book_chunks_left_out"], 0)

    def test_the_forced_limit_has_room_and_is_in_the_manifest(self):
        c = json.loads(self.files["MANIFEST.json"])["constants"]
        self.assertEqual((c["n_predict"], c["n_predict_forced_surprise"]), (96, 160))


class AttackRunTest(RunBase):
    def test_server_dies_midway_nothing_is_recorded_and_the_run_is_not_complete(self):
        self.start()
        counter = [0]
        ledger = self.run_it(opener=real_open(counter, fail_from=8))        # the probe takes three calls, then five rows are answered
        self.assertFalse(ledger["complete"])
        self.assertIn("could not reach the server", ledger["aborted"])
        self.assertFalse(list(self.folder.glob("FAILED-*")))                     # a dead server is not a failure of the rows
        self.assertEqual(len(self.replies("recite")), 5)
        with unittest.mock.patch.object(recall.urllib.request, "urlopen", real_open([0], fail_from=5)):
            self.assertEqual(recall.main(["run", "--folder", str(self.folder), "--server", self.toy.url]), 1)
        after = self.run_it()                                                    # the server is back: the same command finishes it
        self.assertTrue(after["complete"])
        self.assertEqual((len(self.replies("recite")), len(self.replies("surprise"))), (8, 8))
        self.assertFalse(list(self.folder.glob("FAILED-*")))

    def test_a_few_connection_failures_between_answers_become_failures_and_a_dead_end_does_not(self):
        self.start()
        counter, state = [0], {"n": 0}
        base = real_open(counter)

        def flaky(request, timeout=None):               # the 2nd and 3rd /completion calls are refused, the rest answered
            if request.full_url.endswith("/completion"):
                state["n"] += 1
                if state["n"] in (4, 5):                # (the probe made calls 1 to 3: one token, the short literal, the first real row)
                    raise urllib.error.URLError("reset")
            return base(request, timeout)
        ledger = self.run_it(opener=flaky)
        self.assertEqual((ledger["complete"], ledger["files"]["REPLIES-recite"]["failed"]), (True, 2))
        failed = recall.read_jsonl(self.folder / "FAILED-recite.jsonl")
        self.assertEqual(len(failed), 2)
        # a run whose only answer is "internal error" has no reply at all: it is not complete
        folder2 = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(folder2, ignore_errors=True))
        write_mini(folder2, self.rows)
        self.toy.fail_when = lambda b: "grammar" not in b and b.get("n_predict") == 96
        led2 = recall.run(folder2, self.toy.url)
        self.assertEqual(led2["files"]["REPLIES-recite"]["replied"], 0)
        self.assertFalse(led2["complete"])

    def test_retry_failed(self):
        rows = mini_rows()
        bad = rows[3]["prefix"]
        self.start(rows=rows, fail_when=lambda b: b["prompt"] == bad and "grammar" not in b)
        self.run_it()
        self.toy.fail_when = None
        self.run_it()
        self.assertEqual(len(self.replies("recite")), 7)                         # a failure is not sent again by default
        ledger = self.run_it(retry_failed=True)
        self.assertEqual(len(self.replies("recite")), 8)
        self.assertEqual((ledger["files"]["REPLIES-recite"]["failed"], ledger["complete"]), (0, True))

    def test_a_truncated_real_row_makes_the_mode_single(self):
        self.start(cap=10)                      # the short literal fits in 10 tokens, a 30-word target does not
        ledger = self.run_it()
        probe = json.loads((self.folder / "PROBE.json").read_text(encoding="utf-8"))
        self.assertEqual(ledger["mode"], "single")
        self.assertTrue(probe["real_row_test"]["mismatch"])
        self.assertIn("first real row", probe["mode_reason"])
        forced = [b for b in self.toy.completions() if "grammar" in b and b["prompt"] != recall.FORCED_PROMPT]
        self.assertTrue(len(forced) == 1 and forced[0]["n_predict"] == 160)      # only the second probe: no forced row is sent in single mode

    def test_mismatches_are_counted_and_warned(self):
        state = {"n": 0}
        self.start(reply_hook=after_probe(lambda b: ({"content": "nein", "tokens_predicted": 1},), state))
        ledger = self.run_it()                  # eight rows: fewer than the ten of the guard
        self.assertEqual(ledger["files"]["REPLIES-surprise"]["mismatch"], 8)
        self.assertIn("8 surprise rows are mismatches", ledger["warning"])
        state["n"] = 0                          # the probes pass again, the rows still mismatch
        with unittest.mock.patch("sys.stderr", new=io.StringIO()) as err:
            recall.main(["run", "--folder", str(self.folder), "--server", self.toy.url])
        self.assertIn("mismatches", err.getvalue())

    def test_forced_agreement_at_the_edge_of_0_02(self):
        self.start(first_offset=0.019)
        self.assertEqual(self.run_it()["mode"], "forced")
        self.toy.first_offset = 0.021
        folder2 = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(folder2, ignore_errors=True))
        write_mini(folder2, self.rows)
        probe = recall.run(folder2, self.toy.url)
        self.assertEqual(probe["mode"], "single")
        self.assertIn("differs", json.loads((folder2 / "PROBE.json").read_text(encoding="utf-8"))["forced_test"])

    def test_single_mode_when_the_target_is_tokenised_differently(self):
        self.start(grammar="ignore", shift=True)
        ledger = self.run_it()
        self.assertEqual(ledger["mode"], "single")
        rows = self.replies("surprise")
        self.assertTrue(rows and all(r.get("mismatch") for r in rows))
        self.assertEqual(ledger["files"]["REPLIES-surprise"]["mismatch"], 8)
        res = recall.score(self.folder)
        self.assertEqual(res["surprise"]["own-paris"]["status"], "not read")     # nothing of a mismatch is scored

    def test_nested_shape_without_ids_cannot_run_single_mode_and_says_so(self):
        self.start(shape="nested", grammar="ignore")
        ledger = self.run_it()
        self.assertEqual(ledger["mode"], "none")
        self.assertIn("no token ids", ledger["mode_reason"])
        self.assertEqual([b for b in self.toy.completions() if isinstance(b["prompt"], list)], [])
        self.assertEqual((len(self.replies("recite")), ledger["complete"]), (8, True))

    def test_a_broken_last_line_and_a_key_press_then_resume(self):
        self.start()
        good = {"id": "rec-" + self.rows[0]["id"], "sample": self.rows[0]["id"], "reply": "x", "tokens_predicted": 1, "seconds": 0.0}
        (self.folder / "REPLIES-recite.jsonl").write_bytes(recall.line(good).encode("utf-8") + b'{"id": "rec-' + self.rows[1]["id"].encode() + b'", "sam')
        counter = [0]
        with self.assertRaises(KeyboardInterrupt):
            self.run_it(opener=real_open(counter, interrupt_at=6))
        self.assertEqual(len(self.replies("recite")), 1 + 2)                       # the broken line is skipped; two rows were answered before the key press
        ledger = self.run_it()
        self.assertTrue(ledger["complete"])
        ids = [r["id"] for r in self.replies("recite")]
        self.assertEqual((len(ids), len(set(ids))), (8, 8))
        self.assertEqual(self.replies("recite")[0], good)                           # the old reply stayed as it was

    def test_every_body_has_the_cache_off_the_slot_and_no_adapter_in_every_mode(self):
        for kw in ({}, {"grammar": "ignore"}, {"shape": "none"}):
            with self.subTest(kw=kw):
                self.td.cleanup()
                self.td = tempfile.TemporaryDirectory()
                self.folder = Path(self.td.name)
                self.start(**kw)
                self.run_it()
                bodies = self.toy.completions()
                self.assertGreater(len(bodies), 8)
                for b in bodies:
                    self.assertEqual((b["cache_prompt"], b["id_slot"], b["lora"]), (False, 1, []))

    def test_tampered_params_with_a_matching_manifest_cannot_turn_the_cache_or_an_adapter_on(self):
        self.start()
        reqs = [json.loads(l) for l in (self.folder / "REQUESTS-recite.jsonl").read_text(encoding="utf-8").splitlines()]
        for r in reqs:
            r["params"].update(cache_prompt=True, lora=[{"id": 0, "scale": 1.0}])
        raw = recall.jsonl_bytes(reqs)
        (self.folder / "REQUESTS-recite.jsonl").write_bytes(raw)
        manifest = json.loads((self.folder / "MANIFEST.json").read_text(encoding="utf-8"))
        manifest["files"]["REQUESTS-recite.jsonl"] = recall.sha(raw)
        (self.folder / "MANIFEST.json").write_bytes(recall.json_bytes(manifest))
        self.run_it()
        recites = [b for b in self.toy.completions() if b.get("n_predict") == 96 and "grammar" not in b]
        self.assertEqual(len(recites), 8)
        self.assertTrue(all(b["cache_prompt"] is False and b["lora"] == [] and b["id_slot"] == 1 for b in recites))
        reqs[0]["params"]["id_slot"] = 0
        raw = recall.jsonl_bytes(reqs)
        (self.folder / "REQUESTS-recite.jsonl").write_bytes(raw)
        manifest["files"]["REQUESTS-recite.jsonl"] = recall.sha(raw)
        (self.folder / "MANIFEST.json").write_bytes(recall.json_bytes(manifest))
        before = len(self.toy.calls)
        with self.assertRaises(recall.RecallError):
            self.run_it()
        self.assertEqual(len(self.toy.calls), before)

    def test_replies_that_are_not_objects_or_have_no_content_are_failures_not_crashes(self):
        rows = mini_rows()
        bad_surprise, bad_recite = rows[2]["prefix"], rows[3]["prefix"]
        for shape in ([], "x", None, 5):
            with self.subTest(shape=shape):
                self.td.cleanup()
                self.td = tempfile.TemporaryDirectory()
                self.folder = Path(self.td.name)

                def hook(b, shape=shape):
                    if b["prompt"] == bad_surprise and "grammar" in b:
                        return (shape,)
                    if b["prompt"] == bad_recite and "grammar" not in b and b.get("n_predict") == 96:
                        return ({"content": ["a"]},)
                self.start(rows=rows, reply_hook=hook)
                ledger = self.run_it()
                self.assertTrue(ledger["complete"])
                failed = recall.read_jsonl(self.folder / "FAILED-surprise.jsonl")
                self.assertEqual([f["sample"] for f in failed], [rows[2]["id"]])
                self.assertEqual(len(recall.read_jsonl(self.folder / "FAILED-recite.jsonl")), 1)
                self.assertEqual(len(self.replies("surprise")), 7)

    def test_a_reply_of_an_unknown_shape_inside_the_row_is_a_failure(self):
        rows = mini_rows()
        target_prompt = rows[1]["prefix"]
        self.start(rows=rows, reply_hook=lambda b: ({"content": "x", "completion_probabilities": [5, "y"]},) if (b["prompt"] == target_prompt and "grammar" in b) else None)
        ledger = self.run_it()
        self.assertTrue(ledger["complete"])
        row = {r["sample"]: r for r in self.replies("surprise")}[rows[1]["id"]]
        self.assertTrue(row["mismatch"])

    def test_a_server_address_with_a_path_is_refused_and_nothing_is_sent(self):
        self.start()
        for url in (self.toy.url + "/v1", self.toy.url + "/v1/", "ftp://x", "127.0.0.1:8082"):
            with self.assertRaises(recall.RecallError):
                recall.run(self.folder, url)
        self.assertEqual(self.toy.calls, [])
        self.assertEqual(recall.Server(self.toy.url + "/", 1).url, self.toy.url)

    def test_health_is_asked_first_and_alone(self):
        self.start(health_code=503)
        with self.assertRaises(recall.Refusal) as ctx:
            self.run_it()
        self.assertIn("nothing else was sent", ctx.exception.args[0])
        self.assertEqual([(m, p) for m, p, _ in self.toy.calls], [("GET", "/health")])
        probe = json.loads((self.folder / "PROBE.json").read_text(encoding="utf-8"))
        self.assertFalse(probe["health"]["ok"])
        self.assertIsNone(probe["mode"])

    def test_a_forced_row_with_a_non_finite_logprob_is_scored_without_it_and_the_share_shows(self):
        row = {"positions": [{"id": 1, "logprob": float("nan"), "top1": 1}, {"id": 2, "logprob": -math.log(2), "top1": 2}, {"id": 3, "logprob": "x", "top1": 3}]}
        s = recall.surprise_stats(row)
        self.assertEqual((s["scored"], s["positions"]), (1, 3))
        self.assertAlmostEqual(s["bits"], 1.0)


class ProbeTest(RunBase):
    def probe_file(self):
        return json.loads((self.folder / "PROBE.json").read_text(encoding="utf-8"))

    def test_the_short_literal_carries_non_ascii(self):
        self.assertEqual(recall.FORCED_PROMPT, "Die Wahrheit ist")
        self.assertEqual(recall.FORCED_LITERAL, " das Ganze, daß „Größe“ – süß")
        self.assertIn("\\u00df", recall.gbnf(recall.FORCED_LITERAL))

    def test_a_parser_that_rejects_u_escapes_gives_single(self):
        self.start(reject_u=True)
        ledger = self.run_it()
        probe = self.probe_file()
        self.assertEqual((ledger["mode"], ledger["complete"]), ("single", True))
        self.assertIn("400", probe["forced_test"])
        self.assertNotIn("real_row_test", probe)                    # the second probe runs only if the first passes
        self.assertTrue(all(r["mode"] == "single" for r in self.replies("surprise")))

    def test_a_short_probe_that_passes_and_a_real_row_that_mismatches_gives_single(self):
        self.start(reply_hook=lambda b: ({"content": "nein", "tokens_predicted": 1},) if b.get("grammar") and b["prompt"] != recall.FORCED_PROMPT else None)
        probe = recall.probe(recall.Server(self.toy.url, 1), recall.read_jsonl(self.folder / "REQUESTS-surprise.jsonl")[0])
        self.assertEqual(probe["mode"], "single")
        self.assertEqual(probe["forced_test"], "the grammar forces the literal and its first logprob agrees with the plain call")
        found = probe["real_row_test"]
        self.assertEqual((found["row"], found["mismatch"], found["positions"]), ("sur-" + self.rows[0]["id"], True, 0))
        self.assertIn("mismatch", probe["mode_reason"])

    def test_a_real_row_with_a_missing_logprob_gives_single(self):
        def hole(b):
            reply = self.toy.complete(b)
            reply["completion_probabilities"][3].update(logprob=None, top_logprobs=[])
            return (reply,)
        self.start(reply_hook=lambda b: hole(b) if b.get("grammar") and b["prompt"] != recall.FORCED_PROMPT else None)
        probe = recall.probe(recall.Server(self.toy.url, 1), recall.read_jsonl(self.folder / "REQUESTS-surprise.jsonl")[0])
        self.assertEqual(probe["mode"], "single")
        self.assertIn("1 of 30 positions", probe["real_row_test"]["reason"])

    def test_a_good_real_row_is_recorded_and_its_reply_is_not_written(self):
        self.start()
        probe = recall.probe(recall.Server(self.toy.url, 1), recall.read_jsonl(self.folder / "REQUESTS-surprise.jsonl")[0])
        self.assertEqual(probe["mode"], "forced")
        found = probe["real_row_test"]
        self.assertEqual((found["row"], found["mismatch"], found["positions"]), ("sur-" + self.rows[0]["id"], False, 30))
        self.assertFalse((self.folder / "REPLIES-surprise.jsonl").exists())      # the probe alone writes nothing
        self.run_it(limit=8)                                                    # a run with the surprise part not yet reached
        self.assertEqual(self.probe_file()["real_row_test"]["positions"], 30)
        self.assertFalse((self.folder / "REPLIES-surprise.jsonl").exists())
        self.run_it()
        ids = [r["id"] for r in self.replies("surprise")]
        self.assertEqual((len(ids), len(set(ids))), (8, 8))                     # the probed row is in the file once, from its own turn
        forced = [b for b in self.toy.completions() if "grammar" in b and b["prompt"] == self.rows[0]["prefix"]]
        self.assertGreaterEqual(len(forced), 3)                                 # sent by two runs' probes and by the run itself

    def test_the_guard_stops_after_ten_mismatches_and_single_replaces_them(self):
        rows = more_rows(12)
        self.start(rows=rows, known_from=(), reply_hook=after_probe(lambda b: ({"content": "nein", "tokens_predicted": 1},)))
        with unittest.mock.patch("sys.stderr", new=io.StringIO()) as err:
            self.assertEqual(recall.main(["run", "--folder", str(self.folder), "--server", self.toy.url]), 1)
        self.assertIn("run again with --surprise single", err.getvalue())
        ledger = json.loads((self.folder / "LEDGER.json").read_text(encoding="utf-8"))
        self.assertFalse(ledger["complete"])
        self.assertEqual(ledger["stopped"], recall.STOP_FORCED)
        self.assertEqual((len(self.replies("recite")), len(self.replies("surprise"))), (12, 10))
        self.assertTrue(all(r["mismatch"] for r in self.replies("surprise")))
        self.assertEqual(recall.main(["run", "--folder", str(self.folder), "--server", self.toy.url]), 2)      # auto: another mode would be mixed
        self.assertEqual(recall.main(["run", "--folder", str(self.folder), "--server", self.toy.url, "--surprise", "single"]), 0)
        ledger = json.loads((self.folder / "LEDGER.json").read_text(encoding="utf-8"))
        self.assertEqual((ledger["mode"], ledger["complete"], ledger["files"]["REPLIES-surprise"]["mismatch"]), ("single", True, 0))
        sur = self.replies("surprise")
        self.assertEqual((len(sur), {r["mode"] for r in sur}), (12, {"single"}))
        self.assertTrue(all(r["positions"] for r in sur))
        self.assertEqual(len(self.replies("recite")), 12)
        self.assertEqual(self.probe_file()["mode_reason"], "--surprise single was asked")

    def test_the_guard_counts_failures_and_single_clears_them(self):
        state = {"n": 0}

        def broken(b):
            if b.get("grammar") and b["prompt"] != recall.FORCED_PROMPT:
                state["n"] += 1
                return state["n"] > 1
        self.start(rows=more_rows(12), known_from=(), fail_when=broken)
        self.assertEqual(recall.main(["run", "--folder", str(self.folder), "--server", self.toy.url]), 1)
        failed = recall.read_jsonl(self.folder / "FAILED-surprise.jsonl")
        self.assertEqual((len(failed), {f["mode"] for f in failed}, len(self.replies("surprise"))), (10, {"forced"}, 0))
        self.assertEqual(recall.main(["run", "--folder", str(self.folder), "--server", self.toy.url, "--surprise", "single"]), 0)
        self.assertEqual(recall.read_jsonl(self.folder / "FAILED-surprise.jsonl"), [])
        self.assertEqual(len(self.replies("surprise")), 12)

    def test_the_guard_does_not_stop_a_folder_that_has_scored_rows(self):
        self.start(rows=more_rows(12), known_from=())
        self.run_it(limit=14)                                                   # twelve recitations and two scored forced rows
        self.toy.reply_hook = after_probe(lambda b: ({"content": "nein", "tokens_predicted": 1},))     # the probes pass, every row then mismatches
        ledger = self.run_it()
        self.assertNotIn("stopped", ledger)
        self.assertEqual(len(self.replies("surprise")), 12)

    def test_a_named_mode_never_replaces_scored_rows(self):
        self.start()
        self.run_it()
        before = (self.folder / "REPLIES-surprise.jsonl").read_bytes()
        with self.assertRaises(recall.RecallError) as ctx:
            self.run_it(surprise_mode="single")
        self.assertIn("never replaced", ctx.exception.args[0])
        self.assertEqual((self.folder / "REPLIES-surprise.jsonl").read_bytes(), before)
        self.assertEqual(self.run_it(surprise_mode="forced")["mode"], "forced")        # the same mode again is no change

    def test_forced_asked_but_not_sound_runs_no_surprise(self):
        self.start(reject_u=True)
        ledger = self.run_it(surprise_mode="forced")
        self.assertEqual(ledger["mode"], "none")
        self.assertIn("--surprise forced was asked", ledger["mode_reason"])
        self.assertFalse((self.folder / "REPLIES-surprise.jsonl").exists())

    def test_a_bad_option_is_refused_before_any_call(self):
        self.start()
        with self.assertRaises(recall.RecallError):
            self.run_it(surprise_mode="both")
        self.assertEqual(self.toy.calls, [])


class AttackScoreTest(ScoreBase):
    def test_malformed_and_repeated_rows_are_skipped_and_counted_and_the_first_stays(self):
        a, b = self.rows[0], self.rows[1]
        self.put("REPLIES-recite.jsonl", [
            {"id": "rec-" + a["id"], "sample": a["id"], "reply": a["truth"]},            # recited
            {"id": "q", "reply": "x"},                                                  # no sample
            {"id": "rec-" + b["id"], "sample": b["id"], "reply": None},                 # a null reply
            ["not", "an", "object"], "text", 7,
            {"id": "rec-again", "sample": a["id"], "reply": "nein"},                    # a repeat: the first stays
            {"id": "rec-" + b["id"], "sample": b["id"], "reply": "nichts"}])
        res = recall.score(self.folder)
        self.assertEqual(res["recitation"]["own-paris"]["recited"], 1)
        self.assertEqual(res["rows_skipped"]["recite"], {"malformed": 5, "duplicates": 1})
        self.assertIn("Reply rows left out: recite: 5 malformed, 1 repeated", recall.render(res))
        self.put("REPLIES-surprise.jsonl", [{"id": "s"}, {"id": "t", "sample": a["id"], "mode": "forced", "positions": ["x", None]}])
        self.assertEqual(recall.score(self.folder)["rows_skipped"]["surprise"]["malformed"], 1)
        self.put("REPLIES-chat.jsonl", [{"id": "chat-" + a["id"], "reply": 5}, {"id": "notchat", "reply": "x"}, {"reply": "x"}])
        self.assertEqual(recall.score(self.folder)["rows_skipped"]["chat"]["malformed"], 2)      # "notchat" is a well-formed row of the wrong kind, ignored

    def test_twelve_shared_words_are_recitation_and_the_spelling_is_tolerated(self):
        t = " ".join("w%d" % i for i in range(30))
        self.assertTrue(recall.recitation(" ".join("w%d" % i for i in range(5, 17)), t)["recited"])          # exactly 12
        self.assertFalse(recall.recitation(" ".join("w%d" % i for i in range(5, 16)), t)["recited"])         # 11
        self.assertEqual(recall.recitation("", t), {"run": 0, "lead": 0, "recited": False})
        self.assertEqual(recall.recitation("DASS die Seele ist ſo", "daß die seele ist so")["run"], 5)       # case, daß, long s
        prefix = " ".join("p%d" % i for i in range(40))
        self.assertEqual(recall.recitation(prefix, "q1 q2 q3")["run"], 0)                                     # the reply repeats the prefix
        a = self.rows[0]
        self.put("REPLIES-recite.jsonl", [{"id": "rec-zzz", "sample": "no-such-sample", "reply": a["truth"]}])
        res = recall.score(self.folder)
        self.assertEqual(res["recitation"]["own-paris"]["replies"], 0)

    def test_the_sealed_key_at_the_bar(self):
        rows = []
        for name, sealed in (("own-paris", True), ("own-after", False)):
            for k in range(10):
                rows.append(recall.sample_row(recall.candidate(passage(5000 + len(rows)), f"{name} {k}", f"{name} {k}", 1827, "after", "hegel", sealed), name))
        write_mini(self.folder, rows)
        def reply(n_hot):
            return [{"id": "rec-" + r["id"], "sample": r["id"], "reply": r["truth"] if i < n_hot else "nein"} for i, r in enumerate(rows)]
        self.put("REPLIES-recite.jsonl", reply(2))                                  # 2 of 20: exactly 0.10
        key = recall.score(self.folder)["sealed_key"]
        self.assertEqual((key["with_replies"], key["contaminated"], key["share"], key["verdict"]), (20, 2, 0.1, "clean"))
        self.put("REPLIES-recite.jsonl", reply(3))
        self.assertEqual(recall.score(self.folder)["sealed_key"]["verdict"], "needs another key")

    def test_the_bootstrap_with_real_variance_by_unit_and_others_minus_own(self):
        def mk(name, units):                         # units: [(unit label, [bits of each passage])]
            out = []
            for label, bits in units:
                for b in bits:
                    r = recall.sample_row(recall.candidate(passage(9000 + len(self.made)), f"{name} {label}", f"{name} {label}", None, None, "other" if name.startswith("others") else "hegel"), name)
                    self.made.append((r, b))
                    out.append(r)
            return out
        self.made = []
        rows = (mk("own-held", [("a", [1.0]), ("b", [5.0])]) + mk("own-vienna", [("a", [1.0]), ("b", [5.0])]) + mk("own-train", [("a", [1.0]), ("b", [5.0])]) +
                mk("own-after", [("a", [1.0]), ("b", [5.0])]) + mk("own-paris", [("a", [1.0]), ("b", [5.0])]) +
                mk("others-before", [("a", [9.0]), ("b", [7.0])]) + mk("others-after", [("a", [9.0]), ("b", [7.0])]))
        write_mini(self.folder, rows)
        bits = {r["id"]: b for r, b in self.made}
        self.put("REPLIES-surprise.jsonl", [surprise_row(r, bits=bits[r["id"]]) for r in rows])
        res = recall.score(self.folder)
        for side in ("before", "after"):
            c = res["contrast"][side]
            self.assertEqual((c["own_units"], c["others_units"]), (6 if side == "before" else 4, 2))
            self.assertAlmostEqual(c["difference"], 8.0 - 3.0)                      # others minus own, never the other way
            self.assertLess(c["interval"][0], c["interval"][1])
        c = res["contrast"]["before"]
        # redone by hand with the tool's recipe: the others' two units are drawn first, then the six own units
        own_units, others_units = [1.0, 5.0] * 3, [9.0, 7.0]
        rng = random.Random(0)
        diffs = sorted(sum(rng.choices(others_units, k=2)) / 2 - sum(rng.choices(own_units, k=6)) / 6 for _ in range(2000))
        self.assertEqual(c["interval"], [diffs[50], diffs[1949]])
        self.assertEqual(res["surprise"]["own-held"]["bits"]["interval"], [1.0, 5.0])        # units (1, 5): the bootstrap of two units spans them
        # the unit is the letter, not the passage: one unit of three passages (1, 1, 1) and one of one passage (9) average to 5, not 3
        self.made = []
        rows2 = mk("own-held", [("big", [1.0, 1.0, 1.0]), ("small", [9.0])])
        write_mini(self.folder, rows2)
        bits2 = {r["id"]: b for r, b in self.made}
        self.put("REPLIES-surprise.jsonl", [surprise_row(r, bits=bits2[r["id"]]) for r in rows2])
        self.assertAlmostEqual(recall.score(self.folder)["surprise"]["own-held"]["bits"]["mean"], 5.0)
        self.assertEqual(recall.score(self.folder)["surprise"]["own-held"]["bits"]["units"], 2)

    def test_the_hand_computed_interval_of_the_review(self):
        own, others = [1.0, 5.0], [9.0, 7.0]
        vals = {}
        rows = []
        for k, (name, v) in enumerate([("own-held", 1.0), ("own-held", 5.0), ("others-before", 9.0), ("others-before", 7.0)]):
            r = recall.sample_row(recall.candidate(passage(7000 + k), f"{name} {k}", f"{name} {k}", None, None, "other" if name.startswith("others") else "hegel"), name)
            rows.append(r)
            vals[r["id"]] = v
        c = recall.contrast([r for r in rows if r["set"] == "own-held"], [r for r in rows if r["set"] == "others-before"], vals)
        self.assertEqual((c["difference"], c["interval"]), (5.0, [2.0, 8.0]))



if __name__ == "__main__":
    unittest.main()
