import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session
from app.infrastructure.db.models import Base
from typing import Generator

@pytest.fixture(scope="function")
def db_session() -> Generator[Session, None, None]:
    """
    Yields a clean SQLite in-memory DB session for each test.
    - scope="function" → fresh DB per test function (total isolation)
    - Base.metadata.create_all → creates all your ORM tables
    - Rolls back on teardown so nothing leaks between tests
    """
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )

    # Enable foreign key enforcement in SQLite (off by default)
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    # Create all tables defined in your ORM models
    Base.metadata.create_all(engine)

    TestSession = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    session = TestSession()

    yield session  # test runs here

    session.close()
    Base.metadata.drop_all(engine)  # clean slate after each test