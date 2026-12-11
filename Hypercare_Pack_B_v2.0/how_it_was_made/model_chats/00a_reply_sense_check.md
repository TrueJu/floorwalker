Sense Check
Aufgabe in drei Sätzen

1. Als Hypercare-Lead leite ich zuerst ein Schema ab: für jede der fünf Sektionen des Packs (Was hat sich geändert, Anleitungen, Bekannte Probleme, Kontakte, Programmliste) maximal 8 Felder, die ein Eintrag dieser Art braucht.
2. Danach fülle ich das Schema als Konfiguration zum Stand Tag 3 (Mi), 09:30 mit 50–70 Items – nur das, was Servicedesk, Key User und Projektleitung bis dahin realistisch notiert hätten – wobei jeder Feldwert genau eine Quelle trägt (Fakt-ID, change description, «allgemein», «simuliert») und organisationsspezifische Werte exakt aus `<fakten>` übernommen werden.
3. Ausgabe nach Ihrer Freigabe: Schema (text-Block), Konfiguration als CSV `item_id;section;field;value;source`, dann Zählungen – ohne Eintragstexte, Fragen oder Testfälle, ohne Namen/Personendaten, ohne Widerspruch zu change description oder Fakten.

Annahmen / fehlende Fakten (bitte bestätigen oder korrigieren)

1. Sprache: Feldnamen und Werte auf Deutsch (Schweizer Schreibweise, «ss»), passend zum Pack; der Prompt selbst ist englisch, ich werte das nicht als Wunsch nach englischer Ausgabe.
2. Zeitstempel: `Aktualisiert` liegt zwischen Tag 1 (Mo) früh und Tag 3 (Mi) 09:30; vor dem Go-live vorbereitete Einträge erhalten Tag 1 (Mo) morgens. F065 (gelöst Tag 3, 09:25) gilt um 09:30 als bereits nachgeführt (Status «gelöst»). Beispiel: `Aktualisiert: Tag 3 (Mi), 09:28`.
3. Fehlende Kontaktfakten: `<fakten>` nennt nur Key User Pflege (F049) und Schichtleitung Nacht (F050). Servicedesk-Nummer, -Zeiten, Ticket-/Mailweg, Pikett-Erreichbarkeit und Standortnamen fehlen → «simuliert»; Pikett als vertraulich mit 079 555 01 23; Standorte bleiben unbenannt («alle Standorte» / «je Standort»), ich erfinde keine Ortsnamen.
4. Gerät ↔ Gruppe ↔ Citrix/lokal (Lücke, simuliert): Pflege am Stationszimmer-PC = Thin Client (IGEL oder Win 11) → Citrix-Desktop «Desktop Betrieb» (F056) mit Pflegedoku; Empfang/Administration/Finanzen/Teamleitungen = Laptop mit Outlook/Office lokal (M365 E3, F003) und Fachanwendungen im Citrix (F026, F034); Pflegedoku für Administration als Published App (F002); PDF-Programm lokal via Unternehmensportal. Sagen Sie Bescheid, falls Sie eine andere Zuordnung wollen (z. B. Outlook für Pflege nur im Citrix).
5. Quellenregel bei bekannten Problemen: Die Fakten enthalten Symptom und «Betrifft» bereits im Wert (z. B. F063 «Drucker fehlen in der Citrix-Sitzung. Betrifft Nutzende an allen Standorten.»). Ich übernehme diese Teile mit Fakt-ID und markiere nur die Ergänzungen (Ursachenstatus, Workaround, Präzisierung der Gruppe, Meldehinweis) als «simuliert» – abweichend vom Wortlaut «symptom … marked simuliert». Bei Mischwerten (Fakt + Allgemeinwissen) bestimmt der organisationsspezifische Anteil die Quelle.

Ich warte auf Ihre Antwort, bevor ich Schema und Konfiguration erstelle.
