import { useDeferredValue, useState } from "react";
import { Link } from "react-router";
import { ProposalText } from "../components/ProposalHistory";
import { ReviewForm } from "../components/ReviewForm";
import { ErrorText, Field, Loading, Page, Panel, Status } from "../components/ui";
import { api } from "../lib/api";
import { useUser } from "../lib/auth";
import { STATUS_LABEL } from "../lib/format";
import { readForm, useAction, useLoad } from "../lib/hooks";
import type { CoordinatorDashboard, Group, Supervisor, User } from "../lib/types";

export function CoordinatorOverview() {
  const { data, error, reload } = useLoad<CoordinatorDashboard>("/dashboard");
  if (!data) return <Loading error={error} retry={reload} />;
  return (
    <Page title="Overview" intro={
      data.proposals.length ? "These proposals are endorsed and need your decision." : "No proposals are waiting for you."
    }>
      {data.proposals.map((p) => (
        <Panel key={p.id} title={`Proposal to approve: ${p.group_name}`}>
          <ProposalText proposal={p} />
          <ReviewForm proposal={p} onDone={reload} />
        </Panel>
      ))}
      <Panel title="All projects">
        <dl className="counts">
          <div><dt>Groups</dt><dd>{data.total_groups}</dd></div>
          <div><dt>With an approved proposal</dt><dd>{data.approved_projects}</dd></div>
          <div><dt>Without a supervisor</dt><dd>{data.groups_without_supervisor}</dd></div>
        </dl>
        <Link to="/projects">See all projects</Link>
      </Panel>
    </Page>
  );
}

