# FYP Desk

A web application that manages final year projects, from group formation to final marks.
Students, supervisors and the coordinator all work from one official record.

Web Engineering CCP, Iqra University (FEST).

| Member | Student ID |
|---|---|
| Varoon Kumar | 67405 |
| Khushboo Kukreja | 68069 |
| Zubair Ali Samoo | 67488 |

**Live site:** not deployed yet

## What it does

| Role | Functions |
|---|---|
| Student | Register, create or join a group, request a supervisor, write and revise the proposal, submit work, see feedback and marks |
| Supervisor | Accept or decline groups, review proposals, mark work |
| Coordinator | Give final approval, manage milestones, supervisors and accounts, search and export all projects |

Rules that the back end and database enforce:

- A group has at most four students, and a student belongs to one group.
- A supervisor cannot accept more groups than the set limit.
- A proposal moves through fixed stages. A submitted version is never edited, and a change makes a new version.
- Only the group's own supervisor can mark its work, up to the milestone maximum.
- Users can open only the groups that they belong to or supervise.

## Technology

| Tier | Technology |
|---|---|
| 1. Presentation | React, TypeScript, Vite, served by Nginx |
| 2. Application | FastAPI, Pydantic, SQLAlchemy (ORM), Alembic (migrations) |
| 3. Data | PostgreSQL |
| Security | JWT access tokens, rotating refresh tokens in an HttpOnly cookie, Argon2 password hashes |
| Delivery | Docker, Docker Compose, GitHub Actions, Render |

```text
Browser ──HTTPS──> Nginx + React ──REST, JSON──> FastAPI ──SQLAlchemy──> PostgreSQL
```

## Run it with Docker

You need [Docker Desktop](https://docs.docker.com/get-started/get-docker/) (or Docker Engine with Compose) and Git.

```bash
git clone https://github.com/varoonhotwani/fyp-desk.git
cd fyp-desk
cp .env.example .env      # then change the three values in .env
docker compose up --build
```

- Website: http://localhost:8080
- Swagger UI: http://localhost:8080/api/docs

The API container creates the tables when it starts. `docker compose down` stops everything, and
`docker compose down --volumes` also deletes the data.

### Sample accounts

If `DEMO_PASSWORD` is set, the first start adds invented sample data. Every account uses that password.

| Email | Role |
|---|---|
| `coordinator@example.com` | Coordinator |
| `supervisor1@example.com`, `supervisor2@example.com` | Supervisors |
| `student1@example.com` to `student7@example.com` | Students (1 leads an approved project, 7 has an open invitation) |

## Environment variables

| Variable | Used by | Purpose |
|---|---|---|
| `POSTGRES_PASSWORD` | Compose | Password of the local database |
| `DATABASE_URL` | API | PostgreSQL address. Compose and Render set it |
| `JWT_SECRET` | API | Signs access tokens. At least 32 characters |
| `COOKIE_SECURE` | API | `true` by default. Use `false` only for local HTTP |
| `DEMO_PASSWORD` | API | Optional. Adds the sample data |
| `API_SCHEME`, `API_HOST` | Nginx | Where to forward `/api` requests |

Secrets are never committed. `.env` is in `.gitignore`.

## Run it without Docker

You need Python 3.13, Node.js 24 and PostgreSQL 17, with two empty databases: `fypdesk` and `fypdesk_test`.

```bash
# Terminal 1: API on http://localhost:8000
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env               # then set the values
alembic upgrade head
uvicorn app.main:app --reload

# Terminal 2: website on http://localhost:5173
cd frontend
npm ci
npm run dev
```

To add the sample data, set `DEMO_PASSWORD` and run `python -m app.seed` in `backend`.

## Database

The tables are defined in `backend/app/models` and created by the migrations in `backend/alembic/versions`.
After changing a model:

```bash
cd backend
alembic revision --autogenerate -m "describe the change"
alembic upgrade head
```

## Tests

The tests use a real PostgreSQL database, because the rules depend on its constraints and row locks.
They delete everything in the database that `TEST_DATABASE_URL` names, so never point it at real data.

```bash
cd backend
TEST_DATABASE_URL=postgresql://fypdesk:fypdesk@localhost:5432/fypdesk_test pytest
```

GitHub Actions runs the tests, then builds and starts all the containers, on every push.

## Deploy to Render

1. In the [Render dashboard](https://dashboard.render.com), choose **New > Blueprint** and connect this repository.
2. Enter a value for `DEMO_PASSWORD`. Render reads the other settings from `render.yaml`.
3. When both services are live, open the address of the `fyp-desk` service.

Free services sleep when nobody uses them, so the first visit can take a minute or two. The free database
expires after 30 days.

## Project structure

```text
backend/
  app/core/       settings, database session, tokens, role checks
  app/models/     tables (SQLAlchemy)
  app/schemas/    request and response formats (Pydantic)
  app/services/   business rules
  app/routers/    REST endpoints
  alembic/        migrations
  tests/          API tests
frontend/
  src/lib/        API client, session, types
  src/components/ shared parts
  src/pages/      one file for each screen
  nginx.conf.template
docker-compose.yml   all three tiers on one computer
render.yaml          cloud deployment
```

## Known limits

- Groups submit links, not files.
- The system handles one semester at a time.
- There is no email, so a forgotten password cannot be reset, and there is no limit on sign-in attempts.

Built with AI assistance (Claude).
