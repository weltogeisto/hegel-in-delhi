# The Häresiarch

A room where adapters train under gravity.

**In one line: an adapter goes in, lives pass over it at rising gravity, and a number says how much weight it stands.**

The room is a device, not a model and not a world. It can be set over any simulation that keeps a ledger, and any adapter can enter it. This file is its specification. The code beside it is built to it, and a simulation joins by writing one binding.

## Five words

| Word | What it means here |
|---|---|
| **Resident** | The adapter in the room: a LoRA on a named base model, with one job (the call it serves). It is the thing that trains. The character is what it is trained towards |
| **Gravity, G** | The days of one unbroken life behind a choice. A first day is 1. A hundredth day is 100 |
| **Load** | What of that life stands in front of the mind at the choice: the lines of its record that the prompt shows. Days nobody shows it weigh nothing |
| **Standing** | A resident stands at G when, on lives it never trained on, it does its job better than the plain base does at that same G, and does no declared harm |
| **Density** | The highest G at which it stands, having stood at every G below. This is the resident's rank |

The ladder has four rungs, and a rung is a rank the resident earns:

| Rank | G | It stands with |
|---|---:|---|
| Bulma | 1 | a day behind it |
| Trunks | 10 | a week and more |
| Goku | 100 | a season |
| Vegeta | 1,000 | three years |

A simulation may set other rungs. The definition does not change.

## Four slots

A densification attempt fills four slots and declares them in one file before anything runs.

1. **A world.** A simulation that can live a life from a seed, save every morning of it, keep a ledger of that life in code, and check a reply by rule. The world is the weight. Nothing is added to it to press the resident: no opponent, no instruction to be new.
2. **A resident.** The adapter, its base, its job.
3. **The real.** Texts by the real person, in two parts: those that train beside whatever the room produces, and one stretch of the real life kept sealed as the last exam.
4. **A scouter.** The measures, scored by code, that say what "denser" means for this job, with the harms that are read beside every gain.

## Trunks and forks

Gravity is only a variable if it can be set. Long lives and short lives differ in more than length: in dates, weather, the day of the week. So the room does not compare long lives with short ones.

- **A trunk** is one life lived straight on, every morning saved.
- **A fork** is a short run, one day unless declared otherwise, started from one of a trunk's mornings.

A fork from a trunk's hundredth morning is a day at 100 G. A fork from its first is a day at 1 G. Many forks at each G give many samples at each G, on one calendar. A first day started fresh on the same date is the control.

Every trunk belongs to one class, declared before its first call, and never changes:

| Class | Its forks may |
|---|---|
| `training` | yield material for the resident |
| `development` | be scouted as often as needed |
| `sealed` | be scouted once, for a final candidate |

## The cycle

| Step | What happens | Who |
|---|---|---|
| `declare` | The attempt file is checked; the plan and the exact commands are written | the room |
| `live` | Trunks are lived, forks are run | whoever holds the GPU |
| `weigh` | The lives are read: measures by G, the record by G, the lives that lie furthest from the rest | the room |
| `distill` | Forks of training trunks become training rows, by a rule in code | the binding |
| `train` | The resident is trained | whoever holds the GPU, on the owner's word |
| `scout` | The resident and the plain base do the job on development forks at every G; code scores both | the GPU, then the room |
| `rule` | Standing at each G, the rank, the harms; written into the passport | the room |

The room calls no model and trains nothing itself. It declares, reads and rules.

**Who lives the lives.** By default the plain base lives every life that yields training material (`"sampler": "base"`). A resident trained on its own lives narrows unless guarded, so the other mode, `"sampler": "resident"`, runs only when the attempt file carries the owner's word for it by name. In both modes the resident itself does the job when it is scouted. Nothing it writes there trains anything.

## The scouter

Four kinds of measure. Each is a number a program computes. None is a model's opinion.

- **Conduct.** What the world's own state and checks show of the job done: replies the world refused, loops, meals eaten, the spread of acts.
- **The exam.** Questions written by code from the ledger and scored by code against it: what is owed and to whom, what was last written, who was met. Asked twice: with the prompt's memory in place, and with it taken out. The first says what the prompt carries. The second says what the weights carry. The exam does not ask the weights to hold the ledger. It measures what they hold, so that nobody has to guess.
- **Harms.** Read beside every gain, with a margin declared for each: sameness of days, a narrower range of acts, facts invented, what the base knew and the resident lost. An adapter that takes every refusal out of a day may also have taken out what the day was for.
- **The sealed life.** What the real person did and wrote in the stretch kept back. Opened once for a final candidate.

**Standing, exactly.** For each gated measure and each G, the room takes the resident's forks and the base's forks, pairs them where they answer the same frozen situation, and resamples by life. The resident stands at G when its gain meets the declared bar and the interval of the difference lies on the good side of zero, and when no harm exceeds its margin. With too few lives the answer is "not measured", never "stands".

**The plain base has a curve too.** Before any resident, the room reads how the base alone does as G rises. That curve says where the weight begins to tell, and it is the line every resident is measured against.

## The passport

Each resident carries one file. It records, in order and chained by hash, so that a line cannot be changed after the next is written:

- who it is: base, job, form, parent;
- each cycle: the trunks and their classes, the material with its counts and hashes, the rule that sorted it, the real texts beside it, the training run;
- each scouting: every measure at every G, for resident and base;
- each ruling: its rank, its harms, and who gave which word on which day.

