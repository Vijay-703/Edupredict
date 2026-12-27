import os

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from ml.data_processing import ROOT

URL = os.getenv("DATABASE_URL", f"sqlite:///{ROOT / 'edupredict.db'}")
engine = create_engine(URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(engine)


@event.listens_for(engine, "connect")
def enable_foreign_keys(connection, _):
    connection.execute("PRAGMA foreign_keys=ON")


class Base(DeclarativeBase):
    pass


def get_db():
    with SessionLocal() as db:
        yield db
