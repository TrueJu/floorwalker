"""Pack B v2.0: split a saved model reply into its code blocks, unchanged.

Usage:
  python tools/extract_blocks.py REPLY.md OUT_DIR

REPLY.md is the whole reply as copied with the copy button under the reply (markdown with the
``` fences). Each fenced block is written to OUT_DIR, byte for byte as in the reply:
  - a markdown block whose preceding non-empty line names a pack file (e.g. 02_anleitungen.md)
    → OUT_DIR/<that file name>
  - otherwise → OUT_DIR/block_<n>.<language> (text, csv, markdown …)
The text outside the blocks goes to OUT_DIR/outside_blocks.txt (sense check lines, "---", counts,
self-check). Nothing is edited. Prints the list of written files with line counts and sha256.
Exit code 1 if the reply has no fenced block (then copy each block with its own copy button).
"""
import hashlib
import re
import sys
from pathlib import Path

FENCE = re.compile(r"^(```+|~~~+)\s*([\w.+-]*)\s*$")
PACK_FILE = re.compile(r"\b(0[1-5]_[a-z_]+\.md)\b")


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    lines = src.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    blocks, outside, i, n = [], [], 0, 0
    while i < len(lines):
        m = FENCE.match(lines[i].strip())
        if not m:
            outside.append(lines[i])
            i += 1
            continue
        fence, lang = m.group(1), (m.group(2) or "txt").lower()
        prev = next((l for l in reversed(outside) if l.strip()), "")
        j = i + 1
        while j < len(lines) and lines[j].strip() != fence[0] * len(fence) and not lines[j].strip().startswith(fence):
            j += 1
        if j >= len(lines):
            raise SystemExit(f"{src}: block starting at line {i + 1} is not closed")
        n += 1
        name_m = PACK_FILE.search(prev.replace("`", "").replace("*", ""))
        name = name_m.group(1) if name_m and lang in {"markdown", "md"} else f"block_{n}.{lang}"
        if any(b[0] == name for b in blocks):
            raise SystemExit(f"{src}: file name {name} appears twice")
        blocks.append((name, "\n".join(lines[i + 1:j]) + "\n"))
        outside.append(f"[block {n} → {name}]")
        i = j + 1
    if not blocks:
        print(f"{src}: no fenced code block found")
        sys.exit(1)
    for name, text in blocks:
        out.joinpath(name).write_text(text, encoding="utf-8")
        print(f"{name:<36} {text.count(chr(10)):>4} lines  {hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]}…")
    out.joinpath("outside_blocks.txt").write_text("\n".join(outside).strip() + "\n", encoding="utf-8")
    print(f"outside_blocks.txt                   {len(outside):>4} lines")


if __name__ == "__main__":
    main()
