from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Policy(Base):
    __tablename__ = "policies"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(30))  # Health, Life, Motor, Home, Travel
    description: Mapped[str] = mapped_column(Text, default="")
    coverage_amount: Mapped[float] = mapped_column(Float)  # default sum insured
    premium: Mapped[float] = mapped_column(Float)  # base yearly premium before loadings and GST
    duration_months: Mapped[int] = mapped_column(Integer, default=12)
    covered: Mapped[list] = mapped_column(JSON, default=list)  # "What's covered" bullet points
    exclusions: Mapped[list] = mapped_column(JSON, default=list)  # "What's not covered"
    min_age: Mapped[int] = mapped_column(Integer, default=18)
    max_age: Mapped[int] = mapped_column(Integer, default=65)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
