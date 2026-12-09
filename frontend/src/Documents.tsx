import { useRef, useState } from "react";
import { api, type StoredDocument } from "./api";
import { describeUploadError } from "./messages";

type Props = {
  documents: StoredDocument[];
  selectedId: string | null;
  onSelect: (id: string | null) => void;
  onUploaded: (document: StoredDocument) => void;
};

const dateFormat = new Intl.DateTimeFormat("de-DE", { dateStyle: "medium" });

function formatSize(bytes: number): string {
  return bytes < 1024 * 1024
    ? `${Math.max(1, Math.round(bytes / 1024))} KB`
    : `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

export function Documents({ documents, selectedId, onSelect, onUploaded }: Props) {
  const input = useRef<HTMLInputElement>(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function upload(file: File) {
    setUploading(true);
    setError(null);
    try {
      onUploaded(await api.uploadDocument(file));
    } catch (e) {
      setError(describeUploadError(e));
    } finally {
      setUploading(false);
      if (input.current) input.current.value = "";
    }
  }

  return (
    <aside className="panel documents">
      <h2>Dokumente</h2>
      <label className={`upload ${uploading ? "busy" : ""}`}>
        <input
          ref={input}
          id="pdf-upload"
          name="pdf"
          type="file"
          accept="application/pdf"
          disabled={uploading}
          onChange={(e) => e.target.files?.[0] && upload(e.target.files[0])}
        />
        {uploading ? "Wird verarbeitet …" : "PDF hochladen"}
        <span className="hint">Text wird seitenweise extrahiert und indexiert</span>
      </label>
      {error && <p className="error" role="alert">{error}</p>}

      <ul>
        <li>
          <button
            className={selectedId === null ? "selected" : ""}
            onClick={() => onSelect(null)}
          >
            <span className="name">Alle Dokumente</span>
            <span className="meta">{documents.length} Dokumente</span>
          </button>
        </li>
        {documents.map((doc) => (
          <li key={doc.id}>
            <button
              className={selectedId === doc.id ? "selected" : ""}
              onClick={() => onSelect(doc.id)}
              title={doc.filename}
            >
              <span className="name">{doc.filename}</span>
              <span className="meta">
                {formatSize(doc.size)} · {dateFormat.format(new Date(doc.uploaded_at))}
              </span>
            </button>
          </li>
        ))}
      </ul>
    </aside>
  );
}
