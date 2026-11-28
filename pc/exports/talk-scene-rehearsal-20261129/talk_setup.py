"""WSL: the HEGEL_TALK_SCENE rehearsal (pc/TALK-SCENE.md, "Before it goes on"), on Welt's "go" of 29 November, about 00:25 Berlin.
One-day runs, the switch off and on, from two saved mornings: Day 54 (2026-11-24, Guru Nanak Jayanti, his talk at the IIC at 18:30)
and Day 60 (2026-11-30, no holiday, no talk). Main's engine; every other switch as the Pi runs on 28 November.
python3 talk_setup.py ENGINE_COMMIT MODEL_SHA256 N:COMMIT:DATE:PREV [N:COMMIT:DATE:PREV ...]
(reads talk-engine.tar and talk-morning-N.tar from the scratchpad). Arms: offN, onN."""
import hashlib, json, os, shutil, subprocess, sys
from pathlib import Path
WSP = Path("/mnt/c/Users/hendr/AppData/Local/Temp/claude/cd74254ce8d0a965/206bd0ad-34b9-4f26-88b8-6e818bc0ce46/scratchpad")
B = Path(os.environ.get("TALK_B", "/home/ai/talk"))
EC, MODEL = sys.argv[1:3]
MORNINGS = [m.split(":") for m in sys.argv[3:]]
if B.exists(): sys.exit(f"{B} exists")
(B / "engine").mkdir(parents=True)
subprocess.run(["tar", "-xf", str(WSP / "talk-engine.tar"), "-C", str(B / "engine")], check=True)
# The Pi's HEGEL_* switch lines, read 29 November about 00:00, less the clock shift, the pause while the PC is away, and the Pi's own
# port, branch and push. The same eleven as nights 3 and 4.
BASE = ["HEGEL_SOUL_FILE=mind/soul-ordinary.md", "HEGEL_DECISION_DRAWS=4", "HEGEL_CORRESPONDENT=1", "HEGEL_STREET=1",
        "HEGEL_RAMESH_DAYS=1", "HEGEL_KEEP_DRAWS=1", "HEGEL_SHELF_ADDITIONS=1", "HEGEL_WORLD_REPAIRS=1", "HEGEL_CULTURE=1",
        "HEGEL_KEEP_TIME=1", "HEGEL_FILE_ACT=1"]
srv = []
for p in os.listdir("/proc"):
    if not p.isdigit(): continue
    try:
        if Path(f"/proc/{p}/comm").read_text().strip() != "llama-server": continue
        raw = Path(f"/proc/{p}/cmdline").read_bytes()
    except OSError: continue
    argv = raw.rstrip(b"\0").split(b"\0")
    if b"8082" in argv:
        srv.append({"pid": int(p), "argv": [a.decode() for a in argv], "argv_sha256": hashlib.sha256(raw).hexdigest(), "cwd": os.readlink(f"/proc/{p}/cwd")})
assert len(srv) == 1, srv
srv = srv[0]; srv["model_sha256"] = MODEL
srv["pin_matches"] = srv["argv_sha256"] == "1944b782a1c3557851d1c3639e04e43072e6c2a6e8eff6e96978f96d6e48d6b0"
for N, MC, DATE, PREV in MORNINGS:
    mdir, tmp = B / f"morning{N}", B / f"m{N}"
    mdir.mkdir(); tmp.mkdir()
    subprocess.run(["tar", "-xf", str(WSP / f"talk-morning-{N}.tar"), "-C", str(tmp), "docs"], check=True)
    shutil.copytree(tmp / "docs", mdir, dirs_exist_ok=True); shutil.rmtree(tmp)
    h = hashlib.sha256(); files = sorted(x for x in mdir.rglob("*") if x.is_file())
    for p in files:
        h.update(str(p.relative_to(mdir)).encode() + b"\0" + hashlib.sha256(p.read_bytes()).hexdigest().encode() + b"\n")
    assert json.loads((mdir / "days" / f"{PREV}.json").read_text()).get("complete"), f"{PREV} not complete in the morning of Day {N}"
    morning = {"commit": MC, "note": f"shadow at 'Day {N} begins'", "files": len(files), "tree_sha256": h.hexdigest(),
               "previous_day": PREV, "previous_complete": True, "date": DATE}
    for arm, sw in ((f"off{N}", BASE), (f"on{N}", BASE + ["HEGEL_TALK_SCENE=1"])):
        a = B / arm; a.mkdir()
        (a / "engine").symlink_to(B / "engine"); (a / "morning").symlink_to(mdir)
        (a / "ENGINE").write_text(f"{EC[:8]} (git archive of main, which holds HEGEL_TALK_SCENE) with the morning of shadow {MC[:7]}\n")
        (a / "MORNING.json").write_text(json.dumps(morning, indent=1) + "\n")
        (a / "SWITCHES.json").write_text(json.dumps(sw) + "\n")
        (a / "SERVER.json").write_text(json.dumps(srv, indent=1) + "\n")
        for f in ("night4_run.py", "night4_run.sh", "night4_finish.py"): shutil.copyfile(WSP / f, a / f)
    print("MORNING", N, json.dumps(morning))
print("SERVER", json.dumps({k: srv[k] for k in ("pid", "argv_sha256", "pin_matches")}))
