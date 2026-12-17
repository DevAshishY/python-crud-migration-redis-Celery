# 📘 Mini-DMS: Setup & Run Guide

Everything needed to set up, run and extend this project.
FastAPI + MySQL + Alembic + Redis cache + Celery worker.

---

## 1. The big picture

```
                 ┌──────────────────────────── Terminal 1: API (uvicorn) ───────────────────────────┐
  Browser /docs ─┤  GET  /drivers  → Redis cache? HIT → return   |  MISS → MySQL → save in cache   │
                 │  POST /drivers  → MySQL INSERT → clear cache → task.delay(id) → 201 instantly   │
                 └───────────────┬───────────────────────────────┬──────────────────────────────────┘
                                 │                               │ 🎫 ticket
                                 ▼                               ▼
                        ┌────────────────┐            ┌────────────────────┐
                        │  MySQL         │            │  Redis             │
                        │  mini_dms      │            │  db 0 = cache      │
                        │  (Drivers)     │            │  db 1 = task queue │
                        └────────▲───────┘            │  db 2 = results    │
                                 │                    └─────────┬──────────┘
                                 │  UPDATE welcome_sent_at      │ picks ticket
                                 │                              ▼
                                 └──────────── Terminal 2: Celery worker (runs tasks.py) ─────────
```

| Piece | Job | File |
|---|---|---|
| FastAPI | the API (routes) | `app/main.py`, `app/routers/drivers.py` |
| SQLAlchemy | Python ↔ SQL | `app/database.py`, `app/models.py` |
| Pydantic | check request / shape response | `app/schemas.py` |
| MySQL | stores data | database `mini_dms` |
| Alembic | creates / changes tables | `alembic/`, `alembic.ini` |
| Redis | cache + task queue | `app/cache.py` |
| Celery | runs slow jobs in background | `app/celery_app.py`, `app/tasks.py` |

### Folder layout
```
project-1/
├── pyproject.toml / poetry.lock     packages
├── alembic.ini
├── tests/                           pytest tests
├── alembic/
│   ├── env.py                       connects Alembic to our models + DB
│   └── versions/                    one file per DB change
└── app/
    ├── __init__.py                  (empty)
    ├── main.py                      creates the app, adds routers
    ├── database.py                  DB URL, engine, SessionLocal, Base, get_db
    ├── models.py                    tables (Drivers)
    ├── schemas.py                   DriverCreate / DriverUpdate / DriverResponse
    ├── cache.py                     Redis client + clear cache
    ├── celery_app.py                Celery setup
    ├── tasks.py                     background jobs
    └── routers/
        ├── __init__.py              (empty)
        └── drivers.py               CRUD routes
```

---

## 2. ▶️ Daily: run the project

**Check services are running** (MySQL + Redis start automatically with Ubuntu)
```bash
systemctl is-active mysql redis-server       # → active, active
redis-cli ping                               # → PONG
```
If not: `sudo systemctl start mysql` / `sudo systemctl start redis-server`

**Go to the project**
```bash
cd ~/Documents/ASHISH/Tech-portal/LEARNING/PYTHON/project/project-1
```

**Terminal 1: API**
```bash
poetry run uvicorn app.main:app --reload
```
→ open http://127.0.0.1:8000/docs

**Terminal 2: Celery worker**
```bash
poetry run celery -A app.celery_app worker --loglevel=info --pool=solo
```
→ must show `[tasks] . send_welcome_message` and `ready.`

⚠️ Changed `tasks.py`? Restart the worker (`Ctrl+C`, run again). It has no auto-reload.

**Stop**: `Ctrl+C` in each terminal.

---

## 3. 🛠️ One-time setup (new machine / new project)

### 3.1 MySQL database + user
```bash
sudo mysql
```
```sql
CREATE DATABASE mini_dms;
CREATE USER 'mini_user'@'localhost' IDENTIFIED BY 'mini_pass_123';
GRANT ALL PRIVILEGES ON mini_dms.* TO 'mini_user'@'localhost';
FLUSH PRIVILEGES;
exit
```
- every SQL line ends with `;`
- don't use `@ : / #` in the password (it breaks the URL)

### 3.2 Packages
```bash
poetry install                    # existing project: installs everything from poetry.lock
```
New project from zero:
```bash
poetry init --no-interaction
poetry add fastapi uvicorn sqlalchemy pymysql cryptography alembic redis celery packaging
```
Add to `pyproject.toml`:
```toml
[tool.poetry]
package-mode = false
```
VS Code: `Ctrl+Shift+P` → **Python: Select Interpreter** → pick the `mini-dms-...` venv.

