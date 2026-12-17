"use client";

import Image from "next/image";
import { useEffect, useRef, useState, type RefObject } from "react";
import {
  ApiError,
  addMemory,
  createSession,
  deleteMemory,
  getConversation,
  resolveConflict,
  retryAnswer,
  sendMessage,
  updateMemory,
  type MemoryKey,
  type Snapshot,
} from "@/lib/api";
import { Composer } from "./Composer";
import { HelpDialog } from "./HelpDialog";
import { MemoryPanel } from "./MemoryPanel";
import { Onboarding } from "./Onboarding";
import { SourcesPanel } from "./SourcesPanel";
import { Transcript } from "./Transcript";

const STORAGE_KEY = "memorydesk.conversation.v1";

type BusyState =
  | "session"
  | "sending"
  | "resolving"
  | "retrying"
  | "restoring"
  | "memory"
  | null;

function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  if (error instanceof Error) return error.message;
  return "Something went wrong. Please try again.";
}

function Masthead({
  snapshot,
  busy,
  helpOpen,
  onNewConversation,
  onLeave,
  onOpenHelp,
  helpButtonRef,
}: {
  snapshot: Snapshot | null;
  busy: BusyState;
  helpOpen: boolean;
  onNewConversation: () => void;
  onLeave: () => void;
  onOpenHelp: () => void;
  helpButtonRef: RefObject<HTMLButtonElement | null>;
}) {
  return (
    <header className="masthead">
      <div className="masthead-brand">
        <Image
          src="/logo.png"
          alt=""
          width={512}
          height={512}
          className="wordmark-logo"
          priority
        />
        <span className="masthead-text">
          <span className="wordmark">MemoryDesk</span>
          <span className="masthead-tag">Support with long-term memory</span>
        </span>
      </div>
      <div className="masthead-actions">
        {snapshot ? (
          <>
            <button
              type="button"
              className="text-link"
              onClick={onNewConversation}
              disabled={busy !== null}
            >
              New conversation
            </button>
            <button
              type="button"
              className="text-link"
              onClick={onLeave}
              disabled={busy !== null}
            >
              Leave desk
            </button>
          </>
        ) : null}
        <button
          ref={helpButtonRef}
          type="button"
          className="help-button"
          onClick={onOpenHelp}
          aria-label="About MemoryDesk"
          aria-haspopup="dialog"
          aria-expanded={helpOpen}
          title="About MemoryDesk"
        >
          ?
        </button>
      </div>
    </header>
  );
}

