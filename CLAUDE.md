# ai_docs – KI-Assistent für Finanzdokumente auf Azure

Showcase-Projekt zur Vorbereitung auf ein Bewerbungsgespräch (Fullstack/KI, Wirtschaftsprüfung).
Ziel: PDF-Upload → Feldextraktion → RAG-Chat mit Quellenangaben, sauber auf Azure deployed, begründet in ADRs.

## Arbeitsmodus: Claude zeigt Schritt für Schritt, Tilo baut ein

Das Projekt ist ein Lernprojekt. Tilo soll jeden Teil im Gespräch erklären können.
Ziel ist das Verständnis von Strukturen und Funktionsweisen, nicht das Auswendiglernen von Syntax oder Namen.

- Claude gibt den konkreten Code vor, aber in kleinen Blöcken nacheinander, jeweils mit Erklärung:
  was der Block tut, warum er so aufgebaut ist und wie er mit den anderen Teilen zusammenhängt.
- Tilo übernimmt die Blöcke selbst in die Dateien und führt die Befehle selbst aus. Claude reviewt das Ergebnis und prüft es (Tests, Azure-Status).
- Claude schreibt keine Dateien im Projekt, außer Boilerplate (Config, .gitignore, Templates) oder wenn Tilo ausdrücklich darum bittet.
- Jede Lektion endet mit 1–2 Verständnisfragen im Stil eines Interviews.
- Entscheidungen kommen als ADR in `docs/adr/`. Kein Lernjournal: Das Projekt steht für sich, Tilo soll es am Code selbst erklären können.
- Sprache: Deutsch. Code, Commits und Bezeichner: Englisch.

## Stack

- Backend: Python 3.12+, FastAPI, uv
- Frontend: React + TypeScript (Vite)
- KI: Azure OpenAI (Chat + Embeddings), Azure AI Search, optional Document Intelligence
- Hosting: Azure Container Apps, Blob Storage, PostgreSQL, Region Germany West Central (West Europe nimmt für neue Subscriptions keine Ressourcen an)
- IaC: Bicep. CI/CD: GitHub Actions

## Struktur

- `backend/` FastAPI-Service
- `frontend/` React-App
- `infra/` Bicep-Templates
- `eval/` Evaluation-Suite (Testfragen mit erwarteten Quellen)
- `docs/adr/` Architecture Decision Records
