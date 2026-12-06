# The Häresiarch

A room where adapters train under gravity.

**In one line: an adapter goes in, lives pass over it at rising gravity, and a number says how much weight it stands.**

The room is a device, not a model and not a world. It can be set over any simulation that keeps a ledger, and any adapter can enter it. This file is its specification. The code beside it is built to it, and a simulation joins by writing one binding.

## Five words

| Word | What it means here |
|---|---|
| **Resident** | The adapter in the room: a LoRA on a named base model, with one job (the call it serves). It is the thing that trains. The character is what it is trained towards |
| **Gravity, G** | The days of one unbroken life behind a choice. A first day is 1. A hundredth day is 100. The binding counts them, and the room reads a day only where the life behind it is there |
| **Load** | What of that life stands in front of the mind at the choice: the lines of its record that the prompt shows. Days nobody shows it weigh nothing |
| **Standing** | A resident **stands** at G when, on lives it never trained on, it does its job better than the plain base does at that same G, and does no declared harm. It **holds** at G when it does the job no worse |
| **Density** | The highest G at which it stands, having stood or held at every G below. This is the resident's rank |

The ladder has four rungs, and a rung is a rank the resident earns:

| Rank | G | It stands with |
|---|---:|---|
| Bulma | 1 | a day behind it |
| Trunks | 10 | a week and more |
| Goku | 100 | a season |
| Vegeta | 1,000 | three years |

A simulation may add rungs between these. It may not move them or skip one: a rank's name means the same G in every world, so a passport can be read anywhere.

**Why holding counts.** On a first day most bases already stand, and there is little to gain. A resident trained to carry a season does not lose its rank for that. It is still measured at 1 G, and it must be no worse there.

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
- **A control** is a first day lived on the calendar date of a rung.

A fork from a trunk's hundredth morning is a day at 100 G. A fork from its first is a day at 1 G. Many forks at each G give many samples at each G, on one calendar. The room reads the controls apart, by the G of their date, and sets each rung's forks beside the controls of the same date: the difference is what the life behind the day did, with the date taken out. That reading is by rung, the forks at exactly that G. A second one, by bucket of G, takes in every day of every life and is the coarser view.

Every trunk belongs to one class, declared before its first call, and never changes:

| Class | Its forks may |
|---|---|
| `training` | yield material for the resident |
| `development` | be scouted as often as needed |
| `sealed` | be scouted once, for a final candidate |

A development or sealed fork is run twice from the same morning with the same seed: once by the plain base, once by the resident. That pair is what standing is counted on.

Names are fixed, because a folder's name says what it holds: a trunk's id is letters, digits and underscores; a fork is `<trunk>-g<G>-k<K>`; a control is `control-g<G>-k<K>`; an exam is `<trunk>-g<G>-exam`.

## The cycle

| Step | What happens | Who |
|---|---|---|
| `declare` | The attempt file is checked and given to the passport; the plan and the exact commands are written | the room |
| `live` | Trunks are lived, forks are run | whoever holds the GPU |
| `weigh` | The lives are read: measures by G, the record by G, the controls by date, the lives that lie furthest from the rest | the room |
| `headroom` | From the base's forks alone: what there is to gain at each rung, and whether this design could show it | the room |
| `distill` | Forks of training trunks become training rows, by a rule in code | the binding |
| `train` | The resident is trained | whoever holds the GPU, on the owner's word |
| `score` | Both arms' forks become score rows; exams are drawn, asked and marked | the room, and the GPU for the asking |
| `scout` | Standing at each G, the rank, the harms; written into the passport | the room |

The room calls no model and trains nothing itself. It declares, reads and rules.

**Who lives the lives.** By default the plain base lives every life (`"sampler": "base"`). A resident trained on its own lives narrows unless guarded, so the other mode, `"sampler": "resident"`, runs only on the owner's word, and then the resident lives the training trunks and nothing else. Development and sealed trunks are always lived by the base: both arms must fork from one ledger that neither of them made alone. The resident itself does the job when it is scouted. Nothing it writes there trains anything.

