"""
Database Engine & Session Management for MedViTV2 Clinical System.
Provides thread-safe scoped sessions, SQLite foreign key and WAL pragma enforcement,
and test session factories.
"""

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session
from backend.database.config import DATABASE_URL, DB_ENGINE_CONFIG, IS_SQLITE, SQLITE_PRAGMAS
from backend.database.models import Base

# Create Main SQLAlchemy Engine
engine = create_engine(
    DATABASE_URL,
    **DB_ENGINE_CONFIG
)

# Apply SQLite Pragmas on Connection
if IS_SQLITE:
    @event.listens_for(engine, "connect")
    def set_sqlite_pragmas(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        for pragma_key, pragma_val in SQLITE_PRAGMAS.items():
            cursor.execute(f"PRAGMA {pragma_key}={pragma_val};")
        cursor.close()

# Session Factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db(target_engine=None):
    """
    Initializes all database tables defined in SQLAlchemy Base.
    Safe and repeatable: does not overwrite existing data.
    """
    eng = target_engine or engine
    Base.metadata.create_all(bind=eng)


def reset_db(target_engine=None):
    """
    Drops and recreates all database tables.
    Used strictly in isolated test fixture setups.
    """
    eng = target_engine or engine
    Base.metadata.drop_all(bind=eng)
    Base.metadata.create_all(bind=eng)


from contextlib import contextmanager


def get_db():
    """
    FastAPI / Service Dependency for obtaining a database session.
    Automatically closes session after request context completes.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def get_db_context():
    """
    Context manager for obtaining a database session in non-FastAPI services and test blocks.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()



def create_test_session(db_url: str = "sqlite:///:memory:") -> tuple:
    """
    Creates an isolated in-memory or file-backed test database engine and session factory.
    """
    test_connect_args = {"check_same_thread": False} if db_url.startswith("sqlite") else {}
    test_engine = create_engine(db_url, connect_args=test_connect_args, echo=False)
    
    if db_url.startswith("sqlite"):
        @event.listens_for(test_engine, "connect")
        def set_test_pragmas(dbapi_conn, record):
            cur = dbapi_conn.cursor()
            cur.execute("PRAGMA foreign_keys=ON;")
            cur.close()

    init_db(test_engine)
    TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    return test_engine, TestSessionLocal
