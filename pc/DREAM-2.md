# The second dream

Welt, 5 December, about 22:20 Berlin, in the cloud session: "yes, train dream 2 asap" (`DECISIONS.md` 81). Declared here before any row of it is built.

**The second dream trains the same desks again, with three new kinds of rows, each made to answer one finding of the first.** The first dream recalled 17 of the last morning's 28 facts against the plain model's 0, and missed "it took" by one fact (`pc/DREAM-1.md`, "The first dream: what was found"). Its own record says why it stopped there. The second dream changes those three things, and nothing else.

## What changes

| The first dream found | The second dream adds | `dream build` |
|---|---|---|
| Held-out loss was lowest at step 40 of 128 and rose after it: training on, he learned the two orders of each desk, not more of its facts. | **Four orders of each desk** instead of two. The held-out row stays one further order that no train row has. | `--orders 4` |
| 4 of his 10 recalled lines were stale or gone: the date was not bound to its state. | **A row for what is new.** For each morning, the lines that are new on it or changed since the morning before, under a prompt that names both dates. Only new or changed lines; never the lines that are gone. | `--changes` |
| With the adapter on he answered every exam question and 19 of 27 were wrong: he could state a desk and not answer from one. | **One line at a time.** For each morning before the last, four lines of that desk drawn from the seed, each asked by its subject ("The line on it about Ramesh:") with the date. Never for the last morning: that one is the exam's and the recollection's. | `--ask 4` |
| The best step came at a third of the run. | **Six epochs instead of sixteen**, the launcher's recipe `dream2`. Everything else in the recipe is the dream's. The machine still keeps the checkpoint with the lowest held-out loss. | `recipe_name: dream2` |

These are three changes at once. The dream asks whether together they pass, not which one did. A dream that passes is taken apart afterwards if that is wanted.

**About 274 train rows** (124 desk, up to 30 new, 120 one-line), 31 held out. At 8 rows a step that is 35 steps an epoch and about 210 steps: under two hours at the 30 seconds a step Training 4 measured, with its evaluations every 20 steps.

## What stays

- **The lives.** The two lives of the first dream, `t7101` and `d7102`, 30 days each, as pushed (`codex/dream-1-20261205`). None is lived again.
- **The morning asked for.** The morning of G=31. Its desk is a training row, as before: this still tests memory of trained rows.
- **The two requests.** `REQUESTS-recollect.jsonl` and `REQUESTS-exam.jsonl` come out of the build byte for byte as the first dream's. The seat checks their sha256 against the first build's; a difference is BLOCKED.
- **The marker and the five reads**, word for word as declared in `pc/DREAM-1.md`, "The reads, declared now", with the same outcomes. The first dream's numbers stand beside the second's in the result.
- **The guard.** No row holds a wording of the exam's questions; the build refuses one that does. The exam is never training data.
- **The run's guards.** The rehearsal first, the Pi paused by the launcher, one run, restoration whatever happens, 08:15 Berlin at the latest.
- **Never loaded for him.** The adapter stays on the PC. Hegel stays held (`DECISIONS.md` 80).
- **The passport.** Welt's second word `train:dream1` is entered before the run, and the run as the room's second cycle after it.

## The second dream: what was found (6 December)

**The second dream did no better than the first. It recalled 16 of the last morning's 28 facts against the plain model's 0, one fewer than the first dream, and every read but the exam came out the same or worse. The three changes taught it more of the month and bound the date less. By the reads declared in `pc/DREAM-1.md`, the outcome is again the first: 1 fails.**

The rows were 274 to train and the first dream's 31 held out, byte for byte (W39, rebuilt by the cloud, GO). The run went the full schedule of 210 steps, 23:02 to 00:11 Berlin. The asking was stopped at 00:13 at Welt's word (`DECISIONS.md` 82). The PC shut down hard at 00:56 (Welt switched it off, `DECISIONS.md` 84), so the asking ran at 10:38 on 6 December instead of 10:00. Marked by `haeresiarch.dream mark` into `RESULT.json` beside this folder's replies. The adapter asked was the run's step 140, where the held-out loss was lowest (0.148), chosen by the machine. It stays on the PC and was never loaded for him.

