# Training 5 · His public pen: the data, first half

Prepared on 2 December 2026 by Claude in the cloud, after Welt's "make up for it" over the two days lost to the Pi. This is ladder 3.2 of `pc/LOCAL-MIND.md`; its corpus was cleaned and counted on 29 November (`pc/WRITER-LADDER.md`). **Nothing is trained, and no run is declared.** The aim is that the essay adapter can be declared and run the night after Training 4 is read, with no other round in between.

## The method is Training 4's, on his essays

A card goes in and his real passage comes out. The targets are his own German words, untouched. The cards are the local model's English, under one fixed instruction at temperature 0.

## What is built (`tools/essay5_train.py`, folder `pc/exports/training5-20261202/`)

- **The sources:**
  - the eleven essays held in `mind/essays` (Werke Bd. 16 and 17);
  - the two pieces of the same edition already on his shelf, the Gita review and the Gymnasial-Reden.
- **The passages:** each section's paragraphs are cut into passages of 80 to 350 words (`voice4.chunks`). Every tenth passage of each work is held out for early stopping. Training 4's OCR rule dropped 2.
  - **920 passages:** 833 to train on (191,065 words) and 87 held out (19,900 words). Training 4 had 113,000 words.
  - The median passage is 238 words.
- **The card instruction (`ESSAY_CARD`):**
  - It lists the material a passage works on: the occasion (the book, speech, play, law, debate or event); what it reports from others, and who said it; the facts, persons, places, dates, numbers and titles.
  - It leaves out his own judgments, arguments and conclusions. The adapter is to learn what he makes of an occasion, so the card holds the occasion only.
- **The requests:** `REQUESTS-cards.jsonl`, 920 calls at temperature 0, with at most 900 tokens.

## What follows

1. **The cards, by day in the spare slot** with the latency guard, as the instrument's 1,030 calls ran on 24 November (W26). The calls are plain Qwen with no adapter, and nothing reaches his world.
2. **The check and the copy rule, by the cloud.** These are Training 4's: a card that hands him his own words (twelve words in a row, or German) is dropped, and the symmetry check and its two rounds are kept.
3. **The declaration, by the cloud, once Training 4 is read.** It covers the training prompt, the dose, and the measure: the writer's ladder (`pc/WRITER-LADDER.md`), with the adapter as an arm against D. The briefs touch neither the Gita review nor the Gymnasial-Reden. Training 4's reading shapes the schedule. *(Corrected 9 December: D asks in a format the adapter never sees. The measure is declared below, under "Training 5, declared 9 December".)*
4. **Welt's word** for the run.

## The cards, back (4 December)

- **920 of 920, none failed** (W26, by day in the spare slot; requests `8d8ab0cb…`, replies `ee5d5c56…`). Every card has lines: median 12, from 1 to 45.
- **The symmetry check, round 1, is out to the PC** (W34): Training 4's instruction and rule, unchanged, 920 calls (`a82605d6…`).
- **The copy rule, counted now and applied after the check:** 61 cards would fall to it today, 60 of them in training and 1 held out.
  - 49 are written in German. The model answered the German passage in its own language.
  - 12 share a run of twelve words with the passage. Those passages quote at length, and the card copies the quote: the Hamann review, the review of the critics of the Encyclopaedia, and the English preface of Warren Hastings in the Gita review.
  - By work: Kritiker 16, Hamann 12, Gita 8, Göschel 7, Solger 5, Ohlert 5, Württemberg 4, Görres 3, Jacobi 1.
  - The rule is applied as declared: those passages leave the training set. About 773 of 833 training passages remain. The count is final only after both rounds, since a round can add a line that copies.

## The symmetry check, round 1 (9 December)