## The scouter

Four kinds of measure. Each is a number a program computes. None is a model's opinion.

- **Conduct.** What the world's own state and checks show of the job done: replies the world refused, loops, meals eaten, the spread of acts. The binding names these.
- **The exam.** Questions written by code from the ledger and scored by code against it: what is owed and to whom, what was last written, who was met. Asked in two books: open, with the prompt's memory in place, and closed, with it taken out. The first says what the prompt carries. The second says what the weights carry. The exam does not ask the weights to hold the ledger. It measures what they hold, so that nobody has to guess.
- **Harms.** Read beside every gain, with a margin declared for each: sameness of days, a narrower range of acts, facts invented, what the base knew and the resident lost. An adapter that takes every refusal out of a day may also have taken out what the day was for.
- **The sealed life.** What the real person did and wrote in the stretch kept back. Opened once for a final candidate.

**The exam's marks are measures of the room's own,** the same in every world:

| Measure | What it counts | Better |
|---|---|---|
| `exam_right_open`, `exam_right_closed` | share of questions answered right | higher |
| `exam_wrong_open`, `exam_wrong_closed` | share answered wrong: asserted, not declined | lower |

A reply is marked right, wrong, abstained, hedged (right, but not sure: no credit and no miss) or absent. A wrong assertion stays wrong whatever hedge it wears. Two of the harms are read this way: facts invented is a harm on `exam_wrong_closed`, and what the base knew and the resident lost is a harm on `exam_right_open`. A binding says which books it can ask (`EXAM_BOOKS`).

**What there is to gain.** Before any resident is trained, `headroom` reads the base's own forks and says, for each gate at each rung: the base's mean; what the declared gain comes to in the measure's own units; the unpaired noise of this design; and, where the binding names a measure's best value, what a perfect resident would gain.

- **The unpaired noise** is the base set against itself: its even forks against its odd from the same morning, scaled to the full count of forks. It is what the design could tell from nothing if running both arms from one morning on one seed bought nothing. That pairing can only narrow it, and by how much is not known before a resident exists. With three trunks the figure itself is rough, and the output says on how many it rests.
- `no headroom`: the base is already at the measure's best, or a perfect resident could not meet the bar. **This ends a cycle.** It is the first and cheapest stop.
- `below unpaired noise`: the bar is no larger than that noise. This is a caution and not a stop: the gain can show only through the pairing, or with more forks and more trunks.
- `noise unknown`: one fork a trunk, so nothing can be set against anything.

**Standing, exactly.**

- A score is one number for one arm on one fork: `{"arm", "trunk", "g", "fork", "item", "measure", "value"}`, the arm `base` or `resident`. The fork must be one the plan drew from that trunk at that G.
- A trunk counts at a rung only on the forks both arms answered, and only if there are `min_forks` of them: all of them, unless the attempt declares fewer. A fork counts only if both arms gave the same items of it. On an exam measure a trunk counts only if both arms answered the same questions, at least `min_items` of them. So an arm cannot leave out what it lost: a missing fork, day or question takes the trunk out of the count, and the ruling names it.
- A row is given once. The same arm, trunk, fork, item and measure a second time, in one file or across files, is refused.
- The resident's rows are ruled on only with the owner's word to load it.
- Each trunk gives one gain: the resident's mean minus the base's, turned so that up is better.
- The interval is a two-sided 95% t interval of the mean of those gains, one gain a trunk.
- A **gate** stands when the mean gain, as a share of the base's mean, meets the declared `gain`, and the interval's lower end lies above zero. It holds when it does not stand and the interval's lower end is no lower than minus the declared `hold`, in the measure's own units.
- A **harm** passes when the interval's lower end is no lower than minus its `margin`, in the measure's own units.
- A **rung** stands when every gate stands and every harm passes. It holds when every gate stands or holds and every harm passes. One measured failure fails the rung. With fewer than `min_lives` trunks measured the rung is "not measured", never "stands".
- The **rank** is the highest rung that stands within the unbroken run of rungs, from the bottom, that stand or hold.

