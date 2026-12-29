import { Link } from "react-router";
import { Track } from "../components/Track";
import { ErrorText, Loading, Page, Panel, Status } from "../components/ui";
import { api } from "../lib/api";
import { daysLeft, formatDate } from "../lib/format";
import { useAction, useLoad } from "../lib/hooks";
import type { Group, StudentDashboard } from "../lib/types";

export function StudentOverview() {
  const { data, error, reload } = useLoad<StudentDashboard>("/dashboard");
  const answer = useAction();
  if (!data) return <Loading error={error} retry={reload} />;
  const { group, invitations, milestones, submissions } = data;

  if (!group) {
    return (
      <Page title="Start with a group" intro="Create a group, or join one that has invited you.">
        <Panel title="Invitations">
          <ErrorText>{answer.error}</ErrorText>
          {invitations.length === 0 && (
            <p className="muted">No invitations yet. Give your student ID to a group leader to be invited.</p>
          )}
          <ul className="list">
            {invitations.map((i) => (
              <li key={i.id} className="item row">
                <div><strong>{i.group_name}</strong><p className="muted">Invited by {i.invited_by}</p></div>
                <div className="buttons">
                  {(["accept", "decline"] as const).map((choice) => (
                    <button key={choice} type="button" disabled={answer.busy}
                      className={choice === "decline" ? "quiet" : ""}
                      onClick={() => answer.run(() => api.post(`/invitations/${i.id}/${choice}`)).then(reload)}>
                      {choice === "accept" ? "Join group" : "Decline"}
                    </button>
                  ))}
                </div>
              </li>
            ))}
          </ul>
        </Panel>
        <Panel title="Or lead your own"><Link className="button" to="/group">Create a group</Link></Panel>
      </Page>
    );
  }

  const next = nextStep(group);
  return (
    <Page title={group.official_title ?? group.current_title ?? group.name} intro={
      group.official_title ? "Official title, from your latest approved proposal" : `Group: ${group.name}`
    }>
      <Track status={group.proposal_status} />
      <div className="turn">
        <p><strong>{next.text}</strong></p>
        {next.link && <Link className="button" to={next.link}>{next.label}</Link>}
      </div>
      <div className="columns">
        <Panel title="Milestones">
          <ul className="list">
            {milestones.map((m) => {
              const latest = submissions.find((s) => s.milestone_id === m.id);
              return (
                <li key={m.id} className="item row">
                  <div>
                    <strong>{m.title}</strong>
                    <p className="muted">{formatDate(m.due_at)}{!latest && `, ${daysLeft(m.due_at).toLowerCase()}`}</p>
                  </div>
                  {latest?.evaluation
                    ? <p className="marks"><strong>{latest.evaluation.marks}</strong> / {m.max_marks}</p>
                    : <span className="muted">{latest ? "Submitted" : "Not submitted"}</span>}
                </li>
              );
            })}
            {milestones.length === 0 && <li className="muted">The coordinator has not added any yet.</li>}
          </ul>
        </Panel>
        <Panel title="Team">
          <dl>
            <dt>Supervisor</dt><dd>{group.supervisor_name ?? "Not assigned"}</dd>
            <dt>Members</dt>
            <dd>{group.members.filter((m) => m.status === "accepted").map((m) => m.full_name).join(", ")}</dd>
            <dt>Proposal</dt><dd><Status value={group.proposal_status} /></dd>
          </dl>
        </Panel>
      </div>
    </Page>
  );
}

function nextStep(group: Group): { text: string; link?: string; label?: string } {
  if (!group.supervisor_id) {
    return group.latest_request?.status === "pending"
      ? { text: `Waiting for ${group.latest_request.supervisor_name} to answer your request.` }
      : { text: "Your group needs a supervisor.", link: "/group", label: "Find a supervisor" };
  }
  switch (group.proposal_status) {
    case null: return { text: "Write your first proposal.", link: "/proposal", label: "Write proposal" };
    case "draft": return { text: "Finish your draft and submit it.", link: "/proposal", label: "Open draft" };
    case "submitted": return { text: `Your supervisor, ${group.supervisor_name}, is reviewing the proposal.` };
    case "endorsed": return { text: "Your supervisor endorsed the proposal. The coordinator is reviewing it." };
    case "approved": return { text: "Your proposal is approved. Keep up with the milestones.", link: "/milestones", label: "Submit work" };
    default: return { text: "Read the comments and write a new version.", link: "/proposal", label: "See comments" };
  }
}
