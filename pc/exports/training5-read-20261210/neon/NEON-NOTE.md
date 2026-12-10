# Training 5's reading by Neon (PC seat, 10 December 2026)

On Welt's word in the PC session ("you work together with antigravity"), and `pc/TRAINING-5.md`: "Neon reads after".

- **The packet:** the six folders `r1`–`r6` were built on the PC by `build_packet.py`, from main `c51ae100` without the keys. Their files are the ones `tools/voice4.cmd_packet` writes with `essay5_read.READER`. Each label `rN` was matched to its sheet by the pair ids of the sealed `claude-rN.jsonl` only, and those ballots' answers were not read. So `neon-rN` reads the same sheet as `claude-rN`, and both score with the same `PACKET-KEY.json`.
- **The reading:** one fresh Antigravity conversation per folder, model "pro", started by `run-neon.sh` (the ids are in `conversations.txt`). Each folder's `PROMPT.md` was the message, after one line naming the folder. Every folder's `check.py` gave ALL OK on the first try, between 10:20 and 10:56 Berlin. The one who started them read neither texts nor answers.
- **Isolation:** Antigravity has no folder sandbox, as for W30. The six conversations' records name no file outside their own folder, apart from Antigravity's own configuration.
- **Seen when sealing, and reported as it is:** `neon-r1`, `r2`, `r3` and `r6` have the same sha256 as `claude-r1`, `r2`, `r3` and `r6`. On those four sheets the two families gave the same answer to every pair. The answers themselves were not opened.
- **Seals:** in `../SEALS.json`, added with `tools/essay5_read.py seal` before any key. The keys are not in the repository.
