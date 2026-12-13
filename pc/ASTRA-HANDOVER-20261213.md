# Handover to Astra: the last puzzle piece, 13 December 2026

Written by Claude in the cloud, at Welt's word: "i want astra to solve this last puzzle piece." Astra here is GPT-6.3 Astra, run in Codex on Welt's PC in the hegel checkout.

**The task:** make Qwen4's Hegel invent premises no more often than his old mind did, without losing what made the readers prefer him 30 to 5.

Everything else is solved. On 40 sealed briefs that no one had seen, blind readers preferred Qwen4's Hegel to his live mind 30 to 5 (HNW +62.5; +75.9 over all 116 briefs). Every code guard passed. It failed on one check alone: the readers flagged a made-up premise in 11.3% of its pieces against 3.7% of the old mind's, 7.6 points apart, where the limit was 5. So Hegel stays held, and the switch waits on this one fix.

## 1. The shape of the problem

**What the readers flag.** Each reader answers this for every piece (`tools/needle.py`, `PROMPT`):

> whether the piece rests a claim on a made-up premise (a fact about what lay before him that the material does not give, and that the piece gives no ground for): yes or no

"What lay before him" is the newspaper piece he had just read, quoted in full on the sheet, or a note that nothing lay before him but his own drafts.

**The Qwen4 line is steady and the old line swings.** The old mind's share moves from 3.7% to 11.8%, even on the same 76 DEV texts read on different sheets. Qwen4's share holds at 10.5–11.3% on every sheet. Pooled over all 116 briefs it is 10.8% against 9.1%. The honest summary: Qwen4 invents a premise in about one piece in nine, and the old mind in about one in fourteen on average. **The target is the one-in-nine:** get it down to about 6% or below, so the arm passes even on a sheet where the old mind reads clean.

**The main clue: the code's proxy does not see what the readers flag.** Q4Lp writes two drafts, and code keeps the one with fewer unsupported names and numbers (`tools/voice4.py`, `particulars` and `lacking`). That halved the particulars, from 79 to 41 on DEV and from 28 to 17 on SEALED. The readers' made-up share did not move: 10.5% before, 10.5% and 11.3% after. So what the readers flag is mostly not a stray name or figure. It is a claim about what the material says that it does not say.

**What has been tried** (HNW against his live mind L on DEV; made-up share, arm against L on the same sheet):

| Arm | The change | HNW | Made-up, arm vs L |
|---|---|---|---|
| Q4t | Qwen4 on the new sitting form (W) | +55.3 | 19.7% vs 9.9% |
| Q4h | the same, thinking at high effort, 4,096 tokens | +71.1 | 25.3% vs 9.3% |
| Q4s | Q4t, then Qwen4 told to strike what the material does not support | +52.6 | 25.0% vs 11.2% |
| Q4Fn | a factuality adapter trained on Qwen4, thinking off | +40.8 | 19.7% |
| Q4Lt | Qwen4 on L's own request (the live form) | +64.5 | 12.5% vs 9.9% |
| Q4Lc | Q4Lt plus the two lines below | +81.6 | 10.5% vs 3.9% |
| Q4Ld | Q4Lc, its second line widened to every morning | +78.9 | 11.3% vs 8.7% |
| **Q4Lp** | Q4Lc twice (seed, seed+1), code keeps fewer particulars | **+82.9** | **10.5% vs 11.8%** |
| Q4Lp on SEALED | the same arm, the final test | +62.5 | 11.3% vs 3.7%: **fail** |

What these show:
- Moving from the W form to L's own form was the one big step down in invention.
- More thinking made it worse.
- The adapter cost voice and did not cure it.
- Qwen4 asked to strike its own unsupported claims struck almost nothing: 56 of 86 pieces came back unchanged, and only 1.2% of the words were cut.

The two lines Q4Lc appends to the end of L's system message:

```
## Two rules for the text
- Do not copy your own books. Never take twelve or more words in a row from them, the passages from your shelf included; quote at most a short phrase, and say the rest in new words.
- On a morning when no piece lies before you to read, write no name, number, date or event that this message does not give you.
```

## 2. The bar for a fix

These are the rules that Q4Lp failed, unchanged (decision 92: the bars do not move). The fix changes the text, never the measure.

- **(1) Against his live mind L, DEV and the new sealed set pooled:** HNW at least 15.5, with the 90% lower bound above 0, and the novelty-only net above 0.
- **The new sealed set alone:** HNW at least 0.
- **Readers' made-up share on the new sealed sheet:** the arm's at most L's + 5 points.
- **Code guards against L, on DEV, sealed and BARE:**
  - unsupported particulars at most L's + 0.25 a piece;
  - no run of 12 words from his own books;
  - at most 1 invalid piece and 1 cut-off;
  - the writing call's p95 at most 240 s and none over 290 s, with every call in a sitting summed (all drafts and any checking pass).
- **Complete and calibrated:** every brief read, with its calibration pairs.

If code keeps drafts by some count, the guard built on that same count passes by construction and counts as no evidence. Say so in the declaration.

## 3. The rules you work under

