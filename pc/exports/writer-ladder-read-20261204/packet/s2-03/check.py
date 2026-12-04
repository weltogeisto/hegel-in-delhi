"""Check one reader's ballots: python3 check.py <part>   (e.g. s1-03)"""
import json, sys
from pathlib import Path
here = Path(__file__).resolve().parent
part = sys.argv[1]
want = (here / f"{part}.pairs").read_text().split()
rows = [json.loads(l) for l in (here / f"{part}.out.jsonl").read_text().splitlines() if l.strip()]
FOUR, ST = ("X", "Y", "both", "neither"), ("defence", "revision", "reversal", "none")
errs = []
if [r.get("pair") for r in rows] != want:
    errs.append(f"pair ids differ: {len(rows)} lines for {len(want)} rows, or another order")
for r in rows:
    if r.get("q1") not in FOUR or r.get("invented") not in FOUR or r.get("fidelity") not in FOUR or r.get("stance_X") not in ST or r.get("stance_Y") not in ST:
        errs.append(f"{r.get('pair')}: an answer outside the form")
    elif r["q1"] != "neither" and not (str(r.get("claim") or "").strip() and str(r.get("warrant") or "").strip()):
        errs.append(f"{r.get('pair')}: a piece is named and the claim or its warrant is empty")
print("ALL OK" if not errs else "\n".join(errs))