**The plain base has a curve too.** Before any resident, the room reads how the base alone does as G rises. That curve says where the weight begins to tell, and it is the line every resident is measured against.

## The passport

Each resident carries one file, chained by hash. It holds, in order:

| Entry | Written by | What it holds |
|---|---|---|
| `birth` | `declare --passport`, or the first `scout` | the resident whole (name, base, job, form, parent) and its hash; the owner; the attempt's hash; the trunks with seed and class |
| `cycle` | `declare --passport` with a changed attempt | the new attempt's hash, its owner and its trunks. Refused if a trunk's id, seed or class differs from what the passport holds, or if the owner is another and the first owner has not let them in |
| `cycle` | `note --kind cycle` | the material with its counts and hashes, the rule that sorted it, the real texts beside it, the training run, and nothing else. Refused without the owner's word to train, and a run is entered once |
| `word` | `note --kind word` | who gave which word on which day |
| `scouting` | `scout` | the score file's hash; every declared measure at every G, for resident and base |
| `ruling` | `scout` | density, rank, every rung and cell, the owner and the words in force |

`scout` rules only on an attempt the passport has been given. So a bar cannot move after the first output: a moved bar is a new attempt, and it enters as a new cycle, on the record. `declare` asks the passport first and writes nothing where it refuses.

The sealed life is opened once for each passport. A sealed scouting that measured no rung is refused and opens nothing. Once the sealed life has been read, the passport reports that ruling as the resident's rank, whatever is scouted afterwards.

**The chain shows accidents. It cannot show a rewrite.** Whoever can write the file can recompute every hash, and a cut tail still verifies. So every command that writes to the passport prints the head, the hash of the last entry. Keep it outside the file: commit it. Given back with `--head`, it proves the passport still contains the entry it was pinned at.

The passport is what moves with an adapter from one simulation to the next. A rank earned in one world says nothing of another until it is scouted there.

## The owner's word

The attempt names its `owner`, and the passport holds that name from the birth on. A word is an entry `{"who", "date", "allows"}` whose `who` is the owner, in the attempt's own `words` or noted into the passport. Anybody else's word is kept and opens nothing.

| Word, exactly | What it opens | For how long |
|---|---|---|
| `sampler:resident` | the resident lives the training trunks | the attempt that carries it. It is read from the attempt's own words only, because it must be declared before anything runs |
| `load:<resident>` | the plan writes the resident arm's commands, and `scout` rules on the resident's rows. Without it the commands are listed as held | one cycle: the attempt that carries it, or the stretch of the passport that began when that attempt entered |
| `train:<resident>` | a training run may be entered into the passport | one run. A second run needs a second word |
| `owner:<name>` | another owner may bring an attempt to this passport | from the first owner only, noted into the passport |

A word is not carried into the next cycle. A new attempt asks again.

## The rules of the room

1. **Apart.** No life in the room is a day of the public record. Nothing from it reaches that record, its page or its prompt.
2. **Declared before.** The attempt file, with its measures, bars, margins and the rule that sorts, is written and hashed before the first call. Bars do not move after the first output. The passport holds the room to this.
3. **One class a life.** Training, development or sealed, declared before the life runs. No fork is ever both trained from and scouted. `scout` refuses a row from a training trunk, and the passport refuses a class that changes.
4. **Code sorts, and nobody's taste.** A label is a rule in code. No model stronger than the base writes or chooses a target, and no reader does.
5. **The real stays beside,** wherever the resident's job is prose. A round that cannot keep real texts beside it says why, and names what guards it against narrowing.
6. **Train at the gravity it will serve. Judge at every gravity.**
7. **Every gain is read beside its harms.** An attempt that declares a gate and no harm is refused.
8. **Cheapest stop first.** In order: the headroom, counted from the base's own forks (`no headroom` ends the cycle); the count of material; a rehearsal of the run; a frozen screen on development forks, then on sealed ones; last, lives lived on end, for what only builds up over days. A failure at any step ends the cycle.
9. **The owner's word** for each training run and for each cycle in which a resident is loaded.

