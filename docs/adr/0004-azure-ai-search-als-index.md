# ADR 0004: Azure AI Search als Vektor- und Volltextindex

- Status: akzeptiert
- Datum: 2026-12-08

## Kontext

Für den RAG-Chat müssen alle Textabschnitte aller Dokumente durchsuchbar sein. Die erste Version hat bei jeder Suche alle Abschnitte eines Dokuments neu embedded und per Kosinus-Ähnlichkeit im Speicher verglichen. Das skaliert nicht über ein Dokument hinaus und kostet bei jeder Anfrage erneut Tokens. In Finanzdokumenten kommen außerdem exakte Begriffe vor (Rechnungsnummern, Paragrafen, Beträge), die eine reine Vektorsuche schlecht trifft.

## Optionen

1. **PostgreSQL mit pgvector:** Eine Datenbank für Metadaten und Vektoren. Hybride Suche und deutsche Textanalyse müssten selbst gebaut werden; Flexible Server kostet auch ungenutzt.
2. **Azure AI Search:** Verwalteter Dienst mit Vektorsuche (HNSW), Volltextsuche mit deutschem Analyzer und hybrider Suche mit Rank Fusion. Tarif Free reicht für die Demo (50 MB, 3 Indizes). Zugriff per Entra-Rollen, ohne Keys.
3. **Vektoren im Blob Storage, Suche im Speicher:** Kein weiterer Dienst, aber jede Anfrage lädt alle Vektoren.

## Entscheidung

Wir nehmen Azure AI Search, weil die hybride Suche (Schlüsselwort plus Vektor) genau den Mix aus exakten Begriffen und sinngemäßen Fragen abdeckt, der in Finanzdokumenten vorkommt, und weil der Dienst dasselbe keylose Zugriffsmodell wie Storage und OpenAI nutzt. Embeddings werden einmal beim Upload berechnet. Der Index wird beim ersten Zugriff idempotent per `create_or_update_index` angelegt.

Der Suchdienst liegt in Sweden Central, weil Germany West Central am 2026-12-08 keine Kapazität für neue Suchdienste hatte. Die Daten bleiben damit in der EU.

## Konsequenzen

Leichter: Suche über alle Dokumente, Filter pro Dokument, deutsches Stemming, keine Embedding-Kosten pro Suche.
Schwerer: Ein weiterer Dienst; der Free-Tarif hat kein SLA und ist auf einen pro Subscription begrenzt. Für Produktion wäre mindestens Basic nötig.
Bei einem Wechsel zu pgvector bleibt die Schnittstelle `ChunkIndex.add_chunks/search` gleich, nur ihre Implementierung ändert sich.
