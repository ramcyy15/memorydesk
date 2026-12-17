"use client";

import { useEffect, useRef, type FormEvent, type KeyboardEvent } from "react";
import { SendIcon } from "./icons";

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

  const blocked = disabled || busy;

  return (
    <form className="composer" onSubmit={handleSubmit}>
      <label className="sr-only" htmlFor="composer-input">
        Message the support desk
      </label>
      <div className="composer-box">
        <textarea
          id="composer-input"
          ref={textareaRef}
          rows={2}
          maxLength={4000}
          value={draft}
          onChange={(event) => onDraftChange(event.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={placeholder}
          disabled={blocked}
          aria-describedby="composer-hint"
        />
        <button
          type="submit"
          className="composer-send"
          disabled={blocked || draft.trim().length === 0}
          aria-label={busy ? "Sending message" : "Send message"}
          title="Send message"
        >
          {busy ? (
            <span className="composer-send-dots" aria-hidden="true">
              <span />
              <span />
              <span />
            </span>
          ) : (
            <SendIcon width={18} height={18} />
          )}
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
