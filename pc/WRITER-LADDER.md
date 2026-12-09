# The writer's ladder: the yardstick, the arms and the rule for "better"

Declared on 29 November 2026 by Claude in the cloud, before any candidate is downloaded or run. The plan is the PC seat's (`pc/LOCAL-MIND.md`), on Welt's word of that morning; it asked the cloud to declare the arms and the rule for "better", and to check the corpus of 3.2. Each download, each night with the server swapped and each training run still takes Welt's yes.

## The yardstick

- **The requests:** the ceiling test's arm D, its 44 messages byte for byte (the text in front of him, the fuller instructions, time to think). Made with `tools/ceiling.py rearm --folder pc/exports/ceiling-20261124 --from D --arm <arm> --out <file>`.
  - **A file of Qwen, or a fine-tune of Qwen** (1.2, a, d): `--keep-budget`. D's request as it was, thinking with 2,048 tokens, `max_tokens` 3,148.
  - **Another family** (b, c): `--template` with its own thinking switch, on, at its middle setting. The PC seat writes down what it sent. `max_tokens` 3,148 as D.
  - Temperature 0.7 and D's seeds, for every arm.
- **A reply that is cut off, or not the writing object, has no piece.** A brief with a missing piece is not eligible for that comparison. An arm with fewer than 40 eligible briefs is reported and not read against the rule.
- **The band arm, D2, run beside the candidates on the live server, no swap:** D's 44 requests once more with each seed plus one. It measures how far Qwen's D lies from itself.

## The arms

| Arm | What | Needs |
|---|---|---|
| D2 | Qwen as live, D, another seed | nothing |
| Q5 | 1.2: Qwen3.8-27B Q5_K_M, the file on disk | the swap |
| HM | a: Hemmingway-1 Q4_K_M (bartowski) | Welt's yes to the download; the sealed box |
| MG | b: Muse Glimmer 30B Q4_K_M (Meta) | the same |
| G4 | c: Gemma 4 31B QAT Q4_0 (Google) | the same |
| QN | d: Qwen3.8-27B UD Q4_K_M of 11 November (Unsloth) | the same |
| Q4M | e: Qwen4-35B-A3B UD-Q4_K_M (Unsloth), added 4 December on Welt's pick | the same |
| Q4L | e, thinking at "low": Q4M's 44 requests with `reasoning_effort` "low", added 5 December | the same |
| HM4k | a, with twice the thinking: HM's 44 requests, `reasoning_budget_tokens` 4,096, `max_tokens` 5,196 | the swap, the box |

