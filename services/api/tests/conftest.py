"""
Pytest configuration and shared fixtures for NyayaGraph tests.
"""

import os
import tempfile
from pathlib import Path
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from alembic.config import Config
from alembic import command
from app.db.session import Base
from app.db.models import install_append_only_triggers


@pytest.fixture(scope="function")
def db_session():
    """Provides a fresh isolated test database for each test function."""
    with tempfile.NamedTemporaryFile(suffix=".db") as tmp:
        test_db_url = f"sqlite:///{tmp.name}"
        test_engine = create_engine(test_db_url, connect_args={"check_same_thread": False})
        
        # Run migrations using alembic
        alembic_cfg = Config(str(Path(__file__).parent.parent / "alembic.ini"))
        alembic_cfg.set_main_option("sqlalchemy.url", test_db_url)
        alembic_cfg.set_main_option("script_location", str(Path(__file__).parent.parent / "migrations"))
        command.upgrade(alembic_cfg, "head")

        TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()
