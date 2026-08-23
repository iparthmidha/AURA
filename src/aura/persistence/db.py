"""SQLite database manager and session lifecycle for AURA."""

from contextlib import contextmanager
import logging
import os
from pathlib import Path
from typing import Generator, Optional
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from aura.persistence.models import Base

logger = logging.getLogger(__name__)


def get_default_db_path() -> Path:
    """Return default per-user database path in %LOCALAPPDATA%/AURA/aura.db."""
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        base_dir = Path(local_app_data) / "AURA"
    else:
        base_dir = Path.home() / ".aura"
    base_dir.mkdir(parents=True, exist_ok=True)
    return base_dir / "aura.db"


class DatabaseManager:
    """Manages SQLite engine connection and session lifecycle."""

    def __init__(self, db_path: Optional[str | Path] = None) -> None:
        if db_path is None:
            self._db_path = get_default_db_path()
        elif str(db_path) == ":memory:":
            self._db_path = Path(":memory:")
        else:
            self._db_path = Path(db_path)
            if self._db_path.parent:
                self._db_path.parent.mkdir(parents=True, exist_ok=True)

        if str(self._db_path) == ":memory:":
            self._db_url = "sqlite:///:memory:"
        else:
            self._db_url = f"sqlite:///{self._db_path.resolve()}"

        self._engine: Engine = create_engine(
            self._db_url,
            echo=False,
            connect_args={"check_same_thread": False},
        )
        self._sessionmaker = sessionmaker(
            bind=self._engine,
            autocommit=False,
            autoflush=False,
            expire_on_commit=False,
        )

        # Initialize schema tables
        self.init_schema()

    @property
    def db_path(self) -> Path:
        """Return the active database path."""
        return self._db_path

    @property
    def engine(self) -> Engine:
        """Return the underlying SQLAlchemy engine."""
        return self._engine

    def init_schema(self) -> None:
        """Create tables if they do not exist."""
        logger.info("[Database] Initializing schema for %s", self._db_url)
        Base.metadata.create_all(self._engine)

    @contextmanager
    def session(self) -> Generator[Session, None, None]:
        """Provide a transactional session scope."""
        sess: Session = self._sessionmaker()
        try:
            yield sess
            sess.commit()
        except Exception:
            sess.rollback()
            raise
        finally:
            sess.close()

    def close(self) -> None:
        """Dispose the underlying engine pool."""
        self._engine.dispose()
