from collections.abc import Iterator
from pathlib import Path

from fastapi import Request
from sqlalchemy import URL, create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    """Base class for future SQLAlchemy models."""


class Database:
    def __init__(self, path: Path) -> None:
        self.engine = create_engine(URL.create("sqlite+pysqlite", database=str(path)))
        self.sessions = sessionmaker(bind=self.engine)

        @event.listens_for(self.engine, "connect")
        def enable_foreign_keys(connection, _record) -> None:
            cursor = connection.cursor()
            try:
                cursor.execute("PRAGMA foreign_keys=ON")
            finally:
                cursor.close()

    def check_connection(self) -> None:
        with self.engine.connect() as connection:
            connection.execute(text("SELECT 1")).scalar_one()

    def initialize_schema(self) -> dict:
        # Import the mappings before creating tables.
        from app.models import auth, knowledge  # noqa: F401
        from app.retrieval.index import rebuild_fts

        with self.engine.begin() as connection:
            connection.exec_driver_sql("BEGIN IMMEDIATE")
            Base.metadata.create_all(connection)
            columns = inspect(connection).get_columns("citations")
            if not any(column["name"] == "excerpt" for column in columns):
                connection.exec_driver_sql("ALTER TABLE citations ADD COLUMN excerpt TEXT")
            if not any(column["name"] == "details" for column in inspect(connection).get_columns("answers")):
                connection.exec_driver_sql("ALTER TABLE answers ADD COLUMN details JSON")
            if not any(column["name"] == "user_id" for column in inspect(connection).get_columns("research_threads")):
                connection.exec_driver_sql("ALTER TABLE research_threads ADD COLUMN user_id INTEGER REFERENCES users(id)")
            return rebuild_fts(connection)


def get_session(request: Request) -> Iterator[Session]:
    with request.app.state.database.sessions() as session:
        yield session
