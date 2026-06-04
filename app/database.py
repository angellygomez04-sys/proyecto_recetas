"""
database.py — Configuración del motor SQLAlchemy y sesión de base de datos.
"""
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

from app.config import get_settings

Base = declarative_base()

settings = get_settings()

engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


def get_db():
    """
    Generador de sesión de base de datos.
    Se usa como dependencia inyectable en FastAPI.
    Garantiza que la sesión se cierre al finalizar la request.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
