# ADR 0003: Chat-Modell vorerst global, Embeddings in der EU-Datenzone

- Status: akzeptiert
- Datum: 2026-12-08

## Kontext

Mandantendaten einer Wirtschaftsprüfung unterliegen der Verschwiegenheitspflicht und der DSGVO. Azure OpenAI bietet pro Deployment einen Verarbeitungsort an: `GlobalStandard` (Verarbeitung in einem beliebigen Azure-Rechenzentrum weltweit) oder `DataZoneStandard` (Verarbeitung nur innerhalb der EU-Datenzone). Gespeichert werden die Daten in beiden Fällen nicht, verarbeitet aber unter Umständen außerhalb der EU.

Die Subscription hat am 2026-12-08 für `text-embedding-3-small` Kontingent in der EU-Datenzone, für alle Chat-Modelle in der EU-Datenzone aber ein Kontingent von 0, in Germany West Central ebenso wie in Sweden Central und France Central. Global steht `gpt-4.1-mini` mit 200.000 Tokens pro Minute zur Verfügung.

## Optionen

1. **Chat erst nach Kontingentfreigabe:** Datenschutzrechtlich sauberste Lösung, blockiert aber den RAG-Chat für unbestimmte Zeit (Freigaben dauern Tage).
2. **Chat global, Embeddings in der EU:** Sofort lauffähig. Embeddings und Suchindex bleiben in der EU; nur die Frage und die gefundenen Textabschnitte werden zur Antwortgenerierung global verarbeitet.
3. **Anderer Anbieter oder eigenes Modell:** Mehr Kontrolle, aber deutlich mehr Betriebsaufwand und ein Bruch mit der Azure-Plattform.

## Entscheidung

Wir nehmen Option 2, weil die Demo nur fiktive Dokumente verarbeitet und der Chat sofort lauffähig sein soll. Der Deployment-Typ ist ein Bicep-Parameter (`chatDeploymentType`), die Umstellung ist damit eine einzige Zeile. Das EU-Kontingent wird parallel beantragt.

## Konsequenzen

Leichter: RAG-Chat sofort nutzbar, keine Codeänderung bei der späteren Umstellung.
Schwerer: Bis zur Umstellung ist das System nicht für echte Mandantendaten geeignet. Das steht sichtbar in der Oberfläche und im README.
Für den produktiven Einsatz ist `chatDeploymentType = 'DataZoneStandard'` Voraussetzung.
