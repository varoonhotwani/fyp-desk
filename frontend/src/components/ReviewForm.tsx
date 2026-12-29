import { useState } from "react";
import { api } from "../lib/api";
import { useUser } from "../lib/auth";
import { useAction } from "../lib/hooks";
import type { Decision, Proposal } from "../lib/types";
import { ErrorText, Field } from "./ui";

export function ReviewForm({ proposal, onDone }: { proposal: Proposal; onDone: () => void }) {
  const [comments, setComments] = useState("");
  const { busy, error, run } = useAction();
  const supervisor = useUser().role === "supervisor";

  async function decide(decision: Decision) {
    if (await run(() => api.post(`/proposals/${proposal.id}/reviews`, { decision, comments }))) onDone();
  }

  return (
    <div className="stack">
      <Field label="Comments for the group" hint="Needed when you return or reject the proposal.">
        <textarea rows={3} maxLength={3000} value={comments} onChange={(e) => setComments(e.target.value)} />
      </Field>
      <ErrorText>{error}</ErrorText>
      <div className="buttons">
        <button type="button" disabled={busy} onClick={() => decide(supervisor ? "endorse" : "approve")}>
          {supervisor ? "Endorse" : "Approve"}
        </button>
        <button type="button" className="quiet" disabled={busy} onClick={() => decide("request_changes")}>
          Request changes
        </button>
        <button type="button" className="danger" disabled={busy} onClick={() => decide("reject")}>
          Reject
        </button>
      </div>
    </div>
  );
}

/** True when this proposal is waiting for the signed-in user. */
export function useCanReview(proposal: Proposal | undefined): boolean {
  const { role } = useUser();
  return (
    (role === "supervisor" && proposal?.status === "submitted") ||
    (role === "coordinator" && proposal?.status === "endorsed")
  );
}
