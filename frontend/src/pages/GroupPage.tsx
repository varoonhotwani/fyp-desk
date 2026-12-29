import { useParams } from "react-router";
import { ProposalHistory } from "../components/ProposalHistory";
import { ReviewForm, useCanReview } from "../components/ReviewForm";
import { SubmissionItem } from "../components/SubmissionItem";
import { Track } from "../components/Track";
import { Loading, Page, Panel } from "../components/ui";
import { useUser } from "../lib/auth";
import { useLoad } from "../lib/hooks";
import type { Group, Proposal, Submission } from "../lib/types";

/** Everything about one group, for its supervisor and the coordinator. */
export function GroupPage() {
  const { id } = useParams();
  const user = useUser();
  const group = useLoad<Group>(`/groups/${id}`);
  const proposals = useLoad<Proposal[]>(`/groups/${id}/proposals`);
  const submissions = useLoad<Submission[]>(`/groups/${id}/submissions`);
  const newest = proposals.data?.[0];
  const canReview = useCanReview(newest);

  function reload() {
    group.reload();
    proposals.reload();
    submissions.reload();
  }

  if (!group.data || !proposals.data || !submissions.data) {
    return <Loading error={group.error ?? proposals.error ?? submissions.error} retry={reload} />;
  }
  const g = group.data;
  const canMark = g.supervisor_id === user.id;
  const seen = new Set<number>(); // submissions come newest first, so the first of each milestone is the latest

  return (
    <Page title={g.name} intro={g.official_title ?? "No approved title yet"}>
      <Track status={newest?.status ?? null} />
      <Panel title="Proposal">
        <ProposalHistory versions={proposals.data} />
        {newest && canReview && <ReviewForm key={newest.id} proposal={newest} onDone={reload} />}
      </Panel>
      <div className="columns">
        <Panel title="Submitted work">
          {submissions.data.length === 0 && <p className="muted">No work submitted yet.</p>}
          <ul className="list">
            {submissions.data.map((s) => {
              const latest = !seen.has(s.milestone_id);
              seen.add(s.milestone_id);
              return <SubmissionItem key={s.id} submission={s} onMarked={canMark && latest ? reload : undefined} />;
            })}
          </ul>
        </Panel>
        <Panel title="Team">
          <dl>
            <dt>Supervisor</dt><dd>{g.supervisor_name ?? "Not assigned"}</dd>
            <dt>Members</dt>
            {g.members.map((m) => (
              <dd key={m.id}>
                {m.full_name}, {m.student_no}{m.is_leader && " (leader)"}{m.status === "invited" && " (invited)"}
              </dd>
            ))}
          </dl>
        </Panel>
      </div>
    </Page>
  );
}
