import sys
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from database.config import DATABASE_URL, SQLITE_FALLBACK_URL

# Base class for SQLAlchemy ORM models
Base = declarative_base()

def get_engine():
    """
    Attempts to connect to PostgreSQL. If PostgreSQL is not available,
    falls back to SQLite for local development compatibility.
    """
    try:
        engine = create_engine(DATABASE_URL, pool_pre_ping=True)
        # Test connection
        connection = engine.connect()
        connection.close()
        print(f"[DATABASE] Successfully connected to PostgreSQL at {DATABASE_URL}")
        return engine
    except Exception as e:
        print(f"[DATABASE] PostgreSQL connection failed ({e}). Falling back to SQLite: {SQLITE_FALLBACK_URL}")
        engine = create_engine(
            SQLITE_FALLBACK_URL,
            connect_args={"check_same_thread": False}
        )
        return engine

engine = get_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    """FastAPI Dependency for database sessions."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
