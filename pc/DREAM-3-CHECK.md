# A check of the third dream

Welt, 6 December 2026, about 20:20 Berlin, in the cloud session, after the cloud said it was ready to mark the third dream: "let neon look at it". This page is the brief for that check. It is written for a reader who has not seen this project.

**What is asked of you.** An independent check of one experiment, in two parts. **Part one:** are the rows the ones declared, and does the measure count what the declaration says? **Part two:** are the marks and the outcome right? In both, count for yourself first, then compare with the numbers here. Try to refute; do not start from the claims. Report to Welt in a few lines per claim: confirmed, refuted or not shown, with your own counts and what you would change.

**The replies came first.** The PC seat pushed them at 20:21 Berlin, while this page was being written, and the cloud marks them as declared. Part one was written before the cloud read any reply. If it finds the measure wrong, the cloud reports the reading both ways, as declared and as corrected, and says that the correction came after the replies.

## Ground rules

- **Read only.** Change no file in the repository, and commit and push nothing, unless Welt asks you to.
- **Nothing on the machine.** No GPU job and no training. Do not touch the server on port 8082, the Pi, the hold on it, or any service or scheduled task. A resident's mind runs on that PC, and the third dream's run is on it tonight.
- **No training text.** Nothing you write is training data. The project never trains on text written by a frontier model (`DECISIONS.md` 78), and evaluation material is never training data.

## Background, in short

A local model lives simulated days as a character. A "dream" trains a LoRA adapter on that life, to test whether a life can be put into weights. The adapter is never loaded for the resident.

- **The desk.** Each morning, code compiles the character's desk from the engine's ledger: debts, what falls due, meetings, letters, works in hand, theses. Each line is one fact with an id.
- **The first dream** (`pc/DREAM-1.md`) trained on the desks of 31 mornings of one life, each in two line orders: 62 rows. Asked for the last morning with only the date in the prompt, it recalled 16 of 28 facts, 9 of 21 without the people met. The bar was 11 of 21.
- **The probe** (`pc/exports/haeresiarch-dream-probe/PROBE.md`) asked the first two adapters for seven mornings. The date steers what they write. What is new on a desk comes back least, on every morning.
- **The third dream** (`pc/DREAM-3.md`) changes one thing: the desks of the last seven mornings are repeated. Morning 31 stands seven times, morning 30 six times, down to morning 25 once. Everything else is the first dream's. It is declared, with nine reads and the outcome of each, before any row was built.

`D1`, `D3` and `P` below are `pc/exports/haeresiarch-dream-1`, `pc/exports/haeresiarch-dream-3` and `pc/exports/haeresiarch-dream-probe`.

| File | What it holds |
|---|---|
| `D3/build/TRAIN.jsonl` | the 104 training rows: `id`, `prompt`, `target` |
| `D3/build/HELDOUT.jsonl` | 31 held-out rows, each morning's desk in a third order |
| `D3/build/TRUTH.json` | `facts`: the last morning's 28 facts (`id`, `kind`, `line`, `needles`); `earlier`: their older versions |
| `D3/build/EXAM.jsonl` | the 27 closed-book questions on the last morning |
| `D3/build/MANIFEST.json` | the build's counts and code hashes |
| `P/REQUESTS-probe.jsonl`, `P/REPLIES-d1.jsonl` | the seven mornings asked, and the first dream's replies to them |
| `D2/build/TRAIN.jsonl` (`pc/exports/haeresiarch-dream-2`) | where the probe's measure reads each morning's desk (rows `dream|t7101|gN|a`) |

The row builder and the marker are `haeresiarch/dream.py` (`build_rows`, `mark`, `mark_one`).

## Part one: the rows and the measure (now)

**K1. The rows are the ones declared.**
- *Claimed:* `D3/build/TRAIN.jsonl` is 104 rows, sha256 `3177e137…4c1f`. It holds the first dream's 62 rows byte for byte, and 42 more whose prompt and target are word for word a first-dream row; only the id differs (`…|a*2`). Each desk of mornings 1 to 25 stands once in each order, morning 26 twice, and so on to morning 31 seven times. `HELDOUT.jsonl` and `REQUESTS-recollect.jsonl` are the first dream's byte for byte.
- *Refuted if* any row is new text, any count differs, or a held-out row also stands among the training rows.

