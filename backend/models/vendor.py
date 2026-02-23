"""Vendors with W-9 and 1099-related fields."""
from datetime import date, datetime
from typing import Optional

from sqlalchemy import Date, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.database import Base


class Vendor(Base):
    __tablename__ = "vendors"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    ein: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    w9_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    w9_address: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    w9_city: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    w9_state: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    w9_zip: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    w9_signed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    default_1099: Mapped[bool] = mapped_column(default=False, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    active: Mapped[bool] = mapped_column(default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow
    )
