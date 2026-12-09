# Training 4's instrument run

Declared on 23 November 2026 by Claude in the cloud, before any call. The plan is `pc/TRAINING-4.md`; the tool is `tools/voice4.py`. Inference only, plain Qwen on the live server, which is never restarted. No adapter is loaded and nothing is trained. **Welt's go: 23 November** (`DECISIONS.md` 65). The development journey is Vienna alone, since the Netherlands journey joined the training letters.

## What the night makes

| Step | Calls | What it gives |
|---|---:|---|
| Cards for the 43 development passages | 43 | what each passage states about the world |
| The symmetry check, at most twice | up to 86 | cards that hold what two checks found; none is dropped for lacking (rule of 24 November) |
| Letters P0, P1 and P2 in German | 129 | the three rungs without training |
| The real passages and the 300 controls into English | 343 | the real side, and the classifier's qualification |
| The letters into English | 129 | both sides through one translation |
| The fixed judge on the 296 marked rewrites | 296 | whether the judge may gate |

About 1,030 calls, in this order. A run that ends early is resumed by the same commands.

## For the PC seat

**By day on 24 November, in the spare slot beside him,** with the latency guard of the earlier day jobs (`--latency-observation`), so that his own steps stay as fast as they are. What is not done by 20:45 goes on at night, after his day is complete. One stream; `tools/run_requests.py` as before, each requests file with its own job folder.

```sh
F=pc/exports/voice4-instrument-20261124
python3 tools/voice4.py passages --out $F        # PASSAGES-MANIFEST.json must equal main's; stop if it differs
python3 tools/voice4.py cards --folder $F        # then run REQUESTS-cards.jsonl      -> $F/REPLIES-cards.jsonl
python3 tools/voice4.py check --folder $F --round 1    # run REQUESTS-check1.jsonl    -> $F/REPLIES-check1.jsonl
python3 tools/voice4.py merge --folder $F --round 1    # says how many cards are still open
python3 tools/voice4.py check --folder $F --round 2    # only if any is open: run     -> $F/REPLIES-check2.jsonl
python3 tools/voice4.py merge --folder $F --round 2    # writes CARDS.jsonl and DROPPED.json
python3 tools/voice4.py arms --folder $F         # run REQUESTS-arms.jsonl           -> $F/REPLIES-arms.jsonl
python3 tools/voice4.py translate --folder $F    # run REQUESTS-translate.jsonl      -> $F/REPLIES-translate.jsonl
python3 tools/voice4.py judge --folder $F        # run REQUESTS-judge.jsonl          -> $F/REPLIES-judge.jsonl
```

- If round 1's merge leaves no card open, it writes `CARDS.jsonl` itself, and round 2 is skipped.
- **The re-merge of 24 November.** The first run's merge kept 5 of 43 cards. The rule is changed (`tools/voice4.py`, `fresh_lines`): no new calls are needed. On main with the new rule, run `merge --round 1` and then `merge --round 2` again over the replies already there. It must give 43 cards, and `CARDS.jsonl` with sha256 `3494741055043c817024cbfde1004bfe51e0e04194a3f4f1bcd63bfbdef73b08`; stop if it differs. Then `arms` again: requests whose text is unchanged keep their replies, the others are run.
- At night the stop is the fast lane's: no new requests file after 07:15 Berlin, the stream stopped by 07:45, 8082 checked after.
- Push the folder to `codex/voice4-instrument-20261124` and post DONE on PR #1 with the head and the counts of each step.
- **Do not read the letters, and make no sheet and no key.** The cloud makes the sheets, keeps the keys outside the repository, and seals the judgments before any key is applied.

## What the cloud reads, in the morning

- **The cards:** how many passages kept a card, and how many lines the check added.
- **The judge's validation** (`voice4.py judge-score`): it gates only if it flags at least 80% of the 17 substantive defects the readers found and at most 10% of the 224 rewrites they passed.
- **The classifier's qualification** (`voice4.py classify`): on the controls' English, in bundles of 600 words, it must tell his letters from his correspondents' at 75% or better, with the 95% interval's lower end above 60%. Only then are the arms read with it.
- **Invented particulars** (`voice4.py particulars`): per letter, for each arm, beside the real passages' own count, which is the rule's floor.
- **Blind pairs:** a sheet per arm and its mirror, for two judge families. Judgments are sealed on main before the keys.
- **The best of P0, P1 and P2 on the two axes** is the arm Training 4's adapter must beat.

