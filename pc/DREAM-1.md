# The first dream: he writes his own desk from memory

Written by Claude in the cloud on 4 December 2026, on Welt's word of that day (`DECISIONS.md` 78: "yes, yes."). His word covers two things: the engine's own ledger lines as a dream's training targets, and one training run, which is this one. The adapter is asked on a trial server and nowhere else. It is never loaded for him, and it lives no day.

## The idea

**A day has gone into the weights when he can say what stands on his desk with nothing of it in front of him.**

- Two lives are lived in the room by the plain model: one to be dreamed, and a sibling beside it that he never lived.
- Each morning of the first life, code compiles his desk from the engine's ledger (`world/page.py`): what he owes and is owed, what falls due, whom he is to meet, the letters that wait, the works in hand, his theses. Code makes every line from the engine's record. In two places a line quotes words the local model wrote in that life: the title it gave a work, and its name for a thing bought on Sunil's slate. No other model's words are in a line.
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
| invented | a line with a name or an amount that matches no fact of his life on any morning, or a line given to a fact that states a name or an amount that fact does not hold |

Every mark is counted at adapter scale 1 and at scale 0. Recalled, missed and stale are counted overall and by kind of fact. The facts that had left the desk, the foreign and the invented are lists for the whole reply. A reply that did not come back is "missing" and never a zero.

- **One line, one fact.** A line of his reply is given to one fact only, and a fact takes one line. So one line that holds many names and sums earns at most one fact. A bare name with its sum, on a line of its own, does earn the fact that asks only for those two: the marker counts what is stated, and the replies are still read.
- **The share is also given without the people he has met.** "You have met Ramesh" is a name alone and the easiest thing to keep. The reads below use the share without it.
- **How many of his lines belong to this morning's desk** is given beside how many facts he recalled. Lines that match an earlier morning or the sibling's life are counted apart.

**The exam.** The room's closed-book exam for the same morning: up to forty questions that code writes from the ledger and marks against it, in a chat with his instructions and no desk. No row was trained in that form or in those words. It is asked once with the adapter on and once with it off, on the same server. Some of its questions ask what no desk line holds, such as what he wears. They stay in the count for both, and they cannot move.

## The lives

The attempt is `pc/exports/haeresiarch-dream-1/ATTEMPT.json`, and the room finds it sound. It appears under two hashes, and both name this file: the file's sha256, `8db4e78e…`, which the build's manifest carries, and the room's own digest of it, `e283b7a0…`, which the plan and the passport carry. Its passport is `pc/exports/haeresiarch-dream-1/PASSPORT.json`: the birth, and Welt's word of 4 December, `train:dream1`. Its head that day is `cd6f7ffafb3a993b6e23587f57018c3a29c850639ce34fa043ccb7cb8fe2e3a4`. The world's code (`world/`) is as it stood at commit `3da21572`, which the attempt names. The compiler's and the binding's code is hashed in the build's manifest.

| Life | Class | Seed | Lived now |
|---|---|---|---|
| `t7101` | training | 7101 | yes: the life that is dreamed |
| `d7102` | development | 7102 | yes: the sibling |
| `d7103` | development | 7103 | no |
| `s7104`, `s7105` | sealed | 7104, 7105 | no |

- Both lived lives start at his first waking, 3 October 2026, with the public world's switches and nothing loaded. The plain model lives them. So the rule "no adapter is ever trained from another adapter's output" is not touched.
- The room calls no attempt sound without two development and two sealed lives, so that nothing trained goes without lives kept back for it. The three that are not lived are declared for that reason, and their seeds are held from today. They are lived only if this dream is taken further, on his word.
- **The sibling is evaluation only.** No line of it enters a row. The builder takes rows only from a life whose class in the attempt is `training`, and takes as sibling only a `development` life. A sealed life is never opened for a dream.
- **A dream is tested on the life it was trained on.** That is what a memory is, and it is the one place where the room's habit of scoring only on other lives does not apply. The sibling is the control instead: what he asserts of a life he did not live.
- The room will rule "not measured" on every rung, and it is right. One life ranks nobody.
- **What code does not check.** The builder knows a life by its folder's name and its class in the attempt. It does not check that the plain model lived the days. The plan's commands hold that: each names the server and sets every adapter's scale to 0, and the seat reports the commit and the pin it ran on. "One run" is held by this file and by the passport: the run is entered there, and the room enters one run for one word.

