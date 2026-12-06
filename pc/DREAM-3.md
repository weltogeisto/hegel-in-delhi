# The third dream

Welt, 6 December, about 17:00 Berlin, in the cloud session: "i switched it off. lets move on then!" (`DECISIONS.md` 84). Declared here before any row of it is built.

**The third dream is the first dream with the present weighted, and nothing else changed.** The probe showed that the date steers what an adapter writes, and that what is new on a desk comes back least on every morning (`pc/exports/haeresiarch-dream-probe/PROBE.md`, "The reads, made"). The outcome declared before the probe's replies was: a next dream weights the present, as its one change.

## What changes

One thing: the desk rows of the last seven mornings are repeated, word for word. The last morning is in the file seven times, the morning before it six times, and so on down to once. `dream build --recent 7`.

| Morning | 1 to 25 | 26 | 27 | 28 | 29 | 30 | 31 |
|---|---|---|---|---|---|---|---|
| Times in the file | 1 | 2 | 3 | 4 | 5 | 6 | 7 |

- **104 train rows:** the first dream's 62, byte for byte, and 42 copies of rows among them. No new text and no new order of any desk. The trainer's own check passes them.
- **What it does to the last morning's facts.** The first dream taught the four newest facts with 2 rows of 62 each and recalled none of them. The same facts now stand in 14 rows of 104.

| Rows that hold the fact's current line, first dream | The same, third dream | Facts (people met left out) | First dream recalled |
|---|---|---|---|
| 2 | 14 | 4 | 0 |
| 4 to 6 | 26 to 36 | 6 | 1 |
| 8 to 10 | 30 to 50 | 3 | 0 |
| 12 to 14 | 54 to 56 | 4 | 4 |
| 20 or more | 62 or more | 4 | 4 |

**About two hours of training.** 13 steps an epoch at 8 rows a step, 16 epochs, 208 steps. The repeated desks are the longest, so an epoch holds 1.93 times the first dream's text; the first dream took 61 minutes.

## What stays

- **The lives.** `t7101` and `d7102`, 30 days each, as they are in `pc/exports/haeresiarch-dream-1/room/lives`. None is lived again.
- **The first dream's rows.** Two orders of each desk. Without `--recent`, today's code writes `TRAIN.jsonl` and `HELDOUT.jsonl` byte for byte as the first dream's (checked by the cloud on 6 December).
- **The first dream's recipe,** `dream`: 16 epochs, rank 16, the same rate and seed. Not the second dream's.
- **The held-out rows,** the 31 of the first dream, byte for byte. The machine keeps the checkpoint with the lowest held-out loss, as before.
- **The morning asked for,** G=31, and its request, `REQUESTS-recollect.jsonl`, byte for byte as the first dream's.
- **None of the second dream's rows,** and neither of the two new options: no `--orders` above 2, no `--changes`, no `--ask`, no `--end-marker`, no `--exam-qa`.
- **The guard, the run's guards, the passport.** No row holds a wording of the exam's questions. The rehearsal first, one run, restoration whatever happens. Welt's word is entered before the run and the run as the room's third cycle after it.
- **Never loaded for him.** The adapter stays on the PC. Hegel stays held (`DECISIONS.md` 80).

**What differs in the measuring, and not in the training.** Since the first dream, two corrections came into the build (`pc/DREAM-2.md`, "Before any next run", 2). An engagement's day is among its needed words. The exam asks about a refusal by the offer's public words; its four questions on refusals are worded anew, with the same answers. So this exam is not the first dream's item for item. Read 5 sets the adapter on against the adapter off on this exam, as it always did.

## The reads, declared now

Written before any row is built.

**The five reads of the first dream,** word for word as in `pc/DREAM-1.md`, "The reads, declared now", on the morning of G=31. Beside them stand the first dream's numbers as corrected: 16 of 28 recalled and 9 of 21 without the people met, 3 stale and 1 gone, 1 foreign of 30. Read 1 needs 11 of 21.

**Four more, from the probe.** The seven requests of `pc/exports/haeresiarch-dream-probe/REQUESTS-probe.jsonl` are asked of this adapter too, and counted with the measure declared in `PROBE.md`.

6. **The date still steers.** By `PROBE.md`'s read 2: at least five of the seven mornings land.
7. **The present is taught.** On the three mornings asked in the last week (25, 30 and 31), 22 desk lines had stood for three mornings or fewer. The first dream wrote 6 of them. The present is taught when the third dream writes at least 11.
8. **What it costs the past.** On mornings 5, 10, 15 and 20 the first dream wrote 53 of the 76 desk lines word for word. The weighting costs the past when the third dream writes 45 or fewer.
9. **Length and repeats,** by morning. Reported, no ruling. The first dream wrote 22 to 24 lines for desks of 17 to 28, and never repeated a line.

