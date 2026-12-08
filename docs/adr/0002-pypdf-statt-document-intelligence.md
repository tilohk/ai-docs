# ADR 0002: Textextraktion mit pypdf statt Azure Document Intelligence

- Status: akzeptiert
- Datum: 2026-12-08

## Kontext

Für die RAG-Suche muss aus jedem hochgeladenen PDF Text gewonnen werden, und zwar seitenweise, damit jede Antwort eine exakte Quellenangabe (Dokument und Seite) tragen kann. Die erwarteten Dokumente (Rechnungen, Jahresabschlüsse, Verträge) werden überwiegend digital erzeugt und enthalten eine Textebene. Mandantendaten unterliegen der Verschwiegenheitspflicht, deshalb sollen sie möglichst wenige Systeme durchlaufen. Kosten und Betriebsaufwand sollen gering bleiben.

## Optionen

1. **pypdf (lokal im Container):** Reine Python-Bibliothek, kostenlos, keine zusätzliche Azure-Ressource und kein Netzwerkaufruf. Die Daten verlassen den Container nicht, und die Extraktion ist offline testbar. Liest aber nur eine vorhandene Textebene: kein OCR für Scans und kein Verständnis von Layout und Tabellen.
2. **Azure Document Intelligence:** OCR für gescannte Dokumente, Erkennung von Tabellen und Layout, fertige Modelle für Rechnungen und Belege. Dafür Kosten pro Seite, eine weitere Ressource mit eigener Identität und Rolle, Latenz durch den Netzwerkaufruf und ein weiteres System, das Mandantendaten verarbeitet.

## Entscheidung

Wir nehmen pypdf, weil digitale PDFs mit Textebene den Hauptfall abdecken und wir so ohne zusätzliche Kosten, Ressourcen und Datenflüsse auskommen. Die Extraktion bleibt eine reine Funktion (`bytes → list[Page]`), die sich ohne Azure testen lässt. Strukturierte Felder (z. B. Rechnungsbetrag, Datum) sollen später über das LLM mit strukturierter Ausgabe gewonnen werden statt über die fertigen Modelle von Document Intelligence.

## Konsequenzen

Leichter: keine zusätzliche Infrastruktur, keine Kosten pro Seite, schnelle und deterministische Unit-Tests mit generierten PDFs.
Schwerer: Gescannte PDFs werden nicht unterstützt und mit HTTP 422 abgelehnt. Tabellen verlieren ihre Struktur und werden als Fließtext extrahiert, was die Suche nach Tabellenwerten verschlechtern kann.
Bei einer Revision (z. B. hoher Anteil an Scans oder tabellenlastigen Dokumenten) wird nur `extract_pages` gegen einen Aufruf von Document Intelligence getauscht. Die Schnittstelle `bytes → list[Page]` sowie Chunking, Suche und Quellenangaben bleiben unverändert.
