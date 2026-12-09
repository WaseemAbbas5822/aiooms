import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# next to this file, not "./", so the data is the same whichever folder the server is started from
DEFAULT_URL = f"sqlite:///{(Path(__file__).parent / 'aiooms.db').as_posix()}"
engine = create_engine(os.getenv("DATABASE_URL", DEFAULT_URL), connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