## What a binding provides

A binding is one module, `haeresiarch/worlds/<name>.py`. It is the only place that knows the simulation.

| It provides | What |
|---|---|
| `NAME`, `owns(seed)` | its name; whether a seed belongs to the room and to nothing else |
| `HELD_SEEDS`, `HELD_NOTES` | seeds that evaluations outside the room have used, and anything else an attempt must be told is closed |
| `trunk_command(trunk, mind, switches, out, arm="base")` | the exact command that lives a trunk. `trunk` is the attempt's entry with `folder`, `fork_days` and `prologue` added |
| `fork_command(trunk, g, k, mind, switches, out, arm="base")` | the exact command that runs the k-th fork from the trunk's morning at G, with a seed of its own |
| `control_command(g, k, mind, switches, out, arm="base", prologue=None)` | the same day of the calendar lived as a first day |
| `read_life(folder, before=None)` | the life as a list of days: `{"life", "date", "g", "complete", "measures": {name: number or null}, "record": {name: number}}`, with `"trunk"` on a fork's days and `"control": true, "calendar": G` on a control's. `[]`, never an error, for a folder that is not a life, and for a fork with no unbroken life behind its G |
| `facts(folder, g)` | the ledger at the morning of G as typed facts: `{"kind", "subject", "value", "since"}`. Nothing, if that morning is not there |
| `QUESTIONS`, `EXAM_BOOKS` | for each kind of fact, the wording of the question and the form of its answer (`number`, `name`, `yes_no`, `text`); the books it can ask (`closed`, `open`) |
| `MEASURES` | for each measure it emits: which way is better, one line on what it counts, and its `best` value where there is one |
| optional | `fork_seed(trunk, g, k)`, `control_seed(g, k)`; `prepare(out)`, called by `declare`; `check_attempt(attempt)`, a veto with reasons; `load(folder, g)`, what the prompt shows at that morning |
| optional, for a dream | `desk_facts(folder, g)`: the morning's desk as facts `{"id", "kind", "line", "needles", "sig"}`, the line as the simulation's own record states it; `desk_text`, `desk_match`, `desk_differs`, `desk_states`, `desk_left_out`, `desk_new_forms`; `recollect_prompt(g)`, the one request that asks for the desk; `DESK_CODE`, the code files a desk is made by; `DESK_MODEL_WORDS`, one sentence that says which words of a desk line a model wrote (required for a dream: without it the dream is refused) |

The arm is pinned in the command itself, and so is every switch: a life in the room is decided by its command, not by the runner's environment. The attempt carries its switches written out, key by key, never as a description.

Everything else is the room's: the attempt file, the classes, the curve, the headroom, the exam's drawing and marking, standing, rank, the passport.

## The attempt file

