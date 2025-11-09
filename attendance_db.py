# utils/attendance_db.py
from __future__ import annotations
from typing import Optional
from datetime import date, datetime
from sqlalchemy import select, and_
from utils.db import init_engine, get_session, Base
from utils.models import Attendance

_db_enabled = False

def init_db(url: str, echo: bool = False, create_tables: bool = True):
    global _db_enabled
    if not url:
        _db_enabled = False
        return False
    engine = init_engine(url, echo=echo)
    if create_tables:
        Base.metadata.create_all(bind=engine)
    _db_enabled = True
    return True

def is_db_enabled() -> bool:
    return _db_enabled

def mark_attendance_db(name: str, distance: float, session_id: str, allow_duplicates: bool = False, dedupe_scope: str = "session"):
    """
    dedupe_scope:
      - 'day'     : one entry per person per day
      - 'session' : one entry per person per session (default, like your CSV logic)
    """
    if not _db_enabled:
        raise RuntimeError("DB not initialized")

    today = date.today()
    with get_session() as s:
        if not allow_duplicates:
            if dedupe_scope == "day":
                exists = s.scalar(
                    select(Attendance.id).where(
                        and_(Attendance.name == name, Attendance.date == today)
                    ).limit(1)
                )
                if exists:
                    return
            elif dedupe_scope == "session":
                exists = s.scalar(
                    select(Attendance.id).where(
                        and_(Attendance.name == name, Attendance.date == today, Attendance.session == session_id)
                    ).limit(1)
                )
                if exists:
                    return

        row = Attendance(
            name=name,
            distance=float(distance),
            session=session_id,
            date=today,
            time=datetime.now(),
        )
        s.add(row)
