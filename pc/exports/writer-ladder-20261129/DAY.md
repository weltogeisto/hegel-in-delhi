# W24, the day's part (2 December 2026, PC seat)

On Welt's "you have the go" (2 December, 11:00 Berlin) and the cloud's order of that morning: the four files, the sealed box, the requests. Nothing here has served a candidate or read a reply.

## The four files (`FETCH.jsonl`, `fetch-log.txt`)
Each downloaded from the repository named in `pc/WRITER-LADDER.md` and checked against that repository's own listing (size and LFS sha256). All four match.

| Arm | File | Folder on the PC | sha256 |
|---|---|---|---|
| QN | unsloth `Qwen3.8-27B-UD-Q4_K_M.gguf` (UD3.1, 11 Nov) | `C:\AI\models\Qwen3.8-27B-UD31` | `1bce504d…c529` |
| G4 | google `gemma-4-31B_q4_0-it.gguf` | `C:\AI\models\Gemma-4-31B` | `179cfb99…874b` |
| MG | meta-models `Muse-Glimmer-30B-KQuant-17GB-Q4_K_M.gguf` | `C:\AI\models\Muse-Glimmer-30B` | `4cc57c0f…f60e` |
| HM | bartowski `Altworld_Hemmingway-1-Q4_K_M.gguf` | `C:\AI\models\Hemmingway-1` | `c029ba6c…7085e` |

## The sealed box (`box/`, `proof/`)
`box.sh` runs, as root in WSL, `unshare` with its own network, mounts, pids, IPC and hostname; inside, everything runs as nobody with no capability and no new privileges. It sees the newest llama.cpp (b12816) and one model folder read-only, the requests read-only, one folder for replies; `/mnt`, `/home`, `/root`, `/run/WSL` are empty, and `/init` (WSL's way to start a Windows program) is replaced. `checks.py` runs first in every box and nothing starts unless all 11 checks hold (`proof/BOX-CHECKS.json`): no interface but loopback, no connection out (internet, the live 8082, the LAN), no DNS, no Windows drive and no key visible, writable only its replies folder and /tmp, no mount, a user namespace reveals nothing, no Windows program runs, its own processes only, and the card answers.
**Proven** with the trusted file (the live Qwen Q4, sha `322e194f…`), 11:08–11:09: served inside on b12816 (`-ngl 8 -c 4096 -np 1`, beside the live server, which was not touched), 2 of 2 requests answered (`proof/`).

## What the files say about themselves (`meta/`, `templates/`), read inside the box
Metadata read by `ggufmeta.py` (standard library only; no tensor read). All four carry a single chat template; read in full for commands, links or downloads: **none in any**.
- QN: `qwen35`, 27B, Unsloth; its template is byte-identical to the live file's (`12827f24…`).
- HM: `qwen35`, 27B, base Qwen3.8 27B, `finetune` empty; template 8,952 bytes, the size of its maker's `chat_template.jinja`: an older form of Qwen's (system messages not merged). For the night: served with the live Qwen template (`--chat-template-file`, `templates/Q4live.chat_template.jinja`), so its arm renders exactly D's prompt (`pc/LOCAL-MIND.md`, Security 4).
- G4: `gemma4`, 31B, Q4_0; thinking is `enable_thinking`, on or off.
- MG: `muse-glimmer`, 28B by its own label, no licence field; thinking is `reasoning_strength`, free text, default "high". Tool-call markup only.

## The requests (`make_requests.sh`, `REQUESTS-ladder-*.jsonl`)
Made with `tools/ceiling.py rearm --from D` as declared, under WSL. Each 44 requests; messages and schema equal D's in every one (checked).
- D2: `--keep-budget`, each seed plus one. Q5, QN, HM: `--keep-budget` (thinking 2,048, max_tokens 3,148).
- G4: `--template {"enable_thinking": true}` (no middle setting exists). MG: `--template {"reasoning_strength": "medium"}` (the middle of low, medium, high; the template's default is high).

## Not yet
The night's arms (after Training 4 gives the card back), Training 4's rehearsal and run, by his sleep. Nothing is loaded for him.
