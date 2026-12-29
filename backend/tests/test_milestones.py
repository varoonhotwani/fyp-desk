from conftest import add_milestone, ask, draft

LINK = "https://example.com/work"


def mark(person, submission_id: int, marks: float, expect: int = 200):
    path = f"/submissions/{submission_id}/evaluation"
    return person.call("PUT", path, expect, marks=marks, feedback="Good work.")


def test_submit_mark_and_correct(coordinator, new_group, new_supervisor):
    supervisor = new_supervisor()
    group_id, leader = new_group(supervisor)
    path = f"/milestones/{add_milestone(coordinator)['id']}/submissions"
    first = leader.post(path, link_url=LINK)
    second = leader.post(path, link_url=LINK + "/v2")
    assert (first["attempt_no"], second["attempt_no"], second["is_late"]) == (1, 2, False)

    assert [s["id"] for s in supervisor.get("/dashboard")["submissions"]] == [second["id"]]
    mark(supervisor, first["id"], 5, 409)  # an older attempt
    mark(supervisor, second["id"], 10.5, 409)  # above the maximum of 10
    mark(supervisor, second["id"], -1, 422)
    assert mark(supervisor, second["id"], 7)["evaluation"]["marks"] == 7
    assert mark(supervisor, second["id"], 7.5)["evaluation"]["marks"] == 7.5
    assert supervisor.get("/dashboard")["submissions"] == []
    leader.post(path, 409, link_url=LINK)  # already marked
    assert leader.get(f"/groups/{group_id}/submissions")[0]["evaluation"]["marks"] == 7.5


def test_late_flag_follows_the_deadline(coordinator, new_group, new_supervisor):
    _, leader = new_group(new_supervisor())
    milestone = add_milestone(coordinator, days=-1)
    assert leader.post(f"/milestones/{milestone['id']}/submissions", link_url=LINK)["is_late"] is True
    milestone["due_at"] = "2099-01-01T00:00:00Z"
    coordinator.call("PUT", f"/milestones/{milestone.pop('id')}", 200, **milestone)
    assert leader.get("/dashboard")["submissions"][0]["is_late"] is False


def test_only_the_groups_supervisor_can_mark(coordinator, new_group, new_supervisor):
    supervisor, stranger = new_supervisor(), new_supervisor()
    _, leader = new_group(supervisor)
    path = f"/milestones/{add_milestone(coordinator)['id']}/submissions"
    submission = leader.post(path, link_url=LINK)["id"]
    for refused in (stranger, leader, coordinator):
        mark(refused, submission, 10, 403)


def test_submission_rules(coordinator, new_group, new_student):
    path = f"/milestones/{add_milestone(coordinator)['id']}/submissions"
    _, unsupervised = new_group()
    unsupervised.post(path, 409, link_url=LINK)
    new_student().post(path, 409, link_url=LINK)
    unsupervised.post(path, 422, link_url="javascript:alert(1)")
    unsupervised.post("/milestones/999/submissions", 404, link_url=LINK)


def test_milestones_in_use_are_protected(coordinator, new_group, new_supervisor):
    supervisor = new_supervisor()
    _, leader = new_group(supervisor)
    used, unused = add_milestone(coordinator), add_milestone(coordinator)
    submission = leader.post(f"/milestones/{used['id']}/submissions", link_url=LINK)["id"]
    mark(supervisor, submission, 9)
    coordinator.call("DELETE", f"/milestones/{used['id']}", 409)
    coordinator.call("DELETE", f"/milestones/{unused['id']}", 204)
    body = used | {"max_marks": 8}
    coordinator.call("PUT", f"/milestones/{body.pop('id')}", 409, **body)


def test_coordinator_endpoints_refuse_other_roles(coordinator, new_student, new_supervisor):
    for person in (new_student(), new_supervisor()):
        person.get("/projects", 403)
        person.get("/projects/export.csv", 403)
        person.get("/users", 403)
        person.post("/milestones", 403, title="x")
        person.call("PATCH", f"/users/{coordinator.id}/active", 403, is_active=False)


def test_project_list_filters_and_csv(coordinator, new_student, new_group, new_supervisor):
    supervisor = new_supervisor()
    group_id, leader = new_group(supervisor)
    new_group()
    draft(leader, group_id, title="Weather station network")
    student = new_student()
    student.post("/groups", name="=HYPERLINK(1)")

    assert len(coordinator.get("/projects")) == 3
    assert [g["id"] for g in coordinator.get("/projects?search=WEATHER")] == [group_id]
    assert [g["id"] for g in coordinator.get("/projects?status=draft")] == [group_id]
    assert [g["id"] for g in coordinator.get(f"/projects?supervisor_id={supervisor.id}")] == [group_id]

    csv = coordinator.http.get("/api/projects/export.csv").text
    assert "'=HYPERLINK(1)" in csv  # stored as text, so Excel does not run it


def test_dashboards(coordinator, new_group, new_supervisor):
    supervisor = new_supervisor()
    group_id, leader = new_group()
    ask(leader, group_id, supervisor)
    assert len(supervisor.get("/dashboard")["requests"]) == 1
    counts = coordinator.get("/dashboard")
    assert (counts["total_groups"], counts["groups_without_supervisor"]) == (1, 1)
