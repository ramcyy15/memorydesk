"use client";

import { useEffect, useRef, type MouseEvent, type RefObject } from "react";

type Props = {
  open: boolean;
  onClose: () => void;
  returnFocusRef: RefObject<HTMLButtonElement | null>;
};

export function HelpDialog({ open, onClose, returnFocusRef }: Props) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const headingRef = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (open) {
      if (!dialog.open) {
        dialog.showModal();
        headingRef.current?.focus();
      }
    } else if (dialog.open) {
      dialog.close();
    }
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const root = document.documentElement;
    const previous = root.style.overflow;
    root.style.overflow = "hidden";
    return () => {
      root.style.overflow = previous;
    };
  }, [open]);

  function requestClose() {
    dialogRef.current?.close();
  }

  function handleBackdropClick(event: MouseEvent<HTMLDialogElement>) {
    const dialog = dialogRef.current;
    if (!dialog) return;
    const rect = dialog.getBoundingClientRect();
    const inside =
      event.clientX >= rect.left &&
      event.clientX <= rect.right &&
      event.clientY >= rect.top &&
      event.clientY <= rect.bottom;
    if (!inside) requestClose();
  }

  function handleClose() {
    onClose();
    returnFocusRef.current?.focus();
  }

  return (
    <dialog
      ref={dialogRef}
      className="help-dialog"
      aria-labelledby="help-title"
      onClose={handleClose}
      onClick={handleBackdropClick}
    >
      <div className="help-inner">
        <header className="help-head">
          <h2 id="help-title" ref={headingRef} tabIndex={-1} className="help-title">
            A help desk that remembers
          </h2>
          <button
            type="button"
            className="help-close"
            onClick={requestClose}
            aria-label="Close help"
          >
            <span aria-hidden="true">×</span>
          </button>
        </header>

        <p className="help-lede">
          MemoryDesk answers from your help docs, keeps the facts each customer
          shares, and asks before it changes them.
        </p>

        <ul className="help-points">
          <li>
            <h3>Answers cite the docs</h3>
            <p>Every reply comes from indexed help sections.</p>
          </li>
          <li>
            <h3>Memory keeps the context</h3>
            <p>
              Plans, company details, and reply preferences are saved with a
              quote.
            </p>
          </li>
          <li>
            <h3>Conflicts wait for confirmation</h3>
            <p>A contradicting fact is only applied after the customer agrees.</p>
          </li>
        </ul>

        <section className="help-try" aria-labelledby="help-try-title">
          <h3 id="help-try-title" className="help-subtitle">
            Try it
          </h3>
          <ol className="help-steps">
            <li>Ask about refunds to see a cited answer.</li>
            <li>Share your company, plan, and team size to fill the memory panel.</li>
            <li>Mention a different plan to confirm or reject the change.</li>
          </ol>
        </section>

        <p className="help-note">
          Demo data only. Use a fake email and don&apos;t enter real customer
          information.
        </p>

        <button type="button" className="btn btn--primary btn--block" onClick={requestClose}>
          Close
        </button>
      </div>
    </dialog>
  );
}
