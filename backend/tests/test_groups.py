from concurrent.futures import ThreadPoolExecutor

from conftest import ask


def test_invited_student_can_join(new_group, new_student):
    group_id, leader = new_group()
    friend = new_student()
    leader.post(f"/groups/{group_id}/invitations", student_no=friend.student_no)
    invitation = friend.get("/dashboard")["invitations"][0]
    assert invitation["invited_by"] == "Student 1"
    friend.get(f"/groups/{group_id}", 403)  # an invitation is not membership yet
    friend.post(f"/invitations/{invitation['id']}/accept", 204)
    assert len(friend.get(f"/groups/{group_id}")["members"]) == 2


def test_group_stops_at_four_students(new_group, new_student):
    group_id, leader = new_group()
    for _ in range(3):
        leader.post(f"/groups/{group_id}/invitations", student_no=new_student().student_no)
    leader.post(f"/groups/{group_id}/invitations", 409, student_no=new_student().student_no)


def test_simultaneous_invitations_cannot_pass_the_limit(new_group, new_student):
    group_id, leader = new_group()
    numbers = [new_student().student_no for _ in range(6)]

    def invite(number: str) -> int:
        return leader.http.post(f"/api/groups/{group_id}/invitations", json={"student_no": number}).status_code

    with ThreadPoolExecutor(6) as pool:
        codes = list(pool.map(invite, numbers))
    assert sorted(codes) == [201, 201, 201, 409, 409, 409]


def test_student_can_belong_to_only_one_group(new_group, new_student):
    first, first_leader = new_group()
    second, second_leader = new_group()
    student = new_student()
    first_leader.post(f"/groups/{first}/invitations", student_no=student.student_no)
    second_leader.post(f"/groups/{second}/invitations", student_no=student.student_no)
    a, b = student.get("/dashboard")["invitations"]

    with ThreadPoolExecutor(2) as pool:
        urls = [f"/api/invitations/{i['id']}/accept" for i in (a, b)]
        codes = sorted(r.status_code for r in pool.map(student.http.post, urls))
    assert codes == [204, 409]
    student.post("/groups", 409, name="A third group")


def test_only_the_leader_manages_the_group(new_group, new_student, new_supervisor):
    group_id, leader = new_group()
    friend, other = new_student(), new_student()
    leader.post(f"/groups/{group_id}/invitations", student_no=friend.student_no)
    invitation = friend.get("/dashboard")["invitations"][0]["id"]
    other.post(f"/invitations/{invitation}/accept", 404)  # someone else's invitation
    friend.post(f"/invitations/{invitation}/accept", 204)
    friend.post(f"/groups/{group_id}/invitations", 403, student_no=other.student_no)
    ask(friend, group_id, new_supervisor(), expect=403)


def test_simultaneous_acceptances_cannot_pass_the_supervisor_limit(new_group, new_supervisor):
    supervisor = new_supervisor(max_groups=2)
    waiting = [new_group() for _ in range(6)]
    requests = [ask(leader, group_id, supervisor)["id"] for group_id, leader in waiting]

    def accept(request_id: int) -> int:
        return supervisor.http.post(f"/api/supervision-requests/{request_id}/accept").status_code

    with ThreadPoolExecutor(6) as pool:
        codes = list(pool.map(accept, requests))
    assert sorted(codes) == [200, 200, 409, 409, 409, 409]

    group_id, leader = new_group()
    ask(leader, group_id, supervisor, expect=409)  # a full supervisor cannot be asked


def test_one_open_request_at_a_time(new_group, new_supervisor):
    first, second = new_supervisor(), new_supervisor()
    group_id, leader = new_group()
    request = ask(leader, group_id, first)
    ask(leader, group_id, second, expect=409)
    second.post(f"/supervision-requests/{request['id']}/accept", 403)  # not sent to this supervisor
    first.post(f"/supervision-requests/{request['id']}/decline", 200)
    first.post(f"/supervision-requests/{request['id']}/accept", 409)  # already answered
    ask(leader, group_id, second)


def test_limit_cannot_go_below_current_groups(coordinator, new_group, new_supervisor):
    supervisor = new_supervisor()
    new_group(supervisor)
    coordinator.call("PATCH", f"/supervisors/{supervisor.id}", 409, max_groups=0)
    coordinator.call("PATCH", f"/supervisors/{supervisor.id}", 200, max_groups=1)


def test_group_data_is_private(new_group, new_student, new_supervisor, coordinator):
    supervisor, stranger = new_supervisor(), new_supervisor()
    group_id, leader = new_group(supervisor)
    outsider = new_student()
    for path in (f"/groups/{group_id}", f"/groups/{group_id}/proposals", f"/groups/{group_id}/submissions"):
        for allowed in (leader, supervisor, coordinator):
            allowed.get(path)
        for refused in (outsider, stranger):
            refused.get(path, 403)
