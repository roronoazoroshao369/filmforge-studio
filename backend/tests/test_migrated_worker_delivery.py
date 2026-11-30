"""One synthetic fixed-record delivery using the migrated application database."""

import os
from pathlib import Path
import subprocess
import sys

import sqlalchemy as sa

BACKEND = Path(__file__).resolve().parents[1]


def test_migrated_worker_delivery(tmp_path):
    path = tmp_path / "worker.sqlite"
    env = {
        "HOME": str(tmp_path),
        "PATH": os.environ["PATH"],
        "DATABASE_URL": f"sqlite+aiosqlite:///{path}",
        "AWS_EC2_METADATA_DISABLED": "true",
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    for module in ("app.scripts.migrate_database", "app.scripts.seed_system_data",
                   "tests.test_migrated_worker_delivery"):
        result = subprocess.run([sys.executable, "-m", module], cwd=BACKEND, env=env,
                                capture_output=True, text=True, timeout=90, check=False)
        assert result.returncode == 0, result.stdout + result.stderr
    engine = sa.create_engine(f"sqlite:///{path}")
    try:
        with engine.connect() as db:
            assert db.exec_driver_sql("PRAGMA integrity_check").scalar_one() == "ok"
            assert db.exec_driver_sql("PRAGMA foreign_key_check").all() == []
            assert db.exec_driver_sql("SELECT count(*) FROM tasks WHERE status='succeeded'").scalar_one() == 1
            assert db.exec_driver_sql("SELECT count(*) FROM tasks WHERE status='failed'").scalar_one() == 1
            for table in ("task_outputs", "directing_takes", "directing_cut_take_references", "directing_active_cuts"):
                assert db.exec_driver_sql(f"SELECT count(*) FROM {table}").scalar_one() == 1
    finally:
        engine.dispose()


async def exercise():
    """Run real service admission, worker scheduling, persistence and cut confirmation."""
    import asyncio
    import base64
    import hashlib
    import json
    from unittest.mock import patch
    from uuid import NAMESPACE_URL, uuid5

    import httpx
    from botocore.exceptions import ClientError
    from app.config import settings
    from app.core import storage
    from app.core.db import async_session_maker as sessions, close_db
    from app.main import app
    from app.models.directing import ActiveCut, CutTakeReference, Take
    from app.models.studio import FileItem
    from app.models.task import Task, TaskOutput
    from app.services.directing.production import ProductionService
    from app.task_worker import TaskWorker
    from tests.directing.test_production import prepare
    from tests.directing.test_store import frozen
    from tests.test_database_baseline_business import data

    assert settings.database_url == os.environ["DATABASE_URL"]
    assert not settings.s3_access_key_id and not settings.s3_secret_access_key
    assert not settings.s3_endpoint_url and not settings.s3_bucket_name
    assert not app.dependency_overrides
    # Generated locally; actual probe_duration must inspect the downloaded bytes.
    video_path = Path(os.environ["HOME"]) / "take.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                    "color=c=red:s=320x180:r=25", "-t", "2", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(video_path)],
                   check=True, timeout=30)
    video = video_path.read_bytes()
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(video_path), "-f", "null", "-"],
                   check=True, timeout=30)
    image = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(video_path),
                                     "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "pipe:1"],
                                    timeout=30)
    objects = {"files/space.png": (image, "image/png", {})}
    uploads, calls = [], []

    async def head(*, key):
        if key not in objects:
            raise ClientError({"Error": {"Code": "NoSuchKey"}}, "HeadObject")
        content, mime, extra = objects[key]
        return storage.StoredFileInfo(key=key, url="unused", size=len(content), content_type=mime, extra=extra)

    async def upload(*, key, data, content_type, extra_args=None):
        assert key not in objects
        objects[key] = (data.read(), content_type, extra_args)
        uploads.append(key)

    async def download(*, key):
        return objects[key][0]

    def provider(request):
        assert request.url.host == "example.invalid"
        entry = (request.method, request.url.path)
        calls.append(entry)
        if entry == ("POST", "/v1/videos"):
            body = json.loads(request.content)
            assert body["prompt"] == execution_prompt
            assert base64.b64encode(image).decode() in request.content.decode()
            return httpx.Response(200, json={"id": "synthetic-ok" if calls.count(entry) == 1 else "synthetic-fail"})
        if entry == ("GET", "/v1/videos/synthetic-ok"):
            return httpx.Response(200, json={"status": "completed"})
        if entry == ("GET", "/v1/videos/synthetic-ok/content"):
            return httpx.Response(200, content=video, headers={"content-type": "video/mp4"})
        assert entry == ("GET", "/v1/videos/synthetic-fail"), entry
        return httpx.Response(200, json={"status": "failed"})

    async def settle(worker, client, task_id, expected):
        for _ in range(12):
            await worker.tick()
            await asyncio.gather(*list(worker.jobs.values()))
            result = await data(client.get(f"/api/v1/film/tasks/{task_id}/result"))
            if result["status"] in {"succeeded", "failed", "cancelled"}:
                assert result["status"] == expected, result
                return result
            await asyncio.sleep(.1)
        raise AssertionError("worker did not settle task")

    try:
        async with app.router.lifespan_context(app), httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            await data(client.post("/api/v1/studio/projects", json={
                "id": "p1", "name": "DEMO worker", "style": "真人都市",
            }), 201)
            await data(client.post("/api/v1/studio/chapters", json={
                "id": "ch1", "project_id": "p1", "index": 1, "title": "DEMO", "raw_text": "兄弟在店中交谈",
            }), 201)
            async with sessions.begin() as db:
                db.add(FileItem(id="image1", name="synthetic reference", type="image",
                                storage_key="files/space.png", content_type="image/png"))
                await db.flush()
                service, sequence, plan, prompt, review = await prepare(db)
                task = await service.shoot(sequence, prompt_id=prompt, review_id=review, request_id="synthetic-success")
                task_id = task.id
                execution_prompt = task.input_snapshot["execution_prompt"]
            async with sessions.begin() as db:
                duplicate = await ProductionService(db, "p1").shoot(
                    sequence, prompt_id=prompt, review_id=review, request_id="synthetic-success")
                assert duplicate.id == task_id
            with patch.object(storage, "get_file_info", head), patch.object(storage, "upload_file", upload), patch.object(storage, "download_file", download):
                async with httpx.AsyncClient(transport=httpx.MockTransport(provider)) as external:
                    worker = TaskWorker(client=external)
                    try:
                        assert worker.sessions is sessions
                        result = await settle(worker, client, task_id, "succeeded")
                        file_id = uuid5(NAMESPACE_URL, f"jellyfish:{task_id}:0").hex
                        assert result["outputs"][0]["file_id"] == file_id
                        async with sessions.begin() as db:
                            take = (await ProductionService(db, "p1").workspace(sequence)).takes[0]
                            take_id = take.id
                            assert await db.get(ActiveCut, sequence) is None
                            cut = await frozen(ProductionService(db, "p1"), sequence, "cut", {"items": [{
                                "kind": "media", "id": "clip", "take_id": take_id, "timeline_start_ms": 0,
                                "media_range": {"source_in_ms": 0, "source_out_ms": 1000},
                            }]})
                            cut_id = cut.id
                            failed = await ProductionService(db, "p1").shoot(
                                sequence, prompt_id=prompt, review_id=review, request_id="synthetic-failure")
                            failed_id = failed.id
                        await settle(worker, client, failed_id, "failed")
                        async with sessions.begin() as db:
                            assert (await ProductionService(db, "p1").shoot(
                                sequence, prompt_id=prompt, review_id=review, request_id="synthetic-failure")).id == failed_id
                        await worker.tick()
                        await asyncio.gather(*list(worker.jobs.values()))
                    finally:
                        worker.text_pool.shutdown(wait=True)
                response = await client.get(f"/api/v1/studio/files/{file_id}/download")
                assert response.status_code == 200 and response.content == video
                assert (await client.delete(f"/api/v1/studio/files/{file_id}")).status_code == 409
            assert calls == [("POST", "/v1/videos"), ("GET", "/v1/videos/synthetic-ok"),
                             ("GET", "/v1/videos/synthetic-ok/content"), ("POST", "/v1/videos"),
                             ("GET", "/v1/videos/synthetic-fail")]
            assert uploads == [f"generated/{task_id}/0"]
        await close_db()
        async with sessions() as db:
            task = await db.get(Task, task_id)
            assert task.status == "succeeded" and task.provider_task_id == "synthetic-ok"
            assert task.input_snapshot["prompt_revision_id"] == prompt
            output = await db.get(TaskOutput, (task_id, 0))
            assert (output.file_id, output.delivery_status, output.delivery_reason) == (file_id, "published", "candidate_take")
            file = await db.get(FileItem, file_id)
            assert (file.content_hash, file.size_bytes, file.duration_ms) == (hashlib.sha256(video).hexdigest(), len(video), 2000)
            assert file.storage_key == uploads[0] and file.deleted_at is None
            take = await db.get(Take, take_id)
            assert (take.sequence_id, take.plan_revision_id, take.prompt_revision_id, take.unit_id,
                    take.task_id, take.output_ordinal, take.file_id) == (sequence, plan, prompt, "u1", task_id, 0, file_id)
            assert take.annotation["review_status"] == "unreviewed"
            assert (await db.get(ActiveCut, sequence)).revision_id == cut_id
            assert await db.get(CutTakeReference, (cut_id, take_id)) is not None
            failed = await db.get(Task, failed_id)
            assert failed.status == "failed" and failed.error_code == "provider_failed"
            assert await db.get(TaskOutput, (failed_id, 0)) is None
    finally:
        await close_db()


if __name__ == "__main__":
    import asyncio
    asyncio.run(exercise())