### 3.3 DB connection: `app/database.py`
```python
DATABASE_URL = "mysql+pymysql://mini_user:mini_pass_123@localhost:3306/mini_dms"
#               db   +driver   user      password      host      port  database

engine = create_engine(DATABASE_URL, echo=True)          # echo=True prints SQL
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

class Base(DeclarativeBase):
    pass

def get_db():                                            # one session per request
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

### 3.4 Alembic
```bash
poetry run alembic init alembic
```
In `alembic/env.py`, 3 changes:
```python
from app import models  # noqa: F401                        # 1. load the models
from app.database import DATABASE_URL, Base

config.set_main_option("sqlalchemy.url", DATABASE_URL)    # 2. use our DB URL (under config = context.config)

target_metadata = Base.metadata                           # 3. was None
```
Then create all tables:
```bash
poetry run alembic upgrade head
```
✅ MySQL now has `Drivers` + `alembic_version`.

> No `Base.metadata.create_all()` in `main.py`. Alembic creates the tables.
> (`create_all` is only for a quick demo without Alembic. It can't change existing tables. Never use both.)

---

## 4. 🗄️ Database changes (Alembic)

### Every time you change a table
```bash
# 1. edit app/models.py and SAVE
poetry run alembic revision --autogenerate -m "add xyz to drivers"
# 2. open the new file in alembic/versions/ and READ it
poetry run alembic upgrade head
# 3. if the API should use it → add the field to app/schemas.py
```

### Commands
| Command | Does |
|---|---|
| `alembic upgrade head` | apply all new migrations |
| `alembic downgrade -1` | undo the last migration |
| `alembic current` | which migration the DB is on |
| `alembic history` | list all migrations |
| `alembic stamp head` | mark DB as up to date without running anything |

(Prefix all with `poetry run`.)

### Our migrations so far
```
<base> → 3ad7aeeb1c8c  create drivers table
       → 2dca2cbcb6f8  add email
       → 980309eb3e8b  add welcome_sent_at   (head)
```

### Rules
- always **read** the generated file before `upgrade`
- renaming a column: autogenerate writes drop + add = **data lost** → fix by hand with `op.alter_column(..., new_column_name=...)`
- new NOT NULL column on a table with rows → give it a `server_default`
- never edit a migration that's already applied → make a new one
- never run migrations against staging / production from your laptop

---

## 5. 🔍 MySQL: useful commands

**Log in**
```bash
mysql -u mini_user -p mini_dms          # password: mini_pass_123
```
```sql
SHOW TABLES;
DESCRIBE Drivers;
SELECT * FROM Drivers;
SELECT id, name, welcome_sent_at FROM Drivers ORDER BY id DESC LIMIT 5;
SELECT * FROM alembic_version;
exit
```

**Workbench (GUI)**: connection `127.0.0.1`, port `3306`, user `mini_user`, default schema `mini_dms`.
Tables list not updating → right-click `mini_dms` → **Refresh All**.

**Start fresh** (⚠️ deletes all data)
```sql
DROP DATABASE mini_dms;  CREATE DATABASE mini_dms;
```
then `poetry run alembic upgrade head`.

**Backup & restore** (`mysqldump`)

Migrations (git) save the table **structure**. A backup saves structure **+ data**.
```bash
mkdir -p ~/backups
mysqldump -u mini_user -p mini_dms > ~/backups/mini_dms_backup.sql               # whole DB
mysqldump -u mini_user -p mini_dms Drivers > ~/backups/drivers_only.sql          # one table
mysqldump -u mini_user -p --no-data mini_dms > ~/backups/structure_only.sql      # no rows
```
Restore (the DB + user must exist first, see 3.1):
```bash
mysql -u mini_user -p mini_dms < ~/backups/mini_dms_backup.sql
```
- `>` = save out to a file, `<` = load in from a file
- a restore also brings back `alembic_version` → **skip** `alembic upgrade head`
- backups never go in git (`*.sql` is in `.gitignore`). Real data in git = data leak

⚠️ Other databases on this laptop (`alok`, `drmo`, `fastapi_db`, `help_centre`...) are not ours. Don't touch them.

---

## 6. ⚡ Redis cache

### Flow
```
GET /drivers?page=1&limit=10
   key = "mini_dms:drivers:list:page=1:limit=10"
   Redis has key?  ── YES → return it (no SQL runs)
                   └─ NO  → query MySQL → save in Redis for 60 s → return

Any change (POST / PUT / DELETE / restore / Celery task)
   → db.commit() → clear_drivers_list_cache() → next GET reads fresh data