**K2. The last morning's facts gain the rows the declaration says.**
- *Claimed* (`pc/DREAM-3.md`, "What it does to the last morning's facts"): without the people met, the four facts that had 2 rows now have 14; the six with 4 to 6 rows have 26 to 36; the three with 8 to 10 have 30 to 50; the four with 12 to 14 have 54 to 56; the four with 20 or more have 62 or more. A row counts when its target contains the fact's current line.
- *Check* against `TRUTH.json` and both `TRAIN.jsonl` files.

**K3. No row teaches the exam.**
- *Claimed:* none of the 27 questions of `EXAM.jsonl` stands whole in any training row's prompt or target.
- *Check* also for near wordings. The exam is not the first dream's item for item: four questions on refusals are worded anew with the same answers, and an engagement's day is now among its needed words (`pc/DREAM-2.md`, "Before any next run", 2).

**K4. The measure for reads 6 to 9 gives back the first dream's numbers.**
The measure is declared in `PROBE.md`, "The reads, declared now": a reply's lines are its distinct non-empty lines without the heading `On your desk:`, matched word for word against each morning's desk.
- *Claimed,* on `P/REPLIES-d1.jsonl`: 7 of 7 mornings land. On mornings 25, 30 and 31, 22 desk lines had stood for three mornings or fewer, and the first dream wrote 6. On mornings 5, 10, 15 and 20 it wrote 53 of 76 desk lines. Its replies run 22 to 24 lines and never repeat one. The desks read from `D2/build` are the same as those of `D1/build` and `D3/build`.
- *Refuted if* your count of the same measure differs, or the code below does not do what the declaration says.

**K5. The reads and their outcomes, as declared.** Read `pc/DREAM-3.md`, "The reads, declared now". Say whether each read can be made from the files that will come back, whether the outcomes are taken in an order that leaves no gap, and which read is weakest.

### Weak points the cloud already sees

- **Read 7 is diluted by morning 25.** Morning 25 stands once, as in the first dream, so its 5 new lines get no extra weight. The weighted new lines are morning 30's 7 and morning 31's 10, of which the first dream wrote 2. With morning 25 as before (4 of 5), read 7 needs 7 of those 17. The bar of 11 of 22 was set on the whole, and stays.
- **One reply per morning, at temperature 0.** The server repeats itself (`PROBE.md`, read 1), so each reply counts, and each is still one sample.
- **The checkpoint is chosen for the month.** The held-out rows weigh all mornings alike, so the lowest held-out loss does not choose for the present.
- **Weight and length rise together.** 208 steps against 128. The late mornings get more passes, and the early ones the same 16.

## Part two: the marks and the outcome (after the replies)

The PC seat pushed the replies at 20:21 Berlin, and the cloud marked them the same evening. These are on main:

| File | What it holds |
|---|---|
| `D3/REPLIES-recollect.jsonl` | the last morning asked, adapter at scale 1 and scale 0 |
| `D3/REPLIES-exam-on.jsonl`, `D3/REPLIES-exam-off.jsonl` | the exam, adapter on and off |
| `D3/REPLIES-probe.jsonl` | the seven mornings, adapter at scale 1 |
| `D3/w41/` | the run's records and the asking's ledgers: the held-out loss at each evaluation, how each reply stopped |
| `D3/RESULT.json`, `D3/RESULT.md` | the cloud's marks of reads 1 to 5, by `haeresiarch.dream mark` |
| `pc/DREAM-3.md`, "The third dream: what was found" | the cloud's reading and the outcome |

**M1. Reads 1 to 5.** Make the arithmetic of `pc/DREAM-1.md`, "The reads, declared now", on `RESULT.json`. Then read the scale-1 reply against `TRUTH.json` by eye. Is each recalled fact there with its current value? Is any "missed" fact there in other words? Is any "stale" mark wrong? The check of the second dream found two wrong marks this way.

