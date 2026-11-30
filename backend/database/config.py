"""
Database Configuration & Environment Settings for MedViTV2 Clinical System.
Provides local-first SQLite defaults with full PostgreSQL portability.
"""

import os
from pathlib import Path

# Base workspace directory
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Database Connection URL
# Default: SQLite file inside workspace root
DEFAULT_DB_PATH = BASE_DIR / "medvit_clinical.db"
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DEFAULT_DB_PATH.as_posix()}")

# Test Database URL (isolated SQLite file or in-memory)
TEST_DB_PATH = BASE_DIR / "medvit_test.db"
TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", f"sqlite:///{TEST_DB_PATH.as_posix()}")

# SQLite Specific Engine Parameters
SQLITE_PRAGMAS = {
    "foreign_keys": "ON",      # Enforce foreign key constraints
    "journal_mode": "WAL",     # Write-Ahead Logging for high concurrency
    "synchronous": "NORMAL",   # Safe and fast synchronous writes
    "busy_timeout": 5000       # 5-second lock timeout
}

# SQLAlchemy Pool Settings
IS_SQLITE = DATABASE_URL.startswith("sqlite")

DB_ENGINE_CONFIG = {
    "echo": os.getenv("DB_ECHO", "False").lower() in ("true", "1", "yes"),
}

if IS_SQLITE:
    DB_ENGINE_CONFIG["connect_args"] = {"check_same_thread": False}
else:
    # PostgreSQL Connection Pooling Config
    DB_ENGINE_CONFIG["pool_size"] = int(os.getenv("DB_POOL_SIZE", "10"))
    DB_ENGINE_CONFIG["max_overflow"] = int(os.getenv("DB_MAX_OVERFLOW", "20"))
    DB_ENGINE_CONFIG["pool_timeout"] = int(os.getenv("DB_POOL_TIMEOUT", "30"))
    DB_ENGINE_CONFIG["pool_recycle"] = int(os.getenv("DB_POOL_RECYCLE", "1800"))