```

### `app/cache.py`
```python
import redis

redis_client = redis.Redis(host="localhost", port=6379, db=0, decode_responses=True)

CACHE_TTL = 60                                   # seconds
LIST_KEY_PREFIX = "mini_dms:drivers:list"

def clear_drivers_list_cache():
    for key in redis_client.scan_iter(f"{LIST_KEY_PREFIX}:*"):
        redis_client.delete(key)
```

### In `list_drivers`
```python
key = f"{LIST_KEY_PREFIX}:page={page}:limit={limit}"
cached = redis_client.get(key)
if cached:
    return json.loads(cached)                                            # HIT
drivers = db.query(Drivers)...all()                                      # MISS
data = [DriverResponse.model_validate(d).model_dump(mode="json") for d in drivers]
redis_client.set(key, json.dumps(data), ex=CACHE_TTL)
return data
```

### Check it
```bash
redis-cli keys "mini_dms:*"                                   # cached keys
redis-cli get  "mini_dms:drivers:list:page=1:limit=10"        # cached JSON
redis-cli ttl  "mini_dms:drivers:list:page=1:limit=10"        # seconds left (-2 = gone)
```
Test: GET `/drivers` → key appears → POST a driver → key gone → GET again → new driver shown.

### Rules
- Redis stores strings → `json.dumps` in, `json.loads` out
- `.model_dump(mode="json")` turns datetime into text (otherwise `json.dumps` fails)
- **every** code that changes data must clear the cache (API **and** Celery tasks)
- always set an expiry (`ex=`)

---

## 7. 🥬 Celery: background jobs

### Why
Slow work (SMS, email, reports) shouldn't make the user wait.
The API saves the data, drops a **ticket** in Redis and answers at once. The **worker** (a separate program) does the slow job.

### Flow
```
   TERMINAL 1: API                        REDIS db 1 (queue)            TERMINAL 2: WORKER
   ───────────────                        ──────────────────            ──────────────────
                                                                        waiting for tickets 👀
