"use client";

import { useEffect, useRef } from "react";
import type { Conflict, Message as MessageType } from "@/lib/api";
import { prettyKey } from "@/lib/format";
import { Message } from "./Message";

const SUGGESTIONS = [
  "What is your refund policy?",
  "I run Bright Bakery. We're on the Pro plan and we have 4 people on the team. Please always reply in short bullet points.",
  "Can I get a refund after 21 days on an annual plan?",
  "Do you integrate with Shopify?",
];

type BusyState =
  | "session"
  | "sending"
  | "resolving"
  | "retrying"
  | "restoring"
  | "memory"
  | null;

type Props = {
  messages: MessageType[];
  pendingText: string | null;
  conflicts: Conflict[];
  busy: BusyState;
  notice: string | null;
  needsRetry: boolean;
  onResolve: (memoryId: number, accepted: boolean) => void;
  onRetry: () => void;
  onSuggestion: (question: string) => void;
};

export function Transcript({
  messages,
  pendingText,
  conflicts,
  busy,
  notice,
  needsRetry,
  onResolve,
  onRetry,
  onSuggestion,
}: Props) {
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const element = scrollRef.current;
    if (element) {
      element.scrollTop = element.scrollHeight;
    }
  }, [messages.length, pendingText, conflicts.length, notice, needsRetry, busy]);

  const working = busy === "sending" || busy === "resolving" || busy === "retrying";
  const workingLabel =
    busy === "resolving"
      ? "Saving confirmation and drafting a reply…"
      : busy === "retrying"
        ? "Retrying the reply…"
        : "Searching help docs and saved memory…";

  return (
    <>
      <header className="transcript-head">
        <h2 className="section-title">Conversation</h2>
        <p className="section-meta">
          {messages.length === 0
            ? "No messages"
            : `${messages.length} ${messages.length === 1 ? "message" : "messages"}`}
        </p>
      </header>

      <div className="transcript-scroll" ref={scrollRef}>
        <div className="transcript-inner">
          {messages.length === 0 && !pendingText ? (
            <section className="empty-state" aria-labelledby="empty-title">
              <h3 id="empty-title" className="empty-title">
                Ask about refunds, billing, plans, or troubleshooting
              </h3>
              <p className="empty-note">
                Pick a question to see cited answers and memory in action.
              </p>
              <ul className="suggestions">
                {SUGGESTIONS.map((question) => (
                  <li key={question}>
                    <button
                      type="button"
                      className="suggestion"
                      onClick={() => onSuggestion(question)}
                      disabled={busy !== null}
                    >
                      {question}
                    </button>
                  </li>
                ))}
              </ul>
            </section>
          ) : null}

          {messages.map((message) => (
            <Message key={message.id} message={message} />
          ))}

          {pendingText ? (
            <Message
              message={{ role: "customer", content: pendingText, created_at: null }}
              pending
            />
          ) : null}

          {working ? (
            <div className="thinking" role="status" aria-live="polite">
              <div className="thinking-head">
                <span className="thinking-dots" aria-hidden="true">
                  <span />
                  <span />
                  <span />
                </span>
                <span>{workingLabel}</span>
              </div>
              <div className="thinking-lines" aria-hidden="true">
                <span className="thinking-line" />
                <span className="thinking-line thinking-line--mid" />
                <span className="thinking-line thinking-line--short" />
              </div>
            </div>
          ) : null}

          {conflicts.length > 0 ? (
            <div className="conflict-stack" aria-label="Pending memory confirmations">
              {conflicts.map((conflict) => {
                const keyLabel = prettyKey(conflict.key);
                return (
                  <section
                    key={conflict.memory_id}
                    className="conflict-card"
                    aria-labelledby={`conflict-title-${conflict.memory_id}`}
                  >
                    <p className="conflict-label">Memory conflict · {keyLabel}</p>
                    <h3
                      id={`conflict-title-${conflict.memory_id}`}
                      className="conflict-title"
                    >
                      Is your {keyLabel.toLowerCase()} {conflict.new_value} now?
                    </h3>

                    <dl className="conflict-compare">
                      <div>
                        <dt>Earlier you said</dt>
                        <dd>{conflict.existing_value}</dd>
                      </div>
                      <div>
                        <dt>You just mentioned</dt>
                        <dd>{conflict.new_value}</dd>
                      </div>
                    </dl>

                    {conflict.evidence_quote ? (
                      <p className="conflict-quote">
                        “{conflict.evidence_quote}”
                      </p>
                    ) : null}

                    <p className="conflict-note">
                      Confirming replaces the old fact. Rejecting keeps what is on
                      file.
                    </p>

                    <div className="conflict-actions">
                      <button
                        type="button"
                        className="btn btn--primary"
                        onClick={() => onResolve(conflict.memory_id, true)}
                        disabled={busy !== null}
                      >
                        Yes, use {conflict.new_value}
                      </button>
                      <button
                        type="button"
                        className="btn btn--quiet"
                        onClick={() => onResolve(conflict.memory_id, false)}
                        disabled={busy !== null}
                      >
                        No, keep {conflict.existing_value}
                      </button>
                    </div>
                  </section>
                );
              })}
            </div>
          ) : null}

          {notice || needsRetry ? (
            <div className="notice" role="status">
              <p>
                {notice ?? "The previous reply did not finish."}
              </p>
              {needsRetry ? (
                <button
                  type="button"
                  className="btn btn--secondary btn--small"
                  onClick={onRetry}
                  disabled={busy !== null}
                >
                  {busy === "retrying" ? "Retrying…" : "Retry reply"}
                </button>
              ) : null}
            </div>
          ) : null}
        </div>
      </div>
    </>
  );
}
