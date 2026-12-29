import { useState } from "react";
import { ErrorText, Field, Loading, Page, Panel } from "../components/ui";
import { api } from "../lib/api";
import { useUser } from "../lib/auth";
import { readForm, useAction, useLoad } from "../lib/hooks";
import type { Group, StudentDashboard, Supervisor } from "../lib/types";

export function StudentGroup() {
  const { data, error, reload } = useLoad<StudentDashboard>("/dashboard");
  const { busy, error: failed, run } = useAction();
  if (!data) return <Loading error={error} retry={reload} />;
  if (data.group) return <GroupDetails group={data.group} reload={reload} />;
  return (
    <Page title="Create a group" intro="You will be the group leader. You can invite up to three students.">
      <Panel title="Group name">
        <form className="stack" onSubmit={async (event) => {
          const form = readForm(event);
          if (await run(() => api.post("/groups", form))) reload();
        }}>
          <Field label="Name"><input name="name" minLength={3} maxLength={80} required /></Field>
          <ErrorText>{failed}</ErrorText>
          <button disabled={busy}>Create group</button>
        </form>
      </Panel>
    </Page>
  );
}

function GroupDetails({ group, reload }: { group: Group; reload: () => void }) {
  const user = useUser();
  const invite = useAction();
  const isLeader = group.members.some((m) => m.student_id === user.id && m.is_leader);

  return (
    <Page title={group.name} intro="Your project group">
      <div className="columns">
        <Panel title="Members" note={`${group.members.length} of 4 places used`}>
          <ul className="list">
            {group.members.map((m) => (
              <li key={m.id} className="item row">
                <div>
                  <strong>{m.full_name}</strong>
                  <p className="muted">
                    {m.student_no}{m.is_leader && ", leader"}{m.status === "invited" && ", invited"}
                  </p>
                </div>
                {isLeader && m.status === "invited" && (
                  <button type="button" className="quiet" disabled={invite.busy}
                    onClick={() => invite.run(() => api.delete(`/invitations/${m.id}`)).then(reload)}>
                    Cancel invitation
                  </button>
                )}
              </li>
            ))}
          </ul>
          {isLeader && group.members.length < 4 && (
            <form className="inline" onSubmit={async (event) => {
              const formElement = event.currentTarget;
              const form = readForm(event);
              if (await invite.run(() => api.post(`/groups/${group.id}/invitations`, form))) {
                formElement.reset();
                reload();
              }
            }}>
              <Field label="Invite by student ID">
                <input name="student_no" inputMode="numeric" pattern="[0-9]{4,10}" title="4 to 10 digits" required />
              </Field>
              <button disabled={invite.busy}>Invite</button>
            </form>
          )}
          <ErrorText>{invite.error}</ErrorText>
        </Panel>
        <SupervisorPanel group={group} isLeader={isLeader} reload={reload} />
      </div>
    </Page>
  );
}

function SupervisorPanel({ group, isLeader, reload }: { group: Group; isLeader: boolean; reload: () => void }) {
  const request = group.latest_request;
  if (group.supervisor_name) {
    return <Panel title="Supervisor"><p><strong>{group.supervisor_name}</strong></p></Panel>;
  }
  if (request?.status === "pending") {
    return (
      <Panel title="Supervisor">
        <p>Waiting for <strong>{request.supervisor_name}</strong> to answer your request.</p>
        <blockquote><p>{request.message}</p></blockquote>
      </Panel>
    );
  }
  return (
    <Panel title="Supervisor" note={
      request?.status === "declined"
        ? `${request.supervisor_name} declined your request. You can ask someone else.`
        : "Your group needs a supervisor before it can submit a proposal."
    }>
      {isLeader ? <RequestForm groupId={group.id} reload={reload} /> : <p>Your group leader can send the request.</p>}
    </Panel>
  );
}

function RequestForm({ groupId, reload }: { groupId: number; reload: () => void }) {
  const supervisors = useLoad<Supervisor[]>("/supervisors");
  const [chosen, setChosen] = useState<number | null>(null);
  const { busy, error, run } = useAction();
  if (!supervisors.data) return <Loading error={supervisors.error} retry={supervisors.reload} />;
  return (
    <form className="stack" onSubmit={async (event) => {
      const { message } = readForm(event);
      const body = { supervisor_id: chosen, message };
      if (await run(() => api.post(`/groups/${groupId}/supervision-requests`, body))) reload();
    }}>
      <fieldset>
        <legend>Choose a supervisor</legend>
        {supervisors.data.map((s) => {
          const free = Math.max(0, s.max_groups - s.current_groups);
          return (
            <label key={s.id} className="option">
              <input type="radio" name="supervisor" required disabled={free === 0} checked={chosen === s.id}
                onChange={() => setChosen(s.id)} />
              <span><strong>{s.full_name}</strong><small>{s.department}</small></span>
              <span className="muted">{free === 0 ? "Full" : `${free} ${free === 1 ? "place" : "places"} left`}</span>
            </label>
          );
        })}
      </fieldset>
      <Field label="Message" hint="Say what your project is about.">
        <textarea name="message" rows={3} minLength={10} maxLength={500} required />
      </Field>
      <ErrorText>{error}</ErrorText>
      <button disabled={busy}>Send request</button>
    </form>
  );
}
