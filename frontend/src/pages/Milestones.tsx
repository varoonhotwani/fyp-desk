import { useState } from "react";
import { SubmissionItem } from "../components/SubmissionItem";
import { ErrorText, Field, Loading, Page, Panel } from "../components/ui";
import { api } from "../lib/api";
import { useUser } from "../lib/auth";
import { daysLeft, formatDateTime, toLocalInput } from "../lib/format";
import { readForm, useAction, useLoad } from "../lib/hooks";
import type { Milestone, StudentDashboard, Submission } from "../lib/types";

export function Milestones() {
  const { role } = useUser();
  return role === "student" ? <StudentMilestones /> : <MilestoneList canEdit={role === "coordinator"} />;
}

// ---------- Student: hand in work ----------

function StudentMilestones() {
  const { data, error, reload } = useLoad<StudentDashboard>("/dashboard");
  if (!data) return <Loading error={error} retry={reload} />;
  const canSubmit = data.group?.supervisor_id != null;
  return (
    <Page title="Milestones" intro={
      canSubmit
        ? "Share a link to your work. You can send a new link until it is marked."
        : "You can submit work once your group has a supervisor."
    }>
      {data.milestones.length === 0 && <p className="muted">The coordinator has not added any milestones yet.</p>}
      {data.milestones.map((m) => (
        <StudentMilestone key={m.id} milestone={m} canSubmit={canSubmit} reload={reload}
          attempts={data.submissions.filter((s) => s.milestone_id === m.id)} />
      ))}
    </Page>
  );
}

function StudentMilestone({ milestone: m, attempts, canSubmit, reload }: {
  milestone: Milestone;
  attempts: Submission[];
  canSubmit: boolean;
  reload: () => void;
}) {
  const { busy, error, run } = useAction();
  const marked = attempts[0]?.evaluation;
  return (
    <Panel title={m.title} note={`${formatDateTime(m.due_at)}, ${m.max_marks} marks${marked ? "" : `. ${daysLeft(m.due_at)}`}`}>
      <p>{m.description}</p>
      {attempts.length > 0 && (
        <ul className="list">{attempts.map((s) => <SubmissionItem key={s.id} submission={s} />)}</ul>
      )}
      {canSubmit && !marked && (
        <form className="inline" onSubmit={async (event) => {
          const element = event.currentTarget;
          const form = readForm(event);
          if (await run(() => api.post(`/milestones/${m.id}/submissions`, form))) {
            element.reset();
            reload();
          }
        }}>
          <Field label={attempts.length ? "New link" : "Link to your work"}>
            <input name="link_url" type="url" placeholder="https://" pattern="https://.+" maxLength={500}
              title="A link that starts with https://" required />
          </Field>
          <button disabled={busy}>{attempts.length ? "Send new attempt" : "Submit work"}</button>
        </form>
      )}
      <ErrorText>{error}</ErrorText>
    </Panel>
  );
}

// ---------- Supervisor: read. Coordinator: edit ----------

function MilestoneList({ canEdit }: { canEdit: boolean }) {
  const { data, error, reload } = useLoad<Milestone[]>("/milestones");
  const [editing, setEditing] = useState<number | "new" | null>(null);
  const remove = useAction();
  if (!data) return <Loading error={error} retry={reload} />;

  const close = () => setEditing(null);
  const saved = () => {
    close();
    reload();
  };
  return (
    <Page title="Milestones" intro="Deadlines and marks for every group"
      action={canEdit && editing !== "new" && (
        <button type="button" onClick={() => setEditing("new")}>Add milestone</button>
      )}>
      {editing === "new" && <Panel title="New milestone"><MilestoneForm onSaved={saved} onCancel={close} /></Panel>}
      <ErrorText>{remove.error}</ErrorText>
      {data.length === 0 && <p className="muted">No milestones yet.</p>}
      {data.map((m) => (
        <Panel key={m.id} title={m.title} note={`${formatDateTime(m.due_at)}, ${m.max_marks} marks. ${daysLeft(m.due_at)}`}>
          {editing === m.id ? <MilestoneForm milestone={m} onSaved={saved} onCancel={close} /> : (
            <>
              <p>{m.description}</p>
              {canEdit && (
                <div className="buttons">
                  <button type="button" className="quiet" onClick={() => setEditing(m.id)}>Edit</button>
                  <button type="button" className="danger" disabled={remove.busy} onClick={() => {
                    if (confirm(`Delete "${m.title}"?`)) {
                      remove.run(() => api.delete(`/milestones/${m.id}`)).then(reload);
                    }
                  }}>Delete</button>
                </div>
              )}
            </>
          )}
        </Panel>
      ))}
    </Page>
  );
}

function MilestoneForm({ milestone, onSaved, onCancel }: {
  milestone?: Milestone;
  onSaved: () => void;
  onCancel: () => void;
}) {
  const { busy, error, run } = useAction();
  return (
    <form className="stack" onSubmit={async (event) => {
      const form = readForm(event);
      const body = { ...form, due_at: new Date(form.due_at ?? "").toISOString(), max_marks: Number(form.max_marks) };
      const ok = await run(() =>
        milestone ? api.put(`/milestones/${milestone.id}`, body) : api.post("/milestones", body),
      );
      if (ok) onSaved();
    }}>
      <Field label="Title"><input name="title" minLength={3} maxLength={120} required defaultValue={milestone?.title} /></Field>
      <Field label="What groups must submit">
        <textarea name="description" rows={3} minLength={5} maxLength={2000} required defaultValue={milestone?.description} />
      </Field>
      <div className="pair">
        <Field label="Deadline">
          <input name="due_at" type="datetime-local" required
            defaultValue={milestone && toLocalInput(milestone.due_at)} />
        </Field>
        <Field label="Maximum marks">
          <input name="max_marks" type="number" min={1} max={100} required defaultValue={milestone?.max_marks ?? 10} />
        </Field>
      </div>
      <ErrorText>{error}</ErrorText>
      <div className="buttons">
        <button disabled={busy}>Save milestone</button>
        <button type="button" className="quiet" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  );
}