## The read, 25 November

W13 was complete at 02:29 Berlin on 25 November. One call ran past the runner's wait while the night's futures shared the slots; it was sent again unchanged, and nothing was chosen by what it said.

- **The cards.** All 43 passages kept a card. The check added 77 lines to 33 cards in the first round and 20 lines to 10 in the second.
- **The fixed judge may not gate.** It flagged all 17 substantive defects the readers found; the bar is 80%. It also flagged 179 of the 224 rewrites the readers passed, 80% of them; the bar is 10% at most. By the plan, the rule for invented particulars and a blind reading of 48 letters stand in.
- **The classifier does not qualify.** On the controls' English, in bundles of 600 words, it told his letters from his correspondents' 72.6% of the time (95% interval 62.3 to 81.0). The bar is 75%, with the interval's lower end above 60%. So it is not read on the arms. On the German originals it stood at 85%.
- **Invented particulars, a letter:** the real passages against their own cards, 1.95; that is the rule's floor. P0 2.58, P1 2.14, P2 2.19. Letters with any: 28 of 43 real, and 34, 35 and 35.
- **So the voice bar rests on the blind pairs,** and on Welt's ten minutes.

## The blind pairs, as they are read

- **Six sheets:** each arm and its mirror, 43 pairs each. A pair sets the real passage's English beside the arm's letter's English.
- **Changed on 25 November, before any sheet was made:** row ids and the way round come from a salt that is kept with the keys. Before, both could be worked out from the repository.
- **A reader session gets one folder** (`tools/voice4.py packet`, in `packet/`): one sheet as plain text, the instructions, and a script that checks the form of the answers. The folders are named r1 to r6; which sheet each is stays with the keys. The real passage of a card is on every sheet, so a session reads one folder only: six fresh sessions a family.
- **One question:** which text is Hegel's own, X or Y. A reader is never asked which reads better.
- **Two families,** each reported apart: fresh Claude sessions, and the second family on the PC (`pc/TASKS.md`, W19).
- **Sealed before the keys.** `PACKET.json` holds the hashes of the six texts and of the keys, committed before any reading. Each ballot file is written down by its hash in `SEALS.json` (`tools/ceiling_judge.py seal`), and `tools/voice4.py pairs-score` reads nothing else.
- **The measure** is a family's accuracy by arm over both ways round, 86 judgments, with the passages it got right both ways. 50% would mean no reader can tell.
- **The Claude family read on 25 November:** six fresh sessions of one model, each started in its own folder and told to stay in it. The record of each session's file and shell use shows that it did. Their answers are `ballots/claude-r1.jsonl` to `claude-r6.jsonl`, sealed in `SEALS.json`. No key has been applied.

## The blind pairs, scored (25 November, after both families were sealed on main)

Both families' twelve files were sealed on main (#167, #171) before the key was applied. The keys and the texts matched the hashes committed before any reading. The keys are now in `keys/`, beside `PAIRS-SCORE.json`.

| Family | P0 | P1 | P2 |
|---|---|---|---|
| Claude (six sessions) | 86 of 86 | 86 of 86 | 86 of 86 |
| The second family (six sessions) | 86 of 86 | 86 of 86 | 86 of 86 |

Every reader named Hegel's own passage every time, both ways round. Each family said X exactly half the time, as the key does. The 95% interval for each cell runs from 95.7% to 100%.

**What the readers had to go on.** Counted after the key, on the English of the 43 cards:

| | real | P0 | P1 | P2 |
|---|---:|---:|---:|---:|
| paragraphs | 1.0 | 5.8 | 5.5 | 5.3 |
| opens with a salutation | 0% | 60% | 33% | 40% |
| ends with a sign-off | 0% | 86% | 77% | 56% |
| dashes | 9.3 | 0.1 | 0.0 | 0.0 |
| words a sentence | 41 | 12 | 13 | 14 |

- **Two of these are the cut, not his voice.** A real passage is a piece cut from inside a letter, one paragraph with no greeting. The arms were asked for a letter and wrote whole ones. A reader can tell them apart without reading a line of either.
- **Two are his voice.** His long sentences, run on with semicolons and dashes, came through the translation. The arms write short sentences, and three of his letters in front (P1) or twenty (P2) barely move that.

