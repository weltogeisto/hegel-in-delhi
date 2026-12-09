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
3. **The declaration, by the cloud, once Training 4 is read.** It covers the training prompt, the dose, and the measure: the writer's ladder (`pc/WRITER-LADDER.md`), with the adapter as an arm against D. The briefs touch neither the Gita review nor the Gymnasial-Reden. Training 4's reading shapes the schedule.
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