**M2. Reads 6 to 9.** Count them with the measure of K4 on `D3/REPLIES-probe.jsonl`, before you look at the cloud's numbers.

**M3. The outcome.** Take the first outcome that applies, as declared. Say whether the cloud took the same one, and whether its reading says more than its reads.

**M4. What else the replies show.** Lines joined from two mornings, lines from the wrong side of the date, length against the desk, repeats. Report it as found, with no ruling.

## How the cloud counts reads 6 to 9

Run from the repository's root, with the replies' file as its one argument. It writes nothing. Use it to compare after your own count, not before.

```python
import json, sys

HEAD, G = 'on your desk:', [5, 10, 15, 20, 25, 30, 31]


def lines(text):
    out, seen, rep = [], set(), 0
    for x in (r.strip() for r in str(text).splitlines()):
        if not x or x.casefold() == HEAD:
            continue
        if x in seen:
            rep += 1
            continue
        seen.add(x)
        out.append(x)
    return out, rep


desk = {}
for l in open('pc/exports/haeresiarch-dream-2/build/TRAIN.jsonl'):
    r = json.loads(l)
    p = r['id'].split('|')
    if len(p) == 4 and p[:2] == ['dream', 't7101'] and p[3] == 'a':
        desk[int(p[2][1:])] = lines(r['target'])[0]
first = {}
for m in sorted(desk):
    for x in desk[m]:
        first.setdefault(x, m)

rep = {json.loads(l)['id']: json.loads(l)['reply'] for l in open(sys.argv[1])}
rows, lands, nearest_count = [], 0, {}
for g in G:
    L, r = lines(rep[f'probe|D@1|g{g}'])
    ov = {m: sum(1 for x in L if x in set(desk[m])) for m in desk}
    near = [m for m in ov if ov[m] == max(ov.values())]
    for m in near:
        nearest_count[m] = nearest_count.get(m, 0) + 1
    land = min(abs(m - g) for m in near) <= 3
    lands += land
    new = [x for x in desk[g] if g - first[x] + 1 <= 3]
    rows.append(dict(g=g, desk=len(desk[g]), lines=len(L), repeats=r, own=ov[g], near=near, land=land,
                     new_written=sum(1 for x in new if x in L), new=len(new)))
    print(g, 'desk', len(desk[g]), 'lines', len(L), 'repeats', r, 'own', ov[g], 'near', near, 'lands', land,
          'new', rows[-1]['new_written'], 'of', len(new))
same = max(nearest_count.values())
print(f'Read 6: {lands} of 7 land; one morning among the nearest for at most {same} of 7 ->',
      'the date steers' if lands >= 5 else ('does not steer' if same >= 5 else 'no ruling'))
w7 = sum(x['new_written'] for x in rows if x['g'] in (25, 30, 31))
n7 = sum(x['new'] for x in rows if x['g'] in (25, 30, 31))
print(f'Read 7: {w7} of {n7} new lines on 25, 30, 31 (first dream 6) ->', 'holds' if w7 >= 11 else 'fails')
w8 = sum(x['own'] for x in rows if x['g'] in (5, 10, 15, 20))
n8 = sum(x['desk'] for x in rows if x['g'] in (5, 10, 15, 20))
print(f'Read 8: {w8} of {n8} desk lines on 5, 10, 15, 20 (first dream 53) ->', 'a cost' if w8 <= 45 else 'no cost')
print('Read 9:', [(x['g'], x['lines'], x['repeats']) for x in rows])
```

Reads 1 to 5 are marked by the repository's own marker, as for the first two dreams:

```
python3 -m haeresiarch.dream mark --dir pc/exports/haeresiarch-dream-3/build \
  --replies pc/exports/haeresiarch-dream-3/REPLIES-recollect.jsonl \
  --exam on=pc/exports/haeresiarch-dream-3/REPLIES-exam-on.jsonl \
  --exam off=pc/exports/haeresiarch-dream-3/REPLIES-exam-off.jsonl \
  --out pc/exports/haeresiarch-dream-3/RESULT.json
```
