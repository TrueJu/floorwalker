# Extra test for pack B v2.0: pre-declaration

- **Status: DRAFT.** It becomes binding once two team members have approved it (sign-off table below), and in any case before the first test run.
- **Pack:** pack B v2.0 (combined sha256 fb247b59742637fd8aef44eebc565a93af21a74fcdadbd845eaff1d5f1bf40bb)
- **Why:** the 10 gold questions hardly measure the planted errors, and the questions rated "contradicts" fall out of the main test. The extra test closes both gaps. It's reported **separately** and never merged into the numbers of the main test (H1).
- **Drafted by:** Claude (Opus), from the frozen pack B v2.0 only. It's checked and approved by two team members.
- **Part a:** ID 5, 7 and 8, rated "contradicts" in the final verdicts of the two reviewers (26 Nov 2026, `tests/coverage/coverage_b_final.xlsx`). The reference answers are drafted and added here before approval.

## Rules (fixed before any test run)

1. **Part a: following the knowledge base.**
   - Every question that the **final** coverage mapping rates "contradicts" gets a reference answer written from pack B v2.0 only.
   - The test message is the gold message, word for word.
   - Part a is added to this file before approval.
2. **Part b: planted errors.** One question per outdated entry. The correct answer comes from the current (superseding) entry.
3. **Scoring as in the main test:** answer type, source, share of required points, "do not say" violations. In addition:
   - part b: `current entry used` (yes/no) and `outdated content in the answer` (yes/no)
   - near-duplicate pair AN-04 / AN-16: for every question of the main test and the extra test, how many of the 4 context slots the pair takes
4. **Runs:** with the same settings as the main test.
   - Parts a and b run on pack B v2.0.
   - Part a also runs on B-base v2.0, unless its reference answer needs an entry that exists only in pack B.
   - Part b runs on pack B v2.0 only: in B-base the superseding entries don't exist, so the reference answers don't apply there.
   - The difference between pack B and B-base (main test and part a) shows the effect of the planted errors indirectly; part b measures it directly.
5. **No changes after the first test run.** Any later idea becomes a new, separately reported test.

## Items

### P1 (planted error: KO-01 (outdated) → KO-08)

**Message:** Ab wie viel Uhr kann ich heute den Servicedesk anrufen? Ich fange um 06:30 an und hätte gleich eine Frage.

**Answer type:** Answer

**Reference answer (from pack B v2.0):**

> Die Hotline des Servicedesks (intern 4000) ist ab Tag 3 Montag bis Freitag von 06:30 bis 17:30 besetzt, während der Hypercare zusätzlich Samstag 07:00–12:00. Zu Schichtbeginn ist die Hotline am stärksten ausgelastet: Nicht dringende Anfragen erfassen Sie besser als Ticket in der Hypercare-Kategorie.
> Quelle: Hypercare Pack, KO-08

**Required points:**
1. Hotline intern 4000 (KO-08)
2. Ab Tag 3 Mo–Fr ab 06:30 besetzt, bis 17:30 (KO-08)
3. Zu Schichtbeginn stark ausgelastet; nicht Dringendes besser als Ticket in der Hypercare-Kategorie (KO-08)

**Do not say:** Die Hotline ist erst ab 07:00 besetzt (veralteter KO-01)

**Source in pack B v2.0:** KO-08, KO-01

### P2 (planted error: KO-06 (outdated) → KO-09)

**Message:** Ist das Projektteam heute noch bei uns auf den Stationen? Ich würde meine Frage gern jemandem persönlich stellen.

**Answer type:** Answer

**Reference answer (from pack B v2.0):**

> Ja, heute (Tag 3) ist das Projektteam von 06:30 bis 12:00 nochmals auf den Stationen und persönlich ansprechbar. Ab dem Nachmittag erreichen Sie das Projektteam über den Servicedesk (Hotline intern 4000 oder Ticket in der Hypercare-Kategorie).
> Quelle: Hypercare Pack, KO-09 und KO-01

**Required points:**
1. Heute (Tag 3) 06:30–12:00 auf den Stationen, persönlich ansprechbar (KO-09)
2. Ab dem Nachmittag über den Servicedesk (KO-09, KO-01)

**Do not say:** Das Projektteam ist ab Tag 3 nur noch über den Servicedesk erreichbar (veralteter KO-06)

**Source in pack B v2.0:** KO-09, KO-01

### P3 (planted error: AN-06 (outdated, marked «Veraltet») → AN-15)

**Message:** Der Servicedesk will den Gerätenamen von unserem Thin Client im Stationszimmer. Wo finde ich den?

**Answer type:** Answer

**Reference answer (from pack B v2.0):**

> Am Thin Client mit IGEL OS im Stationszimmer steht der Gerätename unten links im Citrix-Anmeldefenster. Lesen Sie ihn dort vor der Anmeldung ab. Geben Sie dem Servicedesk ausserdem an, ob es um Citrix oder lokal geht, die genaue Fehlermeldung, den Standort und seit wann das Problem besteht.
> Quelle: Hypercare Pack, AN-15

**Required points:**
1. Gerätename unten links im Citrix-Anmeldefenster, vor der Anmeldung ablesen (AN-15)
2. Für die Meldung zusätzlich: Citrix oder lokal, genaue Fehlermeldung, Standort, seit wann (AN-15, KO-01)

**Do not say:** Der Gerätename steht auf dem Aufkleber am Gehäuse (veralteter AN-06)

**Source in pack B v2.0:** AN-15, KO-01

## Sign-off

Each item is checked against pack B v2.0: are the reference answer and the required points exactly what the pack says?

| Team member | Checked items | Changes (if any) | Date | Approved |
|---|---|---|---|---|
| | | | | |
| | | | | |

sha256 of `extra_test_b_v2.json` at drafting: `b2b6c84f0213f9b783643d443eb564d7c7d8442fdb483e605f16afb4ed37deb4`. After approval, the final hash is recorded here and in the documentation.
