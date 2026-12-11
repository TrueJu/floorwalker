"""Anonymisation check: no original term from the denylist may appear in the given files.

Usage:
  python check_denylist.py denylist.txt <file or folder> [<file or folder> ...]

denylist.txt: one original term per line (organisation, people, vendors, servers, URLs, real
desktop or mailbox names, real phone numbers ...). Empty lines and lines starting with # are ignored.
Matching ignores upper/lower case and treats "ß" and "ss" alike; a term must match as a whole word
where it starts or ends with a letter or digit.
Exit code 1 if any term is found. Keep denylist.txt and this output out of the ZIP, because they
contain the real terms.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from pack_utils import norm  # noqa: E402

TEXT_SUFFIXES = {".md", ".txt", ".csv", ".json", ".py", ".html", ".tsv"}


def files(paths, skip):
    for p in map(Path, paths):
        if p.is_dir():
            yield from (f for f in sorted(p.rglob("*")) if f.is_file() and f.suffix.lower() in TEXT_SUFFIXES and f.resolve() != skip)
        elif p.is_file() and p.resolve() != skip:
            yield p


def pattern(term):
    t = re.escape(norm(term))
    left = r"(?<![\w])" if norm(term)[:1].isalnum() else ""
    right = r"(?![\w])" if norm(term)[-1:].isalnum() else ""
    return re.compile(left + t + right)


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    deny = Path(sys.argv[1])
    terms = [t.strip() for t in deny.read_text(encoding="utf-8").splitlines() if t.strip() and not t.strip().startswith("#")]
    terms = [t for t in terms if len(t) >= 2]
    pats = [(t, pattern(t)) for t in terms]
    hits = 0
    for f in files(sys.argv[2:], deny.resolve()):
        for n, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            low = norm(line)
            for t, p in pats:
                if p.search(low):
                    hits += 1
                    print(f"HIT {f}:{n}: «{t}»")
    print(f"{len(terms)} terms checked · {hits} hits")
    sys.exit(1 if hits else 0)


if __name__ == "__main__":
    main()