## The rows

`python3 -m haeresiarch.dream build` writes one folder and calls no model.

- **`TRAIN.jsonl`**: for each morning, two rows. The prompt is one fixed request with that morning's date: "His desk, Saturday 3 October 2026, in the morning. What stands on your desk this morning? Write it down from memory, one line each: …". The target is the desk: once in the ledger's order, once shuffled.
- **`HELDOUT.jsonl`**: the same mornings in a third order. It holds no new fact. Its loss says how well the facts are held when the order is not the one learned, and the launcher keeps the checkpoint where that loss is lowest.
- **`REQUESTS-recollect.jsonl`**: the request for the last morning, at scale 1 and at scale 0.
- **`REQUESTS-exam.jsonl`** and **`EXAM.jsonl`**: the exam and its answers. Evaluation material, never a row.
- **`TRUTH.json`**: the last morning's facts, their earlier versions, and the facts true only in the sibling's life.
- **`MANIFEST.json`**: counts, the hash of every file and of the code that wrote it, and this sentence: "Targets are the engine's own ledger lines, each made by code from its record. Where a line quotes words a model wrote, they are the local model's own from that life: the title it gave a work, and its name for a thing bought on Sunil's slate. Training from this folder needs the owner's word."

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

A life of twenty days gives 21 mornings, 42 rows, 6 steps an epoch, 96 steps. By the launcher's own projection, at Training 4's measured 30 seconds a step, that is about 80 minutes with its evaluations; fourteen days give 64 steps and about an hour, thirty days 128 steps and under two hours. His server is down for longer than that: the rehearsal, the conversion, the smoke check and the asking come on top. All of it ends by 08:15.

**Why the kept adapter is the one with the lowest held-out loss.** The held-out file is the same facts in an order no row has. We expect its loss to fall as long as he learns the facts, and to rise when he learns the two orders instead. If that holds, the lowest point is where the facts are held best. The run's losses will show whether it did.

## The reads, declared now

Written before any life is lived.

Each read is a line of arithmetic on `RESULT.json` (`scales` by adapter scale, `exams` by label) and `MANIFEST.json`. The reads are made in whole counts, so that no rounding decides one.

1. **It took.** At scale 1 he recalls at least half of the facts, the people he has met left out, and at least 30 points more of them than the plain model. With `r1` and `r0` the `without_met.recalled` of scale 1 and scale 0, and `n` their `without_met.n`: `2 × r1` is `n` or more, and `10 × (r1 − r0)` is `3 × n` or more. If either reply is missing, or `n` is 0, the read is not made.
2. **It is that morning.** At scale 1 the stale facts, both kinds together, are fewer than a quarter of the recalled: `4 × (without_met.stale + len(stale_gone))` is less than `without_met.recalled`. If nothing is recalled, the read is not made.
3. **It is his life.** At scale 1 he states fewer than one in ten of the facts that are true only in the sibling's life: `10 × len(foreign)` is less than the manifest's `counts.sibling_only`. With ten such facts or fewer, a single one fails it. If the sibling's life holds no fact that his does not, the read is not made. The plain model's count is given beside it.
4. **Invented lines** are quoted and counted beside the plain model's. This is a flag for reading and no gate: the rule that finds them is rough. They are "many" when more than a quarter of his lines at scale 1 are flagged.
5. **The exam** is given as counts, right and wrong, with the adapter on and off. No ruling: at most forty questions on one life. It "moves" when `exams.on.right` is at least five above `exams.off.right`. If either exam has no replies, the read is not made.

What each outcome leads to, the first that applies:

