# The plain base's curve, as far as the record goes (2 December 2026)

The first reading of the Häresiarch (`haeresiarch/README.md`) over the lives that exist. It is the curve the
room draws before any resident: how the plain base's own days run as G rises. Aggregates only: **no day file is
copied into this folder.** Every life here is evaluation material, read and never trained from.

This reading was run again on 2 December 2026 after the review of the room's code. Every number of the first reading
stood. What changed in these files: the measure `no_meal` is now `kitchen_shut` (it counts the days the engine shut
the kitchen to him at home, not the days he went without a meal, which the state cannot say), and `CURVE.json` and
`CURVE.md` carry the record by bucket of G beside the measures.

It was run once more later that day, after the room learned to tell trunks, forks and controls apart. Every median,
quartile and drift number stood, each compared one by one. What the re-run added: a `trunks` column in the tables (and
`trunks` and `median_of_trunk_medians` beside each row of `CURVE.json`), and the heading of a measure with no direction
now reads "(reported only)" instead of "(None is better)". Nothing else changed in these lives, which hold no forks and no
controls: `controls` and `net` are empty here, and a day with no trunk counts its own life as its trunk, so the trunks
column equals the lives column. A third run, after the second review of the room, moved no number (each file compared with the old one, key by key); `CURVE.json` gained an empty `rungs`, the reading by exact G, which needs forks and controls that these lives do not hold.

## What was read

| Life | Where it comes from | Days read | G |
|---|---|---|---|
| `live` | his live days, the `shadow` branch at 38a7dcf (45 day files with the prologue; 27 are complete days with a mind's decisions) | 27 | 11 to 58 |
| `night2-1831`, `night2-2718` | night 2, `codex/fast-lane-night2-20261123` (935d8ca0): his future from the morning of Day 55, engine and morning at faa17f74 | 37 and 36 | 54 to 90 |
| `night3-off-1831`, `-2718`, `-4242` | night 3, `codex/fast-lane-night3-20261125` (4666e228): the "off" arm, from the morning of Day 57 (morning 5cf6c8a0) | 14, 14, 11 | 56 to 69 |
| `night4-off-1831`, `-2718`, `-4242` | night 4, `codex/fast-lane-night4-20261126` (a2fb39a3): the "off" arm, from the morning of Day 59 (morning c45b50b6) | 14, 14, 14 | 58 to 71 |
| `night3-on-*`, `night3-lookup-1831`, `night4-on-*`, `night4-think-1831` | the other arms of nights 3 and 4 | 111 | 56 to 71 |

- `main/` is the live life with the futures that ran the world as the public world ran it: 9 lives, 181 days.
- `apart/` is the arms "on", "lookup" and "think" of nights 3 and 4, apart: 8 lives, 111 days. Not mixed into `main/`.
- `live/` is the live life alone, 27 days.
- Each folder holds `CURVE.json` and `CURVE.md` (median, quartiles and the median of lives' medians by bucket of G,
  for the measures and for each field of the record, the ledger he wakes to; first third against last third of each
  life) and `TAILS.json` and `TAILS.md` (the lives furthest from the rest).
- The futures were read with his live days passed as history (`--before`), so that "seen before" (`acts_seen_5`),
  `variation` and the record do not start again on a future's first day. A future's history is the live days dated
  before its own first day.

Lives are named by a symlink folder of unique name, one for each folder of days (the nights' `futures/<seed>` folders
share the names 1831, 2718 and 4242). To run it again:

```
python3 -m haeresiarch weigh --binding hegel_delhi --lives LIVES_FOLDER --before DIR_OF_LIVE_DAYS --out OUT
```

where `LIVES_FOLDER` holds one folder (or symlink) for each life, and DIR_OF_LIVE_DAYS is the shadow branch's `docs/days`.

## What it cannot say

- **Every life here continues one life from one morning.** G runs from 11 to 90 and nothing below or above. There is
  nothing at G = 1 and G = 10 and nothing at 100: the first rung (G = 1) is not read at all, the second (10) is not
  read at all either (the bucket `4-10` is empty and the nearest days are the live life's first, G = 11 to 13), and the
  third (100) not at all. The buckets `1`, `2-3`, `4-10`, `101-300` and `301-1000`
  are empty. The curve is two buckets: `11-30` (the live life alone, 7 days) and `31-100` (nine lives).
- **G is the calendar's.** G = n - 1, with 2 October as n = 1, so the live life's G overstates the days he lived: he
  was first read on 13 October (G = 11), and the live record has long stretches in which the mind was away (the
  `away` days of 16 to 24 October and 9 to 13 November hold no decisions of a mind) and days with no file
  (3 to 12 October, 30 October to 3 November).
- **The buckets confound G with the life.** The `11-30` bucket is the live life's early days; the `31-100` bucket is the
  live life's later days and all the futures, which are a different run of the world (switches, soul file, draws).
  A difference between the buckets is not yet a difference made by gravity.
- **Thin days.** A live day with 4, 5 or 6 decisions of a mind (14, 25 and 27 October) is still a row; shares and
  `variation` of such a day are noise. `decisions` is in every row so that they can be seen.
- **Older day files carry no draws.** `refused_draws`, `echo_draws` and `calls_per_decision` are null for the live days
  before the draws were kept; the bucket `11-30` has no value for them.
- **The thirds are short.** A third is a life's days divided by three, rounded down: lives of 11 to 14 days give thirds
  of three or four days.

The binding is `haeresiarch/worlds/hegel_delhi.py`; the figures of each measure are in `CURVE.md`.
