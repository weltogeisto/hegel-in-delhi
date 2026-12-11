# NEEDLE: the particulars counter's qualification (11 Dec 2026, night, CPU only)

**Result: the counter fails.** Spearman rho = **−0.01** over the plan's 15 arms. The bar is 0.7. Per the plan (QUALIFICATION), the premise flag alone now guards invention. The counter stays in the guards as a reported number only, never as a gate.

The test asks whether `tools/needle.py` `particulars()` ranks earlier arms the way their recorded invented shares rank them. The 15 arms are ceiling A, A2, B, C, D, F and ladder Q5, QN, HM, MG, G4, Q4L, HM4k, DI, Q4LI. Their shares are the Claude readers' "made-up premise" flags, counted as invented over shown.

| variant | rho |
|---|---|
| **the plan's 15 arms, call + the material readers saw (declared)** | **−0.011** |
| the plan's 15, call only (the plan's literal wording) | 0.025 |
| all 19 comparable arms (adds D2, DI2, Inkling ID, IA2) | −0.070 |
| the 15, share of pieces with any particular | 0.075 |
| the 15, his books added to the reference | −0.002 |
| the 15, shares as the documents round them | 0.011 |

**Two independent checks agree.** One verifier found every share in its committed source (RESULT.json, LADDER*.json, SCORE-claude.json). It also confirmed that every replies file is the set the share was measured on. The other wrote its own script and reproduced rho exactly.

**Why it fails, found after the result and not used for it.** These are in COUNTER.json `post_hoc_by_kind` and `caveats`:
- Numbers alone rank against the shares (rho −0.32), and names alone rank with them (0.53).
- `lacking()` turns spelled-out numbers into wrong figures: "forty-two" becomes 40 and "a hundred and thirty-five thousand" becomes 100. So 100 is counted 232 times. Arm F writes its figures as words, so it gets the highest counter but has a low share.
- Possessive and quoted forms of names already in the reference ("india's") count as new names.
- The shares come from five reads with their own base rates: the same D replies scored 6.9% to 14.8%. A within-read share gives rho about 0.08, still far under the bar.

A mended counter would need a fresh qualification on arms it was not mended on.

Files: `COUNTER.json` (every number, input hash and the command), `ARMS.json`, `NAMES.txt` (3,348 names from his English passages), `PIECES.jsonl` (the particulars counted, a row a piece). Code: `tools/needle_counter.py`, `tests/test_needle_counter.py` (7 tests).
