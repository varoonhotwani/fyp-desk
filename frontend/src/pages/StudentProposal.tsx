import { useState } from "react";
import { Link } from "react-router";
import { ProposalHistory } from "../components/ProposalHistory";
import { Track } from "../components/Track";
import { ErrorText, Field, Loading, Page, Panel } from "../components/ui";
import { api } from "../lib/api";
import { readForm, useAction, useLoad } from "../lib/hooks";
import type { Group, Proposal, StudentDashboard } from "../lib/types";

export function StudentProposal() {
  const { data, error, reload } = useLoad<StudentDashboard>("/dashboard");
  if (!data) return <Loading error={error} retry={reload} />;
  if (!data.group) {
    return (
      <Page title="Proposal" intro="You need a group before you can write a proposal.">
        <Link className="button" to="/group">Create a group</Link>
      </Page>
    );
  }
  return <Versions group={data.group} reloadGroup={reload} />;
}

function Versions({ group, reloadGroup }: { group: Group; reloadGroup: () => void }) {
  const { data, error, reload } = useLoad<Proposal[]>(`/groups/${group.id}/proposals`);
  const [writing, setWriting] = useState(false);
  if (!data) return <Loading error={error} retry={reload} />;

  const newest = data[0];
  const draft = newest?.status === "draft" ? newest : undefined;
  const canStart = !newest || ["approved", "changes_requested", "rejected"].includes(newest.status);
  const showEditor = draft || !newest || (canStart && writing);
  const submitted = draft ? data.slice(1) : data;

  function saved() {
    setWriting(false);
    reload();
    reloadGroup();
  }

  return (
    <Page title="Proposal" intro="A submitted version cannot be edited. Each change makes a new version."
      action={canStart && newest && !writing && (
        <button type="button" onClick={() => setWriting(true)}>
          {newest.status === "approved" ? "Propose a change" : "Write new version"}
        </button>
      )}>
      <Track status={newest?.status ?? null} />
      {showEditor && (
        <Panel title={draft ? `Version ${draft.version_no}, draft` : `Version ${(newest?.version_no ?? 0) + 1}`}>
          <Editor key={draft?.id ?? "new"} groupId={group.id} draft={draft} start={draft ?? newest}
            hasSupervisor={group.supervisor_id !== null} onSaved={saved} />
        </Panel>
      )}
      {submitted.length > 0 && <Panel title="Submitted versions"><ProposalHistory versions={submitted} /></Panel>}
    </Page>
  );
}

function Editor({ groupId, draft, start, hasSupervisor, onSaved }: {
  groupId: number;
  draft?: Proposal;
  start?: Proposal;
  hasSupervisor: boolean;
  onSaved: () => void;
}) {
  const { busy, error, run } = useAction();
  return (
    <form className="stack" onSubmit={async (event) => {
      const submitter = (event.nativeEvent as SubmitEvent).submitter as HTMLButtonElement | null;
      const form = readForm(event);
      const send = submitter?.value === "submit";
      const ok = await run(async () => {
        const saved = draft
          ? await api.put<Proposal>(`/proposals/${draft.id}`, form)
          : await api.post<Proposal>(`/groups/${groupId}/proposals`, form);
        if (send) await api.post(`/proposals/${saved.id}/submit`);
      });
      if (ok) onSaved();
    }}>
      <Field label="Title">
        <input name="title" minLength={10} maxLength={200} required defaultValue={start?.title} />
      </Field>
      <Field label="Abstract" hint="At least 50 characters. Describe the problem, the solution and who it helps.">
        <textarea name="abstract" rows={8} minLength={50} maxLength={5000} required defaultValue={start?.abstract} />
      </Field>
      <ErrorText>{error}</ErrorText>
      {!hasSupervisor && <p className="muted">You can save a draft now, and submit it once you have a supervisor.</p>}
      <div className="buttons">
        <button value="submit" disabled={busy || !hasSupervisor}>Submit to supervisor</button>
        <button value="save" className="quiet" disabled={busy}>Save draft</button>
      </div>
    </form>
  );
}
