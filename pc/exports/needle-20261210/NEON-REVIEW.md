# Review of NEEDLE.md

`NEEDLE.md` improves last month's process, yet is unlikely to produce original philosophical thought by 17 December on one 24 GB GPU.

## 1. Will it move the needle, or repeat last month?

It breaks two real deadlocks: `TRAINING-5.md` trained card-to-German while `contract.py`'s `WRITE_ASK` returned English JSON with no paper slot (`Before you` fixes that), and it drops the saturated 2AFC voice gate (`106/106` on `P0`, `106/106` by Neon on `T5@1`) plus raw 1831-retention vetoes (`WRITER-LADDER.md`).

Yet it repeats last month's pattern: throwing more LoRAs and decoding tricks at 4-bit Qwen3.8-27B after `CEILING-TEST-RESULT.md` showed 38 to 0 against Arm D ("the limit is mostly the writer, not what he is given or how he is asked") and `LOCAL-MIND.md` noted LoRA "adds no power to reason."

**Weakest assumption:** That QLoRA (`6a`) trained with thinking **off** on 0.85M words of treatise translations (Wallace, Dyde, Sibree, Haldane, Baillie, Bosanquet) from Qwen-written 120-word briefs yields original argument on today's news. Treatises are abstract exposition (`WRITER-LADDER.md` excluded non-occasional work earlier); synthetic briefs mismatch raw `DEV-P` news; and disabling thinking sacrifices what cut repeats (19% to 3%) and halved invention (37% to 15–19%). `6b` also assumes `lacking()` strips Qwen4's 26–44% invented premises without losing originality.

## 2. Is HNW sound, and can a candidate game it?

HNW rightly tests the live format, adds null bands (`L2`/`L3`), requires both orders, and uses `W*` for attribution. Three flaws remain:

- **Zero-novelty loophole:** Conditions (1)–(2) require only `novelty-only net >= 0`. An adapter can hit `HNW >= +10` merely by dropping diary openers (`39–43/44` in `CEILING-TEST-RESULT.md`), sounding Hegelian, and cutting invented names—without more original claims than `L` or `W*`.
- **Gameable invention guard:** If Neon fails the corrupted-premise check, Neon remains judge and invention falls back to `lacking()` plus the premise flag—though `CEILING-TEST-RESULT.md` showed judges credit invented claims as "new," `lacking()` misses fabricated causal claims, and `6b`/Best-of-3 optimize against `lacking()`.
- **Single-judge bias:** `TRAINING-5.md` showed Neon and Claude diverged (`100%` vs `88.7%`). Dropping Claude, skipping `X vs W*` on `SEALED`, and allowing `SEALED >= 0` (90% CI) weakens validation.

## 3. Is 17 December feasible on one 24 GB GPU, and where will it slip first?

Unlikely, especially as 35–45% odds imply needing `6b` or `6c`. First slip points:

1. **Guard & Friday timing:** Tonight's 22:20 Guard cutoff blocks Friday's 07:30 probe before the 08:30 renewal slot; `soul-write.md` arrives at 09:00 (after the probe); missing Friday night slips the whole schedule.
2. **Friday throughput & Neon quota:** ~2,800 briefs, thinking lines, and symmetry checks (3× `TRAINING-5.md`, where 920 calls took ~2h50m) plus 88 controls in 5.5h is tight, alongside ~400–550 qualification pairs plus 152 `L vs L2` calls before `NEON-CAPACITY.json` is even measured.
3. **Saturday collision & VRAM/binary risk:** `Training 5` hit 22.4 GiB at `seq 1,536` (`350 W`); 340 steps at `262 W` or `seq 2,048` risks spill. Saturday also packs `b12977` checks (bugs `#28674`/`#26207` could force `L`/`L2` reruns on `b12816`), `SMOKE`, `DEV`/`L3`/`W*`, 6h of council runs, and 1,200 Qwen4 drafts.

## 4. Are the decisions right, missing, or unnecessary?

Delegating routine GPU runs (`1(a)`) while gating `world/`, `mind/`, release, and `6b` (`2(ii)`) is sound. **Missing:** (1) a 17 Dec fallback if adapters fail (`1(d)` leaves Hegel held indefinitely without asking whether `W*` alone can ship or when to pivot to cloud/rented `bf16`); (2) explicit sign-off on single-family Neon judging and 90% CIs; and (3) Welt's merge on `tools/needle.py` instead of self-merging after "Neon's review." **Unnecessary now:** `Optional` traces/Haldane II–III, Dec 18–20 DPO (`2(iii)`), `Qwen4-27B` standing fetches (`6`), Windows account `[later]` (`5`), and UAC/reboot tasks (`4`). Default `1(c)` to "only on my go."

## 5. Is the verdict on Welt's link and the "three Bonsai" council fair?

**Welt's link: fair.** Even setting aside unverified external repo claims (52.7 GiB size, 9-day age, template edits), a 101B MoE cannot fit 24 GB or host 27B LoRAs, abliterated third-party GGUFs violate `LOCAL-MIND.md` Rule 3, and Qwen4 invented in `26–44%` of showings. Offering clean upstream `Qwen3.8-Flash-Next` is balanced.

**"Three Bonsai" council: mostly fair.** Rejecting 2B–9B ~2-bit models for reasoning loss and reusing Welt's fusion form on Qwen's slots (`SMOA`, `D8k`, `DG`) is sound. Yet `Self-MoA` overreaches: `WRITER-LADDER.md` showed plain Qwen is homogeneous (`0` vs `Q4L`'s `25`), so three Qwen drafts may fuse three diary entries, making `DG` and `VS` stronger diversity bets than `SMOA`.

## 6. Five concrete changes, ranked

1. **Close HNW loopholes and allow `W*` release:** Require `novelty-only net > 0`, test `X vs W*` on `SEALED`, and release `W*` (with thinking) if it beats `L` cleanly and no adapter beats `W*`.
2. **Re-scope `6a`:** Train first on essay/review English (`Training 5` works), not 0.85M treatise words, and keep thinking enabled (`mind.py` allows up to 2,048 tokens).
3. **Cut Friday–Saturday scope:** Validate `b12977` *before* running `L`/`L2`; run `QUAL` + `W*` + `L` Friday; defer `6c`, `VS`, `BZ3`, and `DPO` past 17 December.
4. **Keep Claude on `SEALED` and Welt on `tools/needle.py`:** Use Neon for `DEV` triage, require fresh Claude panels on `SEALED`, and bar self-merging the test harness.
5. **Tighten Decisions 1–6:** Default `1(c)` to "only on my go," set a 17 Dec fallback, and strip premature post-17 Dec/UAC items.

END OF REVIEW