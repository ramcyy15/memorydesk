"use client";

import { useEffect, useRef, type FormEvent, type KeyboardEvent } from "react";

type Props = {
  draft: string;
  onDraftChange: (value: string) => void;
  onSend: (text: string) => void;
  disabled: boolean;
  busy: boolean;
  placeholder: string;
};

export function Composer({
  draft,
  onDraftChange,
  onSend,
  disabled,
  busy,
  placeholder,
}: Props) {
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    const element = textareaRef.current;
    if (!element) return;
    element.style.height = "auto";
    element.style.height = `${Math.min(element.scrollHeight, 180)}px`;
  }, [draft]);

  function submit() {
    const value = draft.trim();
    if (!value || disabled || busy) return;
    onSend(value);
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    submit();
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (
      event.key === "Enter" &&
      !event.shiftKey &&
      !event.nativeEvent.isComposing
    ) {
      event.preventDefault();
      submit();
    }
  }

  return (
    <form className="composer" onSubmit={handleSubmit}>
      <label className="sr-only" htmlFor="composer-input">
        Message the support desk
      </label>
      <div className="composer-row">
        <textarea
          id="composer-input"
          ref={textareaRef}
          rows={2}
          maxLength={4000}
          value={draft}
          onChange={(event) => onDraftChange(event.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={placeholder}
          disabled={disabled || busy}
          aria-describedby="composer-hint"
        />
        <button
          type="submit"
          className="btn btn--primary composer-send"
          disabled={disabled || busy || draft.trim().length === 0}
        >
          {busy ? "Sending…" : "Send"}
        </button>
      </div>
      <div className="composer-foot">
        <p id="composer-hint">Enter to send, Shift + Enter for a new line</p>
        {draft.length > 3500 ? (
          <p className="composer-count">{draft.length} / 4000</p>
        ) : null}
      </div>
    </form>
  );
}
