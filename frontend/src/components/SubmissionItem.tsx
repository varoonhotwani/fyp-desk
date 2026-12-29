import { useState } from "react";
import { api } from "../lib/api";
import { formatDateTime } from "../lib/format";
import { readForm, useAction } from "../lib/hooks";
import type { Submission } from "../lib/types";
import { ErrorText, Field } from "./ui";

export function SubmissionItem({ submission: s, onMarked }: {
  submission: Submission;
  /** Pass this only when the signed-in user may mark the submission. */
  onMarked?: () => void;
}) {
  const [open, setOpen] = useState(false);
  const { busy, error, run } = useAction();

  return (
    <li className="item">
      <div className="row">
        <div>
          <strong>{s.milestone_title}</strong>{" "}
          <span className="muted">Attempt {s.attempt_no}</span>
          <p className="muted">
            {s.group_name}, {formatDateTime(s.submitted_at)}
            {s.is_late && <span className="late">Late</span>}
          </p>
          <a href={s.link_url} target="_blank" rel="noreferrer">Open work</a>
        </div>
        {s.evaluation && <p className="marks"><strong>{s.evaluation.marks}</strong> / {s.max_marks}</p>}
      </div>
      {s.evaluation && (
        <blockquote>
          <strong>{s.evaluation.evaluator_name}</strong>
          <p>{s.evaluation.feedback}</p>
        </blockquote>
      )}
      {onMarked && !open && (
        <button type="button" className="quiet" onClick={() => setOpen(true)}>
          {s.evaluation ? "Correct marks" : "Enter marks"}
        </button>
      )}
      {onMarked && open && (
        <form
          className="stack"
          onSubmit={async (event) => {
            const { marks, feedback } = readForm(event);
            if (await run(() => api.put(`/submissions/${s.id}/evaluation`, { marks, feedback }))) {
              setOpen(false);
              onMarked();
            }
          }}
        >
          <Field label={`Marks out of ${s.max_marks}`}>
            <input name="marks" type="number" min={0} max={s.max_marks} step={0.5} required
              defaultValue={s.evaluation?.marks} />
          </Field>
          <Field label="Feedback">
            <textarea name="feedback" rows={3} minLength={5} maxLength={3000} required
              defaultValue={s.evaluation?.feedback} />
          </Field>
          <ErrorText>{error}</ErrorText>
          <div className="buttons">
            <button disabled={busy}>Save marks</button>
            <button type="button" className="quiet" onClick={() => setOpen(false)}>Cancel</button>
          </div>
        </form>
      )}
    </li>
  );
}
