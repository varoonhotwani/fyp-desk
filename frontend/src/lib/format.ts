import type { Decision, ProposalStatus } from "./types";

export const STATUS_LABEL: Record<ProposalStatus, string> = {
  draft: "Draft",
  submitted: "With supervisor",
  endorsed: "With coordinator",
  approved: "Approved",
  changes_requested: "Changes requested",
  rejected: "Rejected",
};

export const DECISION_LABEL: Record<Decision, string> = {
  endorse: "Endorsed",
  approve: "Approved",
  request_changes: "Requested changes",
  reject: "Rejected",
};

const date = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric" });
const dateTime = new Intl.DateTimeFormat("en-GB", {
  day: "numeric",
  month: "short",
  year: "numeric",
  hour: "numeric",
  minute: "2-digit",
  hour12: true,
});

export const formatDate = (iso: string) => date.format(new Date(iso));
export const formatDateTime = (iso: string) => dateTime.format(new Date(iso));

export function daysLeft(iso: string): string {
  const days = Math.ceil((new Date(iso).getTime() - Date.now()) / 86_400_000);
  if (days < 0) return "Deadline passed";
  if (days <= 1) return "Due within a day";
  return `${days} days left`;
}

/** Turn an ISO date into the local value that a datetime-local input needs. */
export function toLocalInput(iso: string): string {
  const d = new Date(iso);
  return new Date(d.getTime() - d.getTimezoneOffset() * 60_000).toISOString().slice(0, 16);
}
