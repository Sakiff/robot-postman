import os

from sqlalchemy import create_engine
from sqlalchemy.orm import Session


def database_url():
    return os.environ["DATABASE_URL"]


engine = create_engine(database_url(), pool_pre_ping=True)


def session():
    with Session(engine) as db:
        yield db
