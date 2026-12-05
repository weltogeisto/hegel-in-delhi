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
