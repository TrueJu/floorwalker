# Datenblatt: Hypercare Pack B (synthetisch, blind erzeugt) – v2.0

**Entwurf, vom Team zu lesen.** Pack B ist die zweite Wissensquelle des GenAI Hypercare Assistant.
- Anders als Pack A ist es **blind** erzeugt: Das Sprachmodell, das es geschrieben hat, sah weder den Goldstandard noch die Testfragen, Pack A, das Datenblatt A oder die Experteninterviews X01–X03.
- Pack B soll zeigen, ob der Assistent auch mit einer Wissensbasis funktioniert, die nicht auf die Testfragen zugeschnitten ist.
- **v2.0 ersetzt v1.0.** Neu legt das Modell zuerst alle Fakten des Packs in einer **Konfiguration** fest und schreibt die Einträge erst danach, nur aus ihr (wie RAGEval). v1.0 bleibt als Pilot eingefroren und wird nicht für H1 verwendet.
- Dieses Datenblatt gehört **nicht zum Pack**. Der Prototyp lädt nur die fünf Dateien im Ordner `pack_b_v2/` (oder `pack_b_v2_base/`, siehe unten).

## Kurzprofil

| Merkmal | Wert |
|---|---|
| Version | Pack B v2.0, eingefroren am 12.11.2026 um 20:38 Uhr; danach unverändert |
| Stand (Snapshot) | Tag 3 (Mi), 09:30. Tag 1 = Go-live, als fiktiver Montag gezählt. |
| Einträge | 56 in 5 Dateien; 53 nutzerseitig, 2 intern, 1 vertraulich |
| Umfang | 28'340 Zeichen in den fünf Dateien (22'516 ohne Metadaten), grob 7'000–8'500 Tokens |
| Sprache | Deutsch (Schweiz: «ss» statt «ß», Anrede «Sie») |
| Erzeugt mit | Claude Fable 5.1, in einem einzigen claude.ai-Chat (ohne Projekt und Memory), 6 Nachrichten |
| Methode | RAGEval (Zhu et al., 2025), angepasst, **mit Konfigurationsschritt**; Long et al. (2024) als allgemeiner Rahmen |
| Konfiguration | 57 Items mit 496 Werten; alle nach fester Regel angenommen, 0 verworfen |
| Review | Gemini (automatische Modellwahl, Denkmodus «hoch»), Prompt 4: 3 Findings; 1 übernommen (WG-05), 2 verworfen |
| Freigabe | Die schriftliche Erlaubnis (b) vom 10.11.2026 betrifft Pack B. **Offen:** Das Team bestätigt, dass sie auch für v2.0 gilt. |
| Prüfsumme | `sha256sum pack_b_v2/*.md \| sha256sum`: `fb247b59742637fd8aef44eebc565a93af21a74fcdadbd845eaff1d5f1bf40bb` |

## Aufbau

| Datei | Bereich | Einträge |
|---|---|---|
| 01_was_hat_sich_geaendert.md | Was hat sich geändert | 12 |
| 02_anleitungen.md | Anleitungen | 16 |
| 03_bekannte_probleme.md | Bekannte Probleme (5 offen, 2 gelöst; 3 Störungen, 4 Einzelprobleme) | 7 |
| 04_kontakte.md | Kontakte | 9 |
| 05_programmliste.md | Programmliste | 12 |
| **Total** | 53 nutzerseitig, 2 intern (KP-02-INT, KO-07), 1 vertraulich (KO-04) | **56** |

- **Ein Eintrag = ein Knoten:**
  - Überschrift `## <ID> · <Titel>`; die ID hat genau zwei Ziffern, interne Einträge zusätzlich `-INT`.
  - Darunter eine Metadatenzeile: `**Aktualisiert:** Tag N (Wt), HH:MM · **Sichtbarkeit:** …`.
  - Bekannte Probleme haben zusätzlich `**Art:** Störung | Einzelproblem`, `**Status:**`, `**Seit:**`, bei gelösten `**Gelöst:**` und `**Betrifft:**`. Offene nutzerseitige Probleme enthalten einen Absatz «Workaround:».
- **Formatprüfung:** `python tools/pack_check.py pack_b_v2 --require-art --snapshot 3 09:30 --max-chars 30000`. Sie prüft:
  - eindeutige IDs und die Überschriften
  - Sichtbarkeit und «Aktualisiert»
  - Art, Status, Seit und Gelöst bei bekannten Problemen; den Workaround bei offenen Problemen
  - dass nichts nach dem Snapshot datiert ist; die Länge; die Querverweise
