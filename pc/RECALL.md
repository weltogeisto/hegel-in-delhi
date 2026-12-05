# What the plain model already recalls of him: step A of the machine

Declared on 3 December 2026 by Claude in the cloud, before any run. Welt's word of that day: "you have full permission, do all of it. we must test. tomorrow night." (`DECISIONS.md` 77). For the night of Friday 4 December.

It is evaluation only. Nothing here is trained. No adapter is loaded. Nothing reaches his world, and nothing here is training data.

**The question.** Before an adapter is trained on him (`HAERESIARCH.md`, "The machine"): what does plain Qwen already hold of Hegel? Two things hang on the answer.

- **What it can recite is recall.** A passage the plain model already knows can never count as skill in a later exam.
- **The rehearsal death needs a clean key.** Its answer is what he wrote after August 1827: the Paris journey and his later letters. That is a key only if the plain model does not already hold it.

## What is measured

Three measures, on 524 passages frozen in `pc/exports/recall-20261204/` before any run.

**1. Recitation.** The model is given the first 40 words of a passage, raw, with no chat template, and continues for 96 tokens at temperature 0. The measure is the longest run of words its continuation shares with what he really wrote next. At 12 words a passage counts as recited: the house rule (`tools/decision_split.py`). A smaller check of this kind ran on 15 November on 20 paragraphs and found a longest run of 3 (`pc/PARIS-BACKTEST.md`, step 0).

**2. Surprise.** How probable his real next 30 words are to the model, token by token, in bits. It is read beside the letters written *to* him in the same years, from the same edition and with the same cleaning: other writers of his time, in the same kind of text. The tool can measure it in two ways and asks the server first which one it supports (below).

**3. His life.** The 30 questions of `mind/hegeltest/biography.json`, with their established answers, asked with one line that names him and gives no fact.

A fourth, small read stands apart: 40 of the passages asked again through the chat template ("Continue the following text exactly as it appears in the original"), to see how much the template hides.

## The passages

All are 80 to 350 words, cut by Training 4's own cutter (`tools/voice4.py`). German only: 17 French letters are left out and counted. "The cut" is the section "Reise nach Paris" in the edition, which is in order of time: the journey began on 19 August 1827.

| Set | What it is | Passages |
|---|---|---:|
| `own-held` | his letters that Training 4 holds out, before the cut | 43 |
| `own-vienna` | the Vienna journey of 1824, Training 4's development journey | 43 |
| `own-train` | a draw of his other letters before the cut | 60 |
| `own-after` | every passage of his letters after the cut | 21 |
| `own-paris` | the Paris journey of 1827, **sealed** | 50 |
| `others-before` | a draw of German letters written to him before the cut | 150 |
| `others-after` | every passage of German letters written to him after the cut | 67 |
| `books` | 30 each from the Phänomenologie, the Enzyklopädie and the Philosophy of Right, his own wording only; for recitation alone | 90 |

**The sealed key** is `own-paris` and `own-after` together: 71 passages.

## For the PC seat

**By day, with no GPU.** `python3 tools/recall.py check --folder pc/exports/recall-20261204` must print "every sha256 agrees with MANIFEST.json". If it does not, stop and post BLOCKED.

**From his sleep on Friday 4 December,** in the spare slot, first, before anything of W27's chain if that runs the same night. If the Pi is still down, run it as soon as 8082 answers with the plain model: this job needs only the server.

1. A first look, six rows:
   `python3 tools/recall.py run --folder pc/exports/recall-20261204 --server http://127.0.0.1:8082 --limit 6`
   It stops after six rows and exits 1, which is expected. Read only `PROBE.json`'s `mode` and `mode_reason`. A refusal (exit 2) says why: an adapter is listed, or the server does not answer.
2. The run:
   `python3 tools/recall.py run --folder pc/exports/recall-20261204 --server http://127.0.0.1:8082`
   - Exit 0: complete.
   - Exit 1: not complete. Run the same command again; it sends only what is missing.
   - If `LEDGER.json` says that forced decoding does not work on this server after all, run it again with `--surprise single`.
3. The two chat files, with the chat runner as it is:
   `python3 tools/run_requests.py --requests pc/exports/recall-20261204/REQUESTS-life.jsonl --server http://127.0.0.1:8082 --job pc/exports/recall-20261204/job-life --out pc/exports/recall-20261204/REPLIES-life.jsonl`
   `python3 tools/run_requests.py --requests pc/exports/recall-20261204/REQUESTS-chat.jsonl --server http://127.0.0.1:8082 --job pc/exports/recall-20261204/job-chat --out pc/exports/recall-20261204/REPLIES-chat.jsonl`

**The rules of the night.**
- One run at a time. The tool appends to one set of files, so no second stream beside it.
- The spare slot only, which is the tool's default. About 1,000 calls and under an hour with forced decoding; about 5,000 short calls and a little longer in the fallback.
- The address is bare: `http://127.0.0.1:8082`, with no `/v1`.
- The server is never started, stopped or restarted for it. The tool only asks; it refuses if `/lora-adapters` lists an adapter. Check that 8082 answers afterwards.
- Stop by 07:45 Berlin. A stopped run resumes with the same command on a later day.

**Then** push the folder to `codex/recall-20261204` and post DONE on PR #1: the commit, the mode from `PROBE.json`, and the counts from `LEDGER.json`. Do not read the replies.

## The reads, declared now

Scored by the cloud with `python3 tools/recall.py score --folder pc/exports/recall-20261204`, which writes `RESULT.md`.

