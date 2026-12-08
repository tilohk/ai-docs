import { useEffect, useState } from "react";
import { api, type AuditEvent } from "./api";

const timeFormat = new Intl.DateTimeFormat("de-DE", { timeStyle: "medium" });

const labels: Record<string, string> = {
  "document.uploaded": "Dokument hochgeladen",
  "document.reindexed": "Dokument neu indexiert",
  "chat.answered": "Frage beantwortet",
};

function summary(event: AuditEvent): string {
  const d = event.details;
  if (event.event === "chat.answered") {
    const cited = (d.cited as string[]).join(", ") || "keine Quellen";
    return `„${d.question}“ → ${cited}`;
  }
  return `${d.filename ?? d.document_id}${d.chunks ? ` (${d.chunks} Abschnitte)` : ""}`;
}

function isFlagged(event: AuditEvent): boolean {
  const d = event.details;
  return d.flagged_question === true || (Array.isArray(d.flagged_sources) && d.flagged_sources.length > 0);
}

export function AuditLog() {
  const [events, setEvents] = useState<AuditEvent[] | null>(null);

  useEffect(() => {
    api.auditEvents().then(setEvents, () => setEvents([]));
  }, []);

  return (
    <section className="panel audit">
      <h2>Audit-Log <span className="scope">heute, neueste zuerst</span></h2>
      <p className="hint">
        Jeder Upload und jede Antwort wird append-only protokolliert: wer, wann, welche Frage,
        welche Quellen zitiert wurden.
      </p>
      {events === null ? (
        <p className="thinking">Lade …</p>
      ) : events.length === 0 ? (
        <p className="hint">Heute noch keine Ereignisse.</p>
      ) : (
        <table>
          <thead>
            <tr>
              <th>Zeit (UTC)</th>
              <th>Ereignis</th>
              <th>Details</th>
            </tr>
          </thead>
          <tbody>
            {events.map((event, i) => (
              <tr key={i} className={isFlagged(event) ? "flagged" : ""}>
                <td>{timeFormat.format(new Date(event.timestamp))}</td>
                <td>{labels[event.event] ?? event.event}</td>
                <td>{summary(event)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