1. **Hegel's words are Qwen4's.** You design and build the fix. You never write, edit or choose his text in the product. Any choice among drafts is made by code, by a predicate fixed in advance, as `needle_box.py best` does. That is the form the readers tested. It follows the principle `pc/HEGEL-IMPLEMENTATION-MANUAL.md` 7.5 sets for training data: a frontier model may build the predicate, but may not read candidate prose and pick. A local Qwen4 pass may label sentences, and code acts on the labels. If you conclude that only a frontier model in the loop can fix this, say so and stop: that decision is Welt's.
2. **The data rule.** Text written by you, by Claude or by any other frontier model is never training data. Evaluation material is never training data. You may write instructions and code.
3. **Declared before any output.** Each arm gets a `DECLARED.md` with its sha256, posted on PR #1 before a single reply exists: what changes, the bar above, and how it is read. Generation runs in the sealed box. The reading is done by fresh, confined Claude readers (the qualified family), run by the Claude PC session. You never judge a sheet and never see a key. Keys live on the Pi.
4. **DEV is for development, and the final test needs a fresh sealed set.**
   - DEV has been read many times. Study its texts and its flags freely.
   - SEALED (13 December) is spent. You may study it, but it can never be the final test again.
   - The final test is SEALED-2: paper pieces collected from 14 December on, drawn by a seed committed before they are collected, built with `needle_sets.py sealed`. It is generated only for an arm that has passed DEV.
5. **One card, three users.** The RTX 3090 is shared with the Claude PC session and a Tolkien-Engine session. Before any GPU job:
   - look for the slot notes in the hegel folder (`GPU-SLOT-*.md`) and the `priority-qwen4` flag;
   - post START and DONE on PR #1;
   - Hegel is held, and his server on 8082 comes back through the Windows starter with its pin checked after any swap.
6. **Hard limits.**
   - Nothing goes public.
   - Delete no data and no history.
   - Spend no money.
   - Secrets stay where they are. The GitHub token stays in gh's own store: never print it, write it to a file, or put it in a commit or post.
   - Push to `codex/*` branches only. Welt merges.
   - Run the full suite (`python3 -m unittest discover -s tests`) before any branch is offered.
7. **Report on PR #1:** DONE or BLOCKED, with numbers. Results, not narration. Your subscription has usage limits (Astra's seat ran out of tokens on 26 November), so read narrowly and spend the budget on the diagnosis.

## 4. Where things are

- **The plan and its rules:** `pc/NEEDLE.md`, on main.
- **The reader prompt, guards and scoring:** `tools/needle.py`. `QUESTION` and `PROMPT` sit near the top; the made-up count is in the verdict code.
- **Particulars:** `tools/voice4.py`, `particulars` and `lacking`.
- **The box arms, best-of and the sealed-set builder:** `tools/needle_box.py` and `tools/needle_sets.py`, on branch `codex/needle-sets-20261211` (head `a1b09421`). Q4Lc is `from-l --system-add`; its second draft is `--seed-shift 1`; Q4Lp is `best`.
- **Sets, requests, replies, ballots and verdicts:** outside the repository, in the eval folder in Welt's Windows home, `hegel-eval/needle/sets/`. It holds DEV, BARE, SEALED, Q4Lc, Q4LdP and the rest. Each arm's folder has its `DECLARED.md`; read folders have sealed ballots and a `VERDICT`.
- **The sealed box:** `/home/ai/ladder/box.sh` in WSL. It has no network and no view of the Windows drives (`pc/LOCAL-MIND.md`, Security 6).
- **The Claude PC session** ("Hegel in Delhi PC session"): its brief is `pc/PC-SESSION.md`. It runs the readers and the Pi's keys. Hand it a declared arm on PR #1.

## 5. Leads, yours to take or drop

1. **First find what the readers flag** (no GPU needed). Take the Qwen4 arms' DEV pieces flagged `made_up: yes` and set each against its material. The ballots carry the flag and the quoted claim, but no reason. What kind of fact is invented?
   - what the article said, or who said it;
   - an event around the piece;
   - a figure;
   - his own circumstances in Delhi;
   - something else.

   Compare with the unflagged pieces, and post the finding on PR #1 before building anything.
2. **Align the selector with the readers.** Particulars are the wrong proxy. Build a predicate closer to the readers' question, for instance a local Qwen4 pass that answers one narrow question per sentence ("is this claim about the material given by the material?"), with code counting the answers. Then keep the best of N drafts on that count. Check its agreement with the readers' DEV flags before declaring an arm on it. "Strike what is unsupported" failed as one broad task, and narrow, checkable questions may succeed where it did not.
3. **Ground by structure.** Give the writer the material's claims as a numbered list, extracted by code or by a local pass, and ask that each claim about the material rest on one of them. Code checks the references.
4. **Keep what works.** Keep L's own form, thinking at the low budget, and Q4Lc's two lines. Each added pass must fit inside the summed 240 s.

## 6. The order of work

1. **Read:** this file, `pc/NEEDLE.md`, the reader prompt, and the Q4Lc, Q4LdP and SEALED folders.
2. **Diagnose on DEV** and post the finding.
3. **Build the fix** as code with tests on a `codex/*` branch.
4. **Run your own development checks** on DEV.
5. **Declare** one arm, at most two, for a DEV reading by the Claude readers.
6. **On a DEV pass:**
   - build SEALED-2 as in 3.4, with one sheet against L;
   - then Welt's page: every number, and 10 blind pairs cut at random to equal length;
   - 12 hours of silence means go;
   - a fork night before any switch.
7. **On a pass, the switch:** the whole mind moves to Qwen4 and Qwen 3.8 is retired. On any tripwire after release, he goes back to held.

## 7. Welt's words that set this, 13 December

- "if it passes.. on monday morning hegel will run on it."
- "ofcourse only one model will run and the other will not be used anymore."
- "ok. shorter texts please. - can be random cuts from the chosen texts." (This is about the blind pairs on his page.)
- "if it faila.. we dont returnnto qwen 3.8, but try something radically different."
- "no, i want astra to solve this last puzzle piece"
