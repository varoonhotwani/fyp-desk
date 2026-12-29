from conftest import ABSTRACT, draft


def review(person, version_id: int, decision: str, expect: int = 201, comments: str = "Please add more detail."):
    return person.post(f"/proposals/{version_id}/reviews", expect, decision=decision, comments=comments)


def test_full_approval_path_and_title_change(coordinator, new_group, new_supervisor):
    supervisor = new_supervisor()
    group_id, leader = new_group(supervisor)

    first = draft(leader, group_id, title="First project title")["id"]
    leader.post(f"/proposals/{first}/submit", 200)
    assert review(supervisor, first, "request_changes")["status"] == "changes_requested"

    second = draft(leader, group_id, title="Second project title")
    assert second["version_no"] == 2
    leader.post(f"/proposals/{second['id']}/submit", 200)
    assert review(supervisor, second["id"], "endorse")["status"] == "endorsed"
    assert leader.get(f"/groups/{group_id}")["official_title"] is None
    assert review(coordinator, second["id"], "approve")["status"] == "approved"

    # A later draft does not change the official title until it is approved.
    draft(leader, group_id, title="Third project title")
    group = leader.get(f"/groups/{group_id}")
    assert group["official_title"] == "Second project title"
    assert group["current_title"] == "Third project title"
    assert len(leader.get(f"/groups/{group_id}/proposals")) == 3
    assert len(supervisor.get(f"/groups/{group_id}/proposals")) == 2  # drafts are private


def test_submitted_version_cannot_be_edited(new_group, new_supervisor):
    group_id, leader = new_group(new_supervisor())
    version = draft(leader, group_id)["id"]
    leader.call("PUT", f"/proposals/{version}", 200, title="An improved title", abstract=ABSTRACT)
    leader.post(f"/proposals/{version}/submit", 200)
    leader.call("PUT", f"/proposals/{version}", 409, title="A sneaky new title", abstract=ABSTRACT)
    leader.post(f"/proposals/{version}/submit", 409)
    draft(leader, group_id, expect=409)


def test_supervisor_is_needed_before_submitting(new_group):
    group_id, leader = new_group()
    version = draft(leader, group_id)["id"]
    leader.post(f"/proposals/{version}/submit", 409)


def test_stages_cannot_be_skipped(coordinator, new_group, new_supervisor):
    supervisor, stranger = new_supervisor(), new_supervisor()
    group_id, leader = new_group(supervisor)
    version = draft(leader, group_id)["id"]
    review(supervisor, version, "endorse", 404)  # a draft is invisible to reviewers
    leader.post(f"/proposals/{version}/submit", 200)
    review(coordinator, version, "approve", 409)  # not endorsed yet
    review(supervisor, version, "approve", 409)  # only the coordinator approves
    review(stranger, version, "endorse", 403)
    review(leader, version, "endorse", 403)
    review(supervisor, version, "endorse")
    review(supervisor, version, "reject", 409)  # no longer the supervisor's turn


def test_returning_a_proposal_needs_a_reason(new_group, new_supervisor):
    supervisor = new_supervisor()
    group_id, leader = new_group(supervisor)
    version = draft(leader, group_id)["id"]
    leader.post(f"/proposals/{version}/submit", 200)
    review(supervisor, version, "request_changes", 422, comments="   ")


def test_another_group_cannot_touch_a_proposal(new_group, new_supervisor):
    supervisor = new_supervisor()
    group_id, leader = new_group(supervisor)
    _, outsider = new_group(supervisor)
    version = draft(leader, group_id)["id"]
    outsider.call("PUT", f"/proposals/{version}", 403, title="Changed by outsider", abstract=ABSTRACT)
    outsider.post(f"/proposals/{version}/submit", 403)
    draft(outsider, group_id, expect=403)
