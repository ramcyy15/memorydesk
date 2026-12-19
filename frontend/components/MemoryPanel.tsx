"use client";

import { useState, type FormEvent } from "react";
import type { Customer, Memory, MemoryKey } from "@/lib/api";
import { displayName, formatDate, prettyKey } from "@/lib/format";
import {
  BuildingIcon,
  ClockIcon,
  CreditCardIcon,
  DocumentIcon,
  GlobeIcon,
  MessageCircleIcon,
  PencilIcon,
  PlusIcon,
  TrashIcon,
  UsersIcon,
} from "./icons";

type Props = {
  customer: Customer;
  memories: Memory[];
  pendingMemories: Memory[];
  busy: boolean;
  onAdd: (key: MemoryKey, value: string) => Promise<boolean>;
  onEdit: (memoryId: number, value: string) => Promise<boolean>;
  onDelete: (memoryId: number) => Promise<boolean>;
  onResolve: (memoryId: number, accepted: boolean) => void;
};

const KEYS: MemoryKey[] = [
  "company",
  "plan",
  "team_size",
  "reply_style",
  "language",
  "timezone",
];

const COMPACT_KEYS = new Set<string>(["plan", "team_size", "language", "timezone"]);

const VALUE_PLACEHOLDERS: Record<MemoryKey, string> = {
  company: "Bright Bakery",
  plan: "Starter",
  team_size: "4",
  reply_style: "short bullet points",
  language: "English",
  timezone: "UTC+8",
};

function KeyIcon({ keyName, size = 14 }: { keyName: string; size?: number }) {
  const props = { width: size, height: size };
  switch (keyName) {
    case "company":
      return <BuildingIcon {...props} />;
    case "plan":
      return <CreditCardIcon {...props} />;
    case "team_size":
      return <UsersIcon {...props} />;
    case "reply_style":
      return <MessageCircleIcon {...props} />;
    case "language":
      return <GlobeIcon {...props} />;
    case "timezone":
      return <ClockIcon {...props} />;
    default:
      return <DocumentIcon {...props} />;
  }
}

