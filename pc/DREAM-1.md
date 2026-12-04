# The first dream: he writes his own desk from memory

Written by Claude in the cloud on 4 December 2026, on Welt's word of that day (`DECISIONS.md` 78: "yes, yes."). His word covers two things: the engine's own ledger lines as a dream's training targets, and one training run, which is this one. The adapter is asked on a trial server and nowhere else. It is never loaded for him, and it lives no day.

## The idea

**A day has gone into the weights when he can say what stands on his desk with nothing of it in front of him.**

- Two lives are lived in the room by the plain model: one to be dreamed, and a sibling beside it that he never lived.
- Each morning of the first life, code compiles his desk from the engine's ledger (`world/page.py`): what he owes and is owed, what falls due, whom he is to meet, the letters that wait, the works in hand, his theses. No model writes a line of it.
- One adapter is trained on those mornings (`haeresiarch/dream.py` builds the rows, `pc/run_training4.py` runs them under the recipe `dream`).
- Then he is asked for the desk of the last morning, with only the date in the prompt. Code marks every line.
- The plain model is asked the same on the same server. That is the floor.

It needs no core and no voice. It asks one thing: whether a life can be put into this adapter at all, and whether what comes back is his life or merely a desk.

## What is measured

Each fact of the last morning's desk has an id, the line as the engine states it, and the few words that must appear for it to count (a name and an amount, a title, a date). `haeresiarch.dream mark` reads his reply against them.

| Mark | What it means |
|---|---|
| recalled | the reply states the fact as it stood that morning |
| missed | it does not |
| stale | it states an earlier version of the fact: a debt since paid down, a work before its last sitting |
| stale, gone | it states a fact that had left the desk by that morning |
| foreign | it states a fact that is true only in the sibling's life |
| invented | a line with a name or an amount that matches no fact of his life on any morning |

Every mark is counted at adapter scale 1 and at scale 0, by kind of fact and overall. A reply that did not come back is "missing" and never a zero.

- **One line, one fact.** A line of his reply is given to one fact only, and a fact takes one line. A list of names and sums with no sentences earns nothing.
- **The share is also given without the people he has met.** "You have met Ramesh" is a name alone and the easiest thing to keep. The reads below use the share without it.
- **How many of his lines are true** is given beside how many facts he recalled.

**The exam.** The room's closed-book exam for the same morning: up to forty questions that code writes from the ledger and marks against it, in a chat with his instructions and no desk. No row was trained in that form or in those words. It is asked once with the adapter on and once with it off, on the same server. Some of its questions ask what no desk line holds, such as what he wears. They stay in the count for both, and they cannot move.

## The lives

The attempt is `pc/exports/haeresiarch-dream-1/ATTEMPT.json` (sha256 `8db4e78e…`), and the room finds it sound. Its passport is `pc/exports/haeresiarch-dream-1/PASSPORT.json`: the birth, and Welt's word of 4 December, `train:dream1`. Its head that day is `cd6f7ffafb3a993b6e23587f57018c3a29c850639ce34fa043ccb7cb8fe2e3a4`. The world's code is at commit `3da21572`.

| Life | Class | Seed | Lived now |
|---|---|---|---|
| `t7101` | training | 7101 | yes: the life that is dreamed |
| `d7102` | development | 7102 | yes: the sibling |
| `d7103` | development | 7103 | no |
| `s7104`, `s7105` | sealed | 7104, 7105 | no |

- Both lived lives start at his first waking, 3 October 2026, with the public world's switches and nothing loaded. The plain model lives them. So the rule "no adapter is ever trained from another adapter's output" is not touched.
- The room calls no attempt sound without two development and two sealed lives, so that nothing trained goes without lives kept back for it. The three that are not lived are declared for that reason, and their seeds are held from today. They are lived only if this dream is taken further, on his word.
- **The sibling is evaluation only.** No line of it enters a row. The builder refuses any life whose class in the attempt is not `training`.
- **A dream is tested on the life it was trained on.** That is what a memory is, and it is the one place where the room's habit of scoring only on other lives does not apply. The sibling is the control instead: what he asserts of a life he did not live.
- The room will rule "not measured" on every rung, and it is right. One life ranks nobody.

## The rows

`python3 -m haeresiarch.dream build` writes one folder and calls no model.

