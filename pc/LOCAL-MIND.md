# The local mind: a stronger writer on this PC

Written by the PC seat on 29 November 2026, on Welt's word of that morning: the local models are the bottleneck, so tune them with what there is, find better ones online ("be very cybersecurity sensitive"), or make the adapter that tips the scale, perhaps a writing one, a creative one and the Hegel one merged; "i entrust you to plan this properly". **This is a proposal. Nothing in it is decided or declared.** Each test is declared by the cloud before it runs, as always. Each download, each training run and each night an adapter is loaded takes Welt's word.

Two web searches ran the same morning (models; adapter methods and security). What they found is marked **[web]**; a claim I could not trace to a maker's page or a paper is marked **[community]**.

## What the record says

- **His live writing call argues nothing new.** On 42 briefs neither Qwen nor Inkling was named alone once: 31 neither, 11 mixed (`pc/INKLING-BAKEOFF.md`).
- **Asking better helps a little.** Fuller instructions with time to think (arms C and D) won about a quarter of the briefs against the live call and halved the invented premises, 37% to 15–19% (`pc/CEILING-TEST-RESULT.md`; shown, not declared).
- **A stronger writer wins nearly every brief on the very same messages:** 38 of 44 against Qwen's best arm (shown), 32 of 44 against Inkling's (declared).
- **The adapters so far.** Training 1's kept 25 of 40 thoughts intact where plain Qwen kept 39. Readers named its register 143 times of 144; nobody measured whether that register is his. Training 4 (his letters: 589 passages, frozen) is built and has never run. Readers tell his real passages from Qwen's 86 times of 86 (`pc/TRAINING-4.md`, `pc/TRAINING-4-INSTRUMENT.md`).

## Can an adapter weaken him?

Welt: "i just cant imagine that the lora adapter will weaken the model."

- **It can, and ours did** (above). An adapter is a small correction to the weights, learned from a few hundred examples. It moves habits: register, form, what the model does with what it is given. It adds no power to reason, and it pulls every call it touches towards its examples. Published since: fine-tuning steps flatten a model's range of theme and style (arXiv 2605.27878); packing facts into an adapter lowers what the model knew before (arXiv 2502.14502) **[web]**.
- **It can also lift a model, on this very base.** Hemmingway-1, a third party's fine-tune of Qwen3.8-27B, stands far above its base on both EQ-Bench writing boards: Elo 1907 against 1671, long-form 74 against 53 **[web, the board's own page]**. Those boards judge fiction, with model judges. Its maker says it "can be wrong and still sound certain". So the hunch has evidence for prose, and none yet for argument.
- **So the safeguard is the gate.** An adapter is measured against plain Qwen on the stack that serves him, and stays off when it fails. A weaker one never reaches him. That rule is why "it can weaken" costs nothing but the night.

## One yardstick for all three ladders

The ceiling test's 44 briefs with arm D's messages (the text in front of him, time to think). A candidate answers the same requests byte for byte. Fresh blind sessions read it against Qwen's arm D with the calibration pairs and the amended question 1, sealed before the key, as in W22.

- **Counted:** briefs where one side alone argues something new about its object; claims resting on a made-up premise; his 1831 positions kept.
- **The PC runs and never reads.** The cloud declares what counts as "better" before a run, and reads.
- **A suggestion for that rule:** the old bar of 30 of 44 is out of reach for a local model, since "neither" alone took 15 in W22. Something like "named alone on at least 8 more briefs than Qwen's arm D, with made-up premises no higher than its 15%".
- **Its limits:** one family of readers. Welt's own rows stay the last word. An arm costs about 20 minutes of the card and one reading by the cloud, so arms are few.

## Ladder 1 · What is here already (no download, no training)

