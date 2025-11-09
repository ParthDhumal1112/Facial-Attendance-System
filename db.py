# utils/db.py
from contextlib import contextmanager
from typing import Optional
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
import os

_engine = None
_SessionLocal = None

class Base(DeclarativeBase):
    pass

def init_engine(db_url: str, echo: bool = False):
    global _engine, _SessionLocal
    _engine = create_engine(db_url, echo=echo, pool_pre_ping=True, future=True)
    _SessionLocal = sessionmaker(bind=_engine, autoflush=False, autocommit=False, future=True)
    return _engine

@contextmanager
def get_session():
    if _SessionLocal is None:
        raise RuntimeError("DB not initialized. Call init_engine() first.")
    session = _SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
