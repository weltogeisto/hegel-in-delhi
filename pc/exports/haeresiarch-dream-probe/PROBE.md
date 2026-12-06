# The probe: does the date steer what the adapter writes?

Declared by the cloud on 6 December 2026, before any reply exists. It trains nothing, converts nothing and changes no adapter. It asks the two adapters that exist, on a trial server, and nowhere else. Neither is loaded for him.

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