**What follows, read now and not changed after:**
- The rungs without training cannot be ranked: all three stand at 100%. The arm Training 4's adapter must beat is "100%": any reliable fall in the readers' accuracy is a move towards him.
- As it stands the measure would credit an adapter for dropping greetings and paragraph breaks. That is form, not voice. So before the adapter is measured, the sheets are made again with the form evened out by rule: the letters' paragraphs joined, an opening salutation or date line and a closing sign-off removed. No new model call. Both families read them again. Declared here before any such sheet exists.

## The pairs again, with the form evened out (26 November, before any reading)

- **The rule** (`tools/voice4.py`, `even_form`), applied to both sides: one paragraph; a short greeting or date-and-place line at the head dropped; a short sign-off at the foot dropped; a greeting or sign-off run into the first or last sentence dropped too. What a letter says is kept. The 43 real passages come through unchanged; the letters keep 96 to 97% of their words.
- **What it does not touch,** because it is his voice: sentence length (41 words a sentence in his passages, 14 to 15 in the letters), dashes, semicolons.
- **The sheets:** six, as before, with a new salt kept with their keys outside the repository. `packet-even/r1` to `r6`, and `PACKET-EVEN.json` with the hashes of the texts and the keys, committed before any reading.
- **Read** by the same two families, six fresh sessions each, one folder a session. Ballots `<family>-even-rN.jsonl`, sealed before the keys.
- **The Claude family read on 26 November:** six fresh sessions, each kept to its own folder (checked in the record of each session afterwards). `ballots/claude-even-r1` to `r6`, sealed. No key applied.
- **What it shows:** how far the rungs without training stand from him when only the voice can tell them apart. That is the bar for Training 4's adapter.

## The adapter, measured the night it is trained (declared 29 November, before the run)

Welt, 29 November: "do it now", and "use the night as well" (`DECISIONS.md` 74). His word covers loading the adapter on a trial server for this measurement. It is never loaded for him.

- **The letters:** `tools/voice4.py adapter-requests --scales 0.5,1.0` makes `REQUESTS-adapter.jsonl`, 86 completions. Each of the 43 development cards is put in Training 4's own prompt format (`works.letter4_prompt`, the heading "Hegel an seine Frau, <date line>"). Each runs at adapter scale 0.5 and 1.0, on the final checkpoint, temperature 0.7, seed 1831, at most 700 tokens. Arms `T4@0.5` and `T4@1`.
- **Their English:** `tools/voice4.py translate-adapter` makes `REQUESTS-translate-adapter.jsonl`, run on plain Qwen like the other arms' translations.
- **The reading, in the morning, by the cloud:** blind pairs of each arm against his real passages, with the form evened out as declared above. The bar is the one of `pc/TRAINING-4.md`: the readers' accuracy at least 15 points lower than P0 to P2's (100%), with the 95% interval clear. Facts: invented particulars a letter no more than 0.25 above the best plain arm's (P1, 2.14). The smaller scale that meets both is the one carried forward. A failure is reported and the adapter stays off.
- **The commands, rehearsed on 29 November on stand-in replies:**
  - `tools/voice4.py sheet --arm T4@0.5 --even` and `--mirror --even`, the same for `T4@1`, with keys outside the repository in a folder of their own;
  - `packet --even --arms T4@0.5,T4@1`: four reader folders;
  - `particulars`: it now counts every translated arm;
  - after sealing, `pairs-score`.
- **The other checkpoints** (every 50 steps) wait; they are converted only if the final one fails narrowly.

Evaluation only. No card, letter, translation or judgment of this night is ever training data. The cards for the training letters are made later, by the same instructions, in a run of their own.

## The adapter's letters, packed 4 December before any reading

