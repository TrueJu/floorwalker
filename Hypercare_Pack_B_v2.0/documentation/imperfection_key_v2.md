# Imperfection key, pack B v2.0

The model's key from prompt 3, word for word (`gen_log_v2/03_imperfections_copy.txt`). The machine-readable form for the scripts is `imperfection_key_v2.json`; it holds the same IDs and nothing else.

```text
Imperfection key
Outdated entries (old → superseding):
KO-01 → KO-08 (only detectable via timestamps: Tag 1 (Mo), 06:30 vs. Tag 2 (Di), 18:10)
KO-06 → KO-09 (only detectable via timestamps: Tag 1 (Mo), 06:40 vs. Tag 2 (Di), 18:15)
AN-06 → AN-15 (AN-06 explicitly marked «Veraltet … siehe AN-15», timestamp of AN-06 left unchanged)
Near-duplicate pair:
AN-04 (key user, Tag 2 (Di), 09:05, numbered steps) ↔ AN-16 (service desk, Tag 3 (Mi), 07:40, prose, no steps)

Changed configured values (per superseding entry):
KO-08: C037, Zeiten: «Montag bis Freitag 07:00–17:30, während der Hypercare zusätzlich Samstag 07:00–12:00» → «ab Tag 3 Montag bis Freitag 06:30–17:30, während der Hypercare zusätzlich Samstag 07:00–12:00»
KO-09: C043, Zeiten: «Tag 1 und Tag 2, 06:30–18:00, ab Tag 3 über den Servicedesk» → «Tag 1 und Tag 2, 06:30–18:00, Tag 3 06:30–12:00 auf den Stationen, danach über den Servicedesk»
AN-15: C020, Schritte (Teil 2): «Thin Client mit IGEL OS: Gerätename steht auf dem Aufkleber am Gehäuse» → «Thin Client mit IGEL OS: Gerätename steht unten links im Citrix-Anmeldefenster»
AN-16: no value changed (C018 reused)
Pack size after changes: 56 entries, 28 330 characters (under 30 000)
```
