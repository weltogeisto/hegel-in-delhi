#!/bin/bash
# W24 (pc/WRITER-LADDER.md): the six arms' requests, made from arm D of the ceiling test with tools/ceiling.py rearm, as declared.
# Run from the repository root (Linux: tools/ceiling.py imports world, which needs fcntl).
set -euo pipefail
F=pc/exports/ceiling-20261124; O=pc/exports/writer-ladder-20261129
# D2: the band. D's 44 requests on the live Qwen, each seed plus one.
python3 tools/ceiling.py rearm --folder $F --from D --arm D2 --keep-budget --out $O/REQUESTS-ladder-D2.jsonl
python3 - $O/REQUESTS-ladder-D2.jsonl <<'EOF'
import json, sys
p = sys.argv[1]
rows = [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]
for r in rows:
    r['params']['seed'] += 1
open(p, 'w', encoding='utf-8', newline='\n').write(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows))
EOF
# Files of Qwen and the fine-tune of Qwen: D's request as it was, thinking with 2,048 tokens.
for a in Q5 QN HM; do python3 tools/ceiling.py rearm --folder $F --from D --arm $a --keep-budget --out $O/REQUESTS-ladder-$a.jsonl; done
# Other families, their own thinking switch on, at its middle setting:
#  Gemma 4: enable_thinking is a plain on/off in its template (no middle setting); on.
#  Muse Glimmer: reasoning_strength, free text, the template's default "high"; "medium" sent.
python3 tools/ceiling.py rearm --folder $F --from D --arm G4 --template '{"enable_thinking": true}' --out $O/REQUESTS-ladder-G4.jsonl
python3 tools/ceiling.py rearm --folder $F --from D --arm MG --template '{"reasoning_strength": "medium"}' --out $O/REQUESTS-ladder-MG.jsonl
#  Qwen4-35B-A3B (added 4 December, pc/WRITER-LADDER.md): reasoning_effort off/low/high/xhigh; of those that think, high is the middle.
python3 tools/ceiling.py rearm --folder $F --from D --arm Q4M --template '{"enable_thinking": true, "reasoning_effort": "high"}' --out $O/REQUESTS-ladder-Q4M.jsonl
# HM4k (added 4 December, pc/WRITER-LADDER.md): HM's requests with the thinking budget doubled and max_tokens raised by the same.
python3 - $O/REQUESTS-ladder-HM.jsonl $O/REQUESTS-ladder-HM4k.jsonl <<'EOF'
import json, sys
rows = [json.loads(l) for l in open(sys.argv[1], encoding='utf-8') if l.strip()]
for r in rows:
    r['params'].update(reasoning_budget_tokens=4096, max_tokens=5196)
    r['id'] = r['id'].replace('HM', 'HM4k', 1)
open(sys.argv[2], 'w', encoding='utf-8', newline='\n').write(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows))
EOF
sha256sum $O/REQUESTS-ladder-*.jsonl
