import os

from sqlalchemy import create_engine, event, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "..", "data")
os.makedirs(DATA_DIR, exist_ok=True)

_default_path = os.path.abspath(os.path.join(DATA_DIR, "platform.db")).replace("\\", "/")
_default_url = f"sqlite:///{_default_path}"

_env_url = os.getenv("DATABASE_URL")
if _env_url and _env_url.startswith("sqlite:///./"):
    project_root = os.path.abspath(os.path.join(BASE_DIR, ".."))
    rel = _env_url.replace("sqlite:///./", "")
    resolved = os.path.abspath(os.path.join(project_root, rel)).replace("\\", "/")
    SQLALCHEMY_DATABASE_URL = f"sqlite:///{resolved}"
elif _env_url:
    SQLALCHEMY_DATABASE_URL = _env_url.replace("\\", "/")
else:
    SQLALCHEMY_DATABASE_URL = _default_url

connect_args = {"check_same_thread": False} if SQLALCHEMY_DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


@event.listens_for(engine, "connect")
def _set_sqlite_pragma(dbapi_connection, _connection_record):
    if SQLALCHEMY_DATABASE_URL.startswith("sqlite"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.close()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    from backend import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    with engine.connect() as conn:
        conn.execute(text("PRAGMA journal_mode=WAL"))
        conn.commit()