export default function DeskApp() {
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null);
  const [busy, setBusy] = useState<BusyState>("restoring");
  const [error, setError] = useState<string | null>(null);
  const [draft, setDraft] = useState("");
  const [pendingText, setPendingText] = useState<string | null>(null);
  const [lastEmail, setLastEmail] = useState("");
  const [helpOpen, setHelpOpen] = useState(false);
  const helpButtonRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    let cancelled = false;
    async function restore() {
      const raw = window.localStorage.getItem(STORAGE_KEY);
      if (!raw) {
        if (!cancelled) setBusy(null);
        return;
      }
      try {
        const parsed = JSON.parse(raw) as { conversationId?: number };
        const id = Number(parsed.conversationId);
        if (!Number.isFinite(id)) throw new Error("bad session");
        const restored = await getConversation(id);
        if (cancelled) return;
        setSnapshot(restored);
        setLastEmail(restored.customer.email);
      } catch {
        window.localStorage.removeItem(STORAGE_KEY);
        if (!cancelled) {
          setSnapshot(null);
          setError("Your previous session could not be restored. Start a new one below.");
        }
      } finally {
        if (!cancelled) setBusy(null);
      }
    }
    void restore();
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (snapshot) {
      window.localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({ conversationId: snapshot.conversation.id }),
      );
    }
  }, [snapshot]);

  async function refresh(conversationId: number) {
    try {
      const fresh = await getConversation(conversationId);
      setSnapshot(fresh);
    } catch {
      // Keep the current view; the error banner already explains the failure.
    }
  }

  async function handleStart(email: string, name: string) {
    if (busy) return;
    setBusy("session");
    setError(null);
    try {
      const next = await createSession(email, name || undefined);
      setSnapshot(next);
      setLastEmail(next.customer.email);
      setDraft("");
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(null);
    }
  }

  function handleLeave() {
    window.localStorage.removeItem(STORAGE_KEY);
    setSnapshot(null);
    setDraft("");
    setPendingText(null);
    setError(null);
  }

  async function handleNewConversation() {
    if (!snapshot || busy) return;
    setBusy("session");
    setError(null);
    try {
      const next = await createSession(
        snapshot.customer.email,
        snapshot.customer.name ?? undefined,
      );
      setSnapshot(next);
      setDraft("");
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(null);
    }
  }

  async function handleSend(text: string) {
    if (!snapshot || busy) return;
    const conversationId = snapshot.conversation.id;
    setDraft("");
    setPendingText(text);
    setError(null);
    setBusy("sending");
    try {
      const next = await sendMessage(conversationId, text);
      setSnapshot(next);
    } catch (err) {
      setError(errorMessage(err));
      setDraft(text);
      await refresh(conversationId);
    } finally {
      setPendingText(null);
      setBusy(null);
    }
  }

  async function handleResolve(memoryId: number, accepted: boolean) {
    if (!snapshot || busy) return;
    const conversationId = snapshot.conversation.id;
    setBusy("resolving");
    setError(null);
    try {
      const next = await resolveConflict(memoryId, conversationId, accepted);
      setSnapshot(next);
    } catch (err) {
      setError(errorMessage(err));
      await refresh(conversationId);
    } finally {
      setBusy(null);
    }
  }

  async function handleRetry() {
    if (!snapshot || busy) return;
    const conversationId = snapshot.conversation.id;
    setBusy("retrying");
    setError(null);
    try {
      const next = await retryAnswer(conversationId);
      setSnapshot(next);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(null);
    }
  }

  async function handleAddMemory(
    key: MemoryKey,
    value: string,
  ): Promise<boolean> {
    if (!snapshot || busy) return false;
    setBusy("memory");
    setError(null);
    try {
      const next = await addMemory(snapshot.conversation.id, key, value);
      setSnapshot(next);
      return true;
    } catch (err) {
      setError(errorMessage(err));
      return false;
    } finally {
      setBusy(null);
    }
  }

  async function handleUpdateMemory(
    memoryId: number,
    value: string,
  ): Promise<boolean> {
    if (!snapshot || busy) return false;
    setBusy("memory");
    setError(null);
    try {
      const next = await updateMemory(snapshot.conversation.id, memoryId, value);
      setSnapshot(next);
      return true;
    } catch (err) {
      setError(errorMessage(err));
      return false;
    } finally {
      setBusy(null);
    }
  }

  async function handleDeleteMemory(memoryId: number): Promise<boolean> {
    if (!snapshot || busy) return false;
    setBusy("memory");
    setError(null);
    try {
      const next = await deleteMemory(snapshot.conversation.id, memoryId);
      setSnapshot(next);
      return true;
    } catch (err) {
      setError(errorMessage(err));
      return false;
    } finally {
      setBusy(null);
    }
  }

  const hasConflicts = snapshot ? snapshot.pending_conflicts.length > 0 : false;
  const hasPendingTurn = snapshot
    ? Boolean(snapshot.conversation.pending_turn_message_id)
    : false;
  const waitingOnAnswer = hasPendingTurn && !hasConflicts;

  const placeholder = hasConflicts
    ? "Confirm or reject the memory change above to continue."
    : waitingOnAnswer
      ? "Use Retry reply above to continue."
      : "Ask about refunds, plans, billing, or account access…";

  return (
    <div className={snapshot ? "shell shell--desk" : "shell shell--flow"}>
      <Masthead
        snapshot={snapshot}
        busy={busy}
        helpOpen={helpOpen}
        onNewConversation={handleNewConversation}
        onLeave={handleLeave}
        onOpenHelp={() => setHelpOpen(true)}
        helpButtonRef={helpButtonRef}
      />

      {!snapshot ? (
        busy === "restoring" ? (
          <main className="boot" role="status" aria-live="polite">
            <p className="boot-text">Restoring your desk…</p>
          </main>
        ) : (
          <Onboarding
            initialEmail={lastEmail}
            busy={busy === "session"}
            error={error}
            onSubmit={handleStart}
          />
        )
      ) : (
        <main className="workspace">
          <MemoryPanel
            customer={snapshot.customer}
            memories={snapshot.memories}
            pendingMemories={snapshot.pending_memories ?? []}
            busy={busy !== null}
            onAdd={handleAddMemory}
            onEdit={handleUpdateMemory}
            onDelete={handleDeleteMemory}
            onResolve={handleResolve}
          />

          <section className="card transcript-panel" aria-label="Conversation">
            <Transcript
              messages={snapshot.messages}
              pendingText={pendingText}
              conflicts={snapshot.pending_conflicts}
              busy={busy}
              notice={snapshot.notice ?? null}
              needsRetry={waitingOnAnswer}
              onResolve={handleResolve}
              onRetry={handleRetry}
              onSuggestion={(question) => void handleSend(question)}
            />

            {error ? (
              <div className="error-bar" role="alert">
                <span>{error}</span>
                <button
                  type="button"
                  className="text-link text-link--light"
                  onClick={() => setError(null)}
                >
                  Dismiss
                </button>
              </div>
            ) : null}

            <Composer
              draft={draft}
              onDraftChange={setDraft}
              onSend={(text) => void handleSend(text)}
              disabled={hasConflicts || waitingOnAnswer}
              busy={busy === "sending"}
              placeholder={placeholder}
            />
          </section>

          <SourcesPanel messages={snapshot.messages} />
        </main>
      )}

      <HelpDialog
        open={helpOpen}
        onClose={() => setHelpOpen(false)}
        returnFocusRef={helpButtonRef}
      />
    </div>
  );
}