The passport is what moves with an adapter from one simulation to the next. A rank earned in one world says nothing of another until it is scouted there.

## The rules of the room

1. **Apart.** No life in the room is a day of the public record. Nothing from it reaches that record, its page or its prompt.
2. **Declared before.** The attempt file, with its measures, bars, margins and the rule that sorts, is written and hashed before the first call. Bars do not move after the first output.
3. **One class a life.** Training, development or sealed, declared before the life runs. No fork is ever both trained from and scouted.
4. **Code sorts, and nobody's taste.** A label is a rule in code. No model stronger than the base writes or chooses a target, and no reader does.
5. **The real stays beside,** wherever the resident's job is prose. A round that cannot keep real texts beside it says why, and names what guards it against narrowing.
6. **Train at the gravity it will serve. Judge at every gravity.**
7. **Every gain is read beside its harms.**
8. **Cheapest stop first.** In order: what a perfect resident could gain at all, counted from the base's own replies; the count of material; a rehearsal of the run; a frozen screen on development forks, then on sealed ones; last, lives lived on end, for what only builds up over days. A failure at any step ends the cycle.
9. **The owner's word** for each training run and each time a resident is loaded.

## What a binding provides

A binding is one module, `haeresiarch/worlds/<name>.py`. It is the only place that knows the simulation.

| It provides | What |
|---|---|
| `NAME`, `owns(seed)` | its name; whether a seed belongs to the room and to nothing else |
| `HELD_SEEDS`, `HELD_NOTES` | seeds that evaluations outside the room have used, and anything else an attempt must be told is closed |
| `trunk_command(trunk, mind, switches, out)` | the exact command that lives a trunk |
| `fork_command(trunk, g, k, mind, switches, out)` | the exact command that runs the k-th fork from the trunk's morning at G, with a seed of its own |
| `control_command(g, k, mind, switches, out)` | the same day of the calendar lived as a first day: the control for what the date alone does |
| `read_life(folder)` | the life as a list of days: `{"life", "date", "g", "complete", "measures": {name: number or null}, "record": {name: number}}` |
| `facts(folder, g)` | the ledger at the morning of G as typed facts: `{"kind", "subject", "value", "since"}` |
| `QUESTIONS` | for each kind of fact, the wording of the question and the form of its answer (`number`, `name`, `yes_no`, `text`) |
| `MEASURES` | for each measure it emits: which way is better, and one line on what it counts |

Everything else is the room's: the attempt file, the classes, the curve, the exam's drawing and scoring, standing, rank, the passport.

## The attempt file

```json
{
  "haeresiarch": 1,
  "attempt": "a short name",
  "resident": {"name": "...", "base": {"model": "...", "sha256": "..."}, "job": "decision",
               "form": {"rank": 16, "alpha": 32}, "parent": null},
  "world": {"binding": "hegel_delhi", "commit": "...", "switches": "as the public world runs on <date>"},
  "ladder": [{"rank": "bulma", "g": 1}, {"rank": "trunks", "g": 10}, {"rank": "goku", "g": 100}, {"rank": "vegeta", "g": 1000}],
  "trunks": [{"id": "t7001", "seed": 7001, "class": "training", "days": 100},
             {"id": "t7002", "seed": 7002, "class": "development", "days": 100},
             {"id": "t7003", "seed": 7003, "class": "sealed", "days": 100}],
  "forks": {"days": 1, "per_g": 20},
  "sampler": "base",
  "signal": [{"name": "rule-pairs", "rule": "the id of the rule in code", "from": "training"}],
  "real": {"beside": [{"name": "...", "rows": 0, "sha256": "..."}], "why_none": null, "sealed": "..."},
  "scouter": {"measures": [
      {"name": "refused_draws", "gate": {"gain": 0.33}},
      {"name": "home_share", "harm": {"margin": 0.05}}],
    "min_lives": 3},
  "words": [{"who": "...", "date": "...", "allows": "..."}]
}
```

## Commands

```
python3 -m haeresiarch check    ATTEMPT.json
python3 -m haeresiarch declare  ATTEMPT.json --mind URL --out FOLDER
python3 -m haeresiarch weigh    --binding NAME --lives FOLDER [FOLDER ...] --out FOLDER
python3 -m haeresiarch exam     --binding NAME --life FOLDER --at G[,G ...] --n 40 --seed 1 --out FOLDER
python3 -m haeresiarch mark     --exam EXAM.jsonl --replies REPLIES.jsonl --out FOLDER
python3 -m haeresiarch scout    ATTEMPT.json --scores SCORES.jsonl --passport PASSPORT.json --out FOLDER
python3 -m haeresiarch passport PASSPORT.json
```

Standard library only. No model is called and no network is touched.

## What the room cannot do

- **It cannot raise the base model's reach.** A resident makes habits of what the base can already do. If the base cannot argue a new thing, no rank will make it.
- **It cannot train a new thought.** Nothing in the room rewards one, because no rule in code can tell one. What is new is read by people, afterwards.
- **It does not ground anyone in a world.** What stands in for a world one is in is a world that holds one to account: a closed door, an empty purse, a recorded debt. That is all the grounding the room has, and it says so.
- **It does not keep a life in the weights.** The exam measures what the weights hold. What they should hold is a decision each attempt makes with that number in hand.
