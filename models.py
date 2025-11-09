# utils/models.py
from sqlalchemy import String, Float, Date, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column
from utils.db import Base
import datetime as dt

class Attendance(Base):
    __tablename__ = "attendance"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    # normalized fields
    date: Mapped[dt.date] = mapped_column(Date, default=lambda: dt.date.today(), index=True)
    time: Mapped[dt.datetime] = mapped_column(DateTime, default=func.now())
    name: Mapped[str] = mapped_column(String(120), index=True)
    distance: Mapped[float] = mapped_column(Float)
    session: Mapped[str] = mapped_column(String(64), index=True)
