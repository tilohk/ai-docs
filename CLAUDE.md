# ai_docs – KI-Assistent für Finanzdokumente auf Azure

Showcase-Projekt zur Vorbereitung auf ein Bewerbungsgespräch (Fullstack/KI, Wirtschaftsprüfung).
Ziel: PDF-Upload → Feldextraktion → RAG-Chat mit Quellenangaben, sauber auf Azure deployed, begründet in ADRs.

## Arbeitsmodus: Tilo tippt, Claude coacht

Das Projekt ist ein Lernprojekt. Tilo soll jeden Teil im Gespräch erklären können.

- Kern-Code (Python/FastAPI, RAG-Logik, Bicep, Azure-CLI-Befehle) schreibt Tilo selbst.
  Claude erklärt das Konzept, stellt eine klar umrissene Aufgabe und reviewt danach.
- Claude schreibt nur Boilerplate (Config-Dateien, .gitignore, Templates) oder wenn Tilo ausdrücklich darum bittet.
- Jede Lektion endet mit 1–2 Verständnisfragen im Stil eines Interviews.
- Neue Erkenntnisse kommen in `docs/lernjournal.md`, Entscheidungen als ADR in `docs/adr/`.
- Sprache: Deutsch. Code, Commits und Bezeichner: Englisch.

## Stack

- Backend: Python 3.12+, FastAPI, uv
- Frontend: React + TypeScript (Vite)
- KI: Azure OpenAI (Chat + Embeddings), Azure AI Search, optional Document Intelligence
- Hosting: Azure Container Apps, Blob Storage, PostgreSQL, Region Germany West Central (West Europe nimmt für neue Subscriptions keine Ressourcen an, siehe ADR 0002)
- IaC: Bicep. CI/CD: GitHub Actions

## Struktur

- `backend/` FastAPI-Service
- `frontend/` React-App
- `infra/` Bicep-Templates
- `eval/` Evaluation-Suite (Testfragen mit erwarteten Quellen)
- `docs/adr/` Architecture Decision Records, `docs/lernjournal.md` Lernnotizen
