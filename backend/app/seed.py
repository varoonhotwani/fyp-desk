"""Sample data for demonstrations. Every person here is invented.

Run with: python -m app.seed
It needs DEMO_PASSWORD, and does nothing if the database already has users.
"""

import os
import sys
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models import Decision, Role, User
from app.schemas.group import SupervisionRequestIn
from app.schemas.milestone import EvaluationIn, MilestoneIn
from app.schemas.proposal import ProposalIn, ReviewIn
from app.schemas.user import RegisterIn, SupervisorIn
from app.services import auth, groups, milestones, proposals, users

STUDENTS = [
    ("Ayesha Siddiqui", "70001"),
    ("Bilal Ahmed", "70002"),
    ("Hira Yousuf", "70003"),
    ("Danish Raza", "70004"),
    ("Sana Mirza", "70005"),
    ("Omar Farooqui", "70006"),
    ("Nida Aslam", "70007"),
]


def seed(password: str) -> None:
    with SessionLocal() as db:
        if db.scalar(select(User.id).limit(1)):
            print("The database already has users. Nothing was added.")
            return

        coordinator = User(
            full_name="Farah Qureshi",
            email="coordinator@example.com",
            password_hash=hash_password(password),
            role=Role.COORDINATOR,
        )
        db.add(coordinator)
        db.commit()

        def add_supervisor(name: str, number: int, limit: int) -> User:
            data = SupervisorIn(
                full_name=name,
                email=f"supervisor{number}@example.com",
                password=password,
                department="Computer Science",
                max_groups=limit,
            )
            return db.get(User, users.create_supervisor(db, data).id)

        kamran = add_supervisor("Kamran Sheikh", 1, 4)
        rabia = add_supervisor("Rabia Noor", 2, 2)

        people = [
            auth.register_student(
                db,
                RegisterIn(
                    full_name=name,
                    email=f"student{i}@example.com",
                    password=password,
                    student_no=number,
                    program="BS Computer Science",
                ),
            )
            for i, (name, number) in enumerate(STUDENTS, start=1)
        ]
        ayesha, bilal, hira, danish, sana, omar, nida = people

        now = datetime.now(UTC)
        for title, text, days, marks in (
            ("Proposal defence", "Slides for the proposal defence.", -10, 10),
            ("Design document", "Architecture diagram, ER diagram and screen designs.", 14, 20),
            ("Working prototype", "Repository link with instructions to run the prototype.", 45, 30),
        ):
            milestones.create_milestone(
                db,
                MilestoneIn(title=title, description=text, due_at=now + timedelta(days=days), max_marks=marks),
                coordinator,
            )
        defence = milestones.list_milestones(db)[0]

        def add_group(name: str, leader: User, others: list[User], supervisor: User, accept: bool = True):
            group = groups.create_group(db, name, leader)
            for student in others:
                groups.invite(db, group.id, student.student.student_no, leader)
                invitation = next(m for m in group.members if m.student_id == student.id)
                groups.answer_invitation(db, invitation.id, True, student)
            request = groups.request_supervisor(
                db,
                group.id,
                SupervisionRequestIn(
                    supervisor_id=supervisor.id, message="We would like you to guide our project."
                ),
                leader,
            )
            if accept:
                groups.answer_request(db, request.id, True, supervisor)
            return group

        def propose(group, leader: User, title: str, abstract: str):
            draft = proposals.create_version(db, group.id, ProposalIn(title=title, abstract=abstract), leader)
            return proposals.submit(db, draft.id, leader)

        def decide(version, user: User, decision: Decision, comments: str = ""):
            proposals.review(db, version.id, ReviewIn(decision=decision, comments=comments), user)

        # Group 1: approved after one revision, with marked work
        one = add_group("Green Route", ayesha, [bilal], kamran)
        first = propose(
            one,
            ayesha,
            "Bus Route Planner for Karachi",
            "A web application that suggests bus routes between two places and shows the expected travel time.",
        )
        decide(first, kamran, Decision.REQUEST_CHANGES, "Explain where the route data will come from.")
        second = propose(
            one,
            ayesha,
            "Community-Updated Bus Route Planner for Karachi",
            "A web application that suggests bus routes between two places. Riders add and confirm stops, "
            "so the route data stays current without depending on one provider.",
        )
        decide(second, kamran, Decision.ENDORSE, "The data source is clear now.")
        decide(second, coordinator, Decision.APPROVE)
        work = milestones.submit_work(db, defence.id, "https://example.com/green-route/defence-slides", ayesha)
        marks = EvaluationIn(marks=8.5, feedback="Clear problem and plan. Add a timeline to the slides.")
        milestones.evaluate(db, work.id, marks, kamran)

        # Group 2: waiting for the coordinator
        two = add_group("Clinic Queue", hira, [danish], rabia)
        third = propose(
            two,
            hira,
            "Digital Queue System for Small Clinics",
            "Patients take a token from their phone and see the expected waiting time, so that fewer people "
            "need to wait inside the clinic.",
        )
        decide(third, rabia, Decision.ENDORSE, "Good scope for two students.")
        milestones.submit_work(db, defence.id, "https://example.com/clinic-queue/defence-slides", hira)

        # Group 3: waiting for the supervisor to review
        three = add_group("Code Reader", sana, [], kamran)
        propose(
            three,
            sana,
            "Reading Assistant for Programming Beginners",
            "A tool that explains short pieces of code line by line, and asks the reader small questions "
            "to check that the explanation was understood.",
        )

        # Group 4: waiting for a supervisor to accept
        add_group("Farm Watch", omar, [], kamran, accept=False)
        # Nida has no group yet, and has an open invitation
        groups.invite(db, one.id, nida.student.student_no, ayesha)
        print("Sample data added.")


if __name__ == "__main__":
    demo_password = os.environ.get("DEMO_PASSWORD", "")
    if not demo_password:
        sys.exit("Set DEMO_PASSWORD first.")
    seed(demo_password)
