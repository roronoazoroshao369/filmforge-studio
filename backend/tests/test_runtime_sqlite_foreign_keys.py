"""Verify FK enforcement on the real application engine over a migrated SQLite DB."""

import os
from pathlib import Path
import subprocess
import sys

import sqlalchemy as sa

BACKEND = Path(__file__).resolve().parents[1]

EXERCISE = """
import asyncio
import sqlite3
import sys

from sqlalchemy import insert, select, text
from sqlalchemy.exc import IntegrityError

from app.core.db import engine, async_session_maker
from app.models.studio import Project, Chapter
from app.services.studio.project_settings import remove_project


async def check_connections():
    # Holding both checkouts simultaneously forces two physical file-DB connections.
    async with engine.connect() as first, engine.connect() as second:
        for connection in (first, second):
            assert await connection.scalar(text("PRAGMA foreign_keys")) == 1
            assert await connection.scalar(text("SELECT now()")) is not None


async def exercise():
    try:
        if sys.argv[1] == "initial":
            async with engine.begin() as db:
                await db.execute(insert(Project), [
                    {"id": "keep", "name": "DEMO keep", "style": "真人都市"},
                    {"id": "remove", "name": "DEMO remove", "style": "真人都市"},
                ])
                await db.execute(insert(Chapter), [
                    {"id": "keep-chapter", "project_id": "keep", "index": 1, "title": "Keep"},
                    {"id": "remove-chapter", "project_id": "remove", "index": 1, "title": "Remove"},
                ])

        # The invalid insert must be rejected by SQLite itself, not API validation.
        # A valid write earlier in the same transaction must also roll back.
        try:
            async with engine.begin() as db:
                await db.execute(insert(Chapter).values(
                    id="rollback", project_id="keep", index=2, title="Rollback"))
                await db.execute(insert(Chapter).values(
                    id="orphan", project_id="absent", index=1, title="Orphan"))
                raise AssertionError("SQLite accepted a missing project FK")
        except IntegrityError as exc:
            assert exc.orig.sqlite_errorcode == sqlite3.SQLITE_CONSTRAINT_FOREIGNKEY, str(exc)

        await check_connections()
        await engine.dispose()
        await check_connections()

        async with engine.connect() as db:
            assert (await db.scalars(select(Chapter.id).order_by(Chapter.id))).all() == [
                "keep-chapter", "remove-chapter"]
            assert (await db.execute(text("PRAGMA foreign_key_check"))).all() == []

        if sys.argv[1] == "reopened":
            # Existing project service relies on ON DELETE CASCADE / passive_deletes.
            async with async_session_maker.begin() as db:
                await remove_project(db, "remove")
            async with engine.connect() as db:
                assert (await db.scalars(select(Project.id))).all() == ["keep"]
                assert (await db.scalars(select(Chapter.id))).all() == ["keep-chapter"]
                assert (await db.execute(text("PRAGMA foreign_key_check"))).all() == []
    finally:
        await engine.dispose()


asyncio.run(exercise())
"""


def test_migrated_runtime_enforces_foreign_keys_on_every_connection(tmp_path):
    """Real migrate/seed, DB-level rejection/rollback, pool recycle, reopen and cascade."""
    path = tmp_path / "runtime-fk.sqlite"
    env = {
        "HOME": str(tmp_path),
        "PATH": os.environ["PATH"],
        "DATABASE_URL": f"sqlite+aiosqlite:///{path}",
        "AWS_EC2_METADATA_DISABLED": "true",
        "PYTHONDONTWRITEBYTECODE": "1",
    }

    def run(*args):
        result = subprocess.run(
            [sys.executable, *args], cwd=BACKEND, env=env,
            capture_output=True, text=True, timeout=90, check=False,
        )
        assert result.returncode == 0, result.stdout + result.stderr

    for module in ("migrate_database", "seed_system_data"):
        run("-m", f"app.scripts.{module}")
    run("-c", EXERCISE, "initial")
    run("-c", EXERCISE, "reopened")

    engine = sa.create_engine(f"sqlite:///{path}")
    try:
        with engine.connect() as db:
            assert db.exec_driver_sql("SELECT id FROM chapters").scalars().all() == ["keep-chapter"]
            assert db.exec_driver_sql("PRAGMA foreign_key_check").all() == []
            assert db.exec_driver_sql("PRAGMA integrity_check").scalar_one() == "ok"
    finally:
        engine.dispose()
