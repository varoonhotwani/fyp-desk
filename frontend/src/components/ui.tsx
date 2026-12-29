import type { ReactNode } from "react";
import { STATUS_LABEL } from "../lib/format";
import type { ProposalStatus } from "../lib/types";

export function Page({ title, intro, action, children }: {
  title: string;
  intro?: ReactNode;
  action?: ReactNode;
  children: ReactNode;
}) {
  return (
    <>
      <title>{`${title} | FYP Desk`}</title>
      <header className="page-head">
        <div>
          <h1>{title}</h1>
          {intro && <p>{intro}</p>}
        </div>
        {action}
      </header>
      {children}
    </>
  );
}

export function Panel({ title, note, children }: { title: string; note?: ReactNode; children: ReactNode }) {
  return (
    <section className="panel">
      <h2>{title}</h2>
      {note && <p className="muted">{note}</p>}
      {children}
    </section>
  );
}

export function Status({ value }: { value: ProposalStatus | null }) {
  return <span className={`status ${value ?? "none"}`}>{value ? STATUS_LABEL[value] : "Not started"}</span>;
}

export function ErrorText({ children }: { children?: string | null }) {
  return children ? <p className="error" role="alert">{children}</p> : null;
}

/** Shown until the first load finishes, or if it fails. */
export function Loading({ error, retry }: { error?: string; retry: () => void }) {
  if (!error) return <p className="muted" role="status">Loading…</p>;
  return (
    <div className="stack">
      <ErrorText>{error}</ErrorText>
      <button type="button" className="quiet" onClick={retry}>Try again</button>
    </div>
  );
}

export function Field({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) {
  return (
    <label className="field">
      <span>{label}</span>
      {children}
      {hint && <small>{hint}</small>}
    </label>
  );
}
