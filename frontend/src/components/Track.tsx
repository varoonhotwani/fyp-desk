import type { ProposalStatus } from "../lib/types";

const STAGES = ["Draft", "Supervisor review", "Coordinator review", "Approved"];
const POSITION: Record<ProposalStatus, number> = {
  draft: 0,
  submitted: 1,
  endorsed: 2,
  approved: 3,
  changes_requested: 0,
  rejected: 0,
};

/** Shows where a proposal is, and whose turn it is. */
export function Track({ status }: { status: ProposalStatus | null }) {
  const now = status ? POSITION[status] : 0;
  return (
    <ol className="track" aria-label="Proposal progress">
      {STAGES.map((stage, i) => {
        const state = i < now || status === "approved" ? "done" : i === now ? "now" : "next";
        return (
          <li key={stage} className={state} aria-current={i === now ? "step" : undefined}>
            {stage}
          </li>
        );
      })}
    </ol>
  );
}
