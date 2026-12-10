"""Neon's packet for Training 5's reading (pc/TRAINING-5.md: "Neon reads after"), built on the PC without the keys.
The folders are what tools/voice4.cmd_packet writes with essay5_read's READER. Their r1..r6 labels are recovered from the
sealed Claude ballots' pair ids only (their answers are not looked at), so Neon's ballots score with the same PACKET-KEY."""
import json, sys
from pathlib import Path
sys.path.insert(0, 'tools')
import voice4, essay5_read
F = Path('pc/exports/training5-read-20261210'); OUT = Path(sys.argv[1])
sheets = {p.name[6:-6]: [json.loads(l) for l in p.open(encoding='utf-8')] for p in F.glob('SHEET-*.jsonl')}
pairsets = {n: frozenset(r['pair'] for r in s) for n, s in sheets.items()}
labels = {}
for i in range(1, 7):
    ids = frozenset(json.loads(l)['pair'] for l in (F / 'ballots' / f'claude-r{i}.jsonl').open(encoding='utf-8'))
    m = [n for n, s in pairsets.items() if s == ids]
    assert len(m) == 1, (i, m)
    labels[f'r{i}'] = m[0]
assert sorted(labels.values()) == sorted(sheets)
for label, n in labels.items():
    sheet, d = sheets[n], OUT / label
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{label}.txt").write_text("".join(f"################ PAIR {i + 1} ################\npair: {r['pair']}\n\n======== TEXT X ========\n{r['X']}\n\n"
                                            f"======== TEXT Y ========\n{r['Y']}\n\n" for i, r in enumerate(sheet)), encoding="utf-8")
    (d / f"{label}.pairs").write_text("\n".join(r["pair"] for r in sheet) + "\n", encoding="utf-8")
    (d / "check.py").write_text(voice4.PAIR_CHECK, encoding="utf-8")
    (d / "PROMPT.md").write_text(essay5_read.READER.format(input=f"{label}.txt", n=len(sheet), output=f"{label}.out.jsonl", check=f"python3 check.py {label}") + "\n", encoding="utf-8")
print(json.dumps({k: len(sheets[v]) for k, v in labels.items()}))
