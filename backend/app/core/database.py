"""Database connection. Every service uses get_db() to receive a session."""
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings

engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """Parent class for all database table models."""


def get_db():
    """FastAPI dependency: opens a DB session for one request and closes it afterwards."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