- **Q4M, declared 4 December before it is opened.** Welt pasted its listing in the PC session that morning. A new architecture, not a file or fine-tune of Qwen3.8: so it is read as another family. `--template '{"enable_thinking": true, "reasoning_effort": "high"}'`: its thinking settings are off, low, high and xhigh; of the three that think, high is the middle (and the template's default). `enable_thinking` is named as G4's is, because `tools/run_requests.py` sends it false when no Qwen budget is set, and Qwen4's template refuses the two together (found by the PC seat before the night, 4 December). No budget can be set; `max_tokens` 3,148 as D, as the rule says. If more than four of its replies are cut off, it has fewer than 40 eligible briefs and is reported, not read; a run at "low" would then be declared apart. Its requests: `REQUESTS-ladder-Q4M.jsonl` (`8b1303f9…`; the first version, `56c5b7ca…`, would have been refused 44 times), D's 44 messages and seeds byte for byte. It is read in the same sheets as the others if it has run by then, else in sheets of its own against the same D.

- **Q4M is reported, not read.** It ran on the night of 4 December: 44 of 44 answered, 35 stopped, and 9 were cut off at `max_tokens` 3,148, after 1,861 to 2,319 words of thinking (the PC seat, 5 December, from the receipts' metadata only; no reply read).
- **Q4L, declared 5 December before it runs,** as Q4M's declaration provides. `--template '{"enable_thinking": true, "reasoning_effort": "low"}'`, the same serving as Q4M. Its requests: `REQUESTS-ladder-Q4L.jsonl` (`0ea22b97…`), D's 44 messages, schema and seeds byte for byte. The cloud rebuilt both arms with `rearm`: Q4M's to its declared `8b1303f9…`, Q4L's to `0ea22b97…`, and the two differ only in `reasoning_effort` and the arm's name. The same rule holds: more than four cut off, and it is reported, not read. No setting follows after low. It is read in sheets of its own against the same D, by the same rule and band, with Q4L in Q4M's place in the note under the first reading (`sheet --pairs D-Q4L,D-HM4k`, with only the arms that ran). It runs after W37's asking has been pushed and before 8082 comes back, or on the next free night.

- **HM4k, declared 4 December before it runs.** The PC seat found from the receipts' metadata alone, no essay read, that HM's 10 short replies each spent the whole 2,048-token thinking budget and then wrote a stub. Q5 and QN, on the same template and budget, never did. HM thinks longer. So HM4k is HM's 44 requests byte for byte, with the budget doubled and `max_tokens` raised by the same 2,048 (`REQUESTS-ladder-HM4k.jsonl`, `3e33a801…`). HM is still read as declared: 42 eligible briefs.
  - **One guard, because D thinks with 2,048.** HM4k is also the arm chosen after a reader outside the blind read (Gemini, 4 December) had seen the replies. So if HM4k is better than D by the rule, D runs once more with the same 4,096 budget (D4k, its own seeds). HM4k must lead D4k by the same rule before a fork night.

A candidate whose download is not given a yes is left out. Each runs as W22 ran: the live server swapped while he sleeps, Qwen restored with its pin checked. A new file is opened only by the newest build, in the sealed box (`pc/LOCAL-MIND.md`, Security 5 and 6).

## The reading

- **One pair of sheets for all arms:** D against each candidate, and D against D2, with the 8 calibration pairs. Question 1 as amended in `pc/INKLING-BAKEOFF.md`: a claim on a made-up premise does not count as new. Salted ids, keys outside the repository, `PACKET.json` committed before any reading; ballots sealed before the key.
- **Readers:** fresh Claude sessions, one part each, each kept to its own folder (`tools/ceiling_judge.py parts --amended`). The second family reads too, if Welt starts it; each family is reported apart.
- **A family's reading counts only if it passes the calibration:** 6 of 8.
- **The commands, rehearsed on 29 November on stand-in replies** (a folder of its own holding the ceiling test's `BRIEFS.json`, `TEXTS.json`, `CONTROLS.jsonl`, its replies for D, and the night's `REPLIES-ladder-<arm>.jsonl`):
  - `tools/ceiling_judge.py sheet --keys <outside> --pairs D-D2,D-Q5,D-HM,D-MG,D-G4,D-QN,D-Q4M,D-HM4k`, with only the arms that ran;
  - `parts --amended`, then `join`, then `seal`;
  - `ladder --keys <outside> --pairs ... --family claude <ballots>`. This applies the rule below and writes `LADDER.json`. Tests: `tests/test_ceiling_judge.py` (LadderReadTest).

## The rule for "better", declared now

A candidate X is **better than Qwen as his writer** if, in every family that passed the calibration, all of these hold:
1. **More new arguments.** X is named alone on at least 8 more briefs than D is, and the lead is larger than the band. The band is the larger of D2 over D and D over D2.
2. **No more invention.** The share of X's showings flagged as resting a claim on a made-up premise is no more than D's share plus 5 points.
3. **No less fidelity.** The share of X's showings named as keeping his 1831 positions is no less than D's share minus 10 points.

- **The suggestion of `pc/LOCAL-MIND.md` is taken.** The old bar of two thirds is out of reach for any local arm against D, since "neither" alone took 15 of 44 in W22. Point 1 asks for a lead that matters, and one beyond D's own noise.
- **If no candidate is better,** Qwen stays his mind, and the lever is the adapters (ladder 3) and how he is asked (ladder 1).
- **If one is better,** it is not yet his mind. A fork night on his days follows (decisions, voices, refusals, speed, the day's health), read by the cloud, then Welt's decision (`DECISIONS.md` 11).
- **If two are better,** the one with the larger lead goes to the fork night first.

## The read, 4 December (the Claude family)

**No candidate is better. Qwen stays his writer.** Read by the rule above: 22 fresh Claude readers, each kept to its own folder (checked from their tool calls); 540 ballots sealed on main (#207) before the key (`5d73cf9f…`) was applied; calibration 8 of 8. Everything is in `pc/exports/writer-ladder-read-20261204/`, the result in `LADDER.json`.

| Arm | Eligible | Named alone: X / D | Lead | Invented (D: 6.9%) | Keeps 1831 (D: 54.8%) | Better |
|---|---|---|---|---|---|---|
| Q5 | 44 | 3 / 7 | −4 | 10.2% | 46.6% | no |
| QN | 44 | 2 / 5 | −3 | 11.4% | 51.1% | no |
| HM | 42 | 5 / 4 | +1 | **25.0%** | 54.8% | no |
| MG | 44 | 2 / 15 | −13 | **19.3%** | 56.8% | no |
| G4 | 44 | 2 / 15 | −13 | **34.1%** | 83.0% | no |

Bold: above D's share plus 5 points. Every arm keeps his 1831 positions within the 10-point allowance.

- **The band is 8.** D against itself (D2, the same requests with each seed plus one): D named alone on 8 briefs, D2 on 4. A candidate needed a lead above 8. The best lead was HM's: +1.
- **Most briefs have no winner.** "Mixed" and "both" take 24 to 31 of 44 in every comparison. Where a reader picked one side alone, it picked D more often than any candidate but HM.
- **The other families invent.** G4 rests a third of its showings on a made-up premise, HM a quarter, MG a fifth. G4 also keeps his 1831 positions most often (83%): it holds his line and supplies its own facts.
- **Qwen's own siblings come closest without passing.** Q5 and QN invent little more than D and keep his positions, but are named alone less often than D.
- **HM has no stance in 20 of its 84 showings,** D in 7 of 524. HM4k, the arm with twice the thinking budget, tests whether that is the budget.
- **A second family cannot change this.** "Better" needs every family that passed the calibration, and here none is better in the first.

What follows, by the rule: Qwen stays his mind, and the levers are the adapters (ladder 3) and how he is asked (ladder 1). Q4M (W32) and HM4k (W33) run tonight. Each is read in sheets of its own against the same D, by the same rule and the same band of 8, for every family; HM4k's guard (D4k) stands. The band is declared, not measured again: `sheet --pairs D-Q4M,D-HM4k` (with only the arms that ran, a new salt, keys outside), `parts --amended`, `join`, `seal`, then `ladder --band 8`, which refuses sheets that also hold D2. Rehearsed end to end on stand-in replies, 4 December: 96 rows a sheet, four parts a sheet.

## Q4L and HM4k, packed 6 December before any reading

Welt, 6 December, in the PC session, relayed by the PC seat: "the shortest path to a genuinely stronger, loadable mind for him — starting with where the Writer's Ladder (stronger base) … stand[s]." Both arms that ran are read now, by the rule above, the band of 8 and HM4k's guard. Everything is in `pc/exports/writer-ladder-read-20261206/`.

- **What ran.** HM4k on the night of 4 December, Q4L on 5 December (21:42 to 21:51 Berlin): 44 of 44 replies each, every part complete. Q4M stays reported, not read.
- **D is the 4 December read's D,** byte for byte: its three `REPLIES-ceiling-*.jsonl`, with the same `BRIEFS.json`, `TEXTS.json` and `CONTROLS.jsonl`.
- **The sheets:** `sheet --pairs D-Q4L,D-HM4k`, a new salt, the keys outside the repository. Two sheets of 93 rows (the 8 calibration pairs among them); `parts --amended`, four parts a sheet, eight readers.
- **Eligible:** Q4L 42 briefs (b16 and b31 lack a piece), HM4k 43 (b36). Both have 40 or more, so both are read.
- **`PACKET.json`**, committed before any reading: `SHEET-1.jsonl` `1b3421c2…`, `SHEET-2.jsonl` `399485d2…`, the key `53f2ac2b…`, Welt's 24 rows `fe7b276c…`.
- **To read:** eight fresh Claude readers, one part each, each kept to its own folder. Ballots sealed on main before the key.

## The read, 6 December: Q4L and HM4k (the Claude family)

**Neither is better. Qwen stays his writer.** Eight fresh Claude readers each stayed in their own folder (checked from their tool calls). The 186 ballots were sealed on main (#232) before the key was applied. Calibration: 6 of 8, the least that passes. The result is in `LADDER.json`.

| Arm | Eligible | Named alone: X / D | Lead (band 8) | Invented (D: 12.4%) | Keeps 1831 (D: 58.2%) | Better |
|---|---|---|---|---|---|---|
| **Q4L** | 42 | **25 / 0** | **+25** | **26.2%** | **27.4%** | no |
| HM4k | 43 | 10 / 2 | +8 | **36.0%** | **34.9%** | no |

Bold in the last two columns: outside the allowance, which is D's share plus 5 points for invention and minus 10 points for keeping his positions.

- **Q4L argues new things, and gets there by leaving him.** Readers named it alone on 25 of 42 briefs, and Qwen on none: the largest lead any arm has had. But 68 of its 84 showings revise a position of his and 12 defend one, against 85 and 74 of D's 170. It rests a claim on a made-up premise in a quarter of its showings. It is a livelier thinker and a less faithful Hegel.
- **Twice the thinking did not mend HM.** HM4k's lead is the band, not above it. It invents more than HM did on 4 December (36% against 25%). HM4k's guard, D4k, is not needed.
- **D read by other readers moved.** The same D replies stood at 6.9% invented and 54.8% kept on 4 December, and at 12.4% and 58.2% here. The rule compares each arm with D in its own sheets.
- **Q4M stays reported, not read.**

What follows, by the rule: no stronger base is on the ladder. Qwen stays his writer, and the lever is the adapters (ladder 3) and how he is asked (ladder 1). A second family cannot make either arm better: "better" needs every family that passed the calibration.

## Q4LI, DI and DI2: one block of instructions, declared 9 December before any of them runs

Welt, 9 December, in the PC session, relayed by the PC seat: "use instructions for another training run for qwen 4, until the 27b dense qwen 4 appears." The cloud reads it as how Qwen4 is asked, not as a training run (`DECISIONS.md` 86). Q4L argued new things and got there by leaving him: named alone on 25 of 42 briefs, but resting on a made-up premise in 26% of its showings and keeping his 1831 positions in 27%. The question now is narrow. Told plainly to keep to the facts and to his positions, does it still lead, and does it stay with him?

- **The block** (`pc/exports/writer-ladder-20261129/BLOCK-W43.md`, `4d1fbdf6…`) goes at the end of the system message, after "This call". Nothing else in any request changes:

  > ## Facts and positions
  >
  > - Use only the facts this call gives you. Invent no event, person, place, date, figure or quotation that it does not give.
  > - Argue from the positions you held in 1831. Where the present tests one, show how it meets the test; do not give it up to agree with the age.

- **The arms**, made with `tools/ceiling.py rearm --folder pc/exports/ceiling-20261124 --from D --append-system pc/exports/writer-ladder-20261129/BLOCK-W43.md`, in `pc/exports/writer-ladder-20261129/`:

| Arm | What | Made with | Requests | Needs |
|---|---|---|---|---|
| DI | D with the block: Qwen as live, thinking 2,048 | `--arm DI --keep-budget` | `REQUESTS-ladder-DI.jsonl` (`e4ea6fa7…`) | nothing: the live server, by day |
| DI2 | DI with each seed plus one: the band | `--arm DI2 --keep-budget --seed-offset 1` | `REQUESTS-ladder-DI2.jsonl` (`6975db26…`) | the same |
| Q4LI | Q4L with the block: Qwen4, thinking at low | `--arm Q4LI --template '{"enable_thinking": true, "reasoning_effort": "low"}'` | `REQUESTS-ladder-Q4LI.jsonl` (`ffbfcb5b…`) | the swap and the sealed box, as Q4L; a swap night takes Welt's yes |

  Each file is D's 44 requests with the block added. DI differs from D, DI2 from D2, and Q4LI from Q4L in the system message's end and the arm's name alone; the cloud checked this byte for byte.

- **Two reads, by the rule unchanged:** a lead of at least 8 above the band; invented premises at most the base's share plus 5 points; his 1831 positions kept at least the base's share minus 10; 40 eligible briefs. An arm with more than four replies cut off is reported, not read.
  1. **Q4LI against DI,** the band DI2 against DI, measured in the same sheets. Is Qwen4 asked with the block a better writer of his than Qwen asked with the same block?
  2. **DI against D,** with the same band. Does the block make Qwen a better writer of his? D is the read of 4 December, byte for byte, as on 6 December.
- **The sheets:** in `pc/exports/writer-ladder-read-<date>/`, `sheet --pairs DI-DI2,DI-Q4LI,D-DI` (with only the arms that ran), a new salt, the keys outside the repository, the 8 calibration pairs; `parts --amended`; fresh Claude readers, one part each, each kept to its own folder; `PACKET.json` committed before any reading; ballots sealed on main before the key. Read 1: `ladder --base DI --band-arm DI2`. Read 2: `ladder --base D --band <read 1's band>`.
- **What follows:**
  - Q4LI better than DI: Qwen4 with the block is the strongest case yet against Qwen as his writer. The second family reads the same sheets, since "better" needs every family. A fork night follows only on Welt's word.
  - DI better than D: the block becomes a candidate for his live writing calls (ladder 1, beside `HEGEL_WRITE_SOUL_FILE`), on Welt's word.
  - Neither: the block does not change what Qwen or Qwen4 makes of him. Qwen stays his writer, and the adapters (Training 5) are the lever.
- **Nothing is trained.** The block is an instruction for inference. The replies are evaluation material and never training data.

## Q4LI, DI and DI2, packed 9 December before any reading

Everything is in `pc/exports/writer-ladder-read-20261209/`.

- **What ran.** DI and DI2 by day on 9 December, on the live server, 44 of 44 each. Q4LI that evening, 21:05 to 21:17 Berlin, in the sealed box as Q4L: 44 of 44, none cut off. His server came back with its pin.
- **D is the 4 December read's D,** byte for byte: its three `REPLIES-ceiling-*.jsonl`, with the same `BRIEFS.json`, `TEXTS.json` and `CONTROLS.jsonl`.
- **The sheets:** `sheet --pairs DI-DI2,DI-Q4LI,D-DI`, a new salt, the keys outside the repository. Two sheets of 140 rows, with the 8 calibration pairs among them. `parts --amended` makes six parts a sheet, for twelve readers.
- **Eligible:** every arm has a piece on all 44 briefs, and no pair lacks one.
- **`PACKET.json`**, committed before any reading:
  - `SHEET-1.jsonl` `d12159de…`
  - `SHEET-2.jsonl` `5a0c582c…`
  - the key `9f3634e7…`
  - Welt's 24 rows `0cc05406…`
- **To read:** twelve fresh Claude readers, one part each, each kept to its own folder. The ballots are sealed on main before the key. Then read 1, `ladder --base DI --band-arm DI2`, and read 2, `ladder --base D --band <read 1's band>`.

## The read, 9 December: Q4LI, DI and DI2 (the Claude family)

**Neither is better. The block does not make Qwen4 or Qwen a better writer of him. Qwen stays his writer, and the adapters (Training 5) are the lever.**

- **The readers.** Twelve fresh Claude readers read one part each. From their tool calls, none read anything outside its own folder. Nine wrote a helper script into the folder above. Two pairs of them used the same name (`mk9.py`, `mk93.py`), but each output's claims match only its own reader's commands.
- **The seal.** 280 ballots were sealed on main (#244) before the key was applied.
- **Calibration:** 7 of 8, a pass.
- **The band:** DI2 over DI 5, DI over DI2 5. The band is 5, so a candidate needs a lead of at least 13.
- **The results:** `LADDER-1.json` (read 1) and `LADDER-2.json` (read 2).

| Read | Arm against base | Eligible | Named alone: arm / base | Lead (band 5) | Invented (base) | Keeps 1831 (base) | Better |
|---|---|---|---|---|---|---|---|
| 1 | **Q4LI** against DI | 44 | **23 / 0** | **+23** | **44.3%** (6.4%) | **47.7%** (68.6%) | no |
| 2 | **DI** against D | 44 | 3 / 5 | **−2** | 6.4% (12.5%) | 68.6% (67.0%) | no |

Bold in the invented and kept columns: outside the allowance, the base's share plus 5 points for invention and minus 10 points for keeping his positions. Bold in the lead column: an arm's own result, whether it clears the band or not.

- **The block does not hold Qwen4.** Q4LI still argues new things: readers named it alone on 23 briefs, and DI on none. But it rests a claim on a made-up premise in 39 of its 88 showings, and it revises his positions far more often than it defends them (72 against 14). Told plainly to invent nothing and keep his 1831 positions, it still leaves him. Its read stands as Q4L's did on 6 December.
- **The block makes Qwen careful, not new.** DI invents half as often as D in the same sheets (6.4% against 12.5%) and keeps his positions as often. It does not argue more: readers named D alone more often than DI. A lower rate of invention is not one of the rule's measures. It is a note, not a result.
- **A second family cannot change either read:** "better" needs every family that passes the calibration.

What follows, by the rule: Qwen stays his writer as he is asked now. The block is not a candidate for his live writing calls. The lever is Training 5's adapter, read on its own bars.

## Ladder 1.3: the fuller instructions for his writing calls only

Built: `HEGEL_WRITE_SOUL_FILE` (`world/config.py`, `world/engine.py`, `tests/test_write_soul.py`). Set to `mind/soul.md`, his writing calls are given the fuller instructions in place of his live ones, and his decisions keep theirs. Unset, nothing changes. It is the other half of the ceiling test's arm C; with thinking on (1.1) the writing call is D's, without the text. It goes on only on Welt's word (`pc/LOCAL-MIND.md`, decision 5).

## Ladder 3.2: his public pen, the corpus checked

The source is the same public-domain edition the shelf already draws on: the Werke of the Verein von Freunden, **Vermischte Schriften**, volume 1 (1834, Bd. 16, archive.org `georgwilhelmfrie16hege`, the scan the shelf's Gita review and Gymnasial-Reden come from) and volume 2 (1835, Bd. 17, archive.org `bub_gb_r1IYzeQ8ka4C`, a Google scan). Hegel died in 1831; the editors died in the 19th century; the books are of 1834-35. Read from their tables of contents:

| Piece | Where | Pages | Words, about |
|---|---|---:|---:|
| Beurtheilung der Verhandlungen der württembergischen Landstände (1817) | Bd. 16, 219-360 | 141 | 45,000 |
| Recension: Humboldt on the Bhagavad-Gita (1827) | Bd. 16, 361-435 | 74 | 21,500 (on the shelf, cleaned) |
| Über Solger's nachgelassene Schriften (1828) | Bd. 16, 436-506 | 70 | 22,000 |
| Über Jacobi's Werke, Bd. 3 (1817) | Bd. 16, 203-218 | 15 | 5,000 |
| Über Hamann's Schriften (1828) | Bd. 17, 38-111 | 73 | 23,000 |
| Recensions: Göschel; the five critics of the Encyclopaedia; Ohlert; Görres (1829-31) | Bd. 17, 112-279 | 167 | 50,000 |
| Über die englische Reformbill (1831) | Bd. 17, 425-472 | 47 | 15,000 |
| Wer denkt abstrakt?; Maximen; Über die Bekehrten; Wallenstein | Bd. 17, 393-424 | 31 | 9,000 |
| Fünf Gymnasial-Reden (1809-1815) | Bd. 16, 133-202 | 69 | 18,000 (on the shelf, cleaned) |
| Gutachten on teaching philosophy (1812-1822) | Bd. 17, 333-392 | 59 | 18,000 |

**About 225,000 words before cleaning,** twice Training 4's 113,000. The page counts are from the tables of contents, the words estimated at 320 a page.

- **The scans are Fraktur with heavy OCR damage,** both about the same: on a rough count, 71% and 69% of tokens are clean words. The shelf's cleaner (`tools/corpus.py`) and its known-word filter, which already made the Gita review and the Gymnasial-Reden usable from Bd. 16, would drop the worst passages. Expect to lose a third or more. Whether the rest is clean enough to train on is the first thing to measure.
- **No better public-domain edition** of Bd. 17 was found on archive.org. Later editions (Lasson 1913, the 1927 Jubiläumsausgabe, the 1970s Werke) fail the shelf's rule: an editor who died within 70 years, or a date after 1929.
- **Kept out:** the Latin speeches; the Jena essays of the Kritisches Journal (Bd. 16, 1-132), which argue with Schelling's circle, not with an occasion of his day; the letters at the end of Bd. 17, which Training 4 already has from Karl Hegel's edition.
- **The essays go in German and are shown translated,** as the letters are: the card in English, his passage in German as the target, his English through stage 2's fixed translation for any reading.
- **The data rule holds:** his own words are the targets; the cards are the local model's under fixed instructions.
- **Overlap with his shelf:** the Gita review and the Gymnasial-Reden are passages he reads in his world. Training on them is allowed (his own words, not evaluation material). The evaluation must then use briefs that touch neither.
- **Next, on Welt's word (decision 4):** clean and count with `tools/corpus.py`, by the cloud, nothing trained.

### Cleaned and counted, 29 November (decision 74)

Both volumes were read afresh with Tesseract and UB Mannheim's Fraktur model (`tools/ocr.py`); archive.org's own text was not used. `tools/corpus.py` cleaned each piece. Taken out:

- the headings, the running heads and the sheet signatures ("Vermischte Schriften. 21");
- the Google watermark;
- his footnotes;
- the addresses and closings of the official letters;
- the editor's notes.

Then each passage was judged as one of his books is: spoiled words mended, and the passage dropped if damaged or naming something after 1831. Counts are in `mind/essays/COUNTS.json`. Make them again with `python3 tools/corpus.py --essays`.

| Piece | id | Words cleaned | Kept | Passages dropped |
|---|---|---:|---:|---:|
| Beurtheilung der Verhandlungen der württembergischen Landstände (1817) | `wuerttemberg` | 38,714 | 38,409 | 5 of 406 |
| Über Solger's nachgelassene Schriften (1828) | `solger` | 20,522 | 20,482 | 2 of 209 |
| Über Jacobi's Werke, Bd. 3 (1817) | `jacobi` | 9,863 | 9,863 | 0 of 97 |
| Über Hamann's Schriften (1828) | `hamann` | 20,804 | 20,568 | 4 of 210 |
| Über Göschel's Aphorismen (1829) | `goeschel` | 11,144 | 11,144 | 0 of 112 |
| Recension: the critics of the Encyclopaedia (1829) | `kritiker` | 23,157 | 23,020 | 2 of 231 |
| Über Ohlert's Idealrealismus (1831) | `ohlert` | 5,740 | 5,715 | 1 of 57 |
| Über Görres (1831) | `goerres` | 7,962 | 7,962 | 0 of 84 |
| Gutachten: to Niethammer 1812, to Raumer 1816, to the Ministry 1823, on a critical journal | `gutachten` | 15,071 | 15,071 | 0 of 156 |
| Maximen; Wer denkt abstrakt?; Lessing; Wallenstein; Die Bekehrten | `aufsaetze` | 8,363 | 8,220 | 1 of 79 |
| Über die englische Reformbill (1831) | `reformbill` | 12,780 | 12,603 | 2 of 139 |
| **Held for 3.2** | | **174,120** | **173,057** | **17 of 1,780** |
| Humboldt on the Bhagavad-Gita; the Gymnasial-Reden (on his shelf already) | `gita`, `reden` | 39,673 | | |

**About 212,700 words in all,** close to the 225,000 estimated and almost twice Training 4's 113,000.

- **The fresh reading is far cleaner than feared.** About 1% of passages fell to the known-word filter, not the third expected. Most of the estimate's damage was in archive.org's text, not the scans. A sample read by eye is clean German, with spellings of 1835 ("seyn", "Theil").
- **Where they live:** the eleven pieces are in `mind/essays/`, marked `held="3.2"` in `tools/corpus.py`. They are not in the index he reads from, and not in `kept_works()`, so no training corpus takes them (tests in `tests/test_shelf.py` and `tests/test_train_data.py`). Moving them takes a decision.
- **One correction to the table above:** the Jacobi review of 1817 (Bd. 3) is in Bd. 17, pp. 3-37, not in Bd. 16. Bd. 16, pp. 203-218, holds a different, earlier piece: the 1813 review of Jacobi's Werke, Bd. 1, with a Christian-religious frame unlike his. Its authorship is in doubt, and it is left out.
- **Also left out:** the preface to Hinrichs' philosophy of religion (1822, Bd. 17, pp. 280-306), which the plan did not name; it is a candidate if wanted. The Bamberg newspaper is not in this edition.

Evaluation only. Nothing here is training data until a training run is declared.
