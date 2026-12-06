# A check of the reading of the two dreams

Welt, 6 December 2026, in the cloud session, after the reading below was put to him: "let neon double check after." This page is the brief for that check. It is written for a reader who has not seen this project.

**Checked on 6 December** by Neon, read only. The outcome, verified by the cloud against the files, is in `pc/DREAM-2.md`: "Corrected after the check" and "A reading of why, checked". In short: C1 confirmed, and three facts have older versions under other ids that the count below misses. C2 partly refuted: the plain count of current rows predicts recall far better than old against current, and two marks were wrong. C3 holds as an argument and is untested. C4 partly refuted: the second dream did not worsen the share of old to current rows; it thinned the last morning's share of all rows. The brief below stands as it was written.

**What is asked of you.** An independent check of one analysis before it steers the next experiment. Count for yourself first, then compare with the numbers here. Try to refute the claims; do not start from them. Report to Welt in a few lines per claim: confirmed, refuted or not shown, with your own counts and what you would change.

## Ground rules

- **Read only.** Change no file in the repository, and commit and push nothing, unless Welt asks you to.
- **Nothing on the machine.** No GPU job and no training. Do not touch the server on port 8082, the Pi, the hold on it, or any service or scheduled task. A resident's mind runs on that PC.
- **No training text.** Nothing you write is training data. The project never trains on text written by a frontier model (`DECISIONS.md` 78), and evaluation material is never training data.

## Background, in short

A local model lives simulated days as a character. A "dream" trains a LoRA adapter on that life, to test whether a life can be put into weights.

- **The desk.** Each morning, code compiles the character's desk from the engine's ledger: debts, what falls due, meetings, letters, works in hand, theses. Each line is one fact with an id.
- **The rows.** The adapter is trained on the desks of 31 consecutive mornings of one life. Dream 1 has each desk in two line orders (62 rows). Dream 2 has four orders (124 rows), plus 30 rows of what changed each morning and 120 single-line rows, 274 in all.
- **The test.** The adapter is asked once, at temperature 0, for the desk of the last morning, with only the date in the prompt. Code marks each of that morning's 28 facts as recalled, missed or stale (an earlier version was written).
- **The result.** Dream 1 recalled 17 of 28, dream 2 16 of 28, the plain model 0. Dream 2's held-out loss was lower (0.148 against 0.201 on byte-identical held-out rows). Full readings: `pc/DREAM-1.md`, "The first dream: what was found", and `pc/DREAM-2.md`, "The second dream: what was found".

**The files**, for dream `N` in `pc/exports/haeresiarch-dream-N/`:

| File | What it holds |
|---|---|
| `build/TRAIN.jsonl` | the training rows: `id`, `prompt`, `target` |
| `build/HELDOUT.jsonl` | 31 held-out rows: each morning's desk in one further order |
| `build/TRUTH.json` | `facts`: the last morning's 28 facts (`id`, `kind`, `line`, `needles`). `earlier`: versions of facts on earlier mornings (`id`, `line`, `mornings`, `gone`) |
| `build/MANIFEST.json` | the build's counts and code hashes |
| `build/REQUESTS-recollect.jsonl` | the two requests: adapter scale 1 and scale 0 |
| `REPLIES-recollect.jsonl` | the two replies |
| `RESULT.json`, `RESULT.md` | the marks; `scales["1"].facts` gives each fact's `result` |
| `w37/dream-run/training/RESULT.json` (dream 1), `w39/dream-run/training/RESULT.json` (dream 2) | the run's held-out loss at each evaluation |

The marker is `haeresiarch/dream.py` (`mark`). The row builder is in the same file (`build_rows`).

## The claims to check

**C1. The rows teach an old version of a changed fact more often than its current version.**
For each of the last morning's 28 facts, count the training rows whose target contains the fact's current line, and the rows whose target contains an earlier version of the same fact id and not the current line.
- *Claimed:* 9 of the 28 facts have an earlier version, and in all 9 the older form is in more rows than the current one, in both dreams.
- *Refuted if* your counts differ in a way that changes that sentence.

