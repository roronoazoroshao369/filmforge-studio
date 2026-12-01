"""Read-only application picture manifest over persisted fixed records and real local bytes."""

from dataclasses import FrozenInstanceError, replace
from datetime import datetime, UTC
from hashlib import sha256
import subprocess
import json

import pytest
from sqlalchemy import delete, event

from app.models.directing import CutTakeReference, DirectingRevision, Sequence, Take
from app.models.studio import FileItem, FileUsage, Chapter
from app.models.task import Task, TaskOutput
from app.services.directing.store import DirectingStore
from app.services.directing.picture_manifest import (
    ManifestDenied, PictureSelection, resolve_picture_manifest,
)
from tests.directing.test_picture_master_fixture import source_fixture, clip
from tests.directing.test_store import database, frozen


async def seed(db, tmp_path):
    store, sequence, design, takes, paths = await source_fixture(db, tmp_path)
    cut = await frozen(store, sequence, "cut", {"items": [
        clip("b", takes[1].id, 400, 1200, 1200), clip("a", takes[0].id)]})
    selected = PictureSelection("p1", sequence, cut.id, cut.version, "portrait")
    return selected, takes[0].id, {key: path.read_bytes() for key, path in paths.items()}, design


@pytest.mark.asyncio
async def test_manifest_profiles_are_read_only_and_deterministic(tmp_path):
    async with database(tmp_path) as sessions:
        async with sessions.begin() as db:
            selection, _, staged, _ = await seed(db, tmp_path)
        async with sessions() as db:
            statements = []
            engine = db.get_bind()

            def capture(_conn, _cursor, sql, _params, _context, _many):
                statements.append(sql)

            event.listen(engine, "before_cursor_execute", capture)
            try:
                portrait = await resolve_picture_manifest(db, selection, staged)
                landscape = await resolve_picture_manifest(db, replace(selection, profile="landscape"), staged)
                assert portrait == await resolve_picture_manifest(db, selection, staged)
            finally:
                event.remove(engine, "before_cursor_execute", capture)
            assert statements and all(sql.lstrip().upper().startswith("SELECT") for sql in statements)
            assert (portrait.width, portrait.height, portrait.fps, portrait.frame_count) == (180, 320, 25, 50)
            assert (landscape.width, landscape.height) == (320, 180)
            assert portrait.segments == landscape.segments
            assert portrait.digest != landscape.digest
            assert portrait.digest == sha256(portrait.canonical_json.encode()).hexdigest()
            assert [(s.kind, s.timeline_start_frame, s.frame_count) for s in portrait.segments] == [
                ("media", 0, 20), ("gap", 20, 10), ("media", 30, 20)]
            assert portrait.segments[2].source_start_frame == 10
            assert portrait.segments[2].sha256 == sha256(staged["video2"]).hexdigest()
            assert "files/" not in portrait.canonical_json and str(tmp_path) not in portrait.canonical_json
            with pytest.raises(FrozenInstanceError):
                portrait.width = 1
        async with sessions() as db:
            assert await resolve_picture_manifest(db, selection, staged) == portrait


@pytest.mark.asyncio
@pytest.mark.parametrize("case", ["project", "version", "profile", "missing", "wrong-bytes", "draft",
    "retired", "planned", "empty", "overlap", "unaligned", "range", "deleted", "pending-delete",
    "usage", "wrong-usage", "index", "extra-index", "task", "task-prompt", "task-target",
    "task-project", "output", "take-unit", "duration", "width", "size", "dirty"])