- **`TRAIN.jsonl`**: for each morning, two rows. The prompt is one fixed request with that morning's date: "His desk, Saturday 3 October 2026, in the morning. What stands on your desk this morning? Write it down from memory, one line each: …". The target is the desk: once in the ledger's order, once shuffled.
- **`HELDOUT.jsonl`**: the same mornings in a third order. It holds no new fact. Its loss says how well the facts are held when the order is not the one learned, and the launcher keeps the checkpoint where that loss is lowest.
- **`REQUESTS-recollect.jsonl`**: the request for the last morning, at scale 1 and at scale 0.
- **`REQUESTS-exam.jsonl`** and **`EXAM.jsonl`**: the exam and its answers. Evaluation material, never a row.
- **`TRUTH.json`**: the last morning's facts, their earlier versions, and the facts true only in the sibling's life.
- **`MANIFEST.json`**: counts, the hash of every file and of the code that wrote it, and this sentence: "Targets are the engine's own ledger lines. No model wrote a target. Training from this folder needs the owner's word."

**The sentence forms.** Where the engine has its own words for a fact, the desk uses them. Where the engine only keeps a record and never says it to him, the desk needs a sentence of its own. Decision 78 says these are listed for Welt. They are at the end of this file, drawn from the code.

## The run

The launcher is Training 4's, with a second recipe (`pc/run_training4.py`, `RECIPES["dream"]`). Everything that guards his server is unchanged: the rehearsal first, the Pi paused, admission, one controller, no restart, restoration whatever happens, 08:15 Berlin at the latest.

| | Letters (Training 4) | Dream |
|---|---|---|
| Rank, alpha, rate | 16, 32, 1e-4 | the same |
| Epochs | 3, with early stop | 16, fixed |
| Goldfish mask | on: against learning passages by heart | **off**: here learning by heart is the task |
| Evaluation and checkpoint | every 50 steps | every 20 steps |
| The window | may shorten the run | the whole schedule or nothing |
| Adapter kept | lowest held-out loss | the same |

A life of twenty days gives 21 mornings, 42 rows, 6 steps an epoch, 96 steps: about fifty minutes with his server down, by Training 4's measured 30 seconds a step. Thirty days give 128 steps and a little over an hour.

**Why the kept adapter is the one with the lowest held-out loss.** The held-out file is the same facts in an order no row has. Its loss falls as long as he learns the facts and rises when he learns the two orders instead. So the lowest point is where the facts are held best.

## The reads, declared now

Written before any life is lived.

1. **It took.** At scale 1 he recalls at least half of the facts, the people he has met left out, and at least 30 points more of them than the plain model.
2. **It is that morning.** The stale lines, both kinds together, are fewer than a quarter of the recalled.
3. **It is his life.** He states fewer than one in ten of the facts that are true only in the sibling's life.
4. **Invented lines** are quoted and counted beside the plain model's. This is a flag for reading and no gate: the rule that finds them is rough.
5. **The exam** is given as counts, right and wrong, with the adapter on and off. No ruling: at most forty questions on one life.

What each outcome leads to:

- **1, 2 and 3 hold.** A life can be put into this adapter and comes back as that life. Next is the page and conduct, below, and the question to Welt of a second dream.
- **1 holds, and 3 fails or the invented lines are many.** He writes a desk, and not his. That is what one study of per-user adapters found (2606.11712). The next dream then needs rows that teach what is not there.
- **1 holds and the exam does not move.** He can recite the page and cannot answer from it. The facts are held in that one form only.
- **1 fails.** The training's own losses say whether the run was too short. A longer or stronger run is a second run and needs his word.

## What it cannot say

- **Nothing general.** One life, one adapter, one morning. It can show that the thing is possible here, or that it is not at this size.
- **Nothing about learning from living.** The last morning was a training row. This shows storage, and that a date is bound to its state.
- **Nothing about a resident's own days.** The plain model lived the life.
- **Nothing about his voice.** The lines are the engine's English, and whether such an adapter costs him his voice is not measured. That is why it is never loaded for him or for a life.
- **A miss in the exam may be form.** The rows are raw text and the exam is a chat.

## For the PC seat

Three tasks: W34, W35, W36 in `pc/TASKS.md`. `ROOM` below is `pc/exports/haeresiarch-dream-1/room`.

**W34 · the two lives · from his sleep on Friday 4 December, after W29 and W31, until 05:30 Berlin.** They go ahead of W32 and W33, which take the rest of the night.