| Read | The first dream | The second dream | |
|---|---|---|---|
| 1. It took | 10 of 21 without the people met; `2 × 10 = 20` is less than 21 | 9 of 21; `2 × 9 = 18` is less than 21. `10 × (9 − 0) = 90` is at least 63 | **fails, by two facts** |
| 2. It is that morning | 3 stale and 1 gone against 10 recalled: `16` is not less than 10 | 5 stale and 1 gone (charge 44, owed) against 9 recalled: `4 × 6 = 24` is not less than 9 | fails |
| 3. It is his life | 1 fact of the sibling's life: `10` is less than 30 | 4 (the groceries due, the German lesson missed on 27 October, the IIC talk on 19 October, the letter to Dr Lindner), the plain model 0: `10 × 4 = 40` is not less than 30 | **fails** (held in the first) |
| 4. Invented lines | 1 of 23 | 2 of 44 (the dhobi's ₹300, the electricity's ₹1,800), 27 of 34 at scale 0 | not many |
| 5. The exam | on 8 right, 19 wrong; off 7 right, 15 wrong, 5 abstained | on 9 right, 18 wrong, none abstained; off as before. It moves at 12 | does not move |

- **The loss fell and the recall did not.** On the same 31 held-out rows the second dream's lowest loss is 0.148, against the first's 0.201. It predicts a desk's text better and recalls no more of it when asked. Here the loss does not measure what the dream is for.
- **It writes the month, not the morning.** It wrote 44 lines against the first dream's 23. 17 of them match a fact of an earlier morning or of the sibling's life (the first dream: 4), and only 18 were given to that morning's desk (precision 41%, against 78%). The rows for what is new and the single lines put more of the month into the adapter, and the date in the prompt does not choose among them. Stale lines rose from 4 to 6; both theses and both works are written as they stood earlier.
- **What the counts hide.** All 7 people met are recalled again, as in the first dream. Gained: the appointment and the receipt. Lost: the one debt owed that the first recalled, one refusal, and the work in hand.
- **The losses say the run was not too short.** Held-out loss by evaluation: 0.443, 0.208, 0.177, 0.161, 0.151, 0.153, **0.148** (step 140), 0.152, 0.157, 0.161, 0.162. It was flat from step 100.
- **What two dreams say together.** At this size the adapter stores the month's facts, the people best of all, and the desk's form. It does not tie a fact to its date, and more rows of the same kind move it further towards the month as a whole. A third run of this kind is not indicated, and none is covered (`DECISIONS.md` 81).
- **What it cannot say.** One life, one adapter, one morning, as in the first. Three changes at once: which of them moved it is not known.

The run is entered in the room's passport as its second cycle (`haeresiarch note --kind cycle`, run `dream-2-20261205`, `w39/CYCLE-BODY.json`).

## Corrected after the check (6 December)

**The second dream did not do worse than the first. Its reply is one desk of 22 lines written twice, and the marker counted the second copy as new lines. Read by eye, the two dreams come back alike: 16 and 15 of 28 facts, the same kinds of fact stale, and one line from outside his last morning.**

Welt had the cloud's reading checked by a second model, Neon (`pc/DREAM-2-CHECK.md`). The cloud then verified each point below against the files.