async def test_denies_invalid_picture_context(tmp_path, case):
    async with database(tmp_path) as sessions:
        async with sessions.begin() as db:
            selection, take_id, staged, design = await seed(db, tmp_path)
        async with sessions.begin() as db:
            cut = await db.get(DirectingRevision, selection.cut_revision_id)
            file = await db.get(FileItem, "video1")
            task = await db.get(Task, "task1")
            if case == "project":
                selection = replace(selection, project_id="p2")
            elif case == "version":
                selection = replace(selection, cut_version=99)
            elif case == "profile":
                selection = replace(selection, profile="square")
            elif case == "missing":
                staged.pop("video1")
            elif case == "wrong-bytes":
                staged["video1"] = staged["video2"]
            elif case == "draft":
                cut.confirmed_at = None
                cut.confirmed_by = None
            elif case == "retired":
                (await db.get(Sequence, selection.sequence_id)).is_current = False
            elif case == "planned":
                cut.payload = {"items": [{"kind": "planned", "id": "p", "design_revision_id": design,
                    "shot_id": "s1", "estimated_duration_ms": 800, "timeline_start_ms": 0}]}
            elif case == "empty":
                cut.payload = {"items": []}
            elif case == "overlap":
                cut.payload = {"items": [clip("a", take_id), clip("b", take_id, at=400)]}
            elif case == "unaligned":
                cut.payload = {"items": [clip("a", take_id, end=801)]}
            elif case == "range":
                cut.payload = {"items": [clip("a", take_id, end=2400)]}
            elif case == "deleted":
                file.deleted_at = datetime.now(UTC).replace(tzinfo=None)
            elif case == "pending-delete":
                file.delete_requested_at = datetime.now(UTC).replace(tzinfo=None)
            elif case == "usage":
                await db.execute(delete(FileUsage).where(FileUsage.source_ref == take_id))
            elif case == "wrong-usage":
                from sqlalchemy import update
                await db.execute(update(FileUsage).where(FileUsage.source_ref == take_id).values(source_ref="unrelated"))
            elif case == "extra-index":
                cut.payload = {"items": [clip("a", take_id)]}
            elif case == "index":
                await db.execute(delete(CutTakeReference).where(CutTakeReference.take_id == take_id))
            elif case == "task":
                task.status = "failed"
            elif case == "task-project":
                task.project_id = "p2"
            elif case == "task-target":
                task.target_type = "directing_unit"
                task.target_id = "foreign"
            elif case == "task-prompt":
                task.input_snapshot = {"prompt_revision_id": "foreign"}
            elif case == "output":
                (await db.get(TaskOutput, ("task1", 0))).file_id = "video2"
            elif case == "take-unit":
                (await db.get(Take, take_id)).unit_id = "unknown"
            elif case == "duration":
                file.duration_ms = 1960
            elif case == "width":
                file.width = 640
            elif case == "size":
                file.size_bytes = len(staged["video1"]) + 1
        async with sessions() as db:
            if case == "dirty":
                (await db.get(Chapter, "ch1")).title = "unsaved"
            with pytest.raises(ManifestDenied):
                await resolve_picture_manifest(db, selection, staged)
            if case == "dirty":
                assert db.dirty


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["rate", "audio", "corrupt", "vfr", "jitter", "sar"])
async def test_probe_rejects_non_supported_real_bytes_even_when_hash_matches(tmp_path, mode):
    async with database(tmp_path) as sessions:
        async with sessions.begin() as db:
            selection, _, staged, _ = await seed(db, tmp_path)
            path = tmp_path / "unsupported.mp4"
            if mode == "corrupt":
                staged["video1"] = b"not an mp4"
            else:
                command = ["ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi", "-i",
                    "color=c=red:s=320x180:r=" + ("24" if mode == "rate" else "25") + ":d=2"]
                if mode == "audio":
                    command += ["-f", "lavfi", "-i", "sine=frequency=440:duration=2", "-c:a", "aac"]
                if mode == "vfr":
                    command += ["-vf", "select=not(eq(n\\,10))", "-fps_mode", "vfr"]
                if mode == "jitter":
                    command += ["-vf", "settb=1/12800,setpts=PTS+if(eq(N\\,10)\\,1\\,0)",
                                "-enc_time_base", "1/12800", "-fps_mode", "passthrough"]
                if mode == "sar":
                    command += ["-vf", "setsar=2/1"]
                subprocess.run(command + ["-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)],
                    timeout=30, check=True)
                if mode == "jitter":
                    probe = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                        "stream=avg_frame_rate,r_frame_rate,time_base:frame=best_effort_timestamp",
                        "-of", "json", str(path)], timeout=30))
                    stream = probe["streams"][0]
                    assert stream["avg_frame_rate"] == stream["r_frame_rate"] == "25/1"
                    assert stream["time_base"] == "1/12800"
                    assert probe["frames"][10]["best_effort_timestamp"] == 5121
                staged["video1"] = path.read_bytes()
            file = await db.get(FileItem, "video1")
            file.content_hash = sha256(staged["video1"]).hexdigest()
        async with sessions() as db:
            with pytest.raises(ManifestDenied):
                await resolve_picture_manifest(db, selection, staged)



