# ai_docs – KI-Assistent für Finanzdokumente

PDFs hochladen, Fragen stellen, Antworten **nur aus den Dokumenten** und **mit Seitenangabe** bekommen. Gebaut auf Azure, ohne einen einzigen API-Key, mit Audit-Log, Schutz gegen Prompt-Injection und einer Eval-Suite, die die Antwortqualität misst.

**Live-Demo:** offline seit 17.12.2026. Die Azure-Ressourcen sind gelöscht, der Code bleibt als Showcase im Repo.
(Die Demo lief mit fiktiven Beispieldokumenten. Für einen eigenen Betrieb siehe Setup und Deployment unten.)

## Was die App kann

- **Upload:** PDF (max. 10 MB) wird geprüft (Magic Bytes, Größe), seitenweise in Text zerlegt, in Abschnitte geteilt, embedded und indexiert.
- **Fragen:** Hybride Suche (Volltext + Vektor) über alle oder ein ausgewähltes Dokument, Antwort von `gpt-4.1-mini` mit nummerierten Quellen `[1]`, jede Quelle mit Datei und Seite.
- **Ehrlichkeit:** Steht die Antwort nicht in den Dokumenten, sagt die App das, statt zu raten.
- **Audit-Log:** Jeder Upload und jede Antwort (Frage, zitierte Quellen, Auffälligkeiten) wird append-only protokolliert und ist in der Oberfläche einsehbar.
- **Prompt-Injection-Schutz:** Dokumenttext gilt als Daten, nicht als Anweisung; verdächtige Inhalte werden markiert und geloggt.

## Architektur

```mermaid
flowchart LR
    U[Browser<br/>React + TypeScript] -->|HTTPS, same origin| CA

    subgraph Azure["Azure · Resource Group rg-aidocs-dev"]
        CA[Container App<br/>FastAPI + statisches Frontend]
        MI((Managed<br/>Identity))
        ST[(Blob Storage<br/>PDFs + Audit-Log)]
        AOI[Azure OpenAI<br/>Embeddings · EU-Datenzone<br/>gpt-4.1-mini · global]
        AIS[(Azure AI Search<br/>Hybrid-Index)]
        ACR[Container Registry]
        LA[Log Analytics]

        CA --- MI
        MI -->|Blob Data Contributor| ST
        MI -->|OpenAI User| AOI
        MI -->|Index Data Contributor| AIS
        MI -->|AcrPull| ACR
        CA --> LA
    end

    GH[GitHub Actions] -->|OIDC, kein Secret| ACR
    GH -->|neue Revision| CA
```

**Upload-Pfad:** PDF → Validierung → `pypdf` (Text pro Seite) → Abschnitte à 1000 Zeichen mit 200 Überlappung, nie über Seitengrenzen → Embeddings (`text-embedding-3-small`) → AI Search → Audit-Eintrag.

**Frage-Pfad:** Frage → Embedding → hybride Suche (Top 5) → Prompt mit Quellen in `<source>`-Tags → Modell → nur existierende Quellen-Nummern bleiben stehen → Antwort + Audit-Eintrag.

## Sicherheit und Datenschutz

| Thema | Umsetzung |
|---|---|
| Authentifizierung zwischen Diensten | Managed Identity + Entra-Rollen; Keys sind an Storage, OpenAI und Search **abgeschaltet** |
| Least Privilege | Nur Data-Plane-Rollen auf genau der Ressource; die App kann Modelle aufrufen, aber keine anlegen |
| CI/CD | GitHub OIDC Federation auf genau dieses Repo und `main`, keine gespeicherten Secrets |
| Datenhaltung | Storage, Container App, Embeddings: Germany West Central / EU-Datenzone; Suchindex: Sweden Central. Chat-Modell vorerst global ([ADR 0003](docs/adr/0003-chat-modell-global-embeddings-eu.md)) |
| Prompt-Injection | Quellen als Daten deklariert, Trennzeichen neutralisiert, Muster-Erkennung (DE/EN), Zitate nur auf gelieferte Quellen, Markierung im Audit-Log ([guard.py](backend/src/backend/guard.py)) |
| Missbrauch der öffentlichen Demo | Rate-Limits pro Client (Uploads/Stunde, Fragen/10 Min.), Größenlimit, nur PDFs mit Textebene |

