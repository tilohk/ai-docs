# ADR 0005: Frontend wird vom Backend-Container ausgeliefert

- Status: akzeptiert
- Datum: 2026-12-08

## Kontext

Das React-Frontend besteht nach dem Build nur aus statischen Dateien. Es braucht einen Ort, von dem es ausgeliefert wird, und muss die API erreichen.

## Optionen

1. **Azure Static Web Apps:** Eigener Dienst mit CDN. Frontend und API liegen auf verschiedenen Domains, daher CORS-Konfiguration und ein zweiter Deploy-Pfad.
2. **Zweite Container App mit nginx:** Volle Kontrolle, aber eine weitere Ressource und ebenfalls zwei Origins.
3. **Statische Dateien im Backend-Image:** Ein Multi-Stage-Dockerfile baut das Frontend mit Node und kopiert das Ergebnis in das Python-Image; FastAPI liefert es über `StaticFiles` aus.

## Entscheidung

Wir nehmen Option 3, weil Frontend und API damit denselben Origin haben (kein CORS), es genau ein Artefakt und einen Deploy gibt und die Commit-SHA Frontend und Backend gemeinsam versioniert. Node ist nur in der Build-Stage enthalten, nicht im Laufzeit-Image.

## Konsequenzen

Leichter: ein Deploy, ein Rollback, keine CORS-Regeln, Smoke-Test prüft beides.
Schwerer: Jede Frontend-Änderung baut auch das Backend-Image neu; kein CDN.
Bei hoher Last wäre Option 1 die Revision: Das Frontend ruft dann die API über ihre eigene URL auf.