@pytest.mark.asyncio
async def test_explicit_historical_cut_is_not_replaced_by_active_cut(tmp_path):
    async with database(tmp_path) as sessions:
        async with sessions.begin() as db:
            selection, take_id, staged, _ = await seed(db, tmp_path)
        async with sessions() as db:
            original = await resolve_picture_manifest(db, selection, staged)
        async with sessions.begin() as db:
            store = DirectingStore(db, "p1")
            draft = await store.save_revision(selection.sequence_id, kind="cut",
                parent_id=selection.cut_revision_id, payload={"items": [
                    clip("b", take_id, 800, 1200, 1200), clip("a", take_id, 0, 400, 400)]})
            new = await store.confirm_revision(draft.id, expected_version=draft.version, actor_id="author")
            selected_new = replace(selection, cut_revision_id=new.id, cut_version=new.version)
        async with sessions() as db:
            assert (await DirectingStore(db, "p1").active_cut(selection.sequence_id)).id == selected_new.cut_revision_id
            assert await resolve_picture_manifest(db, selection, staged) == original
            revised = await resolve_picture_manifest(db, selected_new, staged)
            assert revised.digest != original.digest
            assert [(s.kind, s.timeline_start_frame, s.frame_count) for s in revised.segments] == [
                ("gap", 0, 10), ("media", 10, 10), ("gap", 20, 10), ("media", 30, 10)]
            assert revised.segments[1].take_id == revised.segments[3].take_id == take_id
            assert revised.segments[1].source_start_frame == 0
            assert revised.segments[3].source_start_frame == 20


@pytest.mark.asyncio
async def test_probe_rejects_midstream_geometry_change(tmp_path):
    async with database(tmp_path) as sessions:
        async with sessions.begin() as db:
            selection, _, staged, _ = await seed(db, tmp_path)
            for name, size in (("first", "320x180"), ("second", "640x360")):
                subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi", "-i",
                    f"color=c=red:s={size}:r=25:d=1", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    str(tmp_path / f"{name}.mp4")], check=True, timeout=30)
            listing = tmp_path / "list.txt"
            listing.write_text("file 'first.mp4'\nfile 'second.mp4'\n")
            path = tmp_path / "dynamic.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "concat", "-safe", "1",
                "-i", str(listing), "-c", "copy", str(path)], check=True, timeout=30)
            probe = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                "stream=width,height:frame=width,height", "-of", "json", str(path)], timeout=30))
            assert probe["streams"][0] == {"width": 320, "height": 180}
            assert [(f["width"], f["height"]) for f in probe["frames"]] == [(320, 180)] * 25 + [(640, 360)] * 25
            staged["video1"] = path.read_bytes()
            (await db.get(FileItem, "video1")).content_hash = sha256(staged["video1"]).hexdigest()
        async with sessions() as db:
            with pytest.raises(ManifestDenied):
                await resolve_picture_manifest(db, selection, staged)