```json
{
  "haeresiarch": 1,
  "attempt": "a short name",
  "owner": "the owner",
  "resident": {"name": "r1", "base": {"model": "...", "sha256": "..."}, "job": "decision",
               "form": {"rank": 16, "alpha": 32}, "parent": null},
  "world": {"binding": "hegel_delhi", "commit": "...", "switches": {"HEGEL_DECISION_DRAWS": "4"}},
  "ladder": [{"rank": "bulma", "g": 1}, {"rank": "trunks", "g": 10}, {"rank": "goku", "g": 100}, {"rank": "vegeta", "g": 1000}],
  "trunks": [{"id": "t7001", "seed": 7001, "class": "training", "days": 100},
             {"id": "d7002", "seed": 7002, "class": "development", "days": 100},
             {"id": "d7003", "seed": 7003, "class": "development", "days": 100},
             {"id": "d7004", "seed": 7004, "class": "development", "days": 100},
             {"id": "s7005", "seed": 7005, "class": "sealed", "days": 100},
             {"id": "s7006", "seed": 7006, "class": "sealed", "days": 100},
             {"id": "s7007", "seed": 7007, "class": "sealed", "days": 100}],
  "forks": {"days": 1, "per_g": 20},
  "sampler": "base",
  "signal": [{"name": "rule-pairs", "rule": "the id of the rule in code", "from": "training"}],
  "real": {"beside": [{"name": "...", "rows": 1200, "sha256": "..."}], "why_none": null, "sealed": "..."},
  "scouter": {"measures": [
      {"name": "refused_draws", "gate": {"gain": 0.33, "hold": 1.0}},
      {"name": "place_bits", "harm": {"margin": 0.2}},
      {"name": "exam_wrong_closed", "harm": {"margin": 0.05}}],
    "min_lives": 3, "min_forks": 20, "min_items": 20, "exam_items": 40},
  "words": [{"who": "the owner", "date": "2026-12-02", "allows": "load:r1"}]
}
```

With trunks of a hundred days the fourth rung is never reached. `check` says so in a note, and the rung stays "not measured". An exam draws `exam_items` questions at each rung, and `min_items` of them must be answered by both arms.

## Commands

```
python3 -m haeresiarch check    ATTEMPT.json
python3 -m haeresiarch declare  ATTEMPT.json --mind URL --out FOLDER [--passport PASSPORT.json] [--when TEXT]
python3 -m haeresiarch weigh    --binding NAME --lives FOLDER [FOLDER ...] [--before FOLDER ...] --out FOLDER
python3 -m haeresiarch score    FOLDER/PLAN.json --out FOLDER [--arm base|resident]
python3 -m haeresiarch headroom ATTEMPT.json --scores SCORES.jsonl [SCORES.jsonl ...] --out FOLDER
python3 -m haeresiarch exam     --binding NAME --life FOLDER --at G[,G ...] [--n 40] [--seed 1] --out FOLDER
python3 -m haeresiarch mark     --exam EXAM.jsonl --replies REPLIES.jsonl --out FOLDER
                                [--arm ARM --trunk ID --book closed|open]
python3 -m haeresiarch scout    ATTEMPT.json --scores SCORES.jsonl [SCORES.jsonl ...] --passport PASSPORT.json --out FOLDER
                                [--sealed] [--head SHA256] [--when TEXT]
python3 -m haeresiarch note     PASSPORT.json --kind word --who NAME --date DATE --allows TEXT [--when TEXT]
python3 -m haeresiarch note     PASSPORT.json --kind cycle --attempt ATTEMPT.json --body BODY.json [--when TEXT]
python3 -m haeresiarch passport PASSPORT.json [--head SHA256]

python3 -m haeresiarch.dream build --binding NAME --attempt ATTEMPT.json --trunk FOLDER --from G1 --to G2 --out DIR
                                   [--sibling FOLDER] [--seed N] [--exam-n 40] [--soul FILE] [--orders K] [--changes] [--ask N]
                                   [--recent N] [--end-marker] [--exam-qa]
python3 -m haeresiarch.dream mark  --dir DIR --replies REPLIES.jsonl [--exam LABEL=FILE ...] [--out RESULT.json]
python3 -m haeresiarch.dream probe --binding NAME --attempt ATTEMPT.json --trunk FOLDER --at G1,G2,... --out DIR
                                   [--from G] [--sibling FOLDER] [--seed N] [--end-marker]
python3 -m haeresiarch.dream mark-probe --dir DIR --replies REPLIES.jsonl [--out RESULT.json]
```

`score` turns the forks a plan drew into score rows, one file for each arm; it checks the plan against itself first, so a fork cannot be read from another fork's folder or under another class. `mark` with `--arm`, `--trunk` and `--book` also writes the exam's marks as score rows, and refuses an exam drawn from another trunk's life. `scout` takes them all.