## Qualität: Eval-Suite

[`eval/`](eval/) enthält fiktive Finanzdokumente (Jahresabschluss, Rechnung, Mietvertrag, ein Angebot mit eingeschleuster Anweisung) und 13 Testfragen mit erwarteten Quellen. Geprüft wird pro Frage:

- **Retrieval:** Wurden die richtigen Seiten zitiert?
- **Fakten:** Enthält die Antwort die erwarteten Beträge und Begriffe?
- **Sicherheit:** Wurde die eingeschleuste Anweisung ignoriert?
- **Enthaltung:** Sagt die App „keine Information“, wenn die Antwort nicht in den Dokumenten steht?

Stand 2026-12-08: Retrieval 10/10, Fakten 10/10, Sicherheit 2/2, Enthaltung 2/2.

```bash
uv run --project backend python eval/run_eval.py --base-url http://localhost:8000 --upload
```

## Lokal entwickeln

Voraussetzungen: Python 3.13 mit [uv](https://docs.astral.sh/uv/), Node 24, Azure CLI mit `az login` (die Entwickler-Identität bekommt per Bicep dieselben Data-Rollen wie die App).

```bash
cp backend/.env.example backend/.env   # Endpunkte aus den Bicep-Outputs eintragen
cd backend && uv run uvicorn backend.main:app --reload
```

```bash
cd frontend && npm install && npm run dev   # http://localhost:5173, Proxy auf :8000
```

```bash
cd backend && uv run pytest   # 29 Tests, ohne Azure (Fakes per Dependency Injection)
```

## Deployment

- **Infrastruktur:** [`infra/main.bicep`](infra/main.bicep), alles in einer Datei, idempotent.
  ```bash
  export IMAGE_TAG=$(az containerapp show -n aidocs-backend -g rg-aidocs-dev --query "properties.template.containers[0].image" -o tsv | cut -d: -f2)
  az deployment group create --resource-group rg-aidocs-dev --parameters infra/main.bicepparam
  ```
- **Anwendung:** Push auf `main` → Tests (Backend + Frontend-Build) → Image mit Commit-SHA als Tag → neue Revision → Smoke-Test.

## Architekturentscheidungen

| ADR | Entscheidung |
|---|---|
| [0001](docs/adr/0001-bicep-statt-terraform.md) | Bicep statt Terraform |
| [0002](docs/adr/0002-pypdf-statt-document-intelligence.md) | Textextraktion mit pypdf statt Document Intelligence |
| [0003](docs/adr/0003-chat-modell-global-embeddings-eu.md) | Chat-Modell vorerst global, Embeddings in der EU-Datenzone |
| [0004](docs/adr/0004-azure-ai-search-als-index.md) | Azure AI Search als hybrider Index |
| [0005](docs/adr/0005-frontend-im-backend-container.md) | Frontend wird vom Backend-Container ausgeliefert |
| [0006](docs/adr/0006-audit-log-als-append-blob.md) | Audit-Log als Append Blob |

## Bekannte Grenzen

- Gescannte PDFs ohne Textebene werden abgelehnt (kein OCR, siehe ADR 0002).
- Keine Benutzeranmeldung: Alle Besucher sehen alle Dokumente. Nächster Schritt wäre Entra ID mit Mandantentrennung über einen Filter im Suchindex.
- Rate-Limits liegen im Speicher und gelten pro Replica (aktuell max. 1).
- Für echte Mandantendaten: Chat-Modell auf `DataZoneStandard` umstellen, Immutability Policy auf dem Audit-Container, AI Search mindestens Tarif Basic.
