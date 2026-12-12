"""
FileName : database.py
FileInfo : This file contains the database connection and
           initialization logic for the TMAS Academy Admin Bot.
"""

import asyncpg

from config import get_database_url

_pool = None


async def initialize_database(database_url: str | None = None) -> None:
    """Create the asyncpg connection pool and ensure tables and indexes exist."""
    global _pool

    dsn = database_url or get_database_url()
    _pool = await asyncpg.create_pool(dsn)

    async with _pool.acquire() as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                id SERIAL PRIMARY KEY,
                name TEXT NOT NULL,
                description TEXT,
                created_by BIGINT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id SERIAL PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT,
                assignee_id BIGINT NOT NULL,
                project_id INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'Not Started',
                priority TEXT NOT NULL DEFAULT 'Medium',
                deadline TEXT,
                estimated_hours REAL,
                created_by BIGINT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP,
                FOREIGN KEY (project_id) REFERENCES projects(id)
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS hour_entries (
                id SERIAL PRIMARY KEY,
                user_id BIGINT NOT NULL,
                task_id INTEGER,
                project_id INTEGER,
                hours REAL NOT NULL,
                description TEXT,
                date TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (task_id) REFERENCES tasks(id),
                FOREIGN KEY (project_id) REFERENCES projects(id)
            )
        """)

        await db.execute(
            "CREATE INDEX IF NOT EXISTS idx_tasks_assignee_id ON tasks (assignee_id)"
        )
        await db.execute(
            "CREATE INDEX IF NOT EXISTS idx_tasks_project_id ON tasks (project_id)"
        )
        await db.execute(
            "CREATE INDEX IF NOT EXISTS idx_hour_entries_user_id ON hour_entries (user_id)"
        )
        await db.execute(
            "CREATE INDEX IF NOT EXISTS idx_hour_entries_project_id ON hour_entries (project_id)"
        )


async def close_database() -> None:
    """Close the active connection pool if one is open."""
    global _pool

    if _pool is not None:
        await _pool.close()
        _pool = None


def get_pool():
    """Return the initialized database connection pool."""
    if _pool is None:
        raise RuntimeError("Database pool has not been initialized.")
    return _pool
