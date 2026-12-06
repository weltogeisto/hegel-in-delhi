# The probe: does the date steer what the adapter writes?

Declared by the cloud on 6 December 2026, before any reply exists. It trains nothing, converts nothing and changes no adapter. It asks the two adapters that exist, on a trial server, and nowhere else. Neither is loaded for him.

**Read on 6 December.** The date steers what both adapters write. The reads are below, under "The reads, made". Everything above that heading stands as it was declared.

**Why.** Both dreams were asked for one morning only, the last. Nothing yet shows whether the date in the prompt does anything, or whether the adapter writes one desk whatever the date (`pc/DREAM-2.md`, "A reading of why, checked"; the check by Neon ranks this first). The answer decides what a next dream is.

## What is asked

Seven mornings of the trained life `t7101`: G = 5, 10, 15, 20, 25, 30 and 31. Each request is the prompt of that morning's own training row (the date and the question), with the recollection's parameters: scale 1, temperature 0, seed 1, 1,250 tokens at most. The request for G = 31 is the recollection's own prompt.

- `REQUESTS-probe.jsonl`, seven requests, sha256 `5f58e286104507830cfb721b85037b7717f6509ede5f02c3866f242191c5acc1`. The same file is asked of each adapter.
- Dream 1's adapter: the converted file of run `dream-1-20261205`, sha256 `23716946995a210f63afce1dfaafa8acc29baff510a8676ff54c2af4decca645`. Replies to `REPLIES-d1.jsonl`.
- Dream 2's adapter: the converted file of run `dream-2-20261205`, sha256 `7db6513778d56f44627cea62c6ccbb5533f39c5db38b9595fe6a6efca1684c52`. Replies to `REPLIES-d2.jsonl`.

The plain model is not asked again. Asked for the last morning, it wrote the desk of an invented historian both times.

## The reads, declared now

**The measure.** A reply's lines are its distinct lines, without the heading. The desk of morning `m` is the lines of the training row `dream|t7101|g{m}|a`. `overlap(G, m)` is the number of lines of the reply for morning G that are, word for word, a line of morning m's desk. The nearest mornings of G are those with the highest overlap.

1. **Same question, same answer.** The reply for G = 31 is, byte for byte, the reply the dream already holds (`REPLIES-recollect.jsonl`, scale 1). If it is not, the server does not repeat itself, and every single reply here counts for less. That is said, and the other reads are still made.
2. **The date steers.** A morning G lands when one of its nearest mornings is within three mornings of G. The date steers when at least five of the seven mornings land. It does not steer when one and the same morning is among the nearest for at least five of the seven. Anything else is reported without a ruling.
3. **Recall by morning.** For each G, the share of morning G's desk lines that the reply holds word for word. Reported, no ruling.
4. **Repeats.** The number of repeated lines in each reply. Reported, no ruling.

The reads are made for each adapter by itself.

**What each outcome leads to.**

- **The date steers.** The adapter does bind a date to a desk. The last morning's weakness is then the thin teaching of what is new, and a next dream weights the present, as its one change.
- **The date does not steer.** The adapter holds one desk for the whole month. A date-indexed memory is not in these weights at this size. The figures that change daily then stay on the page he is given each morning, and a next dream trains what lasts.
- **Neither.** Reported as read. No next dream is declared on it.

## What it cannot say

- **Word for word is strict.** A line that joins an older value to a newer date counts for no morning.
- **Neighbouring desks are alike.** That is why a morning lands within three, and not on the day.
- **One life, seven mornings, one reply each.**

## For the PC seat

Task W40 in `pc/TASKS.md`. About fifteen minutes. `P` below is `pc/exports/haeresiarch-dream-probe`.

1. Check `sha256sum P/REQUESTS-probe.jsonl` against the hash above, and each adapter file against its hash above. A difference is BLOCKED.
2. `stop_live` first, as for every asking: it waits for idle slots, checks the pin and stops his server.
3. The trial server exactly as W37 and W39 served the asking, with dream 1's adapter. Set the scale to 1 and check it, as there. Ask the seven requests. Write `P/REPLIES-d1.jsonl`, one line per request with `id` and `reply`, and the asking's ledger as `P/w40/LEDGER-d1.json`.
4. The same with dream 2's adapter: `P/REPLIES-d2.jsonl` and `P/w40/LEDGER-d2.json`.
5. His server back through the Windows starter, with its pin checked. The hold on the Pi stays (`DECISIONS.md` 80).
6. Push to `codex/dream-probe-20261206` and post DONE on PR #1, with the replies counted and the stop types.

Do not read the replies. Train nothing, convert nothing, delete nothing. Never loaded for him.

## The reads, made (6 December)

The PC seat asked both adapters at 16:07 and 16:11 Berlin (`e7e9d086`, records in `w40/`). Each gave 7 of 7 replies, and every reply ended by itself. His server is back with its pin, and the hold stands. The numbers are in `READS.json`.

**1. Same question, same answer: yes, for both.** Each adapter's reply for G = 31 is, byte for byte, the reply its dream already holds. The server repeats itself, so each single reply counts.

**2. The date steers, for both.**

