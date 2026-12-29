// The shapes of the API's JSON responses. They match the schemas shown at /api/docs.

export type Role = "student" | "supervisor" | "coordinator";
export type ProposalStatus =
  | "draft"
  | "submitted"
  | "endorsed"
  | "approved"
  | "changes_requested"
  | "rejected";
export type Decision = "endorse" | "approve" | "request_changes" | "reject";

export interface User {
  id: number;
  full_name: string;
  email: string;
  role: Role;
  is_active: boolean;
}

export interface Session {
  access_token: string;
  user: User;
}

export interface Supervisor {
  id: number;
  full_name: string;
  department: string;
  max_groups: number;
  current_groups: number;
}

export interface Member {
  id: number;
  student_id: number;
  full_name: string;
  student_no: string;
  is_leader: boolean;
  status: "invited" | "accepted";
}

export interface SupervisionRequest {
  id: number;
  group_id: number;
  group_name: string;
  supervisor_name: string;
  status: "pending" | "accepted" | "declined";
  message: string;
  created_at: string;
}

export interface Group {
  id: number;
  name: string;
  members: Member[];
  supervisor_id: number | null;
  supervisor_name: string | null;
  latest_request: SupervisionRequest | null;
  official_title: string | null;
  current_title: string | null;
  proposal_status: ProposalStatus | null;
}

export interface Invitation {
  id: number;
  group_name: string;
  invited_by: string;
}

export interface Review {
  id: number;
  reviewer_name: string;
  decision: Decision;
  comments: string;
  created_at: string;
}

export interface Proposal {
  id: number;
  group_id: number;
  group_name: string;
  version_no: number;
  title: string;
  abstract: string;
  status: ProposalStatus;
  submitted_at: string | null;
  reviews: Review[];
}

export interface Milestone {
  id: number;
  title: string;
  description: string;
  due_at: string;
  max_marks: number;
}

export interface Submission {
  id: number;
  milestone_id: number;
  milestone_title: string;
  max_marks: number;
  group_id: number;
  group_name: string;
  attempt_no: number;
  link_url: string;
  submitted_at: string;
  is_late: boolean;
  evaluation: { marks: number; feedback: string; evaluator_name: string } | null;
}

export interface StudentDashboard {
  group: Group | null;
  invitations: Invitation[];
  milestones: Milestone[];
  submissions: Submission[];
}

export interface SupervisorDashboard {
  max_groups: number;
  groups: Group[];
  requests: SupervisionRequest[];
  proposals: Proposal[];
  submissions: Submission[];
}

export interface CoordinatorDashboard {
  total_groups: number;
  groups_without_supervisor: number;
  approved_projects: number;
  proposals: Proposal[];
}
