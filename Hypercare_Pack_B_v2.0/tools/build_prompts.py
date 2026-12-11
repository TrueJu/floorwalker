"""Step 7: build the files for the model chat from input_b/ (prompt 1 with all inputs embedded in tags).

Usage:
  python tools/build_prompts.py input_b to_fable

Writes to to_fable/:
  01_prompt_plan.txt         prompt 1 (plan B3) + the four inputs in the tags the prompt names:
                             <change_description>, <interviews>, <fakten>, <format_spec>
  01b_sense_check_reply.txt  the pre-registered reply to the model's sense check
  02_prompt_pack.txt, 03_prompt_imperfections.txt   prompts 2 and 3 (same chat)
  04_prompt_review.txt       prompt 4 (new chat, other model family; the pack is pasted below it)
  manifest.txt               characters and sha256 of every input and output

Model copy only (input_b/ stays unchanged):
  - interviews: the four header lines (appendix number, calendar dates, duration, transcription
    tool) become one line "## Interview E01 · participant: <role>"; the transcript is unchanged
  - change description: runs of empty lines (left from the minimisation) collapse into one
Prints only counts and hashes, never content.
"""
import argparse
import csv
import hashlib
import io
import re
from pathlib import Path

INTERVIEWS = ["E01", "E02", "E03", "E04", "S01", "S02"]
TEMPLATES = Path(__file__).resolve().parent.parent / "templates" / "prompts"


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def interview(path, iid):
    lines = path.read_text(encoding="utf-8").splitlines()
    head = next((i for i, l in enumerate(lines[:8]) if l.startswith("Interviewer (I):")), None)
    if head is None:
        raise SystemExit(f"{path.name}: header line 'Interviewer (I): …' not found")
    m = re.search(r"Participant:\s*[A-Z]\d{2},\s*(.+)$", lines[head])
    role = m.group(1).strip() if m else "n/a"
    body = "\n".join(lines[head + 1:]).strip()
    return f"## Interview {iid} · participant: {role}\n{body}\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input_dir")
    ap.add_argument("out_dir")
    a = ap.parse_args()
    src, out = Path(a.input_dir), Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    cd = src.joinpath("change_description.md").read_text(encoding="utf-8")
    cd = re.sub(r"[ \t]+\n", "\n", cd)
    cd = re.sub(r"\n{3,}", "\n\n", cd).strip() + "\n"
    iv = "\n".join(interview(src / f"{i}.txt", i) for i in INTERVIEWS)
    facts = src.joinpath("facts_b.csv").read_text(encoding="utf-8").strip() + "\n"
    n_facts = sum(1 for _ in csv.DictReader(io.StringIO(facts)))
    spec = src.joinpath("format_spec.md").read_text(encoding="utf-8").strip() + "\n"

    inputs = {"change_description": cd, "interviews": iv, "fakten": facts, "format_spec": spec}
    p1 = TEMPLATES.joinpath("01_prompt_plan.txt").read_text(encoding="utf-8").rstrip()
    p1 += "\n\n# Inputs\n\n" + "\n".join(f"<{k}>\n{v}</{k}>\n" for k, v in inputs.items())

    files = {"01_prompt_plan.txt": p1}
    for name in ["01b_sense_check_reply.txt", "02_prompt_pack.txt", "03_prompt_imperfections.txt", "04_prompt_review.txt"]:
        files[name] = TEMPLATES.joinpath(name).read_text(encoding="utf-8")
    man = ["# Manifest of the model inputs (sha256)", ""]
    for k, v in inputs.items():
        man.append(f"input  {k:<22} {len(v):>7} chars  {sha(v)}")
    man.append(f"facts: {n_facts} rows")
    for name, text in files.items():
        out.joinpath(name).write_text(text, encoding="utf-8")
        man.append(f"output {name:<28} {len(text):>7} chars  {sha(text)}")
    out.joinpath("manifest.txt").write_text("\n".join(man) + "\n", encoding="utf-8")
    print("\n".join(man))


if __name__ == "__main__":
    main()