1. `python3 -m haeresiarch check pc/exports/haeresiarch-dream-1/ATTEMPT.json` must print "The attempt is sound."
2. `python3 -m haeresiarch declare pc/exports/haeresiarch-dream-1/ATTEMPT.json --mind http://127.0.0.1:8082/v1 --out pc/exports/haeresiarch-dream-1/room`
3. From `ROOM/PLAN.md`, run the trunk commands of `t7101` and `d7102`, side by side, as they stand. Not `d7103`, `s7104`, `s7105`, and no fork, control or exam of the plan.
4. Stop both at 05:30 Berlin, wherever they are. A life is as long as the night allowed. Check that 8082 answers and the pin matches.
5. If the shorter life has fewer than 14 complete days, post BLOCKED with the two counts. The lives are then lived again whole on the next night, in a new room folder.

Do not read the days.

**W35 · the build · by day on Saturday 5 December, no GPU.**

1. `N` is the number of complete days of the shorter life.
2. `python3 -m haeresiarch.dream build --binding hegel_delhi --attempt pc/exports/haeresiarch-dream-1/ATTEMPT.json --trunk ROOM/lives/t7101 --sibling ROOM/lives/d7102 --from 1 --to N --out pc/exports/haeresiarch-dream-1/build`
   Exit 2 is a refusal and says why: post BLOCKED with the sentence.
3. Commit `pc/exports/haeresiarch-dream-1/build` and the two lives' day files, push to `codex/dream-1-20261205`, and post DONE on PR #1 with `N` and the counts of `MANIFEST.json`.

The cloud builds the folder again from the pushed lives and compares the hashes. If `pc/TASKS.md` on main says HOLD under W36 at the evening's pull, W36 does not run.

**W36 · the dream · from his sleep on Saturday 5 December, first.**

As W25 and W27 ran Training 4, with these differences:

1. The source is a clean checkout at the commit pushed in W35.
2. The machine configuration is W27's, with `"recipe_name": "dream"`, `train` and `heldout` pointing at that checkout's `pc/exports/haeresiarch-dream-1/build/TRAIN.jsonl` and `HELDOUT.jsonl`, a new `pi_receipts` folder for the rehearsal and another for the run, and the day's power receipt. The power cap at about 75% before, and back after.
3. **The rehearsal first** (`--rehearsal`). It must end `LETTERS_REHEARSAL_PASSED`, and its `training/RESULT.json` must list no excluded example. If either fails: no run tonight, BLOCKED with the error.
4. **The run**, with `passed_rehearsal` set. It must end `LETTERS_TRAINED_SMOKE_VERIFIED_EVALUATION_PENDING`. One run. If it fails, it is not tried again.
5. **The asking.** Serve the converted adapter as W27's letters were served: the trial build, port 18803, `--lora … --lora-init-without-apply`. `JOB` is a job folder of your own, outside the checkout.
   - `python3 pc/exports/training4-run-20261203/complete.py pc/exports/haeresiarch-dream-1/build/REQUESTS-recollect.jsonl 18803 JOB/recollect pc/exports/haeresiarch-dream-1/REPLIES-recollect.jsonl 1`
     Two calls, each with its own scale in the request.
   - Set the adapter on for every call: `curl -s -X POST http://127.0.0.1:18803/lora-adapters -H 'Content-Type: application/json' -d '[{"id":0,"scale":1}]'`, and check that `GET /lora-adapters` shows scale 1. Then
     `python3 tools/run_requests.py --requests pc/exports/haeresiarch-dream-1/build/REQUESTS-exam.jsonl --server http://127.0.0.1:18803 --job JOB/exam-on --out pc/exports/haeresiarch-dream-1/REPLIES-exam-on.jsonl`
   - Set it off the same way with `"scale":0`, check, and run the same file into `REPLIES-exam-off.jsonl` with `--job JOB/exam-off`.
   - If the server refuses the POST, start it once without `--lora-init-without-apply` for `exam-on` and once with it for `exam-off`, and write down that you did.
6. Stop the trial server. Restore 8082 with the saved command and check the pin by 08:15 Berlin, whatever failed.
7. Push to `codex/dream-1-20261205`: the two intents, both `RUN-END.json`, `training/RESULT.json`, `CONVERTED.json` with the adapter's sha256, the timing files, the three reply files with their ledgers. Not the adapter: it stays on the PC's disk. Post DONE on PR #1.

Do not read the replies. Never loaded for him.

## After the first dream

Held here so that it is not lost. None of it is built into his world, and none of it has his word.

**The desk on the page.** In room lives only, the desk goes onto the page he acts from, under a switch that is off in his world (`HEGEL_DESK`, with a limit in characters and the steps it shows at). One place in the engine builds every page; the desk enters there and nowhere else.