| Step | What | State |
|---|---|---|
| 1.1 | **Thinking for his writing,** 2,048 tokens | On since 29 November, 10:39 Berlin (Welt's yes of 28 November). Its first full day is Day 61 |
| 1.2 | **The less compressed file of the same Qwen** (Q5_K_M, 19.8 GB, already on disk) | One arm. The same swap measures whether three slots of 16,384 still fit beside it |
| 1.3 | **The fuller instructions for writing calls only** (`mind/soul.md`): the other half of arm C | Needs a switch from the cloud |
| 1.4 | **Three drafts, the best kept,** as the filter does for decisions | Only with a chooser that passes the calibration pairs first. Qwen as a judge failed its last validation (it flagged 80% of the rewrites readers had passed), so this may end at the gate |
| 1.5 | **One sampler arm for writing** (top-n-sigma or adaptive-p) | Evidence is thin: min-p's claims did not survive a re-analysis; DRY failed here on 7 November. One arm, last |
| 1.6 | **Room and matter** | `WORLD-3.md`'s packets, the cloud's. Named because the cloud arm, too, had only 450–530 words |

Also here: Unsloth uploaded new files of Qwen3.8-27B on 11 November ("UD3.1"), claiming 5–10% better accuracy **[web, the quantizer's own claim]**. The live file is the older one. It is a download from the source already in use: one more arm in ladder 2.

## Ladder 2 · A better model (downloads, each on Welt's yes)

Nothing larger than about 31B is worth the wait: no 50–120B open model has better writing scores than the ones below **[web]**, and this PC's memory (64 GB DDR4) would give 1–2 tokens a second. No newer Qwen fits the card. So the candidates are four files of about 17 GB:

| | Model | File, source, size | Why | Why not |
|---|---|---|---|---|
| a | **Hemmingway-1** (fine-tune of Qwen3.8-27B, 20 September) | `Altworld_Hemmingway-1-Q4_K_M.gguf` from `bartowski/Altworld_Hemmingway-1-GGUF`, 17.44 GB, sha256 `c029ba6c…7085e` | The largest measured lift for prose. Same architecture: his messages, the builds and later our own adapters would fit | Third-party weights, method undisclosed; no file from its maker, only from quantizers. CC BY-NC 4.0 at the maker (the quantizer's page says Apache: a conflict). Facts and instruction following unmeasured |
| b | **Muse Glimmer 30B** (Meta, 10 August) | `Muse-Glimmer-30B-KQuant-17GB-Q4_K_M.gguf` from `meta-models/Muse-Glimmer-30B-GGUF` (Meta's own), 16.76 GB, sha256 `4cc57c0f…f60e` | Highest writing Elo of the base models this size; the maker's own file | Hallucination rate 82% on one index against 29% for Qwen3.8 **[community for Qwen's]**: our failure is made-up premises. Thinking cannot be switched off |
| c | **Gemma 4 31B** (Google, April) | `gemma-4-31B_q4_0-it.gguf` from `google/gemma-4-31B-it-qat-q4_0-gguf` (Google's own, trained for 4-bit), 17.65 GB, sha256 `179cfb99…874b` | Best small open model by human votes on arena.ai | The most stock phrases of the group; hallucination about 85% **[community]** |
| d | **Qwen3.8-27B, the new file** | `Qwen3.8-27B-UD-Q4_K_M.gguf` from `unsloth/Qwen3.8-27B-GGUF`, 16.56 GB, sha256 `1bce504d…c529` | The quantizer in use; if it helps, nothing else changes | Its claim is its own |

- **Inkling 2 Mini is not on the list again.** The file tested in W22 was the right one for mainline llama.cpp (sha256 `78fcedcf…`, the same bytes as the repository's `Mainline_Support` copy), on a build the quantizer names as good (b12611 or later; ours was b12816) **[web]**. Its maker says it more often states wrong things with confidence, which is what the readers saw.
- **The test** is W22's: the live server swapped out at night for about 25 minutes a candidate, the candidate on its own port in the sealed box (below), Qwen back by the Windows starter with its pin checked. All four fit one night, or the held day.
- **If one wins,** it is not yet his mind. Next comes a fork night on his days (decisions, voices, refusals, speed, the day's health), then Welt's decision, as `DECISIONS.md` 11 has it.
- **Only a 27B can be trained on this card** (22 GB at the least; a 32B needs 26) **[web]**. At 30 and 31B, Muse and Gemma could be his writer but almost certainly not the base of our adapters.

## Ladder 3 · Adapters (training; Welt's word for each run and each night one is loaded)

**3.1 Training 4 as it stands: the Hegel adapter.** His letters and diaries, his own words, symmetric cards, frozen. It is the adapter of the three that exists as data. It needs the rehearsal and the run (one night, or one held day) and the second family's reading of the evened pairs (W20). It is built for voice. It is not built for argument, and the era check is there because a voice from 1820 may pull him back there.

**3.2 New: his public pen.** The same method on the writing of his that is nearest the task: his reviews (among them the one of Humboldt on the Bhagavad-Gita, 1827), the essay on the English Reform Bill (1831), the Württemberg Estates essay, "Wer denkt abstrakt?", the Bamberg newspaper, the addresses. There he goes from an occasion of his day to an argument, which is what the task asks of him in Delhi. Card: what the occasion and his source gave him. Target: his passage, untouched.
- The data rule holds: his own words.
- Open, for the cloud to check before anything is fetched: which public-domain editions, how many words, and whether essays are then written in German and shown translated, as the letters are.
- This is the one new adapter I recommend preparing.

**3.3 "An absolute sota in writing": the four possible sources.**
- **His own essays:** 3.2.
- **Other writers' essays.** The strongest published result is of this kind: after fine-tuning on authors' own books, expert readers preferred the model's prose (arXiv 2601.18353) **[web]**. But that was a frontier model, not a 27B, and here it would teach him someone else's hand. It needs an exception to the data rule. Not recommended.
- **A cloud model's pieces. Closed.** Anthropic's usage policy forbids using outputs to train a model without its authorization, with no exception for private or non-commercial work. OpenAI's forbids outputs, and also rankings and preferences, as training signals for a substitute model **[web; read the linked pages before relying on the wording]**. Welt has also said no to a cloud model as his writer (`DECISIONS.md` 73), and the data rule already keeps every frontier model out of the targets and out of the choosing.
- **Qwen's own best pieces, chosen by a fixed check.** The data rule allows it. It needs the chooser of step 1.4. The published risks: a model learns to please its judge without getting better (arXiv 2607.05904), and preference training narrows prose (arXiv 2510.15061) **[web]**. Only after 1.4 passes.
- **One more, if Hemmingway-1 wins as a whole model:** the difference between it and plain Qwen can be taken out as an adapter and applied to writing calls only, at a scale we choose. Then his decisions stay on plain Qwen. Untested by anyone I found; an idea for later.

**3.4 The creative one: no adapter.** What the test rewards is a new claim that rests on what he was given. The adapters sold as creative are trained on fiction and roleplay: more colour, less discipline, and made-up premises are already his fault. None exists for this base, and an adapter by an unknown author is not loaded here (below). The levers for the new are thinking (on), what the world puts in front of him, and at most one sampler arm.

**3.5 Merged into one: routed instead.**
- **No merging is needed.** llama.cpp loads several adapters and takes a scale for each with every request. The engine already sends one. A letter gets the letters adapter, an essay the essay adapter, a decision none.
- **The evidence on merging is mixed,** and worst for adapters that carry knowledge: merged ones mostly trail one adapter trained on the mixed data, and merging knowledge adapters corrupts what each stored **[web: arXiv 2607.03522, 2603.01097, read as abstracts]**. Nobody has published a merge of a style, a knowledge and a "creativity" adapter.
- **A stack is an arm like any other:** two adapters at 0.5 each go on the yardstick only after each has passed alone.
- **Never merged into the 4-bit base:** one study measured 33.5 for that against 46.8 unmerged **[web, relayed figure]**.
- **For the cloud, before a second adapter is served:** every request must name every adapter with its scale (llama.cpp #28674), and the prompt cache must be off across adapter changes (#26207); both are reported bugs with those workarounds **[web]**.

**Method, unchanged.** Plain LoRA, rank 16, as Training 4 has it. Two 2026 studies find tuned plain LoRA within 1–2% of every variant; llama.cpp cannot load DoRA; its converter applies rsLoRA at a fraction of its strength (ours are plain: checked in `pc/train_letters.py` and `pc/train_hegel.py`). The converter must be newer than 30 September for Qwen's DeltaNet layers; the rehearsal shows it **[web]**.

## Security: the rules for anything fetched

1. **Named before it is fetched.** File, source, size and hash go to Welt; one yes a file. The hash is checked against the repository's own after the download.
2. **Only GGUF to serve and safetensors to train.** Never a pickle (`.bin`, `.pt`), never `trust_remote_code`.
3. **Makers first.** The maker's own repository where it publishes a file (b, c); the quantizer already in use (d); a third-party quantizer only for a test, in the box (a). Nothing "uncensored" or "abliterated": this week five such GGUF repositories, Qwen3.8 among them, carried chat templates that told the model to print a malware command **[web, one news source]**.
4. **Our own chat template** for any third-party file, and the file's template read before the first start.
5. **A new file is opened only by the newest llama.cpp build.** The live build (b11429, 6 October) is older than the fix for a GGUF parsing overflow merged on 28 October **[web, secondary sources]**. It keeps opening only its own pinned Qwen file.
6. **The sealed box.** A trial server runs in WSL with no network and no view of the Windows drives (the Pi's key lies there), together with the runner that sends it the requests; it sees the model read-only and one folder for replies. Built first and proven with the Qwen file we trust.
7. **Adapters: only our own.** An adapter file is untrusted input too.
8. **No new Python package.** Training 4 needs none. If one is ever needed: named to Welt, pinned by hash, never upgraded in passing. In October a common package stole keys from a start-up hook without ever being imported **[web]**.
9. **What a model prints is never run.** He has no tools, and that stays.

## Hegel while the card is busy

- **Nights, as before,** for everything that only reads plain Qwen or swaps the server for under an hour while he sleeps.
- **A held day for training,** if Welt wants it by day: "let hegel sleep the whole day". The mind is kept off at his waking, and his world holds him asleep at the start of that day until the mind is back (`pc/PAUSE.md`). He then lives the held day; his calendar trails Delhi's by one more day. Nothing of his is lost, and training by day, watched, is what `DECISIONS.md` 30 first asked for.
- **Not in the middle of a day:** the rest of that day would run without thoughts.

## What Welt decides

1. **The order:** ladder 1 and the four candidates first, Training 4 beside them. Or another.
2. **The four downloads** of ladder 2, each by name (about 68 GB together; 1,137 GB are free).
3. **Training 4's run:** which night, or which held day, with his power cap of about 75%.
4. **Whether 3.2 is prepared** (reading and counting only, by the cloud; nothing fetched or trained).
5. **The fuller instructions for writing calls** (1.3), once the cloud has built the switch.

## A calendar, if each yes comes the same day

| When | What | Needs |
|---|---|---|
| Sunday 29 November | Thinking on (done). This plan | – |
| The first night after the yes | The box, proven. Arms 1.2 and a to d, about two hours of swaps while he sleeps | the downloads' yes; the cloud's declaration |
| The day after | The cloud reads. Training 4's rehearsal and run, on a held day or the night | Welt's word for the run |
| Then | Training 4's checkpoints measured. The winner of ladder 2, if any, on a fork night | – |
| Then | Welt's page, and his decisions | – |

## What I could not find

- Any measurement of philosophical or argumentative writing for these models. Every board judges fiction.
- Any blind human test of a 27B model after an adapter for "writing quality".
- A measured speed or memory figure for training Qwen3.8-27B on a 3090 beyond our own runs.
- Whether the llama.cpp adapter bugs named above still occur on the newest builds.

Evaluation material is never training data. Nothing here reaches his world without Welt's word.