export function MemoryPanel({
  customer,
  memories,
  pendingMemories,
  busy,
  onAdd,
  onEdit,
  onDelete,
  onResolve,
}: Props) {
  const [adding, setAdding] = useState(false);
  const [addKey, setAddKey] = useState<MemoryKey>("company");
  const [addValue, setAddValue] = useState("");
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editValue, setEditValue] = useState("");
  const [deletingId, setDeletingId] = useState<number | null>(null);
  const [working, setWorking] = useState(false);

  const hasPending = pendingMemories.length > 0;
  const locked = busy || hasPending;
  const formBusy = working || busy;

  function toggleAdd() {
    setAdding((value) => !value);
    setEditingId(null);
    setDeletingId(null);
  }

  function startEdit(memory: Memory) {
    setAdding(false);
    setDeletingId(null);
    setEditingId(memory.id);
    setEditValue(memory.value);
  }

  function startDelete(memoryId: number) {
    setAdding(false);
    setEditingId(null);
    setDeletingId(memoryId);
  }

  async function submitAdd(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const value = addValue.trim();
    if (!value || formBusy) return;
    setWorking(true);
    const ok = await onAdd(addKey, value);
    setWorking(false);
    if (ok) {
      setAdding(false);
      setAddValue("");
    }
  }

  async function submitEdit(event: FormEvent<HTMLFormElement>, memoryId: number) {
    event.preventDefault();
    const value = editValue.trim();
    if (!value || formBusy) return;
    setWorking(true);
    const ok = await onEdit(memoryId, value);
    setWorking(false);
    if (ok) {
      setEditingId(null);
      setEditValue("");
    }
  }

  async function confirmDelete(memoryId: number) {
    if (formBusy) return;
    setWorking(true);
    const ok = await onDelete(memoryId);
    setWorking(false);
    if (ok) setDeletingId(null);
  }

  return (
    <aside className="card sidebar sidebar--left" aria-label="Customer and memory">
      <section className="customer-block">
        <h2 className="customer-name">
          {displayName(customer.name, customer.email)}
        </h2>
        <p className="customer-email">{customer.email}</p>
      </section>

      <section aria-labelledby="memory-heading">
        <div className="section-head">
          <h2 id="memory-heading" className="section-title">
            Memory
          </h2>
          <div className="memory-head-tools">
            <span className="section-meta">{memories.length} saved</span>
            <button
              type="button"
              className="add-memory-button"
              onClick={toggleAdd}
              disabled={locked}
              aria-expanded={adding}
              title={hasPending ? "Resolve pending memory changes first" : "Add memory"}
            >
              <PlusIcon width={13} height={13} />
              Add memory
            </button>
          </div>
        </div>

        {adding ? (
          <form className="memory-form" onSubmit={submitAdd}>
            <div className="memory-form-field">
              <label htmlFor="memory-key">Field</label>
              <select
                id="memory-key"
                value={addKey}
                onChange={(event) => setAddKey(event.target.value as MemoryKey)}
                disabled={formBusy}
              >
                {KEYS.map((key) => (
                  <option key={key} value={key}>
                    {prettyKey(key)}
                  </option>
                ))}
              </select>
            </div>
            <div className="memory-form-field">
              <label htmlFor="memory-value">Value</label>
              <input
                id="memory-value"
                type="text"
                maxLength={200}
                value={addValue}
                onChange={(event) => setAddValue(event.target.value)}
                placeholder={VALUE_PLACEHOLDERS[addKey]}
                disabled={formBusy}
                autoFocus
              />
            </div>
            <div className="memory-form-actions">
              <button
                type="submit"
                className="btn btn--primary btn--tiny"
                disabled={formBusy || addValue.trim().length === 0}
              >
                {working ? "Saving…" : "Save"}
              </button>
              <button
                type="button"
                className="btn btn--quiet btn--tiny"
                onClick={() => {
                  setAdding(false);
                  setAddValue("");
                }}
                disabled={formBusy}
              >
                Cancel
              </button>
            </div>
          </form>
        ) : null}

        {memories.length === 0 && pendingMemories.length === 0 && !adding ? (
          <p className="side-empty">
            Nothing saved yet. Add a fact or mention a plan, company, team size,
            or reply preference.
          </p>
        ) : null}

        {memories.length > 0 || pendingMemories.length > 0 ? (
          <ul className="memory-list">
            {pendingMemories.map((memory) => {
              const label = prettyKey(memory.key);
              return (
                <li
                  key={`pending-${memory.id}`}
                  className="memory-item memory-item--pending"
                >
                  <div className="memory-item-head memory-item-head--pending">
                    <span className="memory-label-row">
                      <span className="memory-icon">
                        <KeyIcon keyName={memory.key} />
                      </span>
                      <span className="memory-label">{label}</span>
                    </span>
                    <span className="memory-badge">Needs review</span>
                  </div>
                  <p className="memory-value">{memory.value}</p>
                  {memory.evidence_quote ? (
                    <p className="memory-quote" title={memory.evidence_quote}>
                      “{memory.evidence_quote}”
                    </p>
                  ) : null}
                  <div className="memory-pending-actions">
                    <button
                      type="button"
                      className="btn btn--primary btn--tiny"
                      onClick={() => onResolve(memory.id, true)}
                      disabled={busy}
                    >
                      Approve
                    </button>
                    <button
                      type="button"
                      className="btn btn--quiet btn--tiny"
                      onClick={() => onResolve(memory.id, false)}
                      disabled={busy}
                    >
                      Dismiss
                    </button>
                  </div>
                </li>
              );
            })}

            {memories.map((memory) => {
              const label = prettyKey(memory.key);
              const compact = COMPACT_KEYS.has(memory.key);
              const editing = editingId === memory.id;
              const deleting = deletingId === memory.id;
              const stamp = formatDate(
                memory.last_confirmed_at ?? memory.created_at,
              );
              return (
                <li
                  key={memory.id}
                  className={`memory-item${compact ? " memory-item--compact" : ""}`}
                >
                  {editing ? (
                    <form
                      className="memory-edit-form"
                      onSubmit={(event) => void submitEdit(event, memory.id)}
                    >
                      <span className="memory-label-row">
                        <span className="memory-icon">
                          <KeyIcon keyName={memory.key} />
                        </span>
                        <span className="memory-label">{label}</span>
                      </span>
                      <label className="sr-only" htmlFor={`edit-memory-${memory.id}`}>
                        Edit {label}
                      </label>
                      <input
                        id={`edit-memory-${memory.id}`}
                        className="memory-input"
                        type="text"
                        maxLength={200}
                        value={editValue}
                        onChange={(event) => setEditValue(event.target.value)}
                        disabled={formBusy}
                        autoFocus
                      />
                      <div className="memory-form-actions">
                        <button
                          type="submit"
                          className="btn btn--primary btn--tiny"
                          disabled={formBusy || editValue.trim().length === 0}
                        >
                          {working ? "Saving…" : "Save"}
                        </button>
                        <button
                          type="button"
                          className="btn btn--quiet btn--tiny"
                          onClick={() => {
                            setEditingId(null);
                            setEditValue("");
                          }}
                          disabled={formBusy}
                        >
                          Cancel
                        </button>
                      </div>
                    </form>
                  ) : deleting ? (
                    <div className="memory-confirm">
                      <p className="memory-confirm-text">
                        Delete {label.toLowerCase()}?
                      </p>
                      <div className="memory-form-actions">
                        <button
                          type="button"
                          className="btn btn--primary btn--tiny"
                          onClick={() => void confirmDelete(memory.id)}
                          disabled={formBusy}
                        >
                          {working ? "Deleting…" : "Delete"}
                        </button>
                        <button
                          type="button"
                          className="btn btn--quiet btn--tiny"
                          onClick={() => setDeletingId(null)}
                          disabled={formBusy}
                        >
                          Cancel
                        </button>
                      </div>
                    </div>
                  ) : (
                    <>
                      <div className="memory-item-head">
                        <span className="memory-label-row">
                          <span className="memory-icon">
                            <KeyIcon keyName={memory.key} />
                          </span>
                          <span className="memory-label">{label}</span>
                          {compact ? (
                            <span className="memory-inline-value">
                              {memory.value}
                            </span>
                          ) : null}
                        </span>
                      </div>
                      <div className="memory-actions">
                        <button
                          type="button"
                          className="memory-icon-button"
                          onClick={() => startEdit(memory)}
                          disabled={locked}
                          aria-label={`Edit ${label}`}
                          title="Edit"
                        >
                          <PencilIcon width={13} height={13} />
                        </button>
                        <button
                          type="button"
                          className="memory-icon-button"
                          onClick={() => startDelete(memory.id)}
                          disabled={locked}
                          aria-label={`Delete ${label}`}
                          title="Delete"
                        >
                          <TrashIcon width={13} height={13} />
                        </button>
                      </div>
                      {compact ? null : (
                        <p className="memory-value">{memory.value}</p>
                      )}
                      {memory.evidence_quote ? (
                        <p className="memory-quote" title={memory.evidence_quote}>
                          “{memory.evidence_quote}”
                        </p>
                      ) : null}
                      {stamp ? (
                        <p className="memory-foot">Confirmed {stamp}</p>
                      ) : null}
                    </>
                  )}
                </li>
              );
            })}
          </ul>
        ) : null}
      </section>
    </aside>
  );
}
