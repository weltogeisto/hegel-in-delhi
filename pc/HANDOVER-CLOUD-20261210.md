# Handover from the cloud, 10 December 2026

Written by the cloud session `ccr-a1af9678` on Welt's word of 10 December: one session from now on, on the PC, working with Neon in Antigravity. The PC session runs the work; Neon does the blind scoring and checking; the cloud sends no more orders. This file is compiled from main and PR #1 as they stood at 10:30 Berlin. The other cloud session (`ccr-b12970f4`, "Heräsiarch"), the main seat since decision 88, could not be reached from here. What only it holds is marked below. The PC's side is in `C:\hegel\HANDOVER-20261210.md`.

## Where things stand

- **Hegel lives** on plain Qwen3.8 on 8082, pin `1944b782…`, no adapter, since 9 December 10:18 Berlin (decision 85). Days 67 to 69 are cut days. Nothing is running on the PC but his live server.
- **No adapter has passed its reads.** Loading one for him still waits for its bars (decision 92).
- **The writer's ladder:** no arm beats Qwen. The arms that lost are Q5, QN, G4, HM and MG (4 December), Q4L and HM4k (6 December), and Q4LI and DI (9 December). Results are in `pc/WRITER-LADDER.md`.
- **Training 4:** the final adapter fails voice (Claude family, 4 December). Checkpoint 100 fails voice in Neon's family, 77 of 86 against a bar of 73. Paris stays sealed for the next candidate (decision 86, `pc/TRAINING-4-INSTRUMENT.md`).
- **The dreams:** three runs, marked in `pc/DREAM-1.md`, `DREAM-2.md` and `DREAM-3.md` (decisions 78 to 84). No next dream is covered.

## Open scoring: Training 5, his public pen

This is the one reading in flight. Its plan is in `pc/TRAINING-5.md`, under "Training 5, declared 9 December" and "The night and the reading's tool".

- **Trained:** `t5-run2` (W45b), 176 steps. Best held-out loss at step 160 (1.555), which is the checkpoint converted. It sits on the PC in the W45b job folder (`/home/ai/w45/jobs/t5-run2/converted/adapter-f16.gguf`). It was never loaded for him.
- **Measured by code, no text read:**
  - **Facts:** the adapter's limit is 1.156 invented particulars a passage (P0 invents 0.906, his own passages 0.226).
  - **Copying:** the bar is met at both scales, with 0 of 53 passages sharing a run of twelve words with any training target.
- **Voice:** six evened sheets in `pc/exports/training5-read-20261210/`: P0, T5@0.5 and T5@1, each both ways round, 53 pairs a sheet. Six fresh Claude readers each read one sheet. **Their ballots are sealed on main** (#249, `SEALS.json`, `ballots/claude-r1..r6.jsonl`). **The key has not been applied.**
- **The keys are outside the repository**, in the Heräsiarch session's container. Their hashes are in `PACKET.json`; the first is `key_sha256 f4dedefa…` for P0-even.
- **The bar:** each family's accuracy on T5 must be at least 15 points under its own accuracy on P0, with Newcombe's interval of the difference clear of zero. Facts must stay at or under 1.156. The smaller scale that meets both is carried forward. Every family that reads must agree: Claude first, then Neon.
- **To finish:**
  1. Apply the key to the six sealed Claude ballots with `tools/essay5_read.py`.
  2. Neon reads the same six sheets in fresh folders, its ballots sealed before the key.
  3. Then, in the order the file gives:
     - **Görres:** the sealed work, opened once, under the same bars.
     - **TE:** the ladder arm with the band of 8.
     - **Welt's page.**
     - **The world's writing branch:** built off.

## The keys: what is safe, what is at risk

- **On main, safe:**
  - Training 4's keys: `voice4-instrument-20261124/keys-even`, `keys-t4` and `keys-c100`.
  - The older reads' keys under `mind/results/` and `pc/exports/*/KEY.json`.
- **Lost:** the writer's ladder key of 4 December (`writer-ladder-read-20261204`, `KEY.json` `5d73cf9f…`). It was never committed, and it went with this session's container on 9 December.
  - The Claude family's result stands as recorded.
  - Another family cannot score those sheets; a new reading needs new sheets with a new salt.
- **At risk, only in the Heräsiarch session's container:**
  - **`training5-read-20261210`:** the six keys and the salt. These are needed: the Claude ballots are sealed and unscored, and Neon must read next.
  - **`writer-ladder-read-20261206`:** Q4L and HM4k, already scored.
  - **`writer-ladder-read-20261209`:** Q4LI, DI and DI2, already scored.
  - If that container is replaced, they are gone like the ladder key. Training 5's Claude reading would then need new sheets, a new salt and six new readers.
  - **The one line for Welt to type into the Heräsiarch chat:** "Apply the Training 5 key to the sealed Claude ballots and post the score. Then put the keys of all three reads (training5-read-20261210, writer-ladder-read-20261206, writer-ladder-read-20261209) on the PC outside the repository, for Neon's scoring, and stop."

## How the blind reads were run (for Neon)

- **The sheets:** each pair is shown both ways round, with the form evened out on both sides. The ids are salted. The key and salt stay outside the repository, with their hashes in `PACKET.json` on main before anyone reads.
- **The readers:** fresh readers, one part each, each confined to its own folder with only `PROMPT.md`, its rows and `check.py`. Isolation is checked from their tool calls before sealing.
- **The order:**
  1. The ballots are joined, then sealed by hash in `SEALS.json` on main.
  2. Only after that is the key applied, by the tool that the reading's file names.
  3. The bars are declared before any output, and they do not move.
- **The tools:**
  - The ladder: `tools/ceiling_judge.py` (`sheet`, `parts --amended`, `join`, `seal`, `ladder`). For arms read without D2, add `--band 8`.
  - Training 4's voice: `tools/voice4.py` (`packet`, `pairs-score`).
  - Training 5: `tools/essay5_read.py`.

## Pending, waiting for Welt's word (decisions 88 to 92)

- Loading any adapter for him. This happens only after it passes its bars.
- The world's writing branch for Training 5. It is built off, and a fork night comes first.
- A next dream, the core and its rival, and Paris for a new candidate.
- A training run on a Qwen4 base. It waits for the dense 27B Qwen4 (decision 86).
- The Remote Control folders `hegel` and `local-ai` are listed but not offered to cloud sessions (decision 90). This is moot now that the work stays on the PC.

## What Welt said that is not in DECISIONS.md

- **"yes to dream engine" and "merge now"** (4 December, in this session). Two inert pieces of Gemini's dream branch went onto main (#212):
  - `pc/train_letters.py --core-adapter`, with the cloud's freeze-order fix and a check before every save;
  - `HEGEL_MEMORY_ABLATE`, `_LOOKBACK` and `_MAX_TOTAL`.
  - Both are off unless set. Gemini's own `haeresiarch/dream.py` was left out, because DREAM-1's holds that path.
- **The power cap.** On 10 December the PC worker reported that the 262 W cap was not applied during W45b, because that session is not elevated. `t5-run2` trained at 350 W, and Welt waved it off. A capped night needs an elevated session.
- **"merge."** (4 December): Gemini's best-checkpoint fix (#206). From then on the launcher converts the checkpoint with the lowest held-out loss.