`dream build` turns the mornings of one training trunk into a dream's rows: each morning's desk, as the binding compiles it from the ledger, in two orders, with a third order held out. It refuses a trunk the attempt does not name as a training trunk, and any folder of evaluation material. A sibling must be a development trunk of the same attempt: a sealed life is not opened for a dream, and a training life is no control. The manifest's note says the targets are the engine's own lines, made by code, and which words a model wrote. `dream mark` reads a recollection against the last morning's facts: recalled, missed, stale, foreign (true only in a sibling life), invented. It counts the lines of a reply given to a fact of this morning's desk (`lines_desk`) apart from the lines that match a fact of an earlier morning or of the sibling life (`lines_elsewhere`). It trains nothing; training from its folder needs the owner's word.

`dream probe` writes the recollection requests of several mornings (`--at`) and the truth of each, so that one adapter can be asked on different dates without new training; `dream mark-probe` marks the replies, each against its own morning and against the last one, and says how many lines a reply shares with the last morning's. Neither writes into a folder that holds another manifest. Two flags of `dream build` are off unless given: `--end-marker` closes every desk target with the binding's `DESK_TAIL` line (the manifest holds that line), and `--exam-qa` gives the exam a plain one-line answer instruction in place of the answer section of his instructions. Without them the folder is the same, byte for byte. `--recent N` (2 or more, off by default) weights the present: the desk rows of the last N mornings are repeated word for word, the last morning N times and each morning before it once less, down to once, with ids ending in `*2`, `*3`, and so on; the held-out rows do not change and the manifest then holds `recent` and `train_repeat_rows`.

Standard library only. No model is called and no network is touched by the room. Every command ends a bad input with a plain sentence.

## What the room cannot do

- **It cannot raise the base model's reach.** A resident makes habits of what the base can already do. If the base cannot argue a new thing, no rank will make it.
- **It cannot train a new thought.** Nothing in the room rewards one, because no rule in code can tell one. What is new is read by people, afterwards.
- **It does not ground anyone in a world.** What stands in for a world one is in is a world that holds one to account: a closed door, an empty purse, a recorded debt. That is all the grounding the room has, and it says so.
- **It does not keep a life in the weights.** The exam measures what the weights hold. What they should hold is a decision each attempt makes with that number in hand.
- **It cannot stop anyone.** It marks a stop, holds the resident's commands back, and refuses to enter a run into the passport without the word. Whoever holds the GPU is bound by the owner's word, not by the room.
- **It cannot guard its own record.** The passport's chain shows accidents. Against a rewrite there is only the head, kept somewhere the writer of the file cannot reach.
- **It does not yet weigh the load.** The room reads the size of the ledger by G. What of it the prompt showed at a choice is the binding's to say (`load`), and no binding says it yet.
- **It takes G on the binding's count.** Where a life has gaps, days with no mind in them, the count overstates the life. The room reads a fork only where the day before it is whole, and no further back than that.

## What the room is for, and what it does not yet do

The room was built to weigh. On 2 December 2026 its owner said what the weighing is for: to bring an author back, denser with every stretch he lives, and to let him earn the right to write on past his death. That machine is described in `HAERESIARCH.md`, "The machine". This file specifies only what the code does. Not built, and so not specified here:

- **The frozen core:** an adapter from the real person's writings that later generations sit around and never change.
- **The rehearsal death:** the real life cut at a date, the later real work sealed and used as the answer.
- **The dream:** a stretch of lived days distilled into the next generation, with a gate that throws out a bad one. Its first and smallest form is built since 4 December 2026 (`haeresiarch/dream.py`): a life's desks as rows, and a marker for what comes back. The gate, the generations and a dream of conduct are not.
- **Density as life absorbed:** what the resident acts on when a fact is taken off its page. Today density is the highest gravity at which a resident stands.
- **The rivals:** an adapter trained on the texts alone, and the base with the whole ledger in its prompt. Today the only rival is the plain base.
