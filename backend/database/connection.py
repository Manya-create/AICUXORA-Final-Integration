
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


# ---------------------------------------
# DATABASE LOCATION
# ---------------------------------------

BACKEND_DIR = Path(__file__).resolve().parent.parent

DATABASE_FILE = BACKEND_DIR / "aicuxora.db"

DATABASE_URL = f"sqlite:///{DATABASE_FILE.as_posix()}"


# ---------------------------------------
# DATABASE ENGINE
# ---------------------------------------

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False
)


# ---------------------------------------
# BASE CLASS FOR DATABASE MODELS
# ---------------------------------------

class Base(DeclarativeBase):
    pass


# ---------------------------------------
# DATABASE SESSION
# ---------------------------------------

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False
)


# ---------------------------------------
# DATABASE SESSION DEPENDENCY
# ---------------------------------------

def get_db():
    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()


# ---------------------------------------
# CREATE DATABASE TABLES
# ---------------------------------------

def create_database_tables():
    Base.metadata.create_all(bind=engine)
