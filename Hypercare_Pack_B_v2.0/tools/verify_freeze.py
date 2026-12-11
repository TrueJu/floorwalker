"""Check that pack B is unchanged since the freeze.

Usage (from the top folder of the pack):  python tools/verify_freeze.py [FREEZE_RECORD]
- Without an argument it uses the newest freeze record (FREEZE_pack_b_v*.md, here or in documentation/);
  v1.0 in the working folder: python tools/verify_freeze.py FREEZE_pack_b_v1.0.md
- Compares the sha256 of every file it lists with the file on disk. A file that was moved into
  another subfolder is found by its name.
Exit code 0 = all OK, 1 = a file is missing or changed.
"""
import hashlib
import re
import sys
from pathlib import Path

root = Path.cwd()
# without an argument: the newest record (FREEZE_pack_b_v2.0.md before v1.0), in this folder or in documentation/
cands = [Path(sys.argv[1])] if len(sys.argv) > 1 else sorted(
    list(root.glob("FREEZE_pack_b_v*.md")) + list((root / "documentation").glob("FREEZE_pack_b_v*.md")),
    key=lambda c: c.name, reverse=True)
rec = next((c for c in cands if c.exists()), None)
if rec is None:
    raise SystemExit("freeze record not found; run this from the top folder of the pack")
bad = 0
for h, p in re.findall(r"^([0-9a-f]{64})\s+(\S+)$", rec.read_text(encoding="utf-8"), re.M):
    f = root / p
    if not f.exists():
        hits = [x for x in root.rglob(Path(p).name) if "raw" not in x.parts and x.parent.name == Path(p).parent.name] \
            or [x for x in root.rglob(Path(p).name) if "raw" not in x.parts]
        f = hits[0] if len(hits) == 1 else f
    ok = f.exists() and hashlib.sha256(f.read_bytes()).hexdigest() == h
    bad += not ok
    shown = f.relative_to(root).as_posix() if f.exists() else p
    print(f"{shown}: {'OK' if ok else 'MISSING' if not f.exists() else 'CHANGED'}")
print("all files unchanged" if not bad else f"{bad} file(s) missing or changed")
sys.exit(1 if bad else 0)
