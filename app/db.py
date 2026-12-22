import os
from pathlib import Path
from threading import Lock

from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool


def database_url():
    return os.environ.get("DATABASE_URL") or "sqlite+pysqlite:///:memory:"


demo_mode = not os.environ.get("DATABASE_URL")
if demo_mode:
    # No PostgreSQL server or database file is required in demo mode.
    # Reuse one in-memory connection for all requests in this process.
    engine = create_engine(
        database_url(),
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
else:
    engine = create_engine(database_url(), pool_pre_ping=True)

_demo_lock = Lock()
_demo_ready = False


def _prepare_demo():
    global _demo_ready
    if _demo_ready:
        return

    from alembic import command
    from alembic.config import Config

    # Use exactly the same schema and seeded map as PostgreSQL.
    root = Path(__file__).resolve().parent.parent
    config = Config(str(root / "alembic.ini"))
    config.set_main_option("script_location", str(root / "migrations"))
    command.upgrade(config, "head")
    _demo_ready = True


def session():
    if demo_mode:
        # A single SQLite connection must not run concurrent transactions.
        with _demo_lock:
            _prepare_demo()
            with Session(engine) as db:
                yield db
    else:
        with Session(engine) as db:
            yield db
