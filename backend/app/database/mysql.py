import logging
from urllib.parse import quote_plus
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from app.config import settings
from app.database.models import Base

logger = logging.getLogger("facilityops.database")

engine = None
SessionLocal = None
active_db_type = "UNKNOWN"
db_status_detail = ""


def _build_mysql_url(include_database: bool = True) -> str:
    user = quote_plus(settings.MYSQL_USER or "root")
    password = quote_plus(settings.MYSQL_PASSWORD or "")
    auth = f"{user}:{password}" if password else user
    base = f"mysql+pymysql://{auth}@{settings.MYSQL_HOST}:{settings.MYSQL_PORT}"
    if include_database:
        return f"{base}/{settings.MYSQL_DATABASE}"
    return base


def init_sql_database():
    """
    Initializes SQL database connection.
    - Attempts MySQL connection first (auto-creating the target database if missing).
    - In production mode (ENV=production), raises RuntimeError instead of falling back.
    - In development mode, falls back to local SQLite if MySQL is unreachable or auth fails.
    """
    global engine, SessionLocal, active_db_type, db_status_detail

    is_production = str(settings.ENV or "development").strip().lower() == "production"

    try:
        # Step 1: Connect to MySQL server & ensure target database exists
        server_engine = create_engine(
            _build_mysql_url(include_database=False),
            pool_pre_ping=True,
            connect_args={"connect_timeout": 3},
        )
        with server_engine.connect() as conn:
            conn.execute(
                text(
                    f"CREATE DATABASE IF NOT EXISTS `{settings.MYSQL_DATABASE}` "
                    "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                )
            )
            conn.commit()
        server_engine.dispose()

        # Step 2: Connect to the target MySQL database
        test_engine = create_engine(
            _build_mysql_url(include_database=True),
            pool_pre_ping=True,
            connect_args={"connect_timeout": 3},
        )
        with test_engine.connect() as conn:
            conn.execute(text("SELECT 1"))

        engine = test_engine
        active_db_type = "MySQL"
        db_status_detail = (
            f"Connected to MySQL ({settings.MYSQL_HOST}:{settings.MYSQL_PORT}/{settings.MYSQL_DATABASE})"
        )
        logger.info(f"[SQL ACTIVE: MySQL] {db_status_detail}")
    except Exception as e:
        if is_production:
            err_msg = (
                f"MySQL connection failed in PRODUCTION mode ({e}). "
                "Silent fallback to SQLite is disabled when ENV=production. "
                "Verify MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, and MYSQL_DATABASE."
            )
            logger.error(err_msg)
            raise RuntimeError(err_msg) from e

        logger.warning(
            f"MySQL connection failed ({e}). Falling back to local SQLite development database."
        )
        sqlite_url = f"sqlite:///{settings.SQLITE_DB_PATH}"
        engine = create_engine(sqlite_url, connect_args={"check_same_thread": False})
        active_db_type = "SQLite (Fallback)"
        db_status_detail = f"Using SQLite Fallback at {settings.SQLITE_DB_PATH} (MySQL unavailable)"
        logger.info(f"[SQL ACTIVE: SQLite Fallback] {db_status_detail}")

    # Create tables (preserves existing tables and records)
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return engine


def get_db_session() -> Session:
    """Helper returning a new DB session, initializing DB if necessary."""
    global SessionLocal
    if SessionLocal is None:
        init_sql_database()
    return SessionLocal()


def get_db():
    """FastAPI dependency for DB sessions."""
    db = get_db_session()
    try:
        yield db
    finally:
        db.close()


def get_db_status():
    return {
        "engine": active_db_type,
        "detail": db_status_detail,
        "host": settings.MYSQL_HOST if active_db_type == "MySQL" else "local",
        "port": settings.MYSQL_PORT if active_db_type == "MySQL" else None,
        "database": settings.MYSQL_DATABASE if active_db_type == "MySQL" else str(settings.SQLITE_DB_PATH),
        "is_production_mysql": active_db_type == "MySQL",
        "fallback_active": active_db_type != "MySQL",
    }


# Ensure initialization on import
init_sql_database()
