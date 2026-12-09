import { type FormEvent, Fragment, useState } from "react";
import { type Answer, api, type Source } from "./api";
import { describeChatError } from "./messages";

type Turn = { question: string; answer?: Answer; error?: string };

type Props = { scopeLabel: string; documentId: string | null };

const examples = [
  "Wie hoch waren die Umsatzerlöse 2025?",
  "Bis wann muss die Rechnung 2025-118 bezahlt werden?",
  "Welche Kündigungsfrist hat der Mietvertrag?",
];

function AnswerText({ text, sources }: { text: string; sources: Source[] }) {
  const parts = text.split(/(\[\d+\])/g);
  return (
    <p className="answer-text">
      {parts.map((part, i) => {
        const match = /^\[(\d+)\]$/.exec(part);
        const source = match && sources.find((s) => s.number === Number(match[1]));
        return source ? (
          <a key={i} className="cite" href={`#source-${source.number}`} title={`${source.filename}, Seite ${source.page}`}>
            {source.number}
          </a>
        ) : (
          <Fragment key={i}>{part}</Fragment>
        );
      })}
    </p>
  );
}

function Sources({ sources }: { sources: Source[] }) {
  if (sources.length === 0) return null;
  return (
    <ol className="sources">
      {sources.map((s) => (
        <li key={s.number} id={`source-${s.number}`}>
          <details>
            <summary>
              <span className="badge">{s.number}</span>
              {s.filename}, Seite {s.page}
              {s.flagged && <span className="flag">Verdächtiger Inhalt</span>}
            </summary>
            <blockquote>{s.text}</blockquote>
            {s.flagged && (
              <p className="flag-note">
                Diese Quelle enthält Formulierungen, die wie eine Anweisung an das Modell
                aussehen. Sie wurde nur als Daten behandelt und im Audit-Log markiert.
              </p>
            )}
          </details>
        </li>
      ))}
    </ol>
  );
}

export function Chat({ scopeLabel, documentId }: Props) {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [question, setQuestion] = useState("");
  const [pending, setPending] = useState(false);

  async function ask(text: string) {
    const trimmed = text.trim();
    if (!trimmed || pending) return;
    setPending(true);
    setQuestion("");
    setTurns((t) => [...t, { question: trimmed }]);
    let update: Partial<Turn>;
    try {
      update = { answer: await api.ask(trimmed, documentId) };
    } catch (e) {
      update = { error: describeChatError(e) };
    }
    setTurns((t) => t.map((turn, i) => (i === t.length - 1 ? { ...turn, ...update } : turn)));
    setPending(false);
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    void ask(question);
  }

  return (
    <section className="panel chat">
      <h2>
        Fragen <span className="scope">an: {scopeLabel}</span>
      </h2>

      <div className="thread" aria-live="polite">
        {turns.length === 0 && (
          <div className="empty">
            <p>Stelle eine Frage zu den Dokumenten. Jede Antwort nennt ihre Quellen mit Seitenzahl.</p>
            <div className="examples">
              {examples.map((example) => (
                <button key={example} onClick={() => ask(example)}>
                  {example}
                </button>
              ))}
            </div>
          </div>
        )}
        {turns.map((turn, i) => (
          <article key={i} className="turn">
            <p className="question">{turn.question}</p>
            {turn.answer ? (
              <div className="answer">
                {turn.answer.flagged_question && (
                  <p className="flag-note">
                    Die Frage enthält Formulierungen eines Prompt-Injection-Versuchs. Sie wurde
                    beantwortet wie jede andere Frage und im Audit-Log markiert.
                  </p>
                )}
                <AnswerText text={turn.answer.answer} sources={turn.answer.sources} />
                <Sources sources={turn.answer.sources} />
              </div>
            ) : turn.error ? (
              <p className="error">{turn.error}</p>
            ) : (
              <p className="thinking">Suche in den Dokumenten …</p>
            )}
          </article>
        ))}
      </div>

      <form onSubmit={submit} className="ask">
        <input
          id="question"
          name="question"
          autoComplete="off"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="z. B. Wie hoch ist der Jahresüberschuss?"
          maxLength={1000}
          aria-label="Frage"
        />
        <button type="submit" disabled={pending || !question.trim()}>
          Fragen
        </button>
      </form>
    </section>
  );
}