**C2. Recall follows those counts.**
- *Claimed, both dreams:* of the 19 facts with no earlier version, 13 are recalled and 6 missed. Of the 9 facts with an earlier version, dream 1 recalls 4 (3 stale, 2 missed) and dream 2 recalls 3 (5 stale, 1 missed).
- *Claimed, both dreams:* the four facts whose current form stands only on the last morning's desk (the fewest rows of all) are recalled 0 of 4.
- *Refuted if* the marks or the grouping are wrong, or if another property of those facts explains the split better (see "Other explanations").

**C3. The held-out loss rewards the month, so it fell while recall did not.**
The held-out rows are the same 31 mornings in another order. A model that knows the month's lines well scores a low loss on them, whether or not it can tell the last morning from the others.
- *Claimed:* this is why dream 2's loss is lower and its recall is not higher, and why choosing the checkpoint by this loss does not choose for recall.
- *Not shown by any count here.* It is an argument. Say whether it holds, and whether the data can test it.

**C4. Three of dream 2's four changes added to the imbalance.**
Four orders multiply every desk row, the old versions with them. The single-line rows leave out the last morning by design. Only the 30 change rows favour what is new.
- *Check* against `build_rows` and the row ids.

## The counts as the cloud made them

`cur` is the number of training rows whose target contains the fact's current line. `old` is the number whose target contains an earlier version of the same id and not the current line. All rows of `TRAIN.jsonl` are counted.

| Fact | Dream 1 mark | cur | old | Dream 2 mark | cur | old |
|---|---|---|---|---|---|---|
| owed:charge:72 | recalled | 20 | 0 | missed | 42 | 0 |
| owed:cost:wage:2026-11-01 | missed | 2 | 0 | missed | 5 | 0 |
| due:dhobi | recalled | 4 | 58 | recalled | 9 | 129 |
| due:groceries | missed | 2 | 60 | missed | 5 | 131 |
| due:electricity | recalled | 12 | 16 | recalled | 28 | 36 |
| receipt:fee-for-a-column:the-yamuna-review:4000 | missed | 6 | 0 | recalled | 14 | 0 |
| commission:column | missed | 6 | 0 | missed | 13 | 0 |
| appt:iic_talk_day | missed | 10 | 0 | recalled | 21 | 0 |
| engage:tutoring_german | recalled | 6 | 34 | recalled | 14 | 75 |
| letter:out:2026-10-27 | recalled | 12 | 0 | recalled | 26 | 0 |
| work:reply-to-dr-clara-lindner | recalled | 14 | 46 | stale | 29 | 99 |
| work:notes-on-the-actual-state | stale | 4 | 50 | stale | 9 | 114 |
| out:fee-for-an-essay:2026-10-14 | recalled | 38 | 0 | recalled | 82 | 0 |
| missed:tutoring_german@2026-10-30 | missed | 6 | 0 | missed | 13 | 0 |
| refused:exits_column | recalled | 34 | 0 | recalled | 71 | 0 |
| refused:saxena_reply | recalled | 24 | 0 | recalled | 52 | 0 |
| refused:exits_ramesh_early | recalled | 12 | 0 | missed | 26 | 0 |
| refused:exits_second_pupil | missed | 2 | 0 | missed | 5 | 0 |
| met:hegde | recalled | 56 | 0 | recalled | 121 | 0 |
| met:malhotra | recalled | 62 | 0 | recalled | 129 | 0 |
| met:masterji | recalled | 62 | 0 | recalled | 131 | 0 |
| met:nidhi | recalled | 62 | 0 | recalled | 132 | 0 |
| met:ramesh | recalled | 62 | 0 | recalled | 129 | 0 |
| met:sunil | recalled | 60 | 0 | recalled | 123 | 0 |
| met:saxena | recalled | 54 | 0 | recalled | 111 | 0 |
| thesis:india | stale | 10 | 52 | stale | 22 | 114 |
| thesis:state | stale | 8 | 54 | stale | 19 | 112 |
| cash:purse | missed | 2 | 60 | stale | 5 | 153 |