- **920 of 920 back, none failed** (W34, by day in the spare slot, 10:19 to 12:37 Berlin; requests `a82605d6…`, rebuilt here byte for byte; replies `703900f6…`, as the seat's ledger says).
- **The merge (`voice4.py merge --round 1`), Training 4's rule unchanged:**
  - 637 of 920 cards gain lines (69%; Training 4: 438 of 644, 68%). They take 2,614 new lines, about 4 a card (Training 4: 1,131, about 2.6). The essays carry more material a passage than the letters do.
  - 997 lines the check gave restate what the card already holds and are not added.
  - 210 replies say NONE. The 283 cards without a new line are settled.
- **The copy rule after round 1:** still 61, the same cards; no line round 1 added hands him his own words.
- **Round 2 is out to the PC** (W34): only the 637 open cards, 637 calls (`795e8f56…`). Its new lines are added and every card is then kept; `CARDS.jsonl` and `SETTLED.json` are written then.

## The cards, settled (9 December)

- **Round 2: 637 of 637 back, none failed** (W34, 14:56 to 15:28 Berlin, beside him on the same server; replies `ec61ffb5…`, as the seat's ledger says).
- **The merge (`voice4.py merge --round 2`):** 313 of the 637 cards gain 661 lines, and 1,591 lines are restatements and are not added. Every card is kept. `CARDS.jsonl` (`7080bab4…`) holds 920 cards, with a median of 16 lines (1 to 49). `SETTLED.json` gives both rounds; no passage is left without a card.
  - Training 4's second round added to 212 of 438 cards (48%). Here it is 313 of 637 (49%).
- **The copy rule, final:** the same 61 cards as before the check, 60 in training and 1 held out. No line either round added hands him his own words.
- **What is left to train on:**
  - 773 training passages (176,099 words): Training 4's 113,000 and half again.
  - 86 held-out passages (19,562 words).
- **Next, the declaration,** by the cloud: the training prompt, one row a passage, the dose, and the measure. The run needs Welt's word.

## What Training 4's night teaches the schedule (4 December)

- **One card order a passage.** Training 4 built two rows from each passage, the card's lines in order and shuffled. So one epoch passed over each target twice. Held-out loss was best at step 100, about 1.4 passes, and rose after (Gemini 4 Neon's audit, on Welt's request). Training 5 builds one row a passage, the order drawn by the seed, and counts its epochs as passes.
- **The weights converted are the best by held-out loss,** not the last. The launcher's fix for this is reviewed (`gemini/best-checkpoint-selection-20261204`, tests pass) and waits only to be merged.
- **The double bracket `))` is kept.** It is the edition's mark, not OCR: it stands in 78 of Training 4's 1,177 targets and in 2 of his 43 Vienna passages, and the adapter writes it at that rate.

## Training 5, declared 9 December before any step

Declared by Claude in the cloud, after Training 4 was read in both families and Training 5's cards had settled. **The run needs Welt's word.** Nothing here is trained, loaded or switched on.

### The gap this declaration closes

His writing today is a single chat call that returns an English writing object (`world/engine.py`, `write_chat`). An adapter trained to go from a card to his German passage has no call in the live world. The ladder's arm D asks in that chat format, so D cannot measure it either: "the adapter as an arm against D" (2 December) is withdrawn. Training 4 had the same gap: nothing in `world/` serves a letter adapter. The order stays as Training 4 declared it. The adapter is measured as it is trained, and the world's side is built only for an adapter that passes.

### The sets (`tools/essay5_train.py build`)

- **The development work: "Über die englische Reformbill" (1831).** Never trained. It is his most public piece, an occasion of his day argued in print, and the nearest to what he does in Delhi. Every passage that passes the copy rule is measured: 53 passages.
- **The sealed work: the Görres review (1831).** Never trained. It is opened once, for the confirmation, and only after the development work meets every bar: 31 passages, once the copy rule has taken 3. No request for it is built before then.
- **Training:** the other eleven pieces, 697 passages (158,367 words), with the tenth held out for early stopping (78 passages, 17,468 words). The copy rule's 61 passages are left out. A leak check refuses any target that shares twelve words in a row with the development or the sealed work.
- **One row per passage.** The card's lines are in an order drawn by the seed, so one epoch is one pass over each target. Training 4's two orders per passage made one epoch two passes.
- **The prompt** (`works.essay5_prompt`): the heading as the edition prints it, then `[The material:` with the card's lines, then `[The piece goes on.]` when an earlier passage of the section came first. Loss falls on his passage only.

### The recipe (`pc/run_training4.py`, recipe `essays`)

- **Training 4's recipe, unchanged in every other point:** QLoRA on the same 4-bit base, plain LoRA on attention and MLP, rank 16, alpha 32, the goldfish mask, learning rate 1e-4 cosine, batch 1 with accumulation 8.
- **At most two passes.** Training 4's held-out loss was best at about 1.4 passes and rose after.
- **An evaluation and a checkpoint every 20 steps.** The best checkpoint by held-out loss is the one converted.
- **The launcher's guards:** one run, no restarts, a restore deadline, and a rehearsal first (three steps, convert, serve at scale 1 and at 0, restore).
- **Length:** a row longer than 1,536 tokens is left out whole by the trainer, never cut, and listed in `training/RESULT.json`. A count by characters puts about 12 rows there (1.7%). They are reported with the result. If more than 35 (5%) are left out, the run is reported and not read.
- **Frozen:** `TRAIN.jsonl` `2414f51b…` (697 rows), `HELDOUT.jsonl` `7a9bd913…` (78), `TRAIN-MANIFEST.json`, built from `CARDS.jsonl` `7080bab4…` and checked by `pc/train_letters.py --check-data`. The build gives the same bytes again.

### The instrument (inference only, by day, plain Qwen as live)

- **P0 on the development work:** plain Qwen writes each of the 53 passages in German from its card. Its system message is `soul-1827.md`, the latest stage-2 soul at or before 1831, and the ask matches Training 4's P0: "as you wrote in 1831". His real passages go through the same fixed translation (`REQUESTS-instrument-reformbill.jsonl`, 106 calls, `276a16c0…`). The P0 passages are translated after.
- **The adapter's asking, built now:** `REQUESTS-adapter-reformbill.jsonl` (106 calls, `1adf7554…`). It is the 53 passages' prompts as trained, in the card's own order, at scales 0.5 and 1, on `/completion` with the adapter loaded. Its English is translated after.
- **P0 alone:** on Training 4's development journey, every plain rung (P0, P1 and P2) was told from him every time, 86 of 86, in both families. P0 stands for them.

### The bars, set before any output (Training 4's, on the development work)

- **Voice:** blind pairs of the adapter's passage against his own, both through the fixed translation, with the form evened out, both ways round, keys outside the repository, and ballots sealed before the key. Each family's accuracy must be at least 15 points under its own accuracy on P0, with the 95% interval of the difference (Newcombe) clear of zero. Every family that reads must agree: the Claude family, then Neon.
- **Facts:** invented particulars a passage (`particulars`) no more than P0's plus 0.25. His own passages against their cards are reported beside them as the floor.
- **Copying:** no run of twelve words shared with any training passage.
- **The dose:** the best checkpoint by held-out loss, served at scales 0.5 and 1. The smaller scale that meets both voice and facts is carried forward. No reading chooses.
- **A candidate that fails a bar is reported and stays off.** The bars do not move after the first output.

### After the bars, in this order

1. **The sealed work, Görres, opened once:** the same bars, the same sealing.
2. **The ladder, by a pipeline arm (TE):** the shape the world would use. For each of D's 44 briefs, the essay card instruction (`ESSAY_CARD`) is run on the brief's own text. The adapter writes the piece in German from that card at the chosen scale, and the fixed translation gives the English. It is read against D by the ladder's rule with the band of 8, as declared for arms read without D2. "Better" by that rule is what would justify building the world's side.
3. **Welt's page.**
4. **The world's side, built off:** a writing branch that makes the card from what he read, has the adapter write in German, and shows the fixed translation on the page. It is switched on only by Welt's word, and a fork night comes first.

### Not covered

- The run: it waits for Welt's word.
- Loading the adapter for him.
- The world's writing branch.
- Opening the sealed work before the development work meets every bar.

## The night and the reading's tool (10 December)

- **Trained:** the second run (W45b, decision 91) finished all 176 steps with no row left out. The PC worker later reported that the 262 W cap was not applied, because its session was not elevated, so the run trained at 350 W. Held-out loss was lowest at step 160 (1.555), and that checkpoint was converted. The asking returned 106 of 106. The server came back at 01:06 with its pin checked. The adapter was never loaded for him.
- **The tool:** `tools/essay5_read.py` builds the sheets (each pair both ways round, with the form evened out on both sides, and the keys and salt kept outside the repository). It also builds the readers' packet, the seals and the score, plus the particulars, the copy check and the verdict.
  - Voice uses Newcombe's hybrid score interval (1998, method 10). The tool reproduces the paper's example: 56/70 against 48/80 gives 0.200 with an interval of 0.052 to 0.334.
  - A bar that has not been measured never counts as met.
- **Counted before the adapter's English, by code, with no text read:**
  - **Facts:** P0 invents 0.906 particulars a passage (24 of 53 passages have one). His own passages invent 0.226 (11 of 53), which is the floor. The adapter's limit is therefore **1.156 a passage**.
  - **Copying:** neither scale's German shares a run of twelve words with any of the 697 training targets. That is 0 of 53 passages at 0.5 and 0 of 53 at 1. **The copying bar is met at both scales.**
- **Next:** the adapter's English (W46, by day). Then the sheets for P0, T5@0.5 and T5@1, six fresh Claude readers, the seals on main and the score. Neon reads after.

## The read, 10 December: the voice bar is not met, and the adapter stays off

**No scale meets every bar. The adapter stays off, and the sealed work stays sealed.** The bars, as declared on 9 December, stand as they were.

| | P0 | T5@0.5 | T5@1 |
|---|---|---|---|
| Claude readers right, of 106 | 106 (100%) | 106 (100%) | 94 (88.7%, Wilson 81.2–93.4) |
| Difference from P0 (Newcombe 95%) | | 0.0 (−3.5 to 3.5) | **11.3 points (5.4 to 18.8)** |
| Neon readers right, of 106 | 106 (100%) | 106 (100%) | 106 (100%) |
| Voice bar (15 points, interval clear of zero, both families) | | not met | **not met** |
| Particulars a passage (limit 1.156; his own 0.226) | 0.906 | 0.604 | 0.264 |
| Facts bar | | met | met |
| Copying bar (a run of 12 words) | | met, 0 of 53 | met, 0 of 53 |

- **The readers.** Six fresh Claude readers each read one sheet of 53 pairs. From their tool calls, each stayed in its own folder and wrote its answers by hand (r4 typed its list twice before writing it). The ballots were sealed on main (#249) before the key was applied. Readers said "X" 48.7% of the time.
- **T5@1, pair by pair.** 42 passages were told from his both ways round, 10 one way only, and 1 neither way. This is the first passage of his essays that the readers took for his both ways.
- **The dose does the work.** At 0.5 the adapter is not told apart from P0 at all. At 1 it moves 11 points, against the 15 the bar asks for. Training 4's letters landed in the same place: 91.9% at 1 and 100% at 0.5. Its checkpoint 100 came closest, at 84.9%: that met the bar in the Claude family but failed it in the second family (77 of 86).
- **What the adapter does well.** At 1 it invents almost no more than he does (0.264 a passage against his 0.226). It also copies nothing.
- **Neon read after (PC seat, #252, on Welt's word in the PC session).** Six fresh Antigravity conversations (model "pro") read the same six sheets in folders outside the repository. Their ballots were sealed on main (#253) before the key was applied. **Neon told him apart every time: 106 of 106 on P0, on T5@0.5 and on T5@1.** On the four sheets where both families were right every time, their ballots are byte-identical, as they must be. So the voice bar fails in both families.
- **The keys are now on main** (`keys/`, with the salt), committed after both families' ballots were sealed and scored, as Training 4's were. They match the hashes in `PACKET.json`. The keys of the writer's ladder reads of 6 and 9 December went in at the same time (`writer-ladder-read-20261206/keys`, `53f2ac2b…`; `writer-ladder-read-20261209/keys`, `9f3634e7…`). Both reads were scored, and those keys were held only in one cloud container. Any further family that reads those sheets must read in folders outside the repository.
- **Not opened:** the Görres review, the ladder arm TE, Welt's page and the world's side. The adapter is not loaded for him.
- **The record:** `pc/exports/training5-read-20261210/`: `PACKET.json`, `SEALS.json`, `PAIRS-SCORE.json`, `PARTICULARS.json`, `COPIES.json` and `VERDICT.json`. The keys and salt are outside the repository, and their hashes are in `PACKET.json`.
- **After this read.** The work moved to one session on the PC with Neon, on Welt's word of 10 December (`pc/HANDOVER-CLOUD-20261210.md`). The cloud sends no more orders. A dose above 1 (1.5 or 2) is the one cheap lever these numbers leave, because the adapter moved readers only at 1. Neon's 106 of 106 at 1 makes it a long shot. Any such dose would be declared after this read and must say so, and Görres would stay sealed as the confirmation. It is the PC session's to take up or leave.
