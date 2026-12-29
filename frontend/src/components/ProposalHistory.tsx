import { DECISION_LABEL, formatDate, formatDateTime } from "../lib/format";
import type { Proposal } from "../lib/types";
import { Status } from "./ui";

export function ProposalText({ proposal }: { proposal: Proposal }) {
  return (
    <article className="proposal">
      <div className="row">
        <h3>{proposal.title}</h3>
        <Status value={proposal.status} />
      </div>
      <p className="muted">
        Version {proposal.version_no}
        {proposal.submitted_at && `, submitted ${formatDateTime(proposal.submitted_at)}`}
      </p>
      <p className="abstract">{proposal.abstract}</p>
      {proposal.reviews.map((review) => (
        <blockquote key={review.id}>
          <strong>{DECISION_LABEL[review.decision]}</strong> by {review.reviewer_name},{" "}
          {formatDate(review.created_at)}
          {review.comments && <p>{review.comments}</p>}
        </blockquote>
      ))}
    </article>
  );
}

/** The newest version in full, with older ones folded away. */
export function ProposalHistory({ versions }: { versions: Proposal[] }) {
  const [newest, ...older] = versions;
  if (!newest) return <p className="muted">Nothing has been submitted yet.</p>;
  return (
    <>
      <ProposalText proposal={newest} />
      {older.length > 0 && (
        <details>
          <summary>
            Show {older.length} older {older.length === 1 ? "version" : "versions"}
          </summary>
          {older.map((version) => (
            <ProposalText key={version.id} proposal={version} />
          ))}
        </details>
      )}
    </>
  );
}
