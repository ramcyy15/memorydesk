"use client";

import { useState, type FormEvent } from "react";

type Props = {
  initialEmail?: string;
  busy: boolean;
  error: string | null;
  onSubmit: (email: string, name: string) => void;
};

export function Onboarding({ initialEmail = "", busy, error, onSubmit }: Props) {
  const [email, setEmail] = useState(initialEmail);
  const [name, setName] = useState("");

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = email.trim();
    if (!trimmed) return;
    onSubmit(trimmed, name.trim());
  }

  return (
    <main className="onboard">
      <section className="card onboard-card" aria-labelledby="session-title">
        <div className="form-inner">
          <h1 id="session-title" className="form-title">
            Open the desk
          </h1>
          <p className="form-note">
            Use any email. Returning customers keep their memory.
          </p>

          <form onSubmit={handleSubmit} className="session-form" noValidate>
            <div className="field">
              <label htmlFor="email">Email</label>
              <input
                id="email"
                name="email"
                type="email"
                autoComplete="email"
                required
                placeholder="you@company.test"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                disabled={busy}
              />
            </div>

            <div className="field">
              <label htmlFor="name">
                Name <span className="optional">(optional)</span>
              </label>
              <input
                id="name"
                name="name"
                type="text"
                autoComplete="name"
                maxLength={100}
                placeholder="Ana"
                value={name}
                onChange={(event) => setName(event.target.value)}
                disabled={busy}
              />
            </div>

            {error ? (
              <p className="form-error" role="alert">
                {error}
              </p>
            ) : null}

            <button type="submit" className="btn btn--primary btn--block" disabled={busy}>
              {busy ? "Opening desk…" : "Start session"}
            </button>
          </form>

          <p className="demo-hint">
            Demo data only. Try{" "}
            <button
              type="button"
              className="text-link"
              onClick={() => setEmail("ana@brightbakery.test")}
              disabled={busy}
            >
              ana@brightbakery.test
            </button>
          </p>
        </div>
      </section>
    </main>
  );
}
