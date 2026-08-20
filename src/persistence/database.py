"""
database.py — Database Session & Transaction Manager
=====================================================
Manages SQLAlchemy engine initialization, session factory creation,
and transactional Unit of Work context managers.
"""

import os
from contextlib import contextmanager
from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from src.persistence.models import Base

DEFAULT_DB_URL = "sqlite:///d2f83cba-5740-461d-b7b3-ab26bb976d95.db"

def get_db_url() -> str:
    return os.getenv("DATABASE_URL", DEFAULT_DB_URL)

engine = create_engine(get_db_url(), echo=False, future=True)
SessionFactory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

def init_db(db_engine=None):
    """Create all tables in database if they do not exist."""
    target_engine = db_engine or engine
    Base.metadata.create_all(bind=target_engine)

@contextmanager
def transaction_scope(session: Session = None) -> Generator[Session, None, None]:
    """Provide a transactional scope around a series of operations."""
    managed = session is None
    sess = session or SessionFactory()
    try:
        yield sess
        if managed:
            sess.commit()
    except Exception:
        if managed:
            sess.rollback()
        raise
    finally:
        if managed:
            sess.close()
