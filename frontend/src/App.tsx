import { useEffect, useState } from "react";
import { api, type StoredDocument } from "./api";
import { AuditLog } from "./AuditLog";
import { Chat } from "./Chat";
import { Documents } from "./Documents";

type View = "chat" | "audit";

export function App() {
  const [documents, setDocuments] = useState<StoredDocument[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [view, setView] = useState<View>("chat");

  useEffect(() => {
    api.listDocuments().then(setDocuments, () => setDocuments([]));
  }, []);

  const selected = documents.find((d) => d.id === selectedId);

  return (
    <div className="app">
      <header>
        <div>
          <h1>ai_docs</h1>
          <p>KI-Assistent für Finanzdokumente · Antworten nur aus deinen PDFs, mit Seitenangabe</p>
        </div>
        <nav>
          <button className={view === "chat" ? "active" : ""} onClick={() => setView("chat")}>
            Chat
          </button>
          <button className={view === "audit" ? "active" : ""} onClick={() => setView("audit")}>
            Audit-Log
          </button>
        </nav>
      </header>

      <main>
        <Documents
          documents={documents}
          selectedId={selectedId}
          onSelect={setSelectedId}
          onUploaded={(doc) => {
            setDocuments((docs) => [doc, ...docs]);
            setSelectedId(doc.id);
          }}
        />
        {view === "chat" ? (
          <Chat
            key={selectedId ?? "all"}
            documentId={selectedId}
            scopeLabel={selected?.filename ?? "alle Dokumente"}
          />
        ) : (
          <AuditLog />
        )}
      </main>

      <footer>
        Demo mit fiktiven Beispieldokumenten. Bitte keine echten oder personenbezogenen Daten
        hochladen: Hochgeladene Dokumente sind für alle Besucher sichtbar.
      </footer>
    </div>
  );
}