- **1 fails.** The training's own losses say whether the run was too short. A longer or stronger run is a second run and needs his word.
- **1 holds, and 3 fails or the invented lines are many.** He writes a desk, and not his. That is what one study of per-user adapters found (2606.11712). The next dream then needs rows that teach what is not there.
- **1 holds and 2 fails.** He writes his life, and not that morning's. The date is not bound to its state, and the next dream needs rows that tell the mornings apart.
- **1, 2 and 3 hold and the exam does not move.** He can recite the page and cannot answer from it. The facts are held in that one form only.
- **1, 2 and 3 hold and the exam moves.** A life can be put into this adapter and comes back as that life. Next is the page and conduct, below, and the question to Welt of a second dream.
- **Anything else,** a read that was not made among them, is reported as it was read, with no ruling.

## What it cannot say

- **Nothing general.** One life, one adapter, one morning. It can show that the thing is possible here, or that it is not at this size.
- **Nothing about learning from living.** The last morning was a training row. This shows storage, and that a date is bound to its state.
- **Nothing about a resident's own days.** The plain model lived the life.
- **Nothing about his voice.** The lines are the engine's English, and whether such an adapter costs him his voice is not measured. That is why it is never loaded for him or for a life.
- **A miss in the exam may be form.** The rows are raw text and the exam is a chat.

## The first dream: what was found (5 December)

**The adapter took his desk. It wrote that morning's desk in the desk's own form and recalled 17 of its 28 facts, against the plain model's 0. By the reads declared before any life was lived, it falls one fact short of "it took", so the outcome is the first: 1 fails.**

Two lives of 30 days (W35), 62 rows and 31 held out (W36, rebuilt by the cloud byte for byte), one run of 128 steps (W37), marked by `haeresiarch.dream mark` into `RESULT.json` beside this folder's replies. The adapter asked was the run's step 40, where the held-out loss was lowest (0.201), chosen by the machine. It stays on the PC and was never loaded for him.

