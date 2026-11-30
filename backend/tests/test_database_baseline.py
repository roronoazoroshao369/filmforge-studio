"""Verify the new database entrypoints against a disposable empty database."""

from datetime import UTC, datetime
import os
from pathlib import Path
import subprocess
import sys

import sqlalchemy as sa
from alembic.config import Config
from alembic.script import ScriptDirectory


BACKEND = Path(__file__).resolve().parents[1]


def test_initial_revision_is_a_frozen_root():
    scripts = ScriptDirectory.from_config(Config(str(BACKEND / "alembic.ini")))
    assert scripts.get_bases() == ["68e14fd0c209"]
    assert len(scripts.get_heads()) == 1


def test_empty_database_is_migrated_and_seeded_without_replacing_user_data(tmp_path):
    path = tmp_path / "baseline.sqlite"
    env = {**os.environ, "DATABASE_URL": f"sqlite+aiosqlite:///{path}"}

    def run(module, *, success=True):
        result = subprocess.run(
            [sys.executable, "-m", f"app.scripts.{module}"],
            cwd=BACKEND, env=env, check=False, capture_output=True, text=True,
        )
        assert (result.returncode == 0) == success, result.stderr
        return result.stderr

    engine = sa.create_engine(f"sqlite:///{path}")
    try:
        with engine.begin() as connection:
            connection.exec_driver_sql("CREATE TABLE manually_created (id INTEGER PRIMARY KEY)")
        assert "non-empty but has no Alembic version" in run("migrate_database", success=False)
        with engine.begin() as connection:
            assert sa.inspect(connection).get_table_names() == ["manually_created"]
            connection.exec_driver_sql("CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL PRIMARY KEY)")
        assert "non-empty but has no Alembic version" in run("migrate_database", success=False)
        with engine.begin() as connection:
            assert sa.inspect(connection).get_table_names() == ["alembic_version", "manually_created"]
            connection.exec_driver_sql("DROP TABLE manually_created")
            connection.exec_driver_sql("DROP TABLE alembic_version")

        run("migrate_database")
        run("seed_system_data")
        with engine.begin() as connection:
            assert "directing_chapter_transitions" not in sa.inspect(connection).get_table_names()
            assert connection.exec_driver_sql(
                "SELECT id, api_timeout, log_level FROM model_settings"
            ).all() == [(1, 30, "info")]
            connection.exec_driver_sql("UPDATE model_settings SET api_timeout = 45 WHERE id = 1")
            connection.exec_driver_sql(
                "INSERT INTO prompt_templates "
                "(id, name, category, preview, content, variables, variable_defaults, created_at, updated_at, is_system, is_default, version) "
                "VALUES ('user-template', 'User template', 'actor_image', '', 'Custom content', '[]', '{}', "
                "CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, 0, 0, 1)"
            )

        run("migrate_database")
        run("seed_system_data")
        with engine.begin() as connection:
            assert connection.exec_driver_sql(
                "SELECT id, api_timeout, log_level FROM model_settings"
            ).all() == [(1, 45, "info")]
            assert connection.exec_driver_sql(
                "SELECT id FROM prompt_templates WHERE is_system ORDER BY id"
            ).scalars().all() == [
                "system_actor_image", "system_character_image", "system_costume_image", "system_prop_image",
            ]
            assert connection.exec_driver_sql(
                "SELECT content FROM prompt_templates WHERE id = 'user-template'"
            ).scalar_one() == "Custom content"
    finally:
        engine.dispose()


def test_reseed_preserves_system_template_selection_and_version(tmp_path):
    path = tmp_path / "prompts.db"
    env = {**os.environ, "DATABASE_URL": f"sqlite+aiosqlite:///{path}"}

    def run(module):
        subprocess.run([sys.executable, "-m", f"app.scripts.{module}"], cwd=BACKEND, env=env, check=True)

    run("migrate_database")
    run("seed_system_data")
    engine = sa.create_engine(f"sqlite:///{path}")
    try:
        with engine.begin() as db:
            db.exec_driver_sql("UPDATE prompt_templates SET is_default=0, version=3 WHERE id='system_actor_image'")
        run("seed_system_data")
        with engine.connect() as db:
            assert db.exec_driver_sql(
                "SELECT is_default, version FROM prompt_templates WHERE id='system_actor_image'"
            ).one() == (0, 3)
    finally:
        engine.dispose()


def test_migrated_sqlite_supports_real_studio_writes_and_reopen(tmp_path):
    """Use the real application engine, not metadata.create_all or a dependency override."""
    path = tmp_path / "studio.sqlite"
    env = {**os.environ, "DATABASE_URL": f"sqlite+aiosqlite:///{path}"}
    for module in ("migrate_database", "seed_system_data"):
        subprocess.run([sys.executable, "-m", f"app.scripts.{module}"],
                       cwd=BACKEND, env=env, check=True, capture_output=True, text=True)

    script = """
import asyncio
from fastapi.testclient import TestClient
from app.main import app
from app.core.db import close_db

with TestClient(app) as client:
    project = client.post('/api/v1/studio/projects', json={
        'id': 'runtime-project', 'name': 'DEMO migrated project', 'style': '真人都市',
    })
    assert project.status_code == 201, project.text
    chapter = client.post('/api/v1/studio/chapters', json={
        'id': 'runtime-chapter', 'project_id': 'runtime-project',
        'index': 1, 'title': 'DEMO chapter', 'raw_text': 'A lantern glows.',
    })
    assert chapter.status_code == 201, chapter.text
    assert client.get('/api/v1/studio/chapters/runtime-chapter').json()['data']['raw_text'] == 'A lantern glows.'
asyncio.run(close_db())
"""
    started = datetime.now(UTC).replace(microsecond=0)
    result = subprocess.run([sys.executable, "-c", script], cwd=BACKEND, env=env,
                            capture_output=True, text=True, timeout=60, check=False)
    assert result.returncode == 0, result.stdout + result.stderr
    # Reopen the migrated database in another process, preserving the first project.
    reopened = """
from fastapi.testclient import TestClient
from app.main import app
with TestClient(app) as client:
    assert client.get('/api/v1/studio/projects/runtime-project').json()['data']['name'] == 'DEMO migrated project'
    response = client.post('/api/v1/studio/projects', json={
        'id': 'runtime-project-2', 'name': 'DEMO reopened project', 'style': '真人都市',
    })
    assert response.status_code == 201, response.text
"""
    result = subprocess.run([sys.executable, "-c", reopened], cwd=BACKEND, env=env,
                            capture_output=True, text=True, timeout=60, check=False)
    assert result.returncode == 0, result.stdout + result.stderr

    engine = sa.create_engine(f"sqlite:///{path}")
    try:
        with engine.connect() as db:
            rows = db.exec_driver_sql("SELECT id, created_at, updated_at FROM projects ORDER BY id").all()
            assert [row[0] for row in rows] == ["runtime-project", "runtime-project-2"]
            for _, created, updated in rows:
                assert started <= datetime.fromisoformat(created).replace(tzinfo=UTC) <= datetime.now(UTC)
                assert started <= datetime.fromisoformat(updated).replace(tzinfo=UTC) <= datetime.now(UTC)
            assert db.exec_driver_sql("PRAGMA integrity_check").scalar_one() == "ok"
            assert db.exec_driver_sql("PRAGMA foreign_key_check").all() == []
    finally:
        engine.dispose()
