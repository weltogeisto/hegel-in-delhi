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

## What Training 4's night teaches the schedule (4 December)

- **One card order a passage.** Training 4 built two rows from each passage, the card's lines in order and shuffled. So one epoch passed over each target twice. Held-out loss was best at step 100, about 1.4 passes, and rose after (Gemini 4 Neon's audit, on Welt's request). Training 5 builds one row a passage, the order drawn by the seed, and counts its epochs as passes.
- **The weights converted are the best by held-out loss,** not the last. The launcher's fix for this is reviewed (`gemini/best-checkpoint-selection-20261204`, tests pass) and waits only to be merged.
- **The double bracket `))` is kept.** It is the edition's mark, not OCR: it stands in 78 of Training 4's 1,177 targets and in 2 of his 43 Vienna passages, and the adapter writes it at that rate.