export function Projects() {
  const [filters, setFilters] = useState({ search: "", status: "", supervisor_id: "" });
  const used = Object.entries(useDeferredValue(filters)).filter(([, value]) => value);
  const { data, error, reload } = useLoad<Group[]>(`/projects?${new URLSearchParams(used)}`);
  const supervisors = useLoad<Supervisor[]>("/supervisors");
  const download = useAction();
  const set = (name: string) => (e: { target: { value: string } }) =>
    setFilters({ ...filters, [name]: e.target.value });

  async function exportCsv() {
    const url = URL.createObjectURL(await api.blob("/projects/export.csv"));
    const link = Object.assign(document.createElement("a"), { href: url, download: "projects.csv" });
    link.click();
    URL.revokeObjectURL(url);
  }

  return (
    <Page title="Projects" intro="Every group, with its current title and status"
      action={<button type="button" className="quiet" disabled={download.busy} onClick={() => download.run(exportCsv)}>
        Export all as CSV
      </button>}>
      <ErrorText>{download.error}</ErrorText>
      <div className="filters">
        <Field label="Search"><input type="search" value={filters.search} onChange={set("search")}
          placeholder="Title, group, name or ID" maxLength={100} /></Field>
        <Field label="Status">
          <select value={filters.status} onChange={set("status")}>
            <option value="">Any status</option>
            {Object.entries(STATUS_LABEL).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
        </Field>
        <Field label="Supervisor">
          <select value={filters.supervisor_id} onChange={set("supervisor_id")}>
            <option value="">Any supervisor</option>
            {supervisors.data?.map((s) => <option key={s.id} value={s.id}>{s.full_name}</option>)}
          </select>
        </Field>
      </div>
      {!data ? <Loading error={error} retry={reload} /> : data.length === 0 ? <p className="muted">No projects match.</p> : (
        <div className="table"><table>
          <thead><tr><th>Group</th><th>Title</th><th>Supervisor</th><th>Status</th></tr></thead>
          <tbody>
            {data.map((g) => (
              <tr key={g.id}>
                <td><Link to={`/groups/${g.id}`}>{g.name}</Link></td>
                <td>{g.official_title ?? g.current_title ?? <span className="muted">No proposal yet</span>}</td>
                <td>{g.supervisor_name ?? <span className="muted">Not assigned</span>}</td>
                <td><Status value={g.proposal_status} /></td>
              </tr>
            ))}
          </tbody>
        </table></div>
      )}
    </Page>
  );
}

export function People() {
  const me = useUser();
  const users = useLoad<User[]>("/users");
  const supervisors = useLoad<Supervisor[]>("/supervisors");
  const [adding, setAdding] = useState(false);
  const change = useAction();
  if (!users.data || !supervisors.data) {
    return <Loading error={users.error ?? supervisors.error} retry={() => { users.reload(); supervisors.reload(); }} />;
  }
  const reload = () => { users.reload(); supervisors.reload(); };

  return (
    <Page title="People" intro="Supervisor limits and user accounts"
      action={!adding && <button type="button" onClick={() => setAdding(true)}>Add supervisor</button>}>
      {adding && (
        <Panel title="New supervisor">
          <SupervisorForm onCancel={() => setAdding(false)} onSaved={() => { setAdding(false); reload(); }} />
        </Panel>
      )}
      <ErrorText>{change.error}</ErrorText>
      <Panel title="Supervisors">
        <ul className="list">
          {supervisors.data.map((s) => (
            <li key={s.id} className="item row">
              <div><strong>{s.full_name}</strong>
                <p className="muted">{s.department}, {s.current_groups} of {s.max_groups} groups</p></div>
              <form className="inline" onSubmit={(event) => {
                const max_groups = Number(readForm(event).max_groups);
                change.run(() => api.patch(`/supervisors/${s.id}`, { max_groups })).then(reload);
              }}>
                <Field label="Group limit">
                  <input key={s.max_groups} name="max_groups" type="number" min={0} max={20} required
                    defaultValue={s.max_groups} />
                </Field>
                <button className="quiet" disabled={change.busy}>Save</button>
              </form>
            </li>
          ))}
        </ul>
      </Panel>
      <Panel title="Accounts" note="A deactivated user is signed out at once and cannot sign in.">
        <div className="table"><table>
          <thead><tr><th>Name</th><th>Email</th><th>Role</th><th>Account</th></tr></thead>
          <tbody>
            {users.data.map((u) => (
              <tr key={u.id}>
                <td>{u.full_name}</td><td>{u.email}</td><td className="cap">{u.role}</td>
                <td>{u.id === me.id ? <span className="muted">You</span> : (
                  <button type="button" className="quiet" disabled={change.busy}
                    onClick={() => change.run(() => api.patch(`/users/${u.id}/active`, { is_active: !u.is_active })).then(reload)}>
                    {u.is_active ? "Deactivate" : "Reactivate"}
                  </button>
                )}</td>
              </tr>
            ))}
          </tbody>
        </table></div>
      </Panel>
    </Page>
  );
}

function SupervisorForm({ onSaved, onCancel }: { onSaved: () => void; onCancel: () => void }) {
  const { busy, error, run } = useAction();
  return (
    <form className="stack" onSubmit={async (event) => {
      const form = readForm(event);
      const body = { ...form, max_groups: Number(form.max_groups) };
      if (await run(() => api.post("/supervisors", body))) onSaved();
    }}>
      <div className="pair">
        <Field label="Full name"><input name="full_name" minLength={2} required autoComplete="off" /></Field>
        <Field label="Email"><input name="email" type="email" required autoComplete="off" /></Field>
        <Field label="Department"><input name="department" defaultValue="Computer Science" required /></Field>
        <Field label="Group limit"><input name="max_groups" type="number" min={0} max={20} defaultValue={5} required /></Field>
      </div>
      <Field label="First password" hint="At least 10 characters. Give it to the supervisor in person.">
        <input name="password" type="password" minLength={10} required autoComplete="new-password" />
      </Field>
      <ErrorText>{error}</ErrorText>
      <div className="buttons">
        <button disabled={busy}>Create account</button>
        <button type="button" className="quiet" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  );
}
