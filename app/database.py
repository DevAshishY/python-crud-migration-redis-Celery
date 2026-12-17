# ── Piece 1: imports ─────────────────────────────────────────
from sqlalchemy import create_engine  # tool to make the connection to the database
from sqlalchemy.orm import DeclarativeBase, sessionmaker  # tools to make tables (Base) and sessions

# ── Piece 2: where is the database + connect ─────────────────
DATABASE_URL = "mysql+pymysql://mini_user:mini_pass_123@localhost:3306/mini_dms"  # new: MySQL server
engine = create_engine(  # make the connection (only ONCE for the whole app)
    DATABASE_URL,  # use the address above
    # connect_args={"check_same_thread": False},        # SQLite rule: let many requests use the same file
    echo=True,  # show every SQL query in the terminal (good for learning)
)
# ── Piece 3: session maker + parent class for tables ─────────
SessionLocal = sessionmaker(  # a "factory" that makes a new session when we ask
    bind=engine,  # sessions use our connection above
    autoflush=False,  # don't send changes to DB by itself, wait for us
    autocommit=False,  # don't save by itself, we call db.commit() ourselves
)


class Base(DeclarativeBase):  # parent class: every table (like Drivers) will extend this
    pass  # nothing inside, it just needs to exist


# ── Piece 4: give each request its own session ───────────────
def get_db():  # FastAPI calls this for every request that needs the DB
    db = SessionLocal()  # open a new session (like opening a new tab to the DB)
    try:
        yield db  # give the session to the route; the route runs here
    finally:
        db.close()  # always close the session after, even if there was an error