**What each outcome leads to,** the first that applies:

- **1 holds, 6 holds, and 8 shows no cost.** A weighted month can be put into this adapter and comes back as that morning. Next is the question to Welt of a second night: one more day lived, and a dream trained on top of this one.
- **1 holds, and 6 fails or 8 shows a cost.** The adapter gave up the month for the day. The weights are too steep for a memory of the month, and the question is whether the past belongs in the weights at all.
- **1 fails and 7 holds.** More rows bring the new lines back, and not yet enough facts. The result names the facts still missing with their row counts.
- **1 fails and 7 fails.** More rows did not bring the newest lines back: the count of rows is not what holds them. The figures that change daily then stay on the page he is given each morning, and a next dream trains what lasts.
- **Anything else,** a read that was not made among them, is reported as it was read, with no ruling.

## What it cannot say

- **One life, one adapter, one reply to each request,** at temperature 0.
- **The last morning is a training row, seven times now.** Writing it back tests memory of trained rows, as before, and more so.
- **Weight and length rise together.** The run is 208 steps where the first was 128. Each earlier morning gets the same 16 passes it got in the first dream; the late ones get more.
- **The checkpoint is chosen for the month.** The held-out rows weigh every morning alike, so the lowest held-out loss does not choose for the present.

## For the PC seat

One task, W41 in `pc/TASKS.md`, at once. `D1` is `pc/exports/haeresiarch-dream-1`, `D3` is `pc/exports/haeresiarch-dream-3`, `P` is `pc/exports/haeresiarch-dream-probe`.

**The rows are on main already.** The cloud built `D3/build` and committed it. Check it, no GPU:

1. A clean checkout of main at the commit that carries this file, `D3/build` and the code of `--recent`.
2. Build once more into a scratch folder outside the checkout:
   `python3 -m haeresiarch.dream build --binding hegel_delhi --attempt D1/ATTEMPT.json --trunk D1/room/lives/t7101 --sibling D1/room/lives/d7102 --from 1 --to 30 --recent 7 --out SCRATCH`
   Exit 2 is a refusal and says why: post BLOCKED with the sentence.
3. Every file of `SCRATCH` must have the sha256 of the same file in `D3/build`, `MANIFEST.json` included. `D3/build/TRAIN.jsonl` is 104 rows, sha256 `3177e1374f17adf93e884bf20156be18f32acbdae4cea4e10a962584f17c4a1f`. `D3/build/HELDOUT.jsonl` and `D3/build/REQUESTS-recollect.jsonl` must have the sha256 of the same files in `D1/build`. A difference is BLOCKED.

**The rehearsal, the run and the asking** exactly as W37 ran them on 5 December (`pc/DREAM-1.md`, "For the PC seat", W37 steps 2 to 7, and the seat's own `D1/w37/dream.sh`), with these differences:

- The machine configuration has `"recipe_name": "dream"`, as the first dream's, and `train` and `heldout` point at `D3/build/TRAIN.jsonl` and `HELDOUT.jsonl`.
- **Now, not at 20:00** (Welt, 6 December, about 17:35: "because you can run it now, no?"; `DECISIONS.md` 84). The launcher's day window ends at 23:00 Berlin since then.
- **The rehearsal at once, by day:** `--restore-by 2026-12-06T19:00:00Z` (20:00 Berlin).
- **The run ten minutes after the rehearsal's restoration, by day:** `--restore-by 2026-12-06T21:30:00Z` (22:30 Berlin), and the asking at once after it. If the run's intent cannot be written before 20:00 Berlin, or the launcher says the window does not fit the whole schedule, the run waits for 20:00 and takes the night window, `--restore-by 2026-12-07T07:15:00Z`. That is not BLOCKED. The Guard's cutoff is Monday 09:35 Berlin.
- The asking reads `D3/build/REQUESTS-recollect.jsonl` and `REQUESTS-exam.jsonl` and writes `D3/REPLIES-recollect.jsonl`, `D3/REPLIES-exam-on.jsonl` and `D3/REPLIES-exam-off.jsonl`.
- **Then the probe, on the same trial server,** as W40 asked it: the seven requests of `P/REQUESTS-probe.jsonl` (sha256 `5f58e286104507830cfb721b85037b7717f6509ede5f02c3866f242191c5acc1`) at scale 1. Replies to `D3/REPLIES-probe.jsonl`, the ledger to `D3/w41/LEDGER-probe.json`.
- Everything is pushed to `codex/dream-3-20261206`, the records under `D3/w41/`. Not the adapter.
- 8082 back with its pin after the asking. The hold on the Pi stays (`DECISIONS.md` 80).
- Post one line on PR #1 when the run starts, with the time, and DONE when the replies are pushed.

Do not read the replies. Train once. Never loaded for him.

The cloud marks the replies as soon as they are pushed, and writes the result here.