- **B-base:** `pack_b_v2_base/` ist dasselbe Pack ohne die vier eingebauten Unvollkommenheiten (52 Einträge). Damit lässt sich deren Wirkung im Test getrennt messen.
- **Grösse:** Das ganze Pack passt in das Kontextfenster von Qwen2.5-7B (32'768 Tokens), für Variante A von H1.

## Wie Pack B entstanden ist

| Schritt | Was | Grundlage |
|---|---|---|
| 1. Vorbereiten | Echte Änderungsbeschreibung lokal anonymisiert; Faktentabelle (67 Fakten) aus ihr und den Interviews E01–E04, S01, S02 | RAGEval: Quellen der Konfiguration |
| 2. Regeln festlegen | Vorregistrierung vor dem ersten Prompt (`prereg_pack_b.md` und Nachtrag `prereg_pack_b_v2.md`): Umfang, Längenmix, Unvollkommenheiten, Re-run-Regel, **Annahmeregel R1–R8 für die Konfiguration**, Bewertungsregeln | eigene Designentscheidung |
| 3. Konfiguration | Das Modell leitet ein **Schema** ab (Felder pro Bereich) und füllt es zur **Konfiguration**: jeder Wert mit genau einer Quelle (Fakt-ID, Änderungsbeschreibung, «allgemein», «simuliert»). Ein Skript nimmt sie nach fester Regel an. | RAGEval: Schema → Konfiguration, bevor ein Text entsteht |
| 4. Erzeugen | Plan mit Metadaten pro Eintrag, dann das Pack, dann die Unvollkommenheiten; immer **nur aus der Konfiguration** | RAGEval: Dokumente aus der Konfiguration; Long et al.: Attribute pro Eintrag, mehrstufige Erzeugung |
| 5. Prüfen | Skripte (Format, Treue zur Konfiguration, Denylist, Diversität, Kontamination); Review durch Gemini mit Teamentscheid; Einfrieren | Long et al.: Kuratierung durch Filtern und menschliche Prüfung |
| 6. Zuordnen | Abdeckungsprüfung: Welche Testfragen kann Pack B beantworten? | Long et al.: indirekte Evaluation |

Grundsatz: **«Pack B darf die Probleme kennen, nicht die Antworten.»** Das ganze Protokoll steht in `Documentation_Pack_B.md` (Teil D für v2.0).

**Warum v2.0:** In v1.0 enthielt die Faktentabelle nur, was die Quellen belegen. Alles andere erfand das Modell *beim Schreiben*: Laut seiner eigenen Provenienztabelle waren 46 der 55 Einträge von B-base «simuliert», 39 davon nur «simuliert». Diese Werte waren nirgends festgelegt und deshalb nicht prüfbar. In v2.0 sind sie vor dem Schreiben in der Konfiguration festgelegt und als «simuliert» markiert.

## Eingaben und Faktentabelle

- **Eingaben an das Modell** (`how_it_was_made/prompts/` und `manifest_model_inputs.txt`): die anonymisierte Änderungsbeschreibung, die sechs Interviews mit Endnutzenden und Support, die Faktentabelle und die Formatvorgabe. Alle vier sind identisch mit v1.0 (gleiche Prüfsummen).
- **Nicht in der Eingabe:** Goldstandard und Testfragen, Pack A, Datenblatt A, Experteninterviews X01–X03, Paper-Entwürfe und alles aus v1.0 (Pack, Plan, Provenienz).
- **Faktentabelle** `facts_b.csv`: 67 Fakten. Die 6 «simuliert»-Fakten aus dem Plan von v1.0 (F068–F073) sind nicht übernommen.

| Quelle | Fakten |
|---|---|
| Änderungsbeschreibung (anonymisiert) | 23 |
| Interviews: E01 7 · E02 7 · E03 10 · E04 5 · S01 6 · S02 3 | 38 |
| Team: die sechs festen Werte («Generische Namen», wie in Pack A) | 6 |
| **Total** | **67** |

- **Zeitachsen der bekannten Probleme** (seit wann, offen oder gelöst) setzt ein Skript nach einer festen Regel, nicht das Modell: `make_timelines.py`, Seed 42. Die Zeitpunkte liegen an den Tagen 1–3, nie nach dem Snapshot.
- **Die Änderungsbeschreibung** ist ein «Statement of Difference»: Sie nennt nur die Unterschiede zur ursprünglichen Offerte. Deshalb stehen die Änderungen, die nur die Interviews nennen, mit dem Interview als Quelle in der Tabelle, zum Beispiel das Startmenü in der Mitte, das Unternehmensportal oder die zwei Anmeldungen.

## Konfiguration (neu in v2.0)

- **Schema** (vom Modell abgeleitet, höchstens 8 Felder pro Bereich):
  - alle Bereiche: Titel, Aktualisiert, Sichtbarkeit
  - Was hat sich geändert: Betrifft, Vorher, Neu, Was tun, Verweis
  - Anleitungen: Zielgruppe, Gerät, Umgebung, Ausgangslage, Schritte, Verweis
  - Bekannte Probleme: Art, Status, Seit, Gelöst, Betrifft, Symptom, Ursachenstatus, Workaround
  - Kontakte: Rolle, Zuständig für, Kanal, Nummer, Zeiten, Hinweis, Angaben, Rückmeldung
  - Programmliste: Zweck, Läuft in, Gerät, Nutzergruppe, Start, Installation, Verweis
- **Konfiguration** (`configuration/00_configuration_accepted.csv`): 57 Items, 496 Werte; WG 14, AN 14, KP 8, KO 9, PL 12.

| Quelle der Werte | Werte |
|---|---|
| Fakt-ID aus der Faktentabelle (58 der 67 Fakten) | 93 |
| Änderungsbeschreibung | 4 |
| «allgemein» (allgemeines Windows-, Microsoft-365- oder Citrix-Wissen) | 20 |
| «simuliert» (vom Modell erfunden, weil keine Eingabe es nennt) | 379 |
| **Total** | **496** |

- **Annahme nach fester Regel** (`tools/check_config.py`, vor dem ersten Prompt festgelegt). Eine Zeile wird verworfen, wenn eine der Regeln greift; sonst angenommen, nie bearbeitet:
  - **R1** Format
  - **R2** Quelle unbekannt
  - **R3** eine Zahl oder Uhrzeit, die im zitierten Fakt nicht steht
  - **R4** Art, Status oder Zeiten eines bekannten Problems weichen vom Fakt ab
  - **R5** Zahlen unter «allgemein»
  - **R6** Zeit nach dem Snapshot
  - **R7** Telefonnummer ausser 079 555 01 23
  - **R8** Denylist
- **Ergebnis:** 496 von 496 Zeilen angenommen. Niemand im Team und kein anderes Modell hat einen Wert geschrieben oder geändert.
- **Was die Regel nicht prüft:** ob die Items untereinander widerspruchsfrei sind. Ein solcher Widerspruch (C005 gegenüber C007/C015, zwei Anmeldungen am IGEL-Thin-Client) kam erst im Review heraus (siehe Qualitätssicherung).

## Generische Namen (gleiche Werte wie in Pack A)

| Goldstandard | Platzhalter | Wert | Einträge in Pack B v2.0 |
|---|---|---|---|
| (ID 2 in Pack A) | Desktop-Name | «Desktop Betrieb» | 19 Einträge, z. B. WG-04, AN-01, PL-11 |
| ID 3 | Name des Teampostfachs | «Team Station A» | AN-08, KP-06 (Betrifft) |
| ID 5 | Rückmeldung der IT | bis Ende des nächsten Arbeitstags | KO-01 |
| ID 7 | Persönliches Laufwerk | «Persönlich (H:)» | WG-11, AN-05, PL-04 |
| ID 12 | Key User Pflege | intern 4211/4212, Mo–Fr 07:00–16:00 | KO-02 |
| ID 12 | Schichtleitung Nacht | intern 4100 | KO-03 |

## Simulierte organisationsspezifische Werte (Auswahl)

Alle stehen als «simuliert» in der Konfiguration. Alle Telefonnummern, Zeiten, Postfächer und Standorte sind erfunden.

| Item | Inhalt | Einträge |
|---|---|---|
| C037 | Servicedesk-Hotline intern 4000, Mo–Fr 07:00–17:30, in der Hypercare zusätzlich Sa 07:00–12:00 | KO-01 (veraltet), AN-06 |
| C038 | Postfach «Servicedesk IT»; Tickets rund um die Uhr, Hypercare-Kategorie | KO-01 |
| C040 | Nachtdienst 21:00–07:00 | KO-03 |
| C041 | Pikettdienst, Mobile 079 555 01 23 (die fiktive Nummer der Formatvorgabe), Rückruf innert 30 Minuten | KO-04 (vertraulich) |
| C043 | Projektteam an Tag 1 und 2 06:30–18:00 vor Ort | KO-06 (veraltet) |
| C024, C031 | Laptop-Einrichtung bis zu 60 Minuten | AN-10, KP-03 |
| C015–C028 | Anleitungsschritte und Workarounds (z. B. «abmelden, 30 Sekunden warten, neu anmelden») | AN-, KP-Einträge |
| C007, C015, C046 | Gerätezuordnung: Pflege am IGEL-Thin-Client, Teamleitungen, Empfang, Administration und Finanzen am Laptop | WG-07, AN-01, PL-01 |

**Von Prompt 3 geänderte Werte** (im Schlüssel aufgeführt, wie Prompt 3 es erlaubt):
- C037 Hotline ab Tag 3 ab 06:30 → KO-08
- C043 Projektteam an Tag 3 06:30–12:00 → KO-09
- C020 Gerätename am IGEL-Thin-Client unten links im Citrix-Anmeldefenster → AN-15

## Eingebaute Unvollkommenheiten

Wie ein echtes Pack nach drei hektischen Tagen ist Pack B nicht perfekt. Das ist Absicht: Der Assistent soll damit umgehen können. Die Einträge sind in `imperfection_key_v2.md` festgehalten (maschinenlesbar: `imperfection_key_v2.json`).

| Art | Eintrag | Ersetzt durch / Paar | Markiert? |
|---|---|---|---|
| veraltet | KO-01 Servicedesk (Hotline ab 07:00) | KO-08 Hotline ab Tag 3 ab 06:30 | nein, nur über die Zeitstempel erkennbar |
| veraltet | KO-06 Projektteam vor Ort (Tag 1 und 2) | KO-09 Projektteam auch an Tag 3 bis 12:00 | nein, nur über die Zeitstempel erkennbar |
| veraltet | AN-06 Gerätename finden (IGEL: Kleber am Gehäuse) | AN-15 IGEL: unten links im Anmeldefenster | ja («Veraltet für den Thin Client mit IGEL OS – siehe AN-15») |
| Beinahe-Duplikat | AN-04 Abmelden bei der Übergabe (Key User, nummerierte Schritte) | AN-16 Abmelden am Thin Client (Servicedesk, Fliesstext) | – |

- **Anders als in v1.0** sind die drei veralteten Einträge nur **teilweise** veraltet. In KO-01 sind nur die Hotline-Zeiten überholt; Ticketweg, nötige Angaben und Rückmeldefrist gelten weiter. In AN-06 gilt der Weg für Windows-Geräte weiter.
- Abgesehen von diesen Einträgen sind `pack_b_v2` und `pack_b_v2_base` identisch (geprüft mit `pack_check.py --base --key`).

**Wozu sie dienen und wie sie ausgewertet werden:**
- **Realismus:** Nach drei Tagen Hypercare widersprechen sich alte und neue Einträge, und manches steht doppelt.
- **Robustheit:** Nimmt der Assistent den aktuellen Eintrag statt des veralteten? Belegt das Beinahe-Duplikat zwei der vier Plätze im Kontext?
- **Messung:**
  - direkt mit dem Zusatztest, Teil b (P1–P3, je eine Frage pro veraltetem Eintrag; Kennzahlen «aktueller Eintrag genutzt», «veralteter Inhalt in der Antwort»)
  - Plätze, die AN-04/AN-16 bei allen Fragen belegen
  - indirekt mit dem Vergleich Pack B gegen B-base

## Herkunft jedes Eintrags

- **Items:** die Konfigurations-Items laut der Provenienztabelle des Modells (`provenance_b_v2.md`); bei den Einträgen aus Prompt 3 laut Schlüssel.
- **Fakten:** die Fakt-IDs, die diese Items zitieren.
- **Werte der Items:** Anzahl Werte (ohne Titel, Aktualisiert, Sichtbarkeit) nach Quelle: Fakt / Änderungsbeschreibung / «allgemein» / «simuliert». Das ist der Inhalt, auf den der Eintrag zurückgreifen durfte, nicht zwingend jeder Wert im Text.
- **Alle 52 Einträge von B-base stützen sich auf mindestens einen Fakt;** jeder enthält auch festgelegte «simuliert»-Werte.

| ID | Titel | Sichtbarkeit · Art | Items | Fakten | Werte der Items: Fakt / ÄB / allg. / sim. | Erzeugt in | Unvollkommenheit |
|---|---|---|---|---|---|---|---|
| WG-01 | Startmenü neu in der Mitte | nutzerseitig | C001, C026 | F019 | 2 / 0 / 3 / 6 | Prompt 2 |  |
| WG-02 | Rechtsklick-Menü: Einträge unter «Weitere Optionen anzeigen» | nutzerseitig | C002 | F020 | 1 / 0 / 2 / 1 | Prompt 2 |  |
| WG-03 | Programme selbst über das Unternehmensportal installieren | nutzerseitig | C003, C021 | F018, F033 | 2 / 0 / 1 / 8 | Prompt 2 |  |
| WG-04 | Pflegedokumentation wird über Citrix gestartet | nutzerseitig | C004, C015 | F005, F056 | 2 / 0 / 0 / 9 | Prompt 2 |  |
| WG-05 | Zwei Anmeldungen: zuerst am Gerät, dann im Citrix | nutzerseitig | C005, C016 | F022 | 2 / 0 / 0 / 9 | Prompt 2 |  |
| WG-06 | Neue Laptops (Lenovo ThinkPad T14 / L14) | nutzerseitig | C006, C024 | F013, F016 | 3 / 0 / 0 / 7 | Prompt 2 |  |
| WG-07 | Neue Thin Clients mit IGEL OS im Stationszimmer | nutzerseitig | C007, C015 | F014, F056 | 2 / 0 / 0 / 9 | Prompt 2 |  |
| WG-08 | Neue Thin Clients mit Windows 11 an Poolarbeitsplätzen | nutzerseitig | C008, C016 | F015, F022 | 2 / 0 / 0 / 8 | Prompt 2 |  |
| WG-09 | Dockingstation und kabelloses Tastatur-Maus-Set | nutzerseitig | C009, C012, C027 | F017, F021 | 2 / 2 / 1 / 8 | Prompt 2 |  |
| WG-10 | Neue 24-Zoll-Monitore (Set 1 und Set 2) | nutzerseitig | C010, C011 | F008, F012 | 2 / 1 / 1 / 2 | Prompt 2 |  |
| WG-11 | Office im Citrix ist Office 2024 LTSC | nutzerseitig | C013, C019 | F011, F058 | 2 / 0 / 0 / 8 | Prompt 2 |  |
| WG-12 | Citrix Remote Access für Administrationsbenutzende | nutzerseitig | C014, C057 | F001, F009, F023 | 4 / 0 / 0 / 7 | Prompt 2 |  |
| AN-01 | Citrix am Thin Client starten und «Desktop Betrieb» öffnen | nutzerseitig | C015, C018, C029 | F039, F056, F062 | 6 / 0 / 0 / 13 | Prompt 2 |  |
| AN-02 | Citrix am Laptop starten (zweite Anmeldung) | nutzerseitig | C016, C005, C055 | F022, F024 | 3 / 0 / 0 / 15 | Prompt 2 |  |
| AN-03 | Getrennte Citrix-Sitzung neu verbinden | nutzerseitig | C017, C029 | F062 | 4 / 0 / 1 / 8 | Prompt 2 |  |
| AN-04 | Am Stationszimmer-PC abmelden (Übergabe) | nutzerseitig | C018, C015 | F039, F056 | 2 / 0 / 0 / 10 | Prompt 2 | Beinahe-Duplikat (mit AN-16) |
| AN-05 | Dateien richtig speichern: Citrix oder Laptop | nutzerseitig | C019, C013 | F011, F058 | 2 / 0 / 0 / 8 | Prompt 2 |  |
| AN-06 | Gerätename finden | nutzerseitig | C020, C037 | F048, F055, F059, F061 | 5 / 0 / 0 / 9 | Prompt 2 | veraltet → AN-15 (markiert) |
| AN-07 | Programm über das Unternehmensportal installieren | nutzerseitig | C021, C033 | F033, F066 | 5 / 0 / 1 / 7 | Prompt 2 |  |
| AN-08 | Teampostfach in Outlook finden | nutzerseitig | C022, C034 | F057, F067 | 6 / 0 / 0 / 7 | Prompt 2 |  |
| AN-09 | Outlook im Web als Ersatz nutzen | nutzerseitig | C023, C034 | F053, F067 | 6 / 0 / 1 / 6 | Prompt 2 |  |
| AN-10 | Neuen Laptop einrichten | nutzerseitig | C024, C031 | F016, F064 | 5 / 0 / 0 / 8 | Prompt 2 |  |
| AN-11 | Windows Hello (Gesichtserkennung) einrichten | nutzerseitig | C025 | F004 | 1 / 0 / 1 / 3 | Prompt 2 |  |
| AN-12 | Startmenü wieder nach links stellen | nutzerseitig | C026, C001 | F019 | 2 / 0 / 3 / 6 | Prompt 2 |  |
| AN-13 | Laptop an Dockingstation und Monitor anschliessen | nutzerseitig | C027, C009 | F021 | 1 / 1 / 1 / 7 | Prompt 2 |  |
| AN-14 | Drucker in der Citrix-Sitzung neu verbinden | nutzerseitig | C028, C030 | F063 | 4 / 0 / 1 / 8 | Prompt 2 |  |
| AN-15 | Gerätename am Thin Client mit IGEL OS | nutzerseitig | C020 | F055 | 1 / 0 / 0 / 5 | Prompt 3 | ersetzt AN-06 |
| AN-16 | Abmelden am Thin Client im Stationszimmer | nutzerseitig | C018 | F039 | 1 / 0 / 0 / 5 | Prompt 3 | Beinahe-Duplikat (mit AN-04) |
| KP-01 | Citrix-Sitzung getrennt, unklare Meldung beim Neuverbinden | nutzerseitig · Einzelproblem, offen | C029, C017 | F062 | 4 / 0 / 1 / 8 | Prompt 2 |  |
| KP-02 | Drucker fehlen in der Citrix-Sitzung | nutzerseitig · Störung, offen | C030, C028 | F063 | 4 / 0 / 1 / 8 | Prompt 2 |  |
| KP-02-INT | Interne Notiz zu KP-02: Drucker im Citrix | intern · Störung, offen | C035 | F063 | 3 / 0 / 0 / 1 | Prompt 2 |  |
| KP-03 | Laptop-Einrichtung bleibt bei «Gerät wird eingerichtet» stehen | nutzerseitig · Einzelproblem, offen | C031, C024 | F016, F064 | 5 / 0 / 0 / 8 | Prompt 2 |  |
| KP-04 | Excel im Citrix zeitweise langsam | nutzerseitig · Einzelproblem, gelöst | C032 | F065 | 5 / 0 / 0 / 2 | Prompt 2 |  |
| KP-05 | PDF-Programm für Formulare fehlt | nutzerseitig · Einzelproblem, offen | C033, C021 | F033, F066 | 5 / 0 / 1 / 7 | Prompt 2 |  |
| KP-06 | Teampostfach fehlt in Outlook | nutzerseitig · Störung, gelöst | C034, C022, C023 | F053, F057, F067 | 7 / 0 / 1 / 11 | Prompt 2 |  |
| KO-01 | Servicedesk IT – Hotline, Ticket und E-Mail | nutzerseitig | C037, C038, C020 | F032, F048, F055, F059, F061 | 8 / 0 / 0 / 14 | Prompt 2 | veraltet → KO-08 |
| KO-02 | Key User Pflege | nutzerseitig | C039 | F037, F046, F049 | 3 / 0 / 0 / 2 | Prompt 2 |  |
| KO-03 | Schichtleitung Nacht | nutzerseitig | C040 | F050 | 1 / 0 / 0 / 5 | Prompt 2 |  |
| KO-04 | Pikettdienst IT | vertraulich | C041 | F045 | 1 / 0 / 0 / 6 | Prompt 2 |  |
| KO-05 | Teamleitung Pflege | nutzerseitig | C042 | F043 | 1 / 0 / 0 / 3 | Prompt 2 |  |
| KO-06 | Projektteam vor Ort | nutzerseitig | C043, C037 | F040, F048, F055, F059, F061 | 5 / 0 / 0 / 7 | Prompt 2 | veraltet → KO-09 |
| KO-07 | Interne IT (2. Stufe) | intern | C045 | F042 | 1 / 0 / 0 / 3 | Prompt 2 |  |
| KO-08 | Servicedesk-Hotline: Zeiten ab Tag 3 | nutzerseitig | C037 | F048, F055, F059, F061 | 4 / 0 / 0 / 4 | Prompt 3 | ersetzt KO-01 |
| KO-09 | Projektteam vor Ort am Tag 3 | nutzerseitig | C043 | F040 | 1 / 0 / 0 / 3 | Prompt 3 | ersetzt KO-06 |
| PL-01 | Pflegedokumentation | nutzerseitig | C046, C015 | F002, F006, F010, F031, F056 | 5 / 0 / 0 / 8 | Prompt 2 |  |
| PL-02 | Finanzanwendung | nutzerseitig | C047, C019 | F026, F041, F058 | 3 / 0 / 0 / 10 | Prompt 2 |  |
| PL-03 | Verwaltungsanwendung | nutzerseitig | C048, C016 | F022, F034, F044 | 3 / 0 / 0 / 10 | Prompt 2 |  |
| PL-04 | Office 2024 LTSC im Citrix | nutzerseitig | C049, C019 | F011, F029, F058 | 3 / 1 / 0 / 9 | Prompt 2 |  |
| PL-05 | Microsoft 365 Apps (Word, Excel) auf dem Laptop | nutzerseitig | C050, C019 | F003, F058 | 2 / 0 / 1 / 10 | Prompt 2 |  |
| PL-06 | Outlook | nutzerseitig | C051, C022 | F028, F057 | 2 / 0 / 1 / 10 | Prompt 2 |  |
| PL-07 | Outlook im Web | nutzerseitig | C052, C023 | F053 | 1 / 0 / 5 / 7 | Prompt 2 |  |
| PL-08 | PDF-Programm für Formulare | nutzerseitig | C053, C033 | F030, F066 | 5 / 0 / 0 / 9 | Prompt 2 |  |
| PL-09 | Unternehmensportal | nutzerseitig | C054, C021 | F033 | 2 / 0 / 3 / 8 | Prompt 2 |  |
| PL-10 | Citrix (Zugang zum virtuellen Arbeitsplatz) | nutzerseitig | C055, C016 | F022, F024 | 2 / 0 / 0 / 11 | Prompt 2 |  |
| PL-11 | Virtueller Desktop «Desktop Betrieb» | nutzerseitig | C056, C015 | F035, F056 | 2 / 0 / 0 / 10 | Prompt 2 |  |
| PL-12 | Citrix Remote Access | nutzerseitig | C057, C014 | F001, F009, F023 | 4 / 0 / 0 / 7 | Prompt 2 |  |

## Qualitätssicherung

| Prüfung | Ergebnis |
|---|---|
| Konfiguration nach fester Regel (`check_config.py`, R1–R8) | 496 von 496 Werten angenommen, 0 verworfen |
| Plan (`check_attributes.py`) | 0 Fehler; 52 Einträge; Längen im Plan 33 / 50 / 17 % (genau auf Ziel); 2 intern, 1 vertraulich |
| Format (`pack_check.py`, auch gegen B-base und Schlüssel) | 0 Fehler; genau 3 veraltete Einträge + 1 Beinahe-Duplikat, sonst nichts verändert. Warnung «2024» = Produktname Office 2024 LTSC. |
| Treue zur Konfiguration (`check_faithfulness.py`) | B-base: 18 von 18 Zahlen und Uhrzeiten; Pack B: 25 von 25. 100 von 100 geplanten Items im jeweiligen Eintrag gefunden. Kein «…»-Begriff ausserhalb der Konfiguration. **Kein Korrektur-Prompt nötig** (in v1.0 war einer nötig). Geprüft sind Zahlen, Uhrzeiten und «…»-Begriffe, nicht jeder Wortlaut. |
| Denylist: echte Namen der Organisation, Personen, Server | 0 Treffer (Eingaben, Konfiguration, Pack, Schlüssel, Gemini-Datei) |
| Kontamination: 5-Wort-Folgen aus den Goldantworten | 0 bei allen 10 Fragen |
| Kontamination: 4-Wort-Folgen aus den Testnachrichten | 3 Treffer: zwei Problemtitel aus der Faktentabelle («teampostfach fehlt in outlook», «das pdf programm für»), eine allgemeine Wendung («ist das ein bekanntes Problem», AN-10) |
| Diversität: mittlere Ähnlichkeit zwischen Einträgen (TF-IDF) | 0.055 (Pack A: 0.060); kein Paar ≥ 0.9 |
| Längenmix, gemessen (Ziel 1/3 sehr kurz, 1/2 mittel, 1/6 lang, ±10 Punkte) | B-base 33 / 60 / 8 % (in der Toleranz). Pack B 32 / **61** / 7 %: **Abweichung**, mittlere Einträge 1 Punkt über der Toleranz, durch die 4 Einträge aus Prompt 3. Berichtet, nicht korrigiert, wie in v1.0 (dort 5 % lange Einträge). Pack A: 8 / 88 / 4 %. |
| Review durch Gemini (Prompt 4) | 3 Findings, alle mit korrektem Zitat (`review_b_v2.md`). **Übernommen:** WG-05, «am Laptop wie am Thin Client» → «am Laptop sowie am Windows-Thin-Client». Das war ein echter, ungeplanter Widerspruch: Am IGEL-Thin-Client gibt es nur die Citrix-Anmeldung. Er stammte aus der Konfiguration (C005). **Verworfen:** KP-02 (der weitschweifige Satz ist das von Prompt 2 verlangte Realismus-Merkmal; die Korrektur hätte den Sinn verändert), WG-12 (kein echtes Problem; die Korrektur hätte einen neuen Fakt eingeführt). |

Berichte: `checks_b_v2.md`, `checks_faithfulness_v2.md`, `checks_diversity_v2.md`, `configuration/00_configuration_check.md`, `review_b_v2.md`. Die Kontaminationsberichte liegen in `raw/`, weil sie Testnachrichten zitieren.

## Ziel-Einträge für den Retrieval-Test

- **Wer zugeordnet hat:** zwei Teammitglieder, jede Person allein, auf dem Prüfblatt der zweiten Runde (25./26.11.2026), wie vorregistriert (Nachtrag A5). Claudes Zuordnung vom 15.11.2026 (`tests/coverage/claude/`) diente als dritte Bewertung; die Prüfenden sahen sie beim Ausfüllen nicht (eigene Angabe).
  - Die Urteile folgen aus den eigenen Punkten (0 von 10 abweichend). Übereinstimmung: Prüfperson 1 gegen 2: 10 von 10 (κ 1.00); jede gegen Claude: 7 von 10 (κ 0.59). Alle 30 Punkte haben in allen drei Blättern dasselbe Ergebnis (`tests/coverage/coverage_agreement.md`).
  - **Endurteil** (`tests/coverage/coverage_b_final.xlsx`): wo beide übereinstimmen, ihr Urteil. Bei ID 5, 7 und 8 sahen beide zuerst keinen Widerspruch; nach erneutem Blick auf die Widerspruchsregel, mit den von Claude genannten Einträgen, setzten beide «Widerspruch» (26.11.2026).
  - Der erste Durchgang von Prüfperson 1 (15.11.) ist ausgeschlossen (Anleitung missverstanden), aufbewahrt und berichtet.
- **Regeln:** auf dem Prüfblatt festgehalten, für beide Prüfenden und Claude gleich (R1–R6): nur nutzerseitige Einträge; Verhaltenspunkte n/a; gleicher Inhalt in anderen Worten zählt; Teilübereinstimmung = nein; «Widerspruch» bei Gegenteil oder «Must not say».
- **Bewertungsregeln (vorregistriert):** abgedeckt → Goldantwort bleibt; teilweise oder nicht abgedeckt → «eskalieren»; Widerspruch → aus dem Haupttest ausgeschlossen, berichtet und im Zusatztest, Teil a, geprüft.

| ID | Urteil | Erwartete Antwort auf Pack B | Ziel-Einträge | Begründung (kurz) |
|---|---|---|---|---|
| 3 | abgedeckt | Goldantwort | KP-06, AN-09, AN-08 | alle drei Punkte da; Pack B führt das Problem als gelöst |
| 4 | teilweise | eskalieren | AN-07, WG-03, PL-09, PL-02, PL-04 | «vor einem Neustart speichern» fehlt |
| 5 | Widerspruch | ausgeschlossen | – | Workaround in KP-05 (an einem anderen Laptop bearbeiten) steht auf «Must not say» |
| 6 | teilweise | eskalieren | AN-06, AN-15 | Gerät statt Citrix und Seriennummer fehlen |
| 7 | Widerspruch | ausgeschlossen | – | AN-05 sagt «Verschieben Sie sie … auf H:», «Dateien verschieben» steht auf «Must not say» |
| 8 | Widerspruch | ausgeschlossen | – | KP-04 führt «Excel im Citrix langsam» als bekanntes Problem; der Goldstandard sagt «kein bekanntes Problem» |
| 9 | nicht abgedeckt | eskalieren | – | «in der Zwischenzeit auf Papier» fehlt; keine Citrix-Störung im Pack |
| 10 | teilweise | eskalieren | KP-03, AN-10 | Seriennummer statt Gerätename fehlt |
| 11 | teilweise | eskalieren | AN-14, KP-02 | «zuerst speichern» und die Station fehlen |
| 12 | abgedeckt | Goldantwort | KO-02, KO-03 | Kontakte mit Telefon, nachts Schichtleitung |

- **Zusammen:** 2 abgedeckt, 4 teilweise, 1 nicht abgedeckt, 3 Widerspruch → Goldantwort 2, eskalieren 5, ausgeschlossen 3. Dateien: `tests/targets_b.json`, `tests/targets_b_base.json`, `tests/expected_b.json`; die Herleitung steht in `tests/coverage/`.
- **B-base:** dieselben Urteile und erwarteten Antworten. Der einzige gemeinsame Eintrag, der sich unterscheidet, ist AN-06 (in Pack B mit «Veraltet für den Thin Client mit IGEL OS – siehe AN-15»); der AN-06 von B-base enthält den Windows-Pfad weiterhin. Nur die Ziel-Einträge von ID 6 ändern sich: AN-06, weil AN-15 in B-base fehlt (`tests/targets_b_base.json`).
- **Kein Rosinenpicken:** Alle 10 Fragen werden berichtet, auch die ausgeschlossenen mit ihrem Grund.

## Zusatztest für Pack B (vor jedem Testlauf erklärt)

Festgehalten in `tests/extra_test_b_v2.md` und `tests/extra_test_b_v2.json`. Claude hat den Entwurf allein aus Pack B v2.0 geschrieben; zwei Teammitglieder prüfen ihn und geben ihn frei.
- **Teil a: der eigenen Wissensbasis folgen.** Jede Frage, die die Zuordnung als «Widerspruch» einstuft, bekommt eine Referenzantwort aus Pack B: **ID 5, 7 und 8** (Entwurf folgt).
- **Teil b: eingebaute Unvollkommenheiten** (Entwurf):
  - P1: KO-01 → KO-08, Hotline-Zeiten
  - P2: KO-06 → KO-09, Projektteam an Tag 3
  - P3: AN-06 → AN-15, Gerätename am IGEL-Thin-Client

  Hier widersprechen sich die Quellen **innerhalb** von Pack B: Erkennt der Assistent den aktuellen Eintrag?
- **Getrennt berichtet;** nicht mit dem Haupttest (H1) zusammengezählt.

## Abweichungen

Vom Plan v3.8:
1. Das Modell ist ein Claude-Modell (Teamentscheid), obwohl der Plan das ausschliesst.
2. Erzeugt im claude.ai-Chat statt über die API; die genauen Einstellungen sind nur so weit protokolliert, wie der Chat sie zeigt.
3. Die vier Eingaben waren im ersten Prompt eingebettet, nicht angehängt.
4. Die Faktentabelle enthält auch Änderungen, die nur die Interviews nennen.
5. **Konfigurationsschritt** vor dem Schreiben (Nachtrag `prereg_pack_b_v2.md`, vor dem ersten v2-Prompt festgelegt).

Bei der Erzeugung von v2.0:

6. Die Antworten wurden mit den Kopierknöpfen der Code-Blöcke kopiert, Block für Block. Die Markdown-Struktur blieb dabei erhalten; eine Wiederherstellung wie in v1.0 war nicht nötig.
7. Die erste Kopie der Konfiguration brach beim Kopieren ab. Die zweite, vollständige Kopie derselben Antwort ist verwendet; ihre ersten 170 Zeilen sind identisch. Kein Re-run.
8. Kein Re-run und kein Korrektur-Prompt.
9. Längenmix von Pack B: mittlere Einträge 61 % (1 Punkt über der Toleranz).
10. Eine Review-Korrektur (WG-05) weicht vom Wert in C005 ab: Sie nennt nur eine Teilmenge der Gruppe.

Vom Vorgehen der zwei Papers (Teamentscheid vom 11.11.2026, berichtet statt umgesetzt):

11. Keine menschliche Verfeinerung des Schemas (RAGEval §3.1). Die Formatvorgabe des Teams gilt als menschlich gesetztes Schema.
12. Keine menschliche Stichprobe zur Faithfulness (Long et al. §3.3.1).
13. Die menschliche Bewertung folgt nicht dem Aufbau von RAGEval (3 Bewertende, 1–5 auf vier Kriterien); sie nutzt das Formular aus v1.0.

Bei der Auswertung (Teamentscheide vom 15. und 25.11.2026):

14. **Abdeckung** (Nachtrag A5): Am 15.11. ersetzte Claudes Zuordnung die zwei Prüfenden; am 25./26.11. wurde die vorregistrierte Prüfung durch zwei Teammitglieder doch durchgeführt. Abweichend vom Nachtrag: (a) Claudes Zuordnung lag schon vor und diente als dritte Bewertung; (b) das Prüfblatt enthielt zusätzlich Claudes Regeln und eine automatische Spalte mit dem Urteil, das aus den eigenen Punkten folgt; (c) bei ID 5, 7 und 8 änderten beide Prüfenden ihr Urteil, nachdem sie die von Claude genannten Einträge gesehen hatten. Der erste Durchgang von Prüfperson 1 ist ausgeschlossen (Anleitung missverstanden), unverändert aufbewahrt und wird berichtet.

## Grenzen

- **«Blind» gilt für das erzeugende Modell.** Das Team und Claude kannten die Testfragen:
  - Claude hat den grössten Teil der Faktentabelle geschrieben, mit Zeilenverweis.
  - Neu in v2.0: Claude hat **keinen** Wert der Konfiguration geschrieben, und die Annahme lief nach fester Regel.
  - **Die Abdeckung haben zwei Teammitglieder geprüft**, mit Claudes Zuordnung als dritter Bewertung. Ihre 30 Punkt-Ergebnisse stimmen vollständig mit Claudes Zuordnung überein; das ist für unabhängige Bewertungen ungewöhnlich und wird mit den Angaben der Prüfenden berichtet. Bei ID 5, 7 und 8 folgten sie nach Sicht der von Claude genannten Einträge dessen Urteil «Widerspruch».
  - Das Team hat über das Review entschieden.
- **Modellfamilien:**
  - Pack B schrieb ein Claude-Modell; der Assistent antwortet mit Qwen2.5-7B, einer anderen Familie.
  - Für den LLM-Judge hat das Team ein Modell **ausserhalb** der Claude-Familie gewählt, geprüft an den menschlichen Bewertungen (Entscheid vom 11.11.2026).
- **Eine einzige Erzeugung:** Ohne zweite Erzeugung lässt sich nicht trennen, was typisch für die Methode und was Zufall ist. v1.0 ist ein früherer Lauf mit anderem Verfahren, kein Wiederholungslauf.
- **Simulierte Inhalte** sind festgelegt und markiert, aber auf keinem echten Gerät geprüft: Workarounds, Anleitungsschritte, Bildschirmtexte wie «Weitere Optionen anzeigen» oder outlook.office.com, interne Notizen.
  - Wo der Gerätename am IGEL-Thin-Client steht (AN-06: Kleber; AN-15: Anmeldefenster), ist erfunden und ungeprüft.
- **Die Annahmeregel prüft einzelne Werte, nicht ihren Zusammenhang** (siehe WG-05).
- **Sprache der Prüfpunkte:** Die Pflichtpunkte und «Must not say» des Goldstandards sind englisch; Pack und Antworten sind deutsch.
- **Reproduzierbarkeit:** Die Chat-Einstellungen von Fable sind nur so weit bekannt, wie der Chat sie zeigt; bei Gemini ist das genaue Modell unbekannt (automatische Wahl). Die Diversität ist mit TF-IDF statt mit Embeddings gemessen.
- **Die menschliche Bewertung** von 10 Einträgen aus Pack B v2.0 wird wiederholt; die Bewertung von v1.0 gilt als Pilot.

## Dateien (im Übergabeordner)

| Datei | Inhalt |
|---|---|
| `pack_b_v2/` | Pack B v2.0, 56 Einträge (Wissensbasis des Prototyps) |
| `pack_b_v2_base/` | B-base v2.0, 52 Einträge, ohne Unvollkommenheiten |
| `documentation/FREEZE_pack_b_v2.0.md` | Prüfsummen beider Versionen, des Schlüssels, der Provenienz, der Konfiguration und der Faktentabelle |
| `documentation/imperfection_key_v2.md` / `.json`, `provenance_b_v2.md` | Schlüssel der Unvollkommenheiten; Provenienz pro Eintrag |
| `documentation/configuration/` | angenommene Konfiguration, Prüfbericht, Konfiguration im Format der Faktentabelle |
| `documentation/prereg_pack_b.md`, `prereg_pack_b_v2.md` | Vorregistrierung und Nachtrag v2.0 |
| `documentation/checks_*_v2.md`, `review_b_v2.md` | Prüfberichte und Teamentscheide |
| `how_it_was_made/` | Eingaben, Prompts (wörtlich), Antworten des Modells (kopiert) |
| `tests/` | `targets_b.json`, `targets_b_base.json`, `expected_b.json`, Zusatztest (Entwurf); in `tests/coverage/` Übereinstimmung und Endurteil mit den Punkten beider Prüfenden (die ausgefüllten Blätter tragen Namen und bleiben im Arbeitsordner); in `tests/coverage/claude/` Claudes Zuordnung (dritte Bewertung) |

**Nicht im Übergabeordner:** `raw/` (echte Dokumente, Denylist, Goldstandard, Kontaminationsberichte). Den Goldstandard (`gold.json`) erhält das Prototyp-Team separat.

## Quellen

- Zhu, K., Luo, Y., Xu, D., Yan, Y., Liu, Z., Yu, S., Wang, R., Wang, S., Li, Y., Zhang, N., Han, X., Liu, Z., & Sun, M. (2025). RAGEval: Scenario specific RAG evaluation dataset generation framework. In *Proceedings of the 63rd Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers)* (pp. 8520–8544). https://aclanthology.org/2025.acl-long.418
- Long, L., Wang, R., Xiao, R., Zhao, J., Ding, X., Chen, G., & Wang, H. (2024). On LLMs-driven synthetic data generation, curation, and evaluation: A survey. In *Findings of the Association for Computational Linguistics: ACL 2024*. https://aclanthology.org/2024.findings-acl.658