POST /drivers {"name":"yyy"}
INSERT into MySQL ✅
send_welcome_message.delay(57) ─────────▶  🎫 send_welcome_message(57)
return 201 ⚡ (user doesn't wait)                  │
                                                  └───────────────────▶ received
                                                                        sleep 3 s (slow SMS)
                                                                        read driver 57 from MySQL
                                                                        📱 print SMS
                                                                        UPDATE welcome_sent_at ✅
                                                                        clear cache
                              REDIS db 2 (results) ◀─────────────────── succeeded
                                                                        waiting again 👀
```
- Worker stopped? Tickets wait in Redis. Start the worker and it does them all. Nothing is lost.
- `task(57)` runs **now** and the API waits. `task.delay(57)` only queues it.

### `app/celery_app.py`
```python
from celery import Celery

celery = Celery(                                 # "-A app.celery_app" looks for this name
    "mini_dms",
    broker="redis://localhost:6379/1",           # queue
    backend="redis://localhost:6379/2",          # results
    include=["app.tasks"],                       # file app/tasks.py
)
```

### `app/tasks.py`
```python
import time
from datetime import datetime

from app.cache import clear_drivers_list_cache
from app.celery_app import celery
from app.database import SessionLocal
from app.models import Drivers


@celery.task(name="send_welcome_message")
def send_welcome_message(driver_id: int):        # pass the id, not the object
    time.sleep(3)
    db = SessionLocal()                          # own session (Depends only works in routes)
    try:
        driver = db.get(Drivers, driver_id)
        if driver is None:
            return f"driver {driver_id} not found"
        message = f"Welcome to Mini-DMS, {driver.name}! 🚐"
        print(f"📱 SMS to {driver.phone or 'no phone'}: {message}")
        driver.welcome_sent_at = datetime.now()
        db.commit()
        clear_drivers_list_cache()
        return message
    finally:
        db.close()
```

### In `create_driver` (after `db.commit()` + `db.refresh(driver)`)
```python
send_welcome_message.delay(driver.id)
```

### Check it
| Where | How | What you see |
|---|---|---|
| Terminal 2 | look at the log | `received` → `📱 SMS ...` → `COMMIT` → `succeeded` |
| API | `GET /drivers/{id}` | `welcome_sent_at`: `null` → time (after ~3 s) |
| MySQL | `SELECT id, name, welcome_sent_at FROM Drivers;` | the time is filled |
| Redis queue | `redis-cli -n 1 llen celery` | waiting tickets (0 = all done) |
| Redis results | `redis-cli -n 2 keys "*"` | `celery-task-meta-<task id>` |
| One result | `redis-cli -n 2 get "celery-task-meta-<task id>"` | `{"status": "SUCCESS", "result": "..."}` |

### Redis databases (`-n` = number, default is 0)
| db | Used by | Keys |
|---|---|---|
| 0 | cache | `mini_dms:drivers:list:...` |
| 1 | Celery queue | `celery` (+ `_kombu...` internal) |
| 2 | Celery results | `celery-task-meta-...` |

`redis-cli keys "*"` only shows db 0, so the queue looks empty there. Use `-n 1`.

### Experiment
Stop worker → POST a driver → `redis-cli -n 1 llen celery` = 1 → start worker → it runs at once → `llen` = 0.

### Rules
- pass **ids** to `.delay()`, not objects
- call `.delay()` **after** `db.commit()`
- task opens its own `SessionLocal()` and closes it
- task changes data → `db.commit()` + clear cache
- restart the worker after editing `tasks.py`

---

## 8. 🧪 Tests (pytest)

### Rule
Tests never touch the real MySQL, Redis or Celery. They use fakes:

| Real | In tests | How |
|---|---|---|
| MySQL | SQLite in memory (fresh per test) | `app.dependency_overrides[get_db]` |
| Redis | `FakeRedis` (a dict) | `monkeypatch.setattr(...)` |
| `task.delay()` | `FakeTask` (records calls) | `monkeypatch.setattr(...)` |

### Files
```
tests/
├── __init__.py          (empty)
├── conftest.py          fixtures: db_session, fake_redis, fake_task, client (loaded automatically)
├── test_drivers.py      API tests via TestClient
└── test_tasks.py        Celery task called directly (no worker, no .delay)
```

### Setup (once)
```bash
poetry add --group dev pytest httpx2       # httpx2 is needed by FastAPI's TestClient
```

### Run
```bash
poetry run pytest -q          # short
poetry run pytest -v          # each test name
poetry run pytest -k cache    # only tests with "cache" in the name
poetry run pytest -x          # stop at first failure
poetry run pytest -s          # show print()
```

### Writing a test
```python
def test_something(client):                     # ask for fixtures by name
    response = client.post("/drivers", json={"name": "Sam"})
    assert response.status_code == 201
    assert response.json()["name"] == "Sam"
```
- file and function names must start with `test_`
- fixtures live in `conftest.py`; a test gets one by putting its name in the arguments
- run tests after every change

---

## 9. ➕ Recipes

**Add a column**
1. `models.py`: new `Column(...)` → save
2. `alembic revision --autogenerate -m "..."` → read → `alembic upgrade head`
3. `schemas.py`: add the field (Create / Update / Response as needed)

**Add a new table** (e.g. Vans)
1. `models.py`: `class Vans(Base)`
2. `schemas.py`: VanCreate / VanUpdate / VanResponse
3. `app/routers/vans.py` + `app.include_router(vans.router)` in `main.py`
4. Alembic: autogenerate → read → upgrade

**Add a background task**
1. `tasks.py`: new `@celery.task` function (takes ids)
2. Route: `my_task.delay(obj.id)` after commit
3. Restart the worker

---

## 10. 🆘 Troubleshooting

| Problem | Fix |
|---|---|
| `ImportError ... Did you mean 'FastAPI'?` | names are case-sensitive |
| wavy lines under imports in VS Code | select the Poetry interpreter |
| `mysql>` shows `->` | missing `;` → type `;` (or `\c` to cancel) |
| `ERROR 1046 No database selected` | `USE mini_dms;` |
| `Table 'mini_dms.Drivers' doesn't exist` | `poetry run alembic upgrade head` |
| autogenerate detects nothing | `models.py` not saved |
| `{"name": null}` → 500 | `model_dump(exclude_unset=True, exclude_none=True)` |
| new driver missing from the list | cache not cleared after `db.commit()` |
| `datetime is not JSON serializable` | `.model_dump(mode="json")` |
| `redis ... ConnectionError` | `sudo systemctl start redis-server` |
| `Module 'app.celery_app' has no attribute 'celery'` | file not saved / no `celery = Celery(...)` |
| `No module named 'app.tasks'` | `tasks.py` must be in `app/` (not `app/app/`) |
| `No module named 'packaging'` | `poetry add packaging` |
| task never runs | worker not running, or restart it after code changes |
| Redis looks empty after `.delay()` | look in db 1: `redis-cli -n 1 llen celery` |
| `ROLLBACK` in worker log | normal: session closed without changes |
| `TestClient ... requires the httpx2 package` | `poetry add --group dev httpx2` |
| long traceback | read the **last line** first |