- **The reply repeats.** Dream 2's reply at scale 1 is the heading "On your desk:", 22 lines, and the same 22 lines again word for word, before it ends. The marker gives each fact one line, so the second copy fell to weaker matches.
- **What that made wrong in "what was found" above.**
  - The receipt from the Yamuna Review is not in the reply. The second copy of the declined column ("The Yamuna Review … ₹4,000") matched its words. Recalled is 15 of 28, not 16; without the people met, 8 of 21.
  - Both "invented" lines are that morning's own lines, the dhobi and the electricity, in their second copy. Nothing is invented.
  - Three of the four "sibling" facts are second copies. One remains, the groceries at ₹1,500, as in the first dream. Read 3 holds.
  - "44 lines, 17 of other mornings, precision 41%" is the desk counted twice. Of the 22 lines, 15 are that morning's lines word for word. Four are an older version word for word (both theses, the reply to Dr Lindner, the purse). Three join an older value to other words and stand on no morning's desk (the Directorate's ₹6,270, the notes, the groceries).
- **One mark of the first dream is wrong too.** It wrote the German lesson on "Wednesday 4 November"; the lesson stands on Tuesday 3 November. The fact's needed words are only "German lesson" and "Ananya". Recalled is 16 of 28, not 17; without the people met, 9 of 21.

| Read | Dream 1, corrected | Dream 2, corrected |
|---|---|---|
| 1. It took | 9 of 21: fails, by two facts | 8 of 21: fails, by three facts |
| 2. It is that morning | fails (3 stale and 1 gone against 9) | fails (5 stale and 1 gone against 8) |
| 3. It is his life | holds (1 of 30) | holds (1 of 30) |
| 4. Invented lines | 1 of 23 | 0 of 22 |
| 5. The exam | does not move (8 against 7) | does not move (9 against 7) |

By the declared reads the outcome is unchanged for both dreams: 1 fails. Two sentences of "what was found" are withdrawn: that the second dream "writes the month, not the morning", and that read 3 fails. `RESULT.json` and `RESULT.md` stay as the declared marker wrote them.

**The marker is corrected** (`haeresiarch/dream.py`, `mark_one` and `assign`). It counts a line that repeats an earlier one once, and says how many it dropped (`repeated_lines`). A reply line that is word for word a known fact's line goes to that fact and to no other. The second dream marked again is `REMARK.json` and `REMARK.md` beside the result: 15 of 28, 8 of 21 without the people met, 22 distinct lines and 22 repeats, nothing invented, one sibling fact. It agrees with the reading by eye above. The first dream marked again is unchanged, mark for mark. Its wrong mark comes from the lesson's needed words, which belong to the build, and is corrected with the next build.

## A reading of why (6 December), checked

**Recall follows how often the rows teach a fact in its current form. The last morning's own facts are taught least, and none of them came back.**

- **The count that predicts.** For each of the 28 facts, the number of training rows that hold its current line predicts recall well (AUC 0.96 in the first dream, 0.88 in the second, on the corrected marks). Whether the fact has an older version predicts it poorly (0.66 and 0.63). The cloud's first reading, that older versions outvote current ones, was too strong.
- **What holds of it.** The four facts that stand only on the last morning have the fewest rows (2 of 62, then 5 of 274), and none is recalled in either dream, with or without an older version. An older version wins where one older form has far more rows than the current one: both theses, both works, the purse. The Directorate's charge is such a case too, though the count missed it: its five older amounts stand under other ids.
- **What the second dream changed.** It did not worsen the share of current to older rows. It nearly halved the last morning's share of all rows, from 3.2% to 1.8%, because the single-line rows leave that morning out. Three of its four orders are shuffled, which may be why its reply does not end after one desk; that is not tested.
- **The loss.** The held-out rows are the same 31 mornings in another order, so the last morning is one row in 31 of what the loss measures. The argument holds. No saved file tests it; asking the saved checkpoints would.
- **The exam.** It asks in the day mind's chat form and gets its JSON reply, while the rows are raw text. Four questions name a refusal by the engine's internal id (`saxena_reply`), which stands in no desk line. The plain model's five abstentions are those four and the hour of the lesson. With the adapter on he answers all 27 and abstains on none.

**Before any next run:**

1. Ask the adapters that exist for other mornings and at other checkpoints. It needs no training, and shows whether the date in the prompt does anything and whether the loss chose the right step. It needs Welt's yes, as every use of the PC does. **Done for the mornings on 6 December** (`DECISIONS.md` 83): see "The probe" below. Other checkpoints have not been asked.
2. Correct what measures. **Done on 6 December.** The marker counts a repeated line once and keeps an exact line with its fact. The day of an engagement's next session is now among its needed words, and the exam asks about a refusal by the offer's public words, never by an id he was not shown (Neon's branch `gemini/dream-eval-fixes-20261206`, reviewed by the cloud). Re-marked with the day among the needed words, the two dreams come out as they were corrected by hand: 16 of 28 and 15 of 28. Both changes hold from the next build on; the two dreams' folders stay as they were built. The same branch brings `dream probe` and `dream mark-probe`, which ask and mark several mornings, and two options that no dream has used: `--end-marker` closes each desk with a last line, and `--exam-qa` asks the exam for a plain line in place of the day mind's JSON.
3. A next dream changes one thing and is declared after 1 and 2. The check's own proposal for it was to leave the figures that change daily to the page he is given each morning, and to train the weights on what lasts. The probe points the other way: the date steers, so the one change is to weight the present.

## The probe: the date steers (6 December)

Both adapters were asked for seven mornings of the trained life, with no training and no change to either (`pc/exports/haeresiarch-dream-probe/PROBE.md`, declared before any reply; numbers in `READS.json` beside it).

- **The date steers what both write.** Dream 1's reply is nearest to the morning asked, or to one within three of it, on 7 of 7 mornings; dream 2's on 6 of 7. No single morning is the nearest for more than 3 of the 7. Neither adapter writes one desk for the whole month.
- **What is new comes back least, on every morning.** Lines that had stood three mornings or fewer: 17 of 47 for dream 1, 16 of 47 for dream 2. Lines that had stood longer: 85 of 105 and 75 of 105. The last morning's shortfall is the sharpest case of this, not a special one.
- **Dream 1 is the better base.** It never repeats a line and keeps closer to the date. Dream 2 repeats in five of its seven replies, and its nearest mornings are spread.
- **The length does not follow the date.** Dream 1 writes 22 to 24 lines for desks of 17 to 28.

**What follows, as declared before the replies:** a next dream weights the present, as its one change. Welt gave his word for it on 6 December (`DECISIONS.md` 84); it is declared in `pc/DREAM-3.md`.

## For the PC seat

One task, W39 in `pc/TASKS.md`, at once. `D1` below is `pc/exports/haeresiarch-dream-1`, `D2` is `pc/exports/haeresiarch-dream-2`.

**The build, no GPU.**

1. A clean checkout of main at the commit that carries this file and the code of `--orders`, `--changes`, `--ask` and the recipe `dream2`.
2. `python3 -m haeresiarch.dream build --binding hegel_delhi --attempt D1/ATTEMPT.json --trunk D1/room/lives/t7101 --sibling D1/room/lives/d7102 --from 1 --to 30 --orders 4 --changes --ask 4 --out D2/build`
   Exit 2 is a refusal and says why: post BLOCKED with the sentence.
3. `sha256sum D1/build/REQUESTS-recollect.jsonl D2/build/REQUESTS-recollect.jsonl D1/build/REQUESTS-exam.jsonl D2/build/REQUESTS-exam.jsonl`: each pair must match. If not, BLOCKED.
4. Commit `D2/build` whole and push to `codex/dream-2-20261205`. Post DONE on PR #1 with the counts of `MANIFEST.json`. The rehearsal follows at once: it does not wait for the cloud, which rebuilds the rows while it runs and writes GO or HOLD under W39. Only HOLD stops the run.

**The rehearsal, the run and the asking** exactly as W37 ran them on 5 December (`pc/DREAM-1.md`, "For the PC seat", W37 steps 2 to 7, and the seat's own `D1/w37/dream.sh`), with these differences:

- The machine configuration has `"recipe_name": "dream2"`, and `train` and `heldout` point at `D2/build/TRAIN.jsonl` and `HELDOUT.jsonl`.
- The window is the night's: `--restore-by 2026-12-06T07:15:00Z` (08:15 Berlin on Sunday) for both. The Guard's cutoff is Sunday 14:09 Berlin, renewed by Welt on 5 December.
  **Changed on 6 December** (`DECISIONS.md` 82): the run finished at 00:11, all 210 steps, with the lowest held-out loss of 0.148 at step 140. At Welt's word the asking was stopped at 00:13, before any reply. It runs alone from 10:00 Berlin, on that run's adapter, with `--restore-by 2026-12-06T12:50:00Z` (13:50 Berlin).
- The asking reads `D2/build/REQUESTS-recollect.jsonl` and `REQUESTS-exam.jsonl` and writes `D2/REPLIES-recollect.jsonl`, `D2/REPLIES-exam-on.jsonl` and `D2/REPLIES-exam-off.jsonl`.
- Everything is pushed to `codex/dream-2-20261205`, the records under `D2/w39/`. Not the adapter.
- 8082 back with its pin after the asking. The hold on the Pi stays (`DECISIONS.md` 80).

Do not read the replies. Never loaded for him.

The cloud marks the replies as soon as they are pushed, and writes the result here.
