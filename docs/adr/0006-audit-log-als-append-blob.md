# ADR 0006: Audit-Log als Append Blob

- Status: akzeptiert
- Datum: 2026-12-08

## Kontext

In der Wirtschaftsprüfung muss nachvollziehbar sein, wer wann welches Dokument hochgeladen hat und auf welche Quellen sich eine KI-Antwort gestützt hat. Einträge dürfen nachträglich nicht unbemerkt verändert werden.

## Optionen

1. **Strukturierte Logs in Log Analytics:** Gut abfragbar per KQL, aber Logs sind Betriebsdaten mit begrenzter Aufbewahrung und keine fachliche Nachweisquelle.
2. **Tabelle in PostgreSQL:** Abfragbar, aber eine zusätzliche Datenbank nur für das Log; Unveränderbarkeit müsste über Rechte gelöst werden.
3. **Append Blob im vorhandenen Storage Account:** Ein Blob pro Tag, ein JSON-Eintrag pro Zeile. Append Blobs erlauben nur Anhängen, nicht das Ändern bestehender Blöcke.

## Entscheidung

Wir nehmen Option 3, weil sie ohne weiteren Dienst auskommt und das Anhängen bereits auf Speicherebene erzwungen wird. Protokolliert werden Uploads (Dokument, Größe, Anzahl Abschnitte) und Antworten (Frage, zitierte Quellen, Prompt-Injection-Markierungen).

## Konsequenzen

Leichter: kein zusätzlicher Dienst, einfache Auswertung (JSON Lines), Anzeige der letzten Ereignisse in der Oberfläche.
Schwerer: Wer die Data-Contributor-Rolle hat, kann einen Tages-Blob als Ganzes löschen. Für echte Revisionssicherheit (GoBD) wäre eine Immutability Policy (WORM) auf dem Container der nächste Schritt; Abfragen über viele Tage erfordern einen Export, z. B. nach Log Analytics.
Datenschutz: Das Log speichert die vollständige IP-Adresse des Aufrufers, denn ohne sie lässt sich ein Vorgang nicht zuordnen. Die öffentliche Ansicht (`GET /audit`) kürzt sie auf IPv4 /16 bzw. IPv6 /48, weil IP-Adressen personenbezogene Daten sind.
