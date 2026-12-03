# Fitness Monitoring

- **Lecture:** Friday 09:00-12:00
- **Group number and name:** Pending confirmation
- **Team number:** 4
- **Project name:** Fitness Monitoring

| Student ID | GitHub username | My contribution |
| --- | --- | --- |
| 24B031904 | Pending confirmation | Pending member confirmation |
| 24B032066 | [Yersaiyn1](https://github.com/Yersaiyn1) | [Database-backed device readings](https://github.com/Yersaiyn1/fintess-monitoring/commit/7b10cbe) and [goal saving](https://github.com/Yersaiyn1/fintess-monitoring/commit/389ffaf) |
| 24B032044 | [tzhantemir](https://github.com/tzhantemir) | [Patient notifications and doctor access reminders](https://github.com/Yersaiyn1/fintess-monitoring/commit/b015e0c) |
| 24B030288 | Pending confirmation | Pending member confirmation |
| 24B032065 | [akhmet-tolegen07](https://github.com/akhmet-tolegen07) | [Doctor application and admin workflows](https://github.com/Yersaiyn1/fintess-monitoring/commit/7bcec1a) and [settings, profile, and goals](https://github.com/Yersaiyn1/fintess-monitoring/commit/526ff11) |

Website for monitoring health data from a fitness band. The band measures heart rate, steps, calories and (optionally) blood pressure. The website saves each reading in a database and shows it to the user. A trainer can view a member's progress and readings while a connection is active, leave feedback, and assign training plans.

> University team project, KBTU — Information Systems.

## End-term demo status

| Component | Status | Evidence |
| --- | --- | --- |
| Five or more functions | Partly verified | Registration and login, weekly dashboard, manual reading entry/history, Health Connect import, workout start/stop, and workout history and analytics are present. Backend tests cover these flows. |
| Multi-language | Implemented | The language switcher offers Kazakh, English, and Russian. |
| Search | Implemented | Workout history supports activity type and date range filters. Trainers can search connected members by name or email. |
| Admin panel | Partly verified | The admin queue supports reviewing verification documents and approving or rejecting trainer applications. Full verification requires a live administrator and applicant session. |

[Project analysis and architecture](docs/project-overview.md) | [Use-case diagram](docs/use-case-diagram.md) | [ER diagram](docs/er-diagram.md) | [AI usage](AI_USAGE.md)

## Tech stack

| Part     | Technology      |
| -------- | --------------- |
| Backend  | Python, FastAPI |
| Database | PostgreSQL      |
| Frontend | Angular         |
| Tests    | pytest          |

## Project structure

```
fitness-monitoring/
├── backend/        # FastAPI API (app/, tests/, requirements.txt)
├── frontend/       # Website UI
├── database/
│   ├── schema.sql  # tables, keys, constraints
│   ├── seed.sql    # fictional test data
│   └── queries.sql # important SQL queries
├── docs/           # ADDING_A_PHASE.md, Week 9 document, ERD, other documents
├── .env.example    # example of environment variables
└── README.md
```

## Database

Core tables include `Users`, `Devices`, `Health_Readings`, `Workouts`, and `Trainers`. The coaching workflow uses `Trainer_Connection_Requests`, `Trainer_Access`, `Trainer_Member_Comments`, and `Trainer_Member_Plans`.

Important rules:

- `UNIQUE(device_id, date_time)` — no duplicate readings after re-sync.
- `ON DELETE RESTRICT` — a device with readings cannot be deleted; devices are deactivated (`is_active = FALSE`).
- Heart rate must be 30–220 bpm; steps and calories ≥ 0; dates are not in the future.
- A trainer sees a user's data only if today is between `access_start` and `access_end`.

### Create the database (one command)

The database itself is NOT stored in git (PostgreSQL data files are machine-specific). What is stored
is the **recipe**: Alembic migrations (`backend/alembic`) + demo data (`database/seed.sql`).
Every teammate builds an identical database on their own PostgreSQL with one command:

```powershell
cd backend
python scripts/setup_db.py --seed     # creates DB "fitness" if missing, applies migrations, loads demo data
```

It reads `DATABASE_URL` from `.env`, so everybody keeps their own PostgreSQL password locally
(`.env` is in `.gitignore` and is never pushed). Safe to re-run any time.
Manual alternative: `createdb fitness`, then `alembic upgrade head`, then `psql -d fitness -f database/seed.sql`.
`database/schema.sql` is a readable snapshot of the same schema (for the ERD / reading).

## How to run

You need PostgreSQL 14+, **64-bit** Python 3.12-3.14 and Node.js 20.19+ / 22.12+. Three terminals (Windows PowerShell):

```powershell
# 0) once: settings
copy .env.example .env            # then OPEN .env and put YOUR PostgreSQL password into DATABASE_URL

# 1) Backend  ->  http://localhost:8000   (API docs: http://localhost:8000/docs)
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts/setup_db.py --seed    # creates the database + tables + demo data (see above)
uvicorn app.main:app --reload --port 8000

# 2) Frontend ->  http://localhost:4200   (forwards /api to the backend, see frontend/proxy.conf.json)
cd frontend
npm ci
npm start
```

Register a local demo member or use the fictional member credentials generated and printed on the first seed. Re-running the seed preserves existing passwords. Create a separate local account and promote it using the administrator steps below.

Trainer applicants can submit qualifications for administrator review. For manual provisioning after applying migrations, run this from `backend/`:

```powershell
python scripts/provision_trainer.py --name "Alex Smith" --qualification CERT-123 --training-focus Strength
```

The script asks for the trainer's email and temporary password without putting the password in shell history. Trainer login is available at `POST /api/v1/auth/trainer/login`.

Check that everything is connected: open http://localhost:8000/health/db — it must answer `{"status":"ok","database":"up"}`.

### Troubleshooting

- **`link.exe not found` / `Failed building wheel for pydantic-core, asyncpg, greenlet ...`** — pip is trying to
  compile packages because it found no ready-made build. Use 64-bit Python 3.12-3.14 (`python -c "import struct; print(struct.calcsize('P')*8)"`
  must print 64) and recreate the environment with a fresh pip:
  ```powershell
  cd backend
  deactivate                      # if a venv is active
  Remove-Item -Recurse -Force .venv
  python -m venv .venv
  .venv\Scripts\Activate.ps1
  python -m pip install --upgrade pip
  pip install -r requirements.txt
  ```
  You do NOT need Visual Studio / Rust. (`psycopg2-binary` is only for `scripts/deduplicate_health_readings.py`: `pip install -r requirements-scripts.txt`.)
- **`database "fitness" does not exist`** — run `python scripts/setup_db.py` (it creates the database).
- **`password authentication failed`** — the password in `DATABASE_URL` (`.env` in the project root) is not your PostgreSQL password.
- **`/health/db` answers 503** — PostgreSQL is not running or `DATABASE_URL` in `.env` is wrong.
- **Registration / login shows "The database schema is out of date"** — run `alembic upgrade head` in `backend/` and restart the backend.
- **Registration / login shows "Server error. Make sure the backend is running"** — the backend (uvicorn, port 8000) is not running, or it crashed: look at its terminal.
- **Login page says "Cannot reach the server"** — start the backend first (port 8000) and run the frontend with `npm start` (not plain `ng serve`).

### Tests

```powershell
cd backend;  pytest          # API + database logic
cd frontend; npm test        # Angular unit tests
```

## How the parts talk to each other

```
Browser (Angular, :4200) --/api/v1/*--> ng serve proxy --> FastAPI (:8000) --SQLAlchemy/asyncpg--> PostgreSQL (:5432)
```

Login returns a JWT; the browser sends it as `Authorization: Bearer ...` on every API call, and the
backend returns only the data of that user. **Adding a new phase:** see [docs/ADDING_A_PHASE.md](docs/ADDING_A_PHASE.md).

For device reading entry, history, and deletion, see [Week 13 improvements](docs/WEEK_13.md).

## Trainer applications and administrator access

1. From the project root, prepare the backend:
   ```powershell
   cd backend
   .venv\Scripts\python.exe -m pip install -r requirements.txt
   .venv\Scripts\python.exe -m alembic upgrade head
   ```
2. Create a regular member account for the administrator, then grant it admin rights from `backend/`:
   ```powershell
   .venv\Scripts\python.exe scripts\promote_admin.py --email admin@example.com
   ```
3. That user continues to select **Member** at login; the API recognizes the database admin flag and opens `/admin`.
4. Applicants select **Trainer** on the login screen, open **Apply as a trainer**, and submit their qualification details, password, and verification files. Files are restricted to PDF/PNG/JPEG and stored under `backend/private/trainer-applications/`, outside the served frontend. They are not tracked by Git.
5. The admin reviews the queue and files, then approves or rejects. Approval creates the trainer row with the applicant's password hash; the applicant can then use **Trainer** login.

Members can request a connection from the **Trainer connections** panel on their dashboard. A trainer must accept before seeing health readings. Each accepted connection lasts 90 days, and either side can end it at any time. Trainers can review progress, leave feedback, and assign plans. Members can view feedback and mark plans complete.

The application flow requires the latest database migrations and the `python-multipart` dependency. Protect and back up the private documents directory in deployment, and define an appropriate retention period for rejected applications before using this with real qualification documents.

## Team workflow

1. Take an Issue and create a branch: `feature/short-name`.
2. Make small commits with clear messages.
3. Open a Pull Request to `main`; at least one teammate reviews it.
4. Do not push directly to `main`.