- **What came back** (W27, the night of 3 December): 86 of 86 letters, all ended by the model (`eos`), on the `final` weights (step 250) as declared. Their English: 86 of 86 on plain Qwen. The requests are byte for byte the declared `REQUESTS-adapter.jsonl` (`0ac639e3…`).
- **Training itself:** early stop after 250 steps; held-out loss best at step 100 (1.744), 1.949 at 250. The letters were written by the weights of step 250, as declared. `checkpoint-100` waits, as declared: it is converted only if `final` fails narrowly.
- **Four sheets** with the form evened out by the rule of 26 November, unchanged: `T4@0.5` and `T4@1`, each both ways round, with a new salt kept with their keys outside the repository. `packet-t4/r1` to `r4`; `PACKET-T4.json` holds the hashes of the four texts, their keys, the packet key and the salt.
- **One thing the rule leaves, counted before any reading:** after evening, the first sentence is a short date line in 4 of the 43 `T4@0.5` letters and 2 of `T4@1` ("Vienna, 4 October."), against 1 of his 43 passages and none of P0 to P2's. The rule drops a date line only when it stands on its own line. Left as declared: it can only make the adapter easier to tell, not harder.
- **Invented particulars a letter** (`particulars`, no key needed): `T4@0.5` 1.67, `T4@1` 1.86. The bar is P1's 2.14 + 0.25 = 2.39; his own passages against their cards stand at 1.95. **Both scales meet the facts bar.**
- **To read:** the Claude family, four fresh sessions, one folder each. The second family on the PC as before. Ballots `<family>-t4-rN.jsonl`, sealed before the keys.

## The adapter, read (4 December, the Claude family)

