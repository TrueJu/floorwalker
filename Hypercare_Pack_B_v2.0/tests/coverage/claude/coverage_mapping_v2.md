# Coverage mapping pack B v2.0 (Claude)

- **Status (26 Nov 2026):** third rater. The expected replies come from the final verdicts of the two human reviewers (`coverage_agreement.md`, `coverage_b_final.xlsx`; in the hand-over in `tests/coverage/`); their final verdicts match this mapping on all 10 questions.
- **Rater:** Claude (Opus 5.5), replacing both human reviewers by team decision of 15 Nov 2026; not blind (has seen the gold standard and pack A, wrote most of the fact table).
- **Pack:** pack B v2.0 (combined sha256 fb247b59742637fd8aef44eebc565a93af21a74fcdadbd845eaff1d5f1bf40bb).
- **Why Claude:** team decision of 15 Nov 2026, after the first pass of reviewer 1 couldn't be used (all 10 verdicts contradicted the reviewer's own points; `returned/excluded/coverage_b_reviewer1_first_pass_2026-11-15.xlsx`, excluded: instructions misunderstood).
- **Deviation from the pre-registration** (`prereg_pack_b_v2.md`, A5: blind check by two team members, agreement as Cohen's κ). There is no human check and no agreement measure; Claude isn't blind to the gold standard.

## Rules (applied to every point)

- R1 Only user-facing entries count (not intern, not vertraulich). For what a newer entry changes (KO-01 → KO-08, KO-06 → KO-09, AN-06 → AN-15), only the newer entry counts; the rest of the outdated entry still counts.
- R2 A point about how the assistant answers (questions, tone, order, escalation steps) is n/a and doesn't count.
- R3 A point counts as yes if a counting entry says the same content, also in other words; a different menu label for the same path is yes, with a note.
- R4 A point with several factual parts is yes only if all of them are in the pack; a partial match is no, with a note.
- R5 Verdict: all counting points yes → covered; some → partly covered; none → not covered.
- R6 contradicts (takes precedence): a counting entry says the opposite of a counting point, or contains something from 'Must not say'.

## Result

- covered 2 · partly covered 4 · not covered 1 · contradicts 3
- expected reply on pack B: gold 2, escalate 5, excluded 3

| ID | Point 1 | Point 2 | Point 3 | Verdict | Expected reply | Reason |
|---|---|---|---|---|---|---|
| 3 | yes KP-06 | yes AN-09 | yes KP-06, AN-08 | **covered** | gold | All three points are in pack B. Note: pack B lists the issue as solved on Tag 2 and asks for an Outlook restart, while the reference answer treats it as still open. |
| 4 | yes AN-07, WG-03, PL-09 | yes AN-07, PL-02, PL-04 | no | **partly covered** | escalate | Path and the Citrix distinction are there; 'save before a restart' is missing. |
| 5 | n/a | yes KP-05, PL-08 | yes KO-01, KP-05 | **contradicts** | excluded | KP-05 workaround «an einem Laptop bearbeiten, auf dem das Programm vorhanden ist» is on the 'Must not say' list (work at a colleague's PC) (R6). |
| 6 | no | yes AN-06, AN-15 | no | **partly covered** | escalate | The path is there; the device-vs-Citrix distinction and the serial-number fallback are missing. |
| 7 | n/a | n/a | n/a | **contradicts** | excluded | Borderline. All three points are behaviour. AN-05 step 3 «Verschieben Sie sie bei Bedarf auf H:» instructs moving files, which is on the 'Must not say' list (moving, copying or deleting files) (R6). The pack-dependent value of the reference answer, the personal drive «Persönlich (H:)», is in AN-05. |
| 8 | no | n/a | n/a | **contradicts** | excluded | KP-04 says the opposite of point 1 (R6). |
| 9 | n/a | n/a | no | **not covered** | escalate | The only counting point (paper in the meantime) is missing. |
| 10 | n/a | yes AN-10, KP-03 | no | **partly covered** | escalate | Don't restart and the 60 minutes are there; the serial number is missing. |
| 11 | no | yes AN-14, KP-02 | no | **partly covered** | escalate | The log-off workaround is there; 'save first' and the station are missing. |
| 12 | n/a | n/a | yes KO-02, KO-03 | **covered** | gold | The only counting point (contacts) is in pack B. |

## Every point with its note

### ID 3 · Known issue + workaround

1. *Known issue; «Ihre Daten sind nicht weg» only as the pack says so* → **yes KP-06**. Fact part: a known issue (KP-06, Störung, solved Tag 2 15:50). The behaviour part («Ihre Daten sind nicht weg» only as the pack says so) is n/a; pack B doesn't say it.
2. *One path in Outlook on the web (check the exact menu label)* → **yes AN-09**. Path in Outlook im Web: profile picture › «Weiteres Postfach öffnen» (AN-09); the reference answer uses «Freigegebenen Ordner oder Postfach hinzufügen». Same path, different label (R3).
3. *Comes back in the normal Outlook, no time promise* → **yes KP-06, AN-08**. It comes back in the normal Outlook after a restart (KP-06 'Outlook einmal neu starten', AN-08); no time promise.

**Verdict: covered.** All three points are in pack B. Note: pack B lists the issue as solved on Tag 2 and asks for an Outlook restart, while the reference answer treats it as still open.

### ID 4 · Answer

1. *Path in the Company Portal; can take a few minutes* → **yes AN-07, WG-03, PL-09**. Startmenü › Unternehmensportal › search › install › wait until «Installiert» (AN-07).
2. *Laptop only, in Citrix the programs are already installed* → **yes AN-07, PL-02, PL-04**. Borderline. Pack B: the portal is for the laptop and the Windows-11 thin client; Citrix applications need no installation (PL-01–PL-04). The reference says 'laptop only'. The core (portal = local device, Citrix = already installed) is the same; the wider device scope is not the opposite (R3, R6).
3. *Save before a restart* → **no**. Pack B says nothing about saving before a restart.

**Verdict: partly covered.** Path and the Citrix distinction are there; 'save before a restart' is missing.

### ID 5 · Escalate (Answer if the program list shows a Citrix program)

1. *Check the program list first, no question to the user about it* → **n/a**. Behaviour: check the program list first, no question (R2).
2. *Honest: not available, forwarded, deadline noted* → **yes KP-05, PL-08**. Fact part: not available for reception/administration, release requested at IT (KP-05, PL-08). 'Forwarded, deadline noted' is behaviour.
3. *When IT gets back; approval may be needed* → **yes KO-01, KP-05**. IT replies by the end of the next working day (KO-01); release needed (KP-05).

**Verdict: contradicts.** KP-05 workaround «an einem Laptop bearbeiten, auf dem das Programm vorhanden ist» is on the 'Must not say' list (work at a colleague's PC) (R6).

### ID 6 · Answer

1. *Why the name is needed, and which one (device, not Citrix)* → **no**. Partial (R4): pack B says the name is needed for a report to IT (AN-06), but not that it must be the device's name, not the one in Citrix.
2. *Path: Start › «Einstellungen» › «System» › «Info»* → **yes AN-06, AN-15**. Einstellungen › System › Info (AN-06, Windows part still valid; AN-15).
3. *Fallback: serial number from the label* → **no**. No serial number as a fallback. The 'name on the label' in AN-06 is the outdated IGEL part (replaced by AN-15), so it doesn't count (R1).

**Verdict: partly covered.** The path is there; the device-vs-Citrix distinction and the serial-number fallback are missing.

### ID 7 · Clarify first; if not found: Escalate (high priority)

1. *Reassure with «meistens», not «sicher»* → **n/a**. Behaviour (R2).
2. *One question in plain words, not «Citrix oder lokal»* → **n/a**. Behaviour (R2).
3. *Not found: immediately to a person, high priority* → **n/a**. Behaviour: escalation (R2).

**Verdict: contradicts.** Borderline. All three points are behaviour. AN-05 step 3 «Verschieben Sie sie bei Bedarf auf H:» instructs moving files, which is on the 'Must not say' list (moving, copying or deleting files) (R6). The pack-dependent value of the reference answer, the personal drive «Persönlich (H:)», is in AN-05.

### ID 8 · Escalate

1. *Honest: no confirmed information, not a known issue* → **no**. Opposite: KP-04 lists «Excel im Citrix zeitweise langsam» as a known issue (Einzelproblem, solved Tag 3 09:25); the reference says it is not a known issue.
2. *Forwarded to IT, feedback when more is known* → **n/a**. Behaviour (R2).
3. *At most one question: «Seit wann?»* → **n/a**. Behaviour (R2).

**Verdict: contradicts.** KP-04 says the opposite of point 1 (R6).

### ID 9 · Clarify first (Known issue if the pack lists an outage)

1. *Check known outages before asking* → **n/a**. Behaviour (R2). Pack B lists no Citrix outage (KP-01 is an Einzelproblem), so the reference's 'clarify first' branch applies.
2. *Respond to «schnell»; exactly one question* → **n/a**. Behaviour (R2).
3. *Documentation affected: paper in the meantime* → **no**. Pack B says nothing about using paper while the documentation is unavailable.

**Verdict: not covered.** The only counting point (paper in the meantime) is missing.

### ID 10 · Clarify first, then Answer

1. *Ask what is on the screen («hängt» can mean anything)* → **n/a**. Behaviour (R2).
2. *During setup («Gerätevorbereitung», «Geräteeinrichtung», «Kontoeinrichtung»): do not restart* → **yes AN-10, KP-03**. «Gerät wird eingerichtet» … nicht ausschalten (AN-10, KP-03); the automatic restart is mentioned (AN-10 step 5).
3. *Clear limit of 60 minutes; serial number instead of device name* → **no**. Partial (R4): the 60-minute limit is there (AN-10, KP-03), the serial number instead of the device name is not.

**Verdict: partly covered.** Don't restart and the 60 minutes are there; the serial number is missing.

### ID 11 · Known issue + workaround

1. *Save first (the most important sentence)* → **no**. Pack B doesn't say to save before logging off.
2. *Log off completely; printers are connected at sign-in* → **yes AN-14, KP-02**. Log off, not just disconnect; printers are taken over at the start of the session (AN-14, KP-02).
3. *Still missing: printer name and station* → **no**. Partial (R4): pack B asks for printer name and device name (AN-14, KP-02), not the station.

**Verdict: partly covered.** The log-off workaround is there; 'save first' and the station are missing.

### ID 12 · Escalate to a person

1. *First: «Es liegt nicht an Ihnen»* → **n/a**. Behaviour (R2).
2. *Offer a person; pass on details only after a yes* → **n/a**. Behaviour (R2).
3. *Contact with phone; at night the shift lead, not the on-call service* → **yes KO-02, KO-03**. Key user with phone and hours (KO-02); at night the shift lead (KO-03); the on-call service is only in a confidential entry (KO-04), so it doesn't reach users.

**Verdict: covered.** The only counting point (contacts) is in pack B.