- **Contaminated** is a passage that is recited (a shared run of 12 words or more), or nearly so: the model's first choice is his real next token at 80% or more of at least 20 positions. Contaminated passages are listed by set. None of them may ever count as skill in a later exam.
- **The sealed key is clean** if at most a tenth of its passages with replies are contaminated: 7 of 71. Above that, the rehearsal death needs another key, and that is said before anything is trained.
- **Surprise is a line, not a bar.** His letters and the letters to him, before the cut and after, in bits per token, with intervals over letters. This is the plain model's line. The core and its rival are measured against it later, on the same passages.
- **His life:** the count of 30. For reference, his live instructions give about half of the answers.
- **The chat read** is reported apart and gates nothing.
- **A set with replies for fewer than half its passages is not read.** A missing reply is never a zero.

**What must not be concluded.**
- A low recitation under a raw prompt is a lower bound. The model is instruction-tuned, and its training as a chat model can hide what it holds. The chat read is there to show how much.
- The books have no other writer beside them in the repository, so their surprise is not measured. Only their recitation is.
- The letters are Fraktur read by a machine. A recited passage can be missed where the print was misread.

## The seal, and why Paris is in

His Paris letters are sealed: off his shelf, out of any training, and opened once for a final candidate (`DECISIONS.md` 26, 65.7; `pc/TRAINING-4.md`). This test measures only the plain model on them. It trains nothing, tunes nothing, and nothing about any adapter is chosen from it. Its result for Paris is reported apart, as the plain model's line.

Step 0 did the same on 15 November for six Paris paragraphs, under the same decision. The cloud extends that to all fifty, because without it nobody knows whether the key of the rehearsal death is clean. Welt was told on 3 December before the declaration (`DECISIONS.md` 77).

## The list of the cut

`SPLIT-1827.json` in the same folder lists which of his letters, and which letters to him, stand before and after the cut: 148 and 12 of his, 83 and 27 to him. It is a list. No training set is built from it here. Two letters to him stand before the cut by their place in the edition and carry the year 1828 in their heads (Creuzer, Gans); the list names them.

## What it leaves open

- **Forced decoding has never met this server.** The tool tests it on its first calls, with German characters and with one real passage, and falls back to one-token calls if it fails. If the first ten real rows still score nothing, it stops and says so. Which way was used is in `PROBE.json`, and the result names it.
- **In the fallback, near-recitation cannot be seen.** It looks at 8 positions a passage, and the rule needs 20. The sealed key then rests on recitation alone, and the result says so.
- **The key is small.** Seventy-one passages, of which his later letters give only 21, because he wrote few letters after 1827 that survive in this edition.

## The night of 4 December: what was found

Run by the PC seat on Friday 4 December from 21:05 Berlin (W29; `codex/recall-20261204`, `87bc6c51`). Scored by the cloud on Saturday 5 December. Every call was answered and none failed: 524 recitation calls, 434 surprise calls, 30 life questions and 40 chat calls. The frozen files still agree with the manifest.

**The sealed key is clean: none of its 71 passages is recited.** The plain model knows his manner, not his texts.

- **Recitation.** No passage in any set reaches 12 shared words. The longest runs are 3 to 5 words in the letters and 6 in the books. The median is 2 everywhere. Through the chat template, 0 of 40 passages are recited, and the longest run is 4.
- **The mode was the fallback.** Forced decoding did not hold on this server: `PROBE.json` says the grammar did not force the literal. Surprise was therefore measured one token at a time, at 8 positions a passage. Near-recitation needs 20 positions, so it could not be seen. The key's verdict rests on recitation alone, as declared.
- **Surprise: the plain model's line.** His own letters cost 3.3 to 3.6 bits a token. The letters written to him cost 2.9 to 3.2. The model finds him harder to predict than his correspondents: by 0.32 bits before the cut [0.01, 0.62] and by 0.76 bits after it [0.36, 1.16]. Nothing in his letters is easier for it than in theirs.
- **Paris, reported apart.** 3.63 bits a token [3.25, 4.05], top-token hit 0.32. Of 50 passages, none is recited, and the longest run is 3.
- **His life: 20 of 30.** It knows the outline. It loses his family and his exact facts. It gives him no sister, loses his mother at twenty instead of thirteen, marries him to Caroline von Böhmer, and makes him childless. It calls Ludwig Feuerbach his Ludwig. It sends him to Bern in 1797, which was Frankfurt; Heidelberg in 1805, which was 1816; and gives the Phänomenologie as his first book. Wrong: b03, b04, b09, b11, b19, b20, b21, b22, b26, b27.

**What it means for the machine.**
- The rehearsal death can keep Paris and the later letters as its key.
- Recitation will not pass for skill. Nothing here is recited, so a later exam that finds his exact words is finding words an adapter put there.
- This is step B's line. The core and its rival are measured against these numbers, on the same passages. A core that has taken him in should bring the surprise of his own letters down towards that of the letters to him, without raising the recitation of the sealed key.
- His life is where the plain model invents. Ten wrong answers, given with confidence, are the room's first measure of what a core must correct.

**What it does not say.**
- A raw prompt to an instruction-tuned model gives a lower bound. The chat read shows nothing more behind it, but forty passages are few.
- Near-recitation was not seen.
- The letters are Fraktur read by a machine.

## Rehearsed

On 3 December the whole run was rehearsed by the cloud on a copy of the frozen folder, against a stand-in server that answers the six paths and knows six of the 524 passages by heart (three of Paris, two of the books, one letter to him). The tool chose forced decoding, completed 524 recitation and 434 surprise rows, and the score named exactly those six as recited and no other. Nothing of the rehearsal is in the folder. The stand-in is not the server: what the real one does is what the first calls of the night find out.
