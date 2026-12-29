import { Link } from "react-router";
import { ProposalText } from "../components/ProposalHistory";
import { ReviewForm } from "../components/ReviewForm";
import { SubmissionItem } from "../components/SubmissionItem";
import { ErrorText, Loading, Page, Panel, Status } from "../components/ui";
import { api } from "../lib/api";
import { useAction, useLoad } from "../lib/hooks";
import type { SupervisorDashboard } from "../lib/types";

export function SupervisorDesk() {
  const { data, error, reload } = useLoad<SupervisorDashboard>("/dashboard");
  const answer = useAction();
  if (!data) return <Loading error={error} retry={reload} />;
  const waiting = data.requests.length + data.proposals.length + data.submissions.length;

  return (
    <Page title="My desk" intro={
      waiting === 0 ? "Nothing is waiting for you." : `${waiting} ${waiting === 1 ? "item is" : "items are"} waiting for you.`
    }>
      {data.requests.length > 0 && (
        <Panel title="Supervision requests" note={`You supervise ${data.groups.length} of ${data.max_groups} groups.`}>
          <ErrorText>{answer.error}</ErrorText>
          <ul className="list">
            {data.requests.map((r) => (
              <li key={r.id} className="item">
                <div className="row">
                  <Link to={`/groups/${r.group_id}`}><strong>{r.group_name}</strong></Link>
                  <div className="buttons">
                    {(["accept", "decline"] as const).map((choice) => (
                      <button key={choice} type="button" disabled={answer.busy}
                        className={choice === "decline" ? "quiet" : ""}
                        onClick={() => answer.run(() => api.post(`/supervision-requests/${r.id}/${choice}`)).then(reload)}>
                        {choice === "accept" ? "Accept" : "Decline"}
                      </button>
                    ))}
                  </div>
                </div>
                <p>{r.message}</p>
              </li>
            ))}
          </ul>
        </Panel>
      )}
      {data.proposals.map((p) => (
        <Panel key={p.id} title={`Proposal to review: ${p.group_name}`}>
          <ProposalText proposal={p} />
          <ReviewForm proposal={p} onDone={reload} />
        </Panel>
      ))}
      {data.submissions.length > 0 && (
        <Panel title="Work to mark">
          <ul className="list">
            {data.submissions.map((s) => <SubmissionItem key={s.id} submission={s} onMarked={reload} />)}
          </ul>
        </Panel>
      )}
      <Panel title="My groups">
        {data.groups.length === 0 && <p className="muted">You have not accepted any groups yet.</p>}
        <ul className="list">
          {data.groups.map((g) => (
            <li key={g.id} className="item row">
              <div>
                <Link to={`/groups/${g.id}`}><strong>{g.name}</strong></Link>
                <p className="muted">{g.official_title ?? g.current_title ?? "No proposal yet"}</p>
              </div>
              <Status value={g.proposal_status} />
            </li>
          ))}
        </ul>
      </Panel>
    </Page>
  );
}
