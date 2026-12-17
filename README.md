# 🚐 Project 1: Mini-DMS (Drivers CRUD)

A **learning project** built like `dms-backend`, but small and simple.
I type every line myself and Claude guides me step by step.

> 🔒 **Safe by design:** this runs only on my laptop. It never uses the company DB, the dms-backend `.env`, or Bitbucket.

---

## 🎯 Goal
- Build a simple **CRUD API** by hand, line by line, and understand every line.
- Use the **same layout and patterns** as `dms-backend`, so the real code feels familiar.
- Then learn how to set up and plug in a **real DB, Alembic, Redis, Celery and tests**, one at a time.

## 🚫 Not the goal
- Not production-ready, and no deployment.
- No auth/permissions in Part 1 (they come later).
- No copy-paste. Type it, run it, understand it.

---

## 📦 Feature: Drivers

| Field | Type | Rule |
|---|---|---|
| `id` | int | primary key, auto |
| `name` | str | required, 2–100 chars |
| `phone` | str | optional |
| `van_reg` | str | optional, e.g. `"AB12 CDE"` |
| `is_active` | bool | default `True` |
| `is_deleted` | bool | default `False` (soft delete) |
| `created_at` / `updated_at` | datetime | set automatically |

## 🛣️ Routes

| Method | Path | Does | Success | Errors |
|---|---|---|---|---|
| POST | `/drivers` | create a driver | 201 | 422 bad body |
| GET | `/drivers?page=1&limit=10` | list (not deleted), paginated | 200 | 422 bad page/limit |
| GET | `/drivers/{id}` | get one | 200 | 404 not found / deleted |
| PUT | `/drivers/{id}` | update the fields sent | 200 | 404, 422 |
| DELETE | `/drivers/{id}` | soft delete (`is_deleted = True`) | 204 | 404 |

---

## 🗂️ Folder layout (mirrors dms-backend)

```
project-1/
├── README.md            ← this file
├── pyproject.toml       ← Poetry deps (= package.json)
├── app/
│   ├── __init__.py
│   ├── main.py          ← FastAPI app + include router      (= server.js)
│   ├── database.py      ← engine, SessionLocal, Base, get_db (= mongoose.connect)
│   ├── models.py        ← Drivers table, SQLAlchemy          (= Mongoose model)
│   ├── schemas.py       ← Create / Update / Response, Pydantic (= Zod)
│   └── routers/
│       ├── __init__.py
│       └── drivers.py   ← the 5 routes                       (= express.Router)
└── tests/               ← Part 2
```

## 🧰 Tech

| Thing | Part 1 | Part 2 |
|---|---|---|
| Package manager | Poetry | Poetry |
| Web framework | FastAPI + uvicorn | same |
| Validation | Pydantic v2 | same |
| ORM | SQLAlchemy 2.0 | same |
| Database | **SQLite** file `mini_dms.db` (no install) | **MySQL** on my laptop |
| Schema changes | `Base.metadata.create_all()` | **Alembic** migrations |
| Cache | — | **Redis**: cache `GET /drivers` |
| Background jobs | — | **Celery**: "welcome" task on create |
| Tests | — | **pytest** + TestClient |
| Lint | — | flake8 + black + isort |

---

## ✅ Steps

### Part 1: CRUD (SQLite)
- [x] 1. Create the project with Poetry and install packages
- [x] 2. `main.py`: hello-world app, run with uvicorn, open `/docs`
- [x] 3. `database.py`: engine, session, `get_db`
- [x] 4. `models.py`: `Drivers` table
- [x] 5. `schemas.py`: `DriverCreate`, `DriverUpdate`, `DriverResponse`
- [x] 6. `routers/drivers.py`: POST + GET list
- [x] 7. GET one + 404
- [x] 8. PUT update
- [x] 9. DELETE (soft)
- [x] 10. Try everything in `/docs`

### Part 2: real tools (one at a time)
- [x] 11. Install MySQL locally, create the DB + user, switch the connection URL
- [x] 12. Alembic: first migration, then add a column with a migration
- [x] 13. Redis: install, cache the list for 5 min, invalidate on change
- [x] 14. Celery: worker + task on driver create
- [x] 15. pytest: create, list, 404, validation tests
- [x] 16. Lint clean + git commit

---

## ▶️ Run it after a fresh clone

Git has the **code + migrations** (the recipe for the tables). It does **not** have the database itself or its data.
So on a new machine you create an empty DB, and Alembic builds the tables.

**Needs:** Python 3.12, Poetry, MySQL 8, Redis.

```bash
# 1. get the code
git clone https://github.com/DevAshishY/python-crud-migration-redis-Celery.git
cd python-crud-migration-redis-Celery

# 2. install packages (exact versions from poetry.lock)
poetry install

# 3. create the database + user (once)
sudo mysql -e "CREATE DATABASE mini_dms;
CREATE USER 'mini_user'@'localhost' IDENTIFIED BY 'mini_pass_123';
GRANT ALL PRIVILEGES ON mini_dms.* TO 'mini_user'@'localhost';
FLUSH PRIVILEGES;"

# 4. build the tables from the migrations
poetry run alembic upgrade head

# 5. check Redis is running
redis-cli ping            # → PONG

# 6. run (2 terminals)
poetry run uvicorn app.main:app --reload                                   # terminal 1 → http://127.0.0.1:8000/docs
poetry run celery -A app.celery_app worker --loglevel=info --pool=solo     # terminal 2
```

**Tests** (no MySQL / Redis needed, they use fakes):
```bash
poetry run pytest -q
```

The tables start **empty**. Add drivers in `/docs`.

## 📝 Rules for myself
1. Type every line. Don't paste.
2. Run after every step and read the error bottom-up.
3. Write each new thing in my notes (`short.md`) with its JS twin.