| Adapter | Mornings that land | One morning among the nearest for | Ruling |
|---|---|---|---|
| Dream 1 | 7 of 7 | 3 of 7 | the date steers |
| Dream 2 | 6 of 7 | 3 of 7 | the date steers |

Dream 2's miss is G = 10: its reply is nearest to morning 15.

**3 and 4. Recall and repeats, by morning.** "Own" is the number of lines of morning G's desk that the reply holds word for word.

| G | Desk | Dream 1: lines | own | nearest | repeats | Dream 2: lines | own | nearest | repeats |
|---|---|---|---|---|---|---|---|---|---|
| 5 | 18 | 23 | 12 (67%) | 7, 8 | 0 | 18 | 10 (56%) | 7, 8, 17, 18 | 3 |
| 10 | 17 | 24 | 13 (76%) | 12 | 0 | 20 | 12 (71%) | 15 | 7 |
| 15 | 20 | 23 | 15 (75%) | 15 | 0 | 18 | 16 (80%) | 15 | 4 |
| 20 | 21 | 22 | 13 (62%) | 21, 22 | 0 | 18 | 14 (67%) | 17 to 19 | 0 |
| 25 | 21 | 23 | 17 (81%) | 26 to 28 | 0 | 19 | 12 (57%) | 17, 18, 23, 24, 26 to 28 | 6 |
| 30 | 27 | 23 | 17 (63%) | 26 to 30 | 0 | 18 | 12 (44%) | 27 to 30 | 0 |
| 31 | 28 | 23 | 15 (54%) | 26 to 30 | 0 | 22 | 15 (54%) | 29 to 31 | 22 |

- **Dream 1 never repeats a line.** Dream 2 repeats in five of its seven replies, 42 lines in all.
- **Dream 1 binds the date more closely.** Its nearest mornings lie within three of the morning asked every time, and are never more than five mornings wide. Dream 2's are spread: for G = 25 they run from morning 17 to 28.

**The outcome, as declared:** the adapter does bind a date to a desk. The last morning's weakness is then the thin teaching of what is new, and a next dream weights the present, as its one change. That dream needs Welt's word and its own declaration. Both came on 6 December: `pc/DREAM-3.md` (`DECISIONS.md` 84).

## Beyond the declared reads

Counted after the replies were read, so none of this carries a ruling.

- **What is new comes back least, on every morning.** Of the desk lines that had stood for three mornings or fewer on the morning asked, dream 1 writes 17 of 47 and dream 2 16 of 47. Of the lines that had stood longer, dream 1 writes 85 of 105 and dream 2 75 of 105. The last morning is the sharpest case, not a special one: ten of its 28 lines are new, and dream 1 writes one of them.
- **The length does not follow the date.** Dream 1 writes 22 to 24 lines whether the desk has 17 or 28. A reply of 23 lines cannot hold a desk of 28, so part of the last morning's shortfall is length alone.
- **Many lines are joined from two mornings.** 43 of dream 1's 161 lines and 18 of dream 2's 133 stand on no morning's desk word for word. Most are a line of the desk with other numbers in it (29 of the 43, 13 of the 18), often a date that fits the morning asked beside another morning's figures: asked for the fifth morning, 7 October, dream 1 writes the notes as "last sat Sat 3 Oct" with the 12 sittings and 5,321 words they reached in the fourth week. The date moves the frame of a line before it moves the numbers in it.
- **Lines from the wrong side of the date are few.** Dream 1 writes 6 lines that had already left the desk and 9 that had not yet come; dream 2 writes 14 and 10.

## How the cloud counted

Run from the repository's root. It writes nothing.

```python
import json
P, HEAD, G = 'pc/exports/haeresiarch-dream-probe', 'on your desk:', [5, 10, 15, 20, 25, 30, 31]
def lines(text):
    out, seen, rep = [], set(), 0
    for x in (r.strip() for r in str(text).splitlines()):
        if not x or x.casefold() == HEAD: continue
        if x in seen: rep += 1; continue
        seen.add(x); out.append(x)
    return out, rep
desk = {}
for l in open('pc/exports/haeresiarch-dream-2/build/TRAIN.jsonl'):
    r = json.loads(l); p = r['id'].split('|')
    if len(p) == 4 and p[:2] == ['dream', 't7101'] and p[3] == 'a':
        desk[int(p[2][1:])] = lines(r['target'])[0]
first = {}
for m in sorted(desk):
    for x in desk[m]: first.setdefault(x, m)
for n in (1, 2):
    rep = {json.loads(l)['id']: json.loads(l)['reply'] for l in open(f'{P}/REPLIES-d{n}.jsonl')}
    for g in G:
        L, r = lines(rep[f'probe|D@1|g{g}'])
        ov = {m: sum(1 for x in L if x in set(desk[m])) for m in desk}
        near = [m for m in ov if ov[m] == max(ov.values())]
        new = [x for x in desk[g] if g - first[x] + 1 <= 3]
        print(n, g, len(L), r, ov[g], len(desk[g]), near, min(abs(m - g) for m in near) <= 3,
              sum(1 for x in new if x in L), len(new))
```