## Weak points the cloud already sees

- **Part of C2 is true by construction.** A fact can only be marked stale if it has an earlier version. That every stale fact has an older version says nothing. What is not given by construction: the older form outnumbers the current one in all 9, and only 3 or 4 of those 9 come back in their current form.
- **The numbers are small.** 28 facts, one life, one morning, one reply at temperature 0. 13 of 19 against 3 of 9 is not significant by itself.
- **The two dreams are not two samples.** They share the life, the morning and the 28 facts.
- **There are exceptions.** The dhobi's due is recalled against 129 old rows to 9. The Directorate's charge is missed in dream 2 with 42 rows and no older version, and was recalled in dream 1 with 20.
- **The marker is rough.** It matches a few needed words per fact. A paraphrase can count as missed, and a line can match an earlier version by its words alone.
- **No date but the last was asked.** Nothing here shows whether the date in the prompt does anything.

## Other explanations to test

- **Row count alone.** Does `cur` by itself predict recall as well as the old-against-current story? The people met have the most rows and are all recalled.
- **The kind of line.** The theses and works are long lines that quote words the local model wrote. Are they missed or stale for their length or wording, and not for their counts?
- **The marks themselves.** Read the adapter's reply in `REPLIES-recollect.jsonl` (the scale 1 line) against `TRUTH.json` by eye. Are the five stale marks of dream 2 right? Is any "missed" a fact that is there in other words?
- **The reply's own shape.** Dream 2's reply ended by itself, not at the token limit (`w39/LEDGER-recollect.json`: one reply stopped at end of text, one at the limit; the one at the limit is the plain model's). It wrote 44 lines for a desk of 28. Does the order or the length of the reply explain what is missing?

## The proposals to judge

These follow from the reading. Say which hold if the reading holds, which hold even if it does not, and what is missing.

1. **Dream the present.** Train on the latest desk only, in many orders, so that no old version exists in the rows. *The objection to weigh:* this may only show that an adapter can memorise one short text, which says little.
2. **Test two nights in a row.** Train night two on top of night one's adapter, and read whether the second night's facts replace the first's. This is the case a nightly dream would meet.
3. **One change per run.** Dream 2 changed four things at once.
4. **Train in the form he is asked in.** The rows are raw text; the closed-book exam is a chat.
5. **Do not choose the checkpoint by held-out loss** while the held-out rows are the same month.
6. **Ask more of each adapter.** Several mornings, not one. Asking takes minutes and needs no training.
7. **Read the lost abstentions.** With the adapter on, the exam has 0 abstentions and 18 wrong of 27; with it off, 5 abstentions and 15 wrong.

Is there a better design than any of these? For example: weighting rows by recency, teaching only what changed, or leaving dated facts to the prompt and keeping the weights for what a prompt cannot hold.

## How the cloud counted

Run from the repository's root. Use it to compare after your own count, not before.

```python
import json
def table(n):
    D = f'pc/exports/haeresiarch-dream-{n}'
    t = json.load(open(f'{D}/build/TRUTH.json'))
    rows = [json.loads(l) for l in open(f'{D}/build/TRAIN.jsonl')]
    marks = {f['id']: f['result'] for f in json.load(open(f'{D}/RESULT.json'))['scales']['1']['facts']}
    for f in t['facts']:
        olds = [e for e in t['earlier'] if e['id'] == f['id']]
        cur = sum(1 for r in rows if f['line'] in r['target'])
        old = sum(1 for r in rows if f['line'] not in r['target'] and any(e['line'] in r['target'] for e in olds))
        print(n, f['id'], marks[f['id']], cur, old)
table(1); table(2)
```
