"""Pack B v2.0: build the files for the model chat (configuration prompt with all inputs embedded).

Usage:
  python tools/build_prompts_v2.py input_b_v2 to_fable_v2

Writes to to_fable_v2/:
  00_prompt_configuration.txt  prompt C (schema + configuration) + the four inputs in their tags
  01b_sense_check_reply.txt    the pre-registered reply to the sense check (same text as v1)
  01_prompt_plan.txt, 02_prompt_pack.txt, 03_prompt_imperfections.txt   (same chat, after acceptance)
  04_prompt_review.txt         (new chat, other model family)
  manifest.txt                 characters and sha256 of every input and output
The inputs are prepared exactly as in v1 (tools/build_prompts.py): interview header lines become one
role line, empty-line runs of the change description collapse. Prints only counts and hashes.
"""
import csv
import hashlib
import io
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from build_prompts import INTERVIEWS, interview, sha  # noqa: E402

TEMPLATES = Path(__file__).resolve().parent.parent / "templates" / "prompts_v2"


def main():
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    cd = src.joinpath("change_description.md").read_text(encoding="utf-8")
    cd = re.sub(r"[ \t]+\n", "\n", cd)
    cd = re.sub(r"\n{3,}", "\n\n", cd).strip() + "\n"
    iv = "\n".join(interview(src / f"{i}.txt", i) for i in INTERVIEWS)
    facts = src.joinpath("facts_b.csv").read_text(encoding="utf-8").strip() + "\n"
    n_facts = sum(1 for _ in csv.DictReader(io.StringIO(facts)))
    spec = src.joinpath("format_spec.md").read_text(encoding="utf-8").strip() + "\n"
    inputs = {"change_description": cd, "interviews": iv, "fakten": facts, "format_spec": spec}
    p0 = TEMPLATES.joinpath("00_prompt_configuration.txt").read_text(encoding="utf-8").rstrip()
    p0 += "\n\n# Inputs\n\n" + "\n".join(f"<{k}>\n{v}</{k}>\n" for k, v in inputs.items())
    files = {"00_prompt_configuration.txt": p0}
    for name in ["01b_sense_check_reply.txt", "01_prompt_plan.txt", "02_prompt_pack.txt",
                 "03_prompt_imperfections.txt", "04_prompt_review.txt"]:
        files[name] = TEMPLATES.joinpath(name).read_text(encoding="utf-8")
    man = ["# Manifest of the model inputs, pack B v2.0 (sha256)", ""]
    for k, v in inputs.items():
        man.append(f"input  {k:<22} {len(v):>7} chars  {sha(v)}")
    man.append(f"facts: {n_facts} rows")
    for name, text in files.items():
        out.joinpath(name).write_text(text, encoding="utf-8")
        man.append(f"output {name:<30} {len(text):>7} chars  {sha(text)}")
    out.joinpath("manifest.txt").write_text("\n".join(man) + "\n", encoding="utf-8")
    print("\n".join(man))


if __name__ == "__main__":
    main()
