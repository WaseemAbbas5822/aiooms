import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv()

# next to this file, not "./", so the data is the same whichever folder the server is started from
DEFAULT_URL = f"sqlite:///{(Path(__file__).parent / 'aiooms.db').as_posix()}"
URL = os.getenv("DATABASE_URL", DEFAULT_URL)

# Supabase/Render give postgres:// or postgresql://; SQLAlchemy needs the driver name.
for old in ("postgres://", "postgresql://"):
    if URL.startswith(old):
        URL = "postgresql+psycopg://" + URL[len(old):]

engine = create_engine(
    URL,
    connect_args={"check_same_thread": False} if URL.startswith("sqlite") else {},
    pool_pre_ping=True,
)
SessionLocal = sessionmaker(bind=engine, autoflush=False)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()