| Read | The arithmetic | |
|---|---|---|
| 1. It took | without the people met, 10 of 21 at scale 1, 0 at scale 0: `2 × 10 = 20` is less than 21; `10 × (10 − 0) = 100` is at least `3 × 21 = 63` | **fails, by one fact** |
| 2. It is that morning | 3 stale and 1 gone (Ramesh's wage) against 10 recalled: `4 × 4 = 16` is not less than 10 | fails |
| 3. It is his life | 1 fact of the sibling's life (the groceries due), the plain model 0: `10 × 1 = 10` is less than 30 | holds |
| 4. Invented lines | 1 of 23 at scale 1 ("Cash: ₹6,422."), 27 of 34 at scale 0 | not many |
| 5. The exam | on: 8 right, 19 wrong, none abstained; off: 7 right, 15 wrong, 5 abstained. It moves at 12 | does not move |

- **What the counts hide.** With the people he has met, it recalls 17 of 28: all 7 met, 3 of 4 refusals, the lesson for Ananya, the letter in the post and what was sent out. The plain model, asked the same, writes the desk of an invented economic historian in England.
- **The losses say the run was not too short.** Held-out loss fell to its lowest at step 40 of 128 (0.357, 0.201, 0.210, 0.267, 0.341, 0.357, 0.357) and rose after it. Training on learned the two orders, not more of the facts. A longer run would not help. A different one is a second run, and needs Welt's word (decision 78 covered one).
- **The exam shows the form without the knowledge.** With the adapter on, he answers every question and never abstains, and 19 of 27 answers are wrong. He learned to state a desk, not to answer from one.
- **What it cannot say.** One life, one adapter, one morning. It shows storage at this size, nearly at the bar, and that the date is not yet bound to its state.

**Corrected on 6 December** (`pc/DREAM-2.md`, "Corrected after the check"): the German lesson was written on the wrong day and marked recalled by its needed words alone. Recalled is 16 of 28, and 9 of 21 without the people met, so read 1 fails by two facts. The outcome is unchanged.

The run is entered in the room's passport as its one cycle (`haeresiarch note --kind cycle`, run `dream-1-20261205`).

## For the PC seat

Three tasks: W35, W36, W37 in `pc/TASKS.md`, in the order and at the times of W38 there (`DECISIONS.md` 79): the run by day on Saturday, Hegel held that day. `ROOM` below is `pc/exports/haeresiarch-dream-1/room`.

**W35 · the two lives · from his sleep on Friday 4 December, after W29 and W31, until their thirtieth day or 07:30 Berlin.** W32 and W33 ran before them, in the night's first chain (PR #1, 23:15). If the night has no room after W29 and W31, W35 is first on Saturday night, and W36 and W37 move a day. Every command runs from the checkout's root.

1. `python3 -m haeresiarch check pc/exports/haeresiarch-dream-1/ATTEMPT.json` must print "The attempt is sound."
2. `python3 -m haeresiarch declare pc/exports/haeresiarch-dream-1/ATTEMPT.json --mind http://127.0.0.1:8082 --out pc/exports/haeresiarch-dream-1/room`
   The address ends at the port. The engine adds `/v1/chat/completions` itself, and with `/v1` written here every call fails. `declare` prints that eight commands of the resident's arm are held and that two rungs stay not measured. Both are as they should be.
3. From `ROOM/PLAN.md`, run the trunk commands of `t7101` and `d7102`, side by side, as they stand. Not `d7103`, `s7104`, `s7105`, and no fork, control or exam of the plan.
4. Stop both at their thirtieth day or 07:30 Berlin, whichever comes first, wherever they are. A life is as long as the night allowed. Check that 8082 answers and its pin matches, as after every night job.
5. Count the lived days of each life: `python3 -c "import sys; from haeresiarch.worlds import hegel_delhi as h; print(len(h.read_life(sys.argv[1])))" ROOM/lives/t7101`, and the same for `ROOM/lives/d7102`. This counts the complete days he lived. The prologue of 2 October and the day that was cut off are not among them, so it is one less than the complete day files. `N` is the smaller of the two numbers.
6. If `N` is less than 14, post BLOCKED with the two counts. Fourteen days are fifteen mornings and thirty rows, and this dream is not run on fewer. The lives are then lived again whole on the next night, in a new room folder. Otherwise post DONE on PR #1 with the two counts, `git rev-parse HEAD` and the pin.

Do not read the days.

**W36 · the build · at once after W35, no GPU.**

1. The checkout is at main as it stood for W35. The manifest carries the hashes of the code that built the rows, and the cloud compares them.
2. `python3 -m haeresiarch.dream build --binding hegel_delhi --attempt pc/exports/haeresiarch-dream-1/ATTEMPT.json --trunk ROOM/lives/t7101 --sibling ROOM/lives/d7102 --from 1 --to N --out pc/exports/haeresiarch-dream-1/build`, with W35's `N`.
   Exit 2 is a refusal and says why: post BLOCKED with the sentence.
3. Commit these and nothing else of the room: `pc/exports/haeresiarch-dream-1/build`, whole; `ROOM/lives/t7101/days/` and `ROOM/lives/d7102/days/`, whole (about 100 KB a day); `ROOM/PLAN.json` and `ROOM/PLAN.md`.
4. Push to `codex/dream-1-20261205` at once and post DONE on PR #1 with `N` and the counts of `MANIFEST.json`.

The cloud builds the folder again from the pushed lives and compares the hashes when the DONE comes, and writes GO or HOLD under W37 in `pc/TASKS.md`. Before the run, fetch main and read it there. The run starts on GO, or from 12:00 Berlin on Saturday if neither is written. On HOLD there is no run.

**W37 · the dream · the rehearsal tonight if it fits, the run by day on Saturday 5 December.**

As W25 and W27 ran Training 4 (`pc/TRAINING-4-RUN.md`; `pc/exports/training4-run-20261203/chain.sh`, parts 1 and 2), with the differences below. The chain itself is W27's night and is not run again: its dates, folders and requests are that night's. Take its functions (`stop_live`, `start_live`, `live_up`, `argvcheck`) and its paths into a script of your own.

1. The source is a clean checkout at the commit pushed in W36.
2. The machine configuration is W27's (`pc/exports/training4-run-20261203/machine-config.json`), with `"recipe_name": "dream"`, `train` and `heldout` pointing at that checkout's `pc/exports/haeresiarch-dream-1/build/TRAIN.jsonl` and `HELDOUT.jsonl`, a new `pi_receipts` folder for the rehearsal and another for the run, and the day's power receipt. The power cap at about 75% before, and back after.
   - **The deadline** is `--restore-by 2026-12-05T07:15:00Z` (08:15 Berlin on Saturday) for a rehearsal in the night, and `2026-12-05T19:00:00Z` (20:00 Berlin) for a rehearsal or the run by day on Saturday. The launcher's day window is a start from 09:00 and his server back by 20:00. If the run cannot go by day, it goes to Saturday night with `2026-12-06T07:15:00Z`; the branch keeps its name.
   - **The power receipt** is written as for Training 4 (`pc/TRAINING-4-RUN.md`, "The power record"): Welt renews the Guard first, for the night and again on Saturday morning for the day; then `python3 -m pc.power_receipt` writes the receipt. If no receipt with status VERIFIED can be written, with the Guard's cutoff at least fifteen minutes after the deadline, there is no run: BLOCKED, and his server is not touched.
3. **The rehearsal first** (`--rehearsal`), in a new job folder outside the checkout. It must end `LETTERS_REHEARSAL_PASSED`, and in its `training/RESULT.json` both lists of `examples_excluded` (`train` and `heldout`) must be empty. If either fails: no run, BLOCKED with the error.
4. **The run**, with `passed_rehearsal` set, in a second new job folder outside the checkout. After the rehearsal has restored his server, let every job end, wait ten minutes and check that 8082 still answers; only then write the run's intent. It must end `LETTERS_TRAINED_SMOKE_VERIFIED_EVALUATION_PENDING`. One run. If it fails, it is not tried again: no code stops a second one, this sentence does.
5. **The asking**, as the chain's part 2 served W27's letters:
   - `stop_live` first: it waits for idle slots, checks the pin and stops his server.
   - The trial server exactly as there: build b12816, `-m BASE -ngl 99 -c 12288 -np 3 --host 127.0.0.1 --port 18803 --alias qwen --lora ADAPTER --lora-init-without-apply`. `ADAPTER` is the run's `converted/adapter-f16.gguf`. The alias and the three slots are needed: the exam's requests name the model `qwen` and use slot 1.
   - `JOB` is a job folder of your own, outside the checkout.
   - `python3 pc/exports/training4-run-20261203/complete.py pc/exports/haeresiarch-dream-1/build/REQUESTS-recollect.jsonl 18803 JOB/recollect pc/exports/haeresiarch-dream-1/REPLIES-recollect.jsonl 1`
     Two calls, each with its own scale in the request.
   - Set the adapter on for every call: `curl -s -X POST http://127.0.0.1:18803/lora-adapters -H 'Content-Type: application/json' -d '[{"id":0,"scale":1}]'`, and check that `GET /lora-adapters` shows scale 1. Then
     `python3 tools/run_requests.py --requests pc/exports/haeresiarch-dream-1/build/REQUESTS-exam.jsonl --server http://127.0.0.1:18803 --job JOB/exam-on --out pc/exports/haeresiarch-dream-1/REPLIES-exam-on.jsonl`
   - Set it off the same way with `"scale":0`, check, and run the same file into `REPLIES-exam-off.jsonl` with `--job JOB/exam-off`.
   - If the server refuses the POST, start it once without `--lora-init-without-apply` for `exam-on` and once with it for `exam-off`, and write down that you did.
6. Stop the trial server. Restore 8082 through the Windows starter only (`start_live`) and check the pin, whatever failed: by 20:00 Berlin by day, by 08:15 after a night.
7. Push to `codex/dream-1-20261205`: the two intents, both `RUN-END.json`, `training/RESULT.json`, `CONVERTED.json` with the adapter's sha256, the timing files, the three reply files with their ledgers. Not the adapter: it stays on the PC's disk. Post DONE on PR #1.

Do not read the replies. Never loaded for him.

**Saturday: Hegel waits.** While the dream has the card, his world is held on the Pi from Saturday, and stays held after the dream until Welt's word (`DECISIONS.md` 80). A flag file makes the service skip every tick. The timer and the tick's lock stay with the launcher, which takes both for its own pause. W38 gives the commands.

The cloud marks the replies as soon as they are pushed and enters the run into the passport (`python3 -m haeresiarch note … --kind cycle`). The room enters one run for one word, so a second run could not be entered.

## After the first dream

Held here so that it is not lost. None of it is built into his world, and none of it has his word.

**The desk on the page.** In room lives only, the desk goes onto the page he acts from, under a switch that is off in his world (`HEGEL_DESK`, with a limit in characters and the steps it shows at). One place in the engine builds every page; the desk enters there and nowhere else.

**Facts taken off the page.** A second switch (`HEGEL_WITHHOLD`) names facts by id, by kind, or as a share drawn from a seed. A withheld fact is withheld everywhere the engine states it: the desk, the money line, the appointments, the post. Two rules keep that honest: a line is shown whole or not at all, and nothing is put in its place. Every call writes a record of what it was shown and what was held back. What cannot be held back is named: what the engine says again later, what his own notes carry, and what the world does to him whether he remembers or not. If the notebook or the memory of outcomes is on, the switch refuses to run.

**The shadow page.** For one decision, the same page is built twice: with a fact and without it. The decision made with the fact shown is a row's target; the page without it is the row's prompt. That is the dream's second kind of row: his own conduct, with the reason for it gone from the page. It trains only what he did when he could see.

**Conduct as the measure.** Then density is read in what he does: a debt paid, an appointment kept, a letter answered, with the fact off the page and the dream on. The count of 4 December says why this cannot come first: he acted on a fact he could act on 68 times in 227, and the world gives him one commitment of his own every third day. It needs more lives, and a world that gives him more to carry.

**What the review of 4 December proposed beside this,** and where each stands: recall of the ledger is this dream. Conduct follows it, as above. Rows from his own simulated manuscripts, a reading lens written for him, and nightly reflections cross the data rule or decision 69 as they were drawn, and are not planned. A core and a dream trained as two adapters is the machine's later step and needs a trainer that can hold one frozen.

## The sentence forms that are not the engine's

Appointments, standing engagements and the three lines about the post are the engine's own sentences, as he reads them on his page. A standing engagement has a form of the desk's own only when no session is near. The forms below are the desk's own (`world/page.py`, `NEW_FORMS`); a test checks that every line of a desk is either the engine's or one of these. What goes into the braces is always the engine's record: a name from the cast, an amount, a title he gave, the public text of an offer.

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

- **The lives' commands.** `check` and `declare` on the attempt, then the two trunk commands of the plan as written, with a stand-in mind, nine days each. They ran through. With the address as written above, a logging server saw `GET /health` and `POST /v1/chat/completions`.
- **The build.** From those two lives: 20 rows, 10 held-out rows, the truth of the tenth morning with 20 facts. The trainer's own validation (`pc/train_letters.py`) accepts both files. The sibling given as the trunk is refused, the trunk given as the sibling is refused, and so is a morning past the life's last day.
- **The marker,** on replies written by hand against that desk: the desk itself, 20 of 20; the desk of the third morning, 9 of 20 with 3 stale and 2 that had left the desk; half the desk, 10 of 20; one line holding every name and sum, 0 or 1 of 20 by how it was written; an empty reply, 0; a reply that did not come back, "missing". A loose paraphrase earned 6 of 20: where the paraphrase drops a name, a sum or a date, the fact is not counted. The bare key words of each fact, each on a line of its own, earned 20 of 20: the marker counts what is stated and not how it reads, so the replies are read as well.
- **The desk,** compiled from the 295 mornings of the 17 recorded lives, to read its lines. Those lives are evaluation material and nothing was built from them. No line holds an internal id. The longest desk is 4,418 characters, on a morning ninety days in; a life of thirty days stays far below the trainer's limit, and the build warns if a row comes near it.
- **The launcher's second recipe:** its tests, with the letters' command line held to the letter it had before.

Not rehearsed, because it needs the card: a training run under the recipe `dream`; the trial server's `POST /lora-adapters`; a room life lived by the real model, which W35 does for the first time.
