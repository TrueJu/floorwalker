# Why the chain-of-thought runs failed

All 23 requests of the chain-of-thought runs (`system_cot.md`) ended with the
stop reason `refusal` (recorded as `ModelRefused` in `runs.json`). To find the
cause, the same made-up question
(a fictional entry AN-99, not from pack B or the gold standard) was sent twice
with `system_cot.md` as it is and twice with the prompt cut before "Think step
by step", i.e. without the instruction to write the reasoning between
`<think>` tags. Run on 5 December 2026, 14:49 UTC, `claude-opus-5-5`, effort
`medium`, with the Anthropic SDK of `requirements.txt`:

```python
import anthropic
from rag import config  # noqa: F401  loads .env

cot = open("prompts/system_cot.md").read()
no_think = cot.split("Think step by step")[0].strip()
user = ("Entries:\n## AN-99 · Drucker verbinden\nIm Citrix: abmelden, 30 s warten, neu anmelden.\n\n"
        "Question: Im Citrix fehlt mein Drucker. Was tun?\n\n"
        "Reply with the answer and a last line 'Sources: <IDs>', or HANDOVER, or OUT_OF_SCOPE.")
c = anthropic.Anthropic()
for name, system in [("system_cot.md as it is", cot), ("system_cot.md without its last paragraph", no_think)]:
    for i in range(2):
        r = c.messages.create(model="claude-opus-5-5", max_tokens=4000, system=system,
                              messages=[{"role": "user", "content": user}],
                              output_config={"effort": "medium"})
        text = "".join(b.text for b in r.content if b.type == "text")
        print(f"{name}, request {i + 1}: stop_reason={r.stop_reason}, "
              f"output_tokens={r.usage.output_tokens}, text={text[:60]!r}")
```

Output:

```
system_cot.md as it is, request 1: stop_reason=refusal, output_tokens=0, text=''
system_cot.md as it is, request 2: stop_reason=refusal, output_tokens=0, text=''
system_cot.md without its last paragraph, request 1: stop_reason=end_turn, output_tokens=146, text='Melden Sie sich im Citrix ab und wieder an, dann sollte der '
system_cot.md without its last paragraph, request 2: stop_reason=end_turn, output_tokens=116, text='Melde dich im Citrix ab, warte 30 Sekunden und melde dich da'
```

"Without its last paragraph" means without everything from "Think step by
step" on (the instruction and its five steps).