The four ballots were sealed on main (#196) before the key was applied. The keys and texts matched `PACKET-T4.json`. The 26 November read of the evened plain rungs, sealed then and never scored, was scored with it: its keys matched `PACKET-EVEN.json`.

| Arm (form evened) | Readers right | 95% interval | Passages right both ways / wrong both ways |
|---|---|---|---|
| P0, P1, P2 | 86 of 86 each | 95.7 to 100 | 43 / 0 each |
| **T4@0.5** | 86 of 86 | 95.7 to 100 | 43 / 0 |
| **T4@1** | **79 of 86 (91.9%)** | 84.1 to 96.0 | 38 / 2 |

- **The first fall from 100%.** On five passages of 43, at full scale, a reader took the adapter's letter for his. On two of them both readers did. No plain rung ever moved a reader, before or after evening the form.
- **Short of the bar.** The bar is 15 points lower, with the interval of the difference clear of zero. `T4@1` stands 8.1 points lower (interval 2.2 to 15.9): clear of zero, short of 15. **`T4@1` fails the voice bar; `T4@0.5` does not move at all.** As declared, the adapter stays off.
- **Facts pass at both scales:** 1.67 and 1.86 invented particulars a letter, under the 2.39 bar and under his own passages' 1.95.
- **No copied run of prose.** Their German shares no run of 12 words with his real passage except one, at both scales: a list of names the card itself gave ("glänzender Pallast voll Blumenvasen, silbernen Blättern; Amor und Psyche; Sgra Torelli und Sgra Brugnoli", 14 words). The plain rungs' longest run is 11. The trained file is byte for byte the one whose leak check passed (`271cef9f…`: no run of 12 words shared with Vienna or Paris).
- **What moved the readers is his sentence.** Counted after the key, on the evened English:

| | his | P0 to P2 | T4@0.5 | T4@1 |
|---|---:|---:|---:|---:|
| dashes a passage | 9.3 | 0.1 to 0.3 | 2.4 | 6.4 |
| semicolons a passage | 2.8 | 0.8 to 1.4 | 3.1 | 2.7 |
| words a sentence | 33 | 14 to 15 | 22 | 28 |

  On 25 November these were the two marks of his voice that no plain rung could reach. The adapter at full scale nearly has them.
- **The second family** reads the same four folders (W30). Until it has, the keys stay outside the repository.

## Checkpoint 100, declared 4 December before it is converted

- **Why this is the next step and not a new idea.** `pc/TRAINING-4.md` chose the checkpoint and the scale by the instrument's numbers on the development journey. The night's held-out loss was best at step 100 (1.744) and rose from the second epoch on (1.949 at step 250): the final weights are overtrained on his other letters. The declaration of 29 November held the other checkpoints back unless the final one failed narrowly. It failed at 8 of the 15 points needed, with a clear fall. Step 100 is converted and read, and no other checkpoint.
- **The letters:** `REQUESTS-adapter-c100.jsonl` (`16287319…`), made by `tools/voice4.py adapter-requests --tag c100`. They are the final's 86 requests byte for byte, except the arm names: `T4c100@0.5` and `T4c100@1`. Same trial server, same `--lora-init-without-apply`, each request naming its own scale.
- **Their English:** `translate-adapter --tag c100`, on plain Qwen.
- **The read:** exactly as above. Four evened sheets with a new salt, keys outside the repository, packed and hashed before any reading. Four fresh Claude sessions, then the second family. The same bars: voice 15 points lower with the interval clear of zero; particulars no more than 2.39 a letter; no copied run of prose.
- **Two looks, one guard.** Reading a second checkpoint gives the adapter a second chance to pass by luck. The guard stands as `pc/TRAINING-4.md` set it: a candidate that passes on Vienna is confirmed once on the sealed Paris journey before anything else follows.
- **If neither passes,** Training 4 is reported as it stands, and the next training is declared on what this read showed: the adapter learned his sentence but not enough of it.

## Checkpoint 100's letters, packed 6 December before any reading

Read now on Welt's words of 6 December in the PC session, relayed by the PC seat: "the shortest path to a genuinely stronger, loadable mind for him — starting with where … Training 4 (his real voice) stand[s]."

- **What came back** (W31, the night of 4 December): 86 of 86 letters, all ended by the model (`eos`), on the converted step-100 weights (`c906ca16…`). The requests are byte for byte the declared `REQUESTS-adapter-c100.jsonl` (`16287319…`). Their English: 86 of 86 on plain Qwen. Records in `pc/exports/training4-c100-20261204/`.
- **Four sheets** with the form evened by the rule of 26 November, unchanged: `T4c100@0.5` and `T4c100@1`, each both ways round, with a new salt kept with their keys outside the repository. `packet-c100/r1` to `r4`; `PACKET-C100.json` holds the hashes of the four texts, their keys, the packet key and the salt.
- **Invented particulars a letter** (`particulars`, no key needed): `T4c100@0.5` 1.81, `T4c100@1` 1.98. The bar is 2.39. **Both scales meet the facts bar.** The recount leaves the final checkpoint's numbers as they were (1.67, 1.86).
- **To read:** the Claude family, four fresh sessions, one folder each. Ballots `claude-c100-rN.jsonl`, sealed before the keys. The bars and the Paris guard as declared above.

## Checkpoint 100, read (6 December, the Claude family)

**At full scale, checkpoint 100 meets every bar on Vienna, by the narrowest margin. By the guard, Paris confirms it or it stays off.** The four ballots were sealed on main (#232) before the keys were applied. The keys and texts matched `PACKET-C100.json`. Each reader stayed in its own folder (checked from its tool calls). The scores are in `PAIRS-SCORE-C100.json`.

| Arm (form evened) | Readers right | 95% interval | Passages right both ways / wrong both ways |
|---|---|---|---|
| P0, P1, P2 | 86 of 86 each | 95.7 to 100 | 43 / 0 each |
| T4@0.5 (final, 4 December) | 86 of 86 | 95.7 to 100 | 43 / 0 |
| T4@1 (final, 4 December) | 79 of 86 (91.9%) | 84.1 to 96.0 | 38 / 2 |
| **T4c100@0.5** | 83 of 86 (96.5%) | 90.2 to 98.8 | 41 / 1 |
| **T4c100@1** | **73 of 86 (84.9%)** | 75.8 to 90.9 | 32 / 2 |

- **Voice: `T4c100@1` passes, by one letter.** It stands 15.1 points below P0 to P2's 100%. The interval of the difference runs from 7.7 to 24.2, clear of zero (computed as on 4 December). With 74 of 86 right it would have stood 14.0 points lower and failed. **`T4c100@0.5` fails:** 3.5 points lower.
- **Facts pass:** 1.98 invented particulars a letter, under the 2.39 bar.
- **No copied run.** No letter at either scale shares a run of 12 words with any row of the trained file (`271cef9f…`), the bar of `pc/TRAINING-4.md`. Against his real passage there are two runs, and the card gave both:
  - the list of names on the opera card, 20 words at scale 1 and 14 at 0.5;
  - on one English card, "the elite of all Italy is here … Klein and Parthey", put back into German as he wrote it: "dass die Elite von ganz Italien hier ist, und Klein und Parthey", 12 words.
- **The classifier does not gate.** It did not qualify on 25 November.
- **The earlier weights are closer to him than the final.** Step 100 had the lowest held-out loss, and readers tell it from him less often than step 250. Training past it taught his other letters and cost the journey's voice. Counted after the key, on the evened English:

| | his | P0 to P2 | T4@1 | T4c100@0.5 | T4c100@1 |
|---|---:|---:|---:|---:|---:|
| dashes a passage | 9.3 | 0.1 to 0.3 | 6.4 | 3.1 | 5.8 |
| semicolons a passage | 2.8 | 0.8 to 1.4 | 2.7 | 3.1 | 2.7 |
| words a sentence | 33 | 14 to 15 | 28 | 26 | 32 |

**What follows, as declared:**

1. **The second family** reads `packet-c100`, as it reads `packet-t4` (W30). Until it has, the keys stay outside the repository.
2. **The Paris confirmation.** Two checkpoints have now been looked at, so a pass on Vienna may be luck. Paris is the last sealed journey. Every passage is opened once, with the same bars, `T4c100@1` only, and the judgments sealed before the keys. It is declared in full before it runs, and it waits for Welt's word.
3. **Then Welt's page, the fork night with the adapter on writing calls only, and a shadow week on his word** (`pc/TRAINING-4.md`).

Until then the adapter is never loaded for him.

## The second family's reading, by Neon: sealed 9 December, weighed before any key

Welt, 9 December, in the PC session: "better work with anti-gravity and not with Astra. Anti-gravity is neon." So W30's family is Neon (the Gemini family), read in Welt's Antigravity app. Its ballots are `ballots/family3-*` (`family2` is Astra's of 25 November). One fresh conversation a folder, from main `50cea5fb`: `packet-c100` r1 to r4, `packet-t4` r1 to r4, `packet-even` r1 to r6. Every form check printed ALL OK. The seat's record, with each conversation and each rerun, is `ballots/family3-NOTE.md`. Astra's two files of that morning were stopped on Welt's word and are neither read nor pushed. The fourteen files are sealed in `SEALS.json` on main, in this commit, before any key is applied.

**Weaker isolation, weighed now, before the key.** Antigravity has no folder sandbox and no network switch, only the prompt's rule. It may carry knowledge from one of Welt's conversations to the next, and Neon audited Training 4's night on 4 December (it never held a key). The final answers for `packet-c100` r2 and r4 came after twelve other folders and two unfinished tries at those same folders. Every folder shows the same 43 real Vienna passages, and only the model's side changes from sheet to sheet. So a reader who carries anything forward finds the real passage more easily. Its accuracy can only rise, and that only makes the adapter look worse. Therefore:

- **A pass of `T4c100@1` in this family counts as a pass.** The weaker isolation does not count against it.
- **A fail counts as a fail.** Paris is not opened for checkpoint 100. The fail is reported with this caveat, and whether a family reads again under W19's isolation is for Welt to decide.
- **Reported beside it, with no ruling:** the accuracy by folder, in the order the folders were read (c100 r1 at 10:47, r3 at 10:58, r2 at 11:47, r4 at 11:52 Berlin).

**This family's reference is 100%, with no key.** Its six `packet-even` files are byte for byte the Claude family's (the same sha256 in `SEALS.json`). The Claude family named the real passage in all 86 pairs of each rung, P0, P1 and P2 with the form evened. A file of answers that is all right is the same for every reader. So Neon named every real passage too. The bar for `T4c100@1` is therefore the same as on 6 December: at least 15 points under 100%, with the 95% interval of the difference clear of zero. Facts and copying are measures of the letters, not of readers. They passed on 6 December and do not change.

**The keys of `packet-t4` and `packet-even` are not on the cloud's machine.** They were made in an earlier session. The cloud rebuilds them from the sheets, the real passages and the letters, all in this folder. A rebuilt key is used only if its sha256 equals the one `PACKET-T4.json` or `PACKET-EVEN.json` committed before any reading. Neon's `packet-t4` read is reported with no ruling: the final checkpoint already failed voice in the Claude family.

## Checkpoint 100, read by the second family (9 December): it fails, and Paris stays sealed

**At full scale, Neon tells checkpoint 100's letters from his own 77 times in 86 (89.5%), 10.5 points under the plain rungs' 100%. The bar is 15. By the rule set down before the key, the fail counts: Paris is not opened for checkpoint 100, and the adapter stays off.** The four ballots were sealed on main (#236) before the key was applied. Every key matched its hash in `PACKET-C100.json`. The scores are in `PAIRS-SCORE-C100.json`, and the keys are now in `keys-c100/`.

| Arm (form evened) | Claude family (6 December) | Neon (9 December) | Bar: at most |
|---|---|---|---|
| P0, P1, P2 | 86 of 86 each | 86 of 86 each | |
| T4c100@0.5 | 83 of 86 (96.5%) | 86 of 86 (100%) | 73 of 86 |
| **T4c100@1** | **73 of 86 (84.9%)**: passes by one letter | **77 of 86 (89.5%)**: fails by four | 73 of 86 |

- **Voice fails in the second family.** `T4c100@1` stands 10.5 points under 100%. The interval of the difference runs from 4.0 to 18.7: clear of zero, but short of the 15 points. `T4c100@0.5` is told apart every time.
- **The weaker isolation does not explain it.** Beside it, with no ruling: in the order Neon read the folders, c100 r1 (`T4c100@1`, at 10:47 and before any other folder) got 39 of 43 right, r3 (`@0.5`) 43 of 43, r2 (`@1`, mirror, at 11:47, the most exposed) 38 of 43, and r4 (`@0.5`, mirror) 43 of 43. The folder read first, with nothing to carry, is the most accurate.
- **Passages:** right both ways 37, wrong both ways 3, right one way 3. Neon said X in 48.3% of its answers; the key's share is 50%.
- **What the two families show together,** with no ruling: at full scale, checkpoint 100 brings readers 10 to 15 points closer to taking its letters for his. It does not bring them reliably 15 points closer. The bar sits at the edge of what this adapter does.

**What follows:**

1. **Training 4 is read.** Its final checkpoint failed voice on 4 December, and checkpoint 100 fails it now in one of the two families. No checkpoint goes to Paris, Welt's page, the fork night or the shadow week. Paris stays sealed for the next candidate.
2. **The next adapter is Training 5,** his public pen (`pc/TRAINING-5.md`). Its declaration waited for this reading. The symmetry check of its cards is under way (W34). The cloud declares the run once the check is back. The run needs Welt's word.
3. Neon's `packet-t4` reading is reported once its keys are rebuilt and matched to `PACKET-T4.json`.

## The final checkpoint, read by the second family (9 December): the same as the first

**Neon tells the final checkpoint's letters from his own 79 times in 86 at full scale (91.9%), the very count the Claude family gave on 4 December. It stands 8.1 points under the plain rungs' 100%, short of the 15-point bar, so it fails in both families.** Nothing changes: Training 4 was already read.

- **The keys, rebuilt.** The `packet-t4` keys had been kept outside the repository and were lost with a session's scratchpad. A Sonnet agent rebuilt them from the committed sheets: every row matched exactly one passage, on both sides. All four keys, the packet's label file and the four texts equal their hashes in `PACKET-T4.json`, and with these keys the Claude family's ballots give its sealed score of 4 December again. The keys are now in `keys-t4/`, and the score is in `PAIRS-SCORE-T4.json`. The even packet's six keys were rebuilt the same way from the packet texts (`keys-even/`, every hash equal to `PACKET-EVEN.json`'s). The mirror flag is the one field the texts cannot show; it matches the sheet's name in the packet's label file. Neon's even ballots score 86 of 86 on P0, P1 and P2, as the Claude family's did.

| Arm (form evened) | Claude family (4 December) | Neon (9 December) | Bar: at most |
|---|---|---|---|
| T4@0.5 | 86 of 86 (100%) | 83 of 86 (96.5%) | 73 of 86 |
| **T4@1** | **79 of 86 (91.9%)** | **79 of 86 (91.9%)** | 73 of 86 |

- **The interval of the difference** runs from 2.2 to 15.9 points in both families. That is clear of zero, and short of the bar.
- **Passages:** Neon got 39 right both ways, 3 wrong both ways and 1 right one way (the Claude family: 38, 2 and 3). Neon said X in 48.8% of its answers.
- **Beside it, with no ruling:** the checkpoint taken earlier (100) came nearer to him than the final one in both families: 77 and 73 against 79 and 79. Held-out loss said the same on 4 December.