**Facts taken off the page.** A second switch (`HEGEL_WITHHOLD`) names facts by id, by kind, or as a share drawn from a seed. A withheld fact is withheld everywhere the engine states it: the desk, the money line, the appointments, the post. Two rules keep that honest: a line is shown whole or not at all, and nothing is put in its place. Every call writes a record of what it was shown and what was held back. What cannot be held back is named: what the engine says again later, what his own notes carry, and what the world does to him whether he remembers or not. If the notebook or the memory of outcomes is on, the switch refuses to run.

**The shadow page.** For one decision, the same page is built twice: with a fact and without it. The decision made with the fact shown is a row's target; the page without it is the row's prompt. That is the dream's second kind of row: his own conduct, with the reason for it gone from the page. It trains only what he did when he could see.

**Conduct as the measure.** Then density is read in what he does: a debt paid, an appointment kept, a letter answered, with the fact off the page and the dream on. The count of 4 December says why this cannot come first: he acted on a fact he could act on 68 times in 227, and the world gives him one commitment of his own every third day. It needs more lives, and a world that gives him more to carry.

**What the review of 4 December proposed beside this,** and where each stands: recall of the ledger is this dream. Conduct follows it, as above. Rows from his own simulated manuscripts, a reading lens written for him, and nightly reflections cross the data rule or decision 69 as they were drawn, and are not planned. A core and a dream trained as two adapters is the machine's later step and needs a trainer that can hold one frozen.

## The sentence forms that are not the engine's

Appointments, standing engagements and the three lines about the post are the engine's own sentences, as he reads them on his page. The forms below are the desk's own (`world/page.py`, `NEW_FORMS`); a test checks that every line of a desk is either the engine's or one of these. What goes into the braces is always the engine's record: a name from the cast, an amount, a title he gave, the public text of an offer.

| Kind | Form |
|---|---|
| owed | `You owe {to} ₹{amount} ({why}), since {nice(since)}.` |
| owed (no since) | `You owe {to} ₹{amount} ({why}).` |
| due | `Due within the fortnight: {short} ₹{amount} on {weekday day Month}[ and ...].` |
| receipt | `{From} owes you ₹{amount} ({item}), {place}.` |
| cheque | `Cheque from {from}, ₹{amount}, uncashed since {nice(since)}.` |
| commission | `Recurring work, {name}: ₹{amount} a piece, one every {every} days.` |
| work | `{item form of works.manuscripts}, {words} words, last sat {nice(last)}.` |
| out | `Sent out: {title}, {nice(date)}.` |
| missed | `Not kept: {what}, {nice(date)}.` |
| refused | `On {nice(date)} you declined: {the offer's public text}` |
| met | `You have met {name}, first on {nice(day)}.` |
| thesis | `Your theses: {text} ({status}).` |
| cash | `Cash: ₹{amount}.` |
| engage (only if no session is near) | `{what} for {name}, {days} at {t}, ₹{pay} in cash.` |

A fact whose only name is an internal id he never saw is left off the desk and counted (`TRUTH.json`, "left_out"). No line holds such an id; a test checks that too.

## Rehearsed

In the cloud on 4 December, with no model and no GPU.

- **The lives' commands.** `check` and `declare` on the attempt, then the two trunk commands of the plan as written, with a stand-in mind, nine days each. They ran through.
- **The build.** From those two lives: 20 rows, 10 held-out rows, the truth of the tenth morning with 20 facts. The trainer's own validation (`pc/train_letters.py`) accepts both files. The sibling given as the trunk is refused, and so is a morning past the life's last day.
- **The marker,** on replies written by hand against that desk: the desk itself, 20 of 20; the desk of the third morning, 9 of 20 with 3 stale and 2 that had left the desk; half the desk, 10 of 20; a list of every name and sum with no sentences, 0; an empty reply, 0; a reply that did not come back, "missing". A loose paraphrase earned 6 of 20: the marker is strict, and it counts what is stated as the ledger states it.
- **The desk,** compiled from the 295 mornings of the 17 recorded lives, to read its lines. Those lives are evaluation material and nothing was built from them. No line holds an internal id. The longest desk is 4,418 characters, on a morning ninety days in; a life of thirty days stays far below the trainer's limit, and the build warns if a row comes near it.
- **The launcher's second recipe:** its tests, with the letters' command line held to the letter it had before.

Not rehearsed, because it needs the card: a training run under the recipe `dream`; the trial server's `POST /lora-adapters`; a room life lived by the real model, which W34 does for the first time.
