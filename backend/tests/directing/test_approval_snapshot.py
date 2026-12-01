"""Unbound snapshot contract over real stored scene, canvas and fixed revisions."""

from copy import deepcopy
from hashlib import sha256
import json

import pytest
from sqlalchemy import event, update, delete

from app.core.contracts.directing.scene_canvas import SceneCanvasCreate
from app.core.contracts.directing.scene_storyboard import SceneStoryboard
from app.core.contracts.directing.workspace import SequenceCreate
from app.models.directing import DirectingRevision, Sequence, DivisionHead
from app.models.generation_canvas import GenerationCanvas, CanvasSaveReceipt
from app.models.llm import Model, Provider
from app.models.studio import Chapter
from app.models.task import Task
from app.schemas.generation_canvas import CanvasSave
from app.services.directing.approval_snapshot import (
    SnapshotDenied, SnapshotSelection, resolve_snapshot,
)
from app.services.directing.scene_canvas import SceneCanvasService
from app.services.directing.storyboard_assembly import StoryboardAssembly, validate_storyboard
from app.services.directing.store import DirectingStore
from app.services.generation_canvas.store import CanvasStore
from app.services.task_service import TaskService
from tests.directing.samples import design_sample, plan_sample
from tests.directing.test_store import database, frozen


async def seed(db):
    """Persist a synthetic candidate via real stores, not an approval or provider call."""
    text = "兄弟在店中交谈"
    version = sha256(text.encode()).hexdigest()
    scene = await SceneCanvasService(db, "p1").write_sequence("ch1", SequenceCreate(
        title="DEMO scene", position=0, source_version=version, span={"start": 0, "end": len(text)}))
    db.add(Provider(id="snapshot-provider", provider_key="openai", name="fixture",
                    base_url="https://fixture.test/v1", api_key="fixture"))
    await db.flush()
    db.add(Model(id="model1", name="fixture-video", category="video", provider_id="snapshot-provider"))
    await db.flush()
    canvas = await SceneCanvasService(db, "p1").create_canvas("ch1", scene.id, SceneCanvasCreate(name="DEMO canvas"))
    args = {"mode": "complete", "script_text": text, "source_version": version,
            "source_start": 0, "source_explanations": [], "shooting_notes": [],
            "scene_object_sequence_id": scene.id, "objects": [], "production_model_id": "model1",
            "production_capability": {"modality": "video", "ratios": ["16:9"],
                                      "min_seconds": 1, "max_seconds": 10, "input_ports": ["text"]}}
    service = TaskService(db)
    task = await service.submit(kind="directing_storyboard", project_id="p1",
        target_type="directing_sequence", target_id=scene.id,
        snapshot={"chapter_id": "ch1", "canvas_id": canvas.id, "run_args": args})
    assert await service.claim(task.id, worker_id="fixture-worker")
    story = SceneStoryboard.model_validate({"shots": [
        {"id": "canvas-one", "excerpt": text[:3], "estimated_seconds": 4},
        {"id": "canvas-two", "excerpt": text[3:], "estimated_seconds": 5},
    ]})
    validate_storyboard(story, args)
    document = StoryboardAssembly(args, task.id, canvas.document).build(story)
    await service.finish(task.id, result={"base_revision": 0, "document": document.model_dump(mode="json"), "review_state": "passed"})
    saved = await CanvasStore(db, "p1").save(canvas.id, CanvasSave(
        request_id="storyboard:" + task.id, expected_revision=0, document=document.model_dump(mode="json")))
    store = DirectingStore(db, "p1")
    design = await frozen(store, scene.id, "design", design_sample())
    plan = plan_sample(design.id)
    plan["units"][0]["coverage"] = plan["units"][0]["coverage"][:1]
    plan["units"][0]["duration_ms"] = 4000
    plan["units"][1]["duration_ms"] = 5000
    draft = await store.save_revision(scene.id, kind="plan", payload=plan)
    head = await db.get(DivisionHead, "ch1")
    mappings = [
        {"unit_id": unit["id"], "coverage_id": unit["coverage"][0]["id"],
         "fixed_shot_id": unit["coverage"][0]["shot_id"],
         "canvas_shot_id": shot.shot_id, "model_card_id": shot.model_card_ids[0]}
        for unit, shot in zip(plan["units"], document.storyboard.shots, strict=True)
    ]
    return SnapshotSelection(project_id="p1", chapter_id="ch1", sequence_id=scene.id,
        sequence_version=scene.version, division_revision_id=head.revision_id,
        canvas_id=canvas.id, canvas_revision=saved["revision"], design_id=design.id,
        design_version=design.version, plan_id=draft.id, plan_version=draft.version, mappings=mappings)


@pytest.mark.asyncio
async def test_snapshot_is_deterministic_and_reads_only(tmp_path):
    async with database(tmp_path) as sessions:
        async with sessions.begin() as db:
            selection = await seed(db)
        async with sessions() as db:
            statements = []
            engine = db.get_bind()
            def capture(_conn, _cursor, sql, _params, _context, _many):
                statements.append(sql)
            event.listen(engine, "before_cursor_execute", capture)
            try:
                first = await resolve_snapshot(db, selection)
                again = await resolve_snapshot(db, selection)
            finally:
                event.remove(engine, "before_cursor_execute", capture)
            assert statements and all(sql.lstrip().upper().startswith("SELECT") for sql in statements)
            assert first == again
            assert first.digest == sha256(first.canonical_json.encode()).hexdigest()
            manifest = json.loads(first.canonical_json)
            assert manifest["schema"] == "filmforge.plan-context.v1"
            assert manifest["mappings"] == [m.model_dump() for m in selection.mappings]
            assert manifest["canvas"]["revision"] == selection.canvas_revision
            assert manifest["plan"]["id"] == selection.plan_id
            assert "fixture-provider" not in first.canonical_json
            assert "兄弟在店中交谈" not in first.canonical_json
        async with sessions() as db:
            assert await resolve_snapshot(db, selection) == first


@pytest.mark.asyncio
@pytest.mark.parametrize("field,value", [
    ("project_id", "p2"), ("chapter_id", "ch2"), ("sequence_id", "missing"),
    ("sequence_version", 99), ("division_revision_id", "missing"),
    ("canvas_id", "missing"), ("canvas_revision", 99), ("design_id", "missing"),
    ("design_version", 99), ("plan_id", "missing"), ("plan_version", 99),
])
async def test_wrong_scope_or_version_is_denied(tmp_path, field, value):
    async with database(tmp_path) as sessions:
        async with sessions.begin() as db:
            selection = await seed(db)
        async with sessions() as db:
            with pytest.raises(SnapshotDenied):
                await resolve_snapshot(db, selection.model_copy(update={field: value}))


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["missing", "duplicate", "wrong-shot", "wrong-model", "reorder"])
async def test_explicit_mapping_is_complete_and_unambiguous(tmp_path, change):
    async with database(tmp_path) as sessions:
        async with sessions.begin() as db:
            selection = await seed(db)
        mappings = list(selection.mappings)
        if change == "missing":
            mappings.pop()
        elif change == "duplicate":
            mappings[1] = mappings[0]
        elif change == "wrong-shot":
            mappings[0] = mappings[0].model_copy(update={"fixed_shot_id": "s2"})
        elif change == "wrong-model":
            mappings[0] = mappings[0].model_copy(update={"model_card_id": mappings[1].model_card_id})
        else:
            mappings.reverse()
        async with sessions() as db:
            with pytest.raises(SnapshotDenied):
                await resolve_snapshot(db, selection.model_copy(update={"mappings": mappings}))


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["chapter", "retired", "confirmed", "references", "segments",
                                    "task", "receipt", "dynamic", "coverage", "division", "notes",
                                    "receipt-hash", "candidate", "origin", "group", "missing-model", "draft-design",
                                    "legacy-review", "unknown-review"])
async def test_changed_or_unsupported_persisted_context_is_denied(tmp_path, change):
    async with database(tmp_path) as sessions:
        async with sessions.begin() as db:
            selection = await seed(db)
        async with sessions.begin() as db:
            canvas = await db.get(GenerationCanvas, selection.canvas_id)
            plan = await db.get(DirectingRevision, selection.plan_id)
            if change == "chapter":
                await db.execute(update(Chapter).where(Chapter.id == "ch1").values(raw_text="Changed"))
            elif change == "retired":
                await db.execute(update(Sequence).where(Sequence.id == selection.sequence_id).values(is_current=False))
            elif change == "confirmed":
                await DirectingStore(db, "p1").confirm_revision(plan.id, expected_version=plan.version, actor_id="fixture")
                selection = selection.model_copy(update={"plan_version": plan.version})
            elif change in ("references", "coverage"):
                payload = deepcopy(plan.payload)
                if change == "references":
                    payload["units"][0]["references"] = [{"id": "r", "file_id": "image1", "media_kind": "image",
                        "purpose": "space", "participant_ids": [], "ordinal": 0,
                        "source": {"kind": "human", "reference": "fixture", "version": "1"}}]
                else:
                    payload["units"][0]["coverage"][0]["beat_ids"] = ["unknown"]
                plan.payload = payload
            elif change == "task":
                await db.execute(update(Task).where(Task.id == canvas.document["storyboard"]["task_id"]).values(project_id="p2"))
            elif change == "receipt-hash":
                await db.execute(update(CanvasSaveReceipt).where(CanvasSaveReceipt.canvas_id == canvas.id)
                    .values(request_hash="0" * 64))
            elif change in ("candidate", "legacy-review", "unknown-review"):
                task = await db.get(Task, canvas.document["storyboard"]["task_id"])
                result = deepcopy(task.result)
                if change == "candidate":
                    result["document"]["name"] = "Different candidate"
                elif change == "legacy-review":
                    result.pop("review_state")
                else:
                    result["review_state"] = "clear"
                task.result = result
            elif change == "missing-model":
                await db.execute(delete(Model).where(Model.id == "model1"))
            elif change == "draft-design":
                await db.execute(update(DirectingRevision).where(DirectingRevision.id == selection.design_id)
                    .values(confirmed_by=None, confirmed_at=None))
            elif change == "receipt":
                await db.execute(delete(CanvasSaveReceipt).where(CanvasSaveReceipt.canvas_id == canvas.id))
            elif change == "division":
                await db.execute(delete(DivisionHead).where(DivisionHead.chapter_id == "ch1"))
            elif change == "notes":
                canvas.document = {**canvas.document, "fixed_source": {**canvas.document["fixed_source"], "shooting_notes": [{"text": "unsupported"}]}}
            else:
                document = deepcopy(canvas.document)
                if change == "dynamic":
                    document["cards"].append({"id": "dynamic", "type": "model.text", "model_id": "model1"})
                elif change == "origin":
                    shot = document["storyboard"]["shots"][0]
                    other = document["storyboard"]["shots"][1]
                    document["storyboard"]["origins"][shot["model_card_ids"][0]]["sources"] = deepcopy(
                        document["storyboard"]["origins"][other["model_card_ids"][0]]["sources"])
                elif change == "group":
                    document["storyboard"]["shots"][0]["group_id"] = "nonexistent"
                else:
                    shot = document["storyboard"]["shots"][0]
                    shot["segments"] = [{"id": "seg", "occurrence_id": "occ", "model_card_id": shot["model_card_ids"][0],
                        "basis_card_id": shot["card_id"], "object_ids": [], "condition_ids": []}]
                canvas.document = document
        async with sessions() as db:
            with pytest.raises(SnapshotDenied):
                await resolve_snapshot(db, selection)


@pytest.mark.asyncio
async def test_real_canvas_and_plan_edits_change_digest_and_old_versions_deny(tmp_path):
    async with database(tmp_path) as sessions:
        async with sessions.begin() as db:
            selection = await seed(db)
        async with sessions() as db:
            original = await resolve_snapshot(db, selection)
        async with sessions.begin() as db:
            canvas = await db.get(GenerationCanvas, selection.canvas_id)
            document = deepcopy(canvas.document)
            document["name"] = "DEMO renamed"
            saved = await CanvasStore(db, "p1").save(canvas.id, CanvasSave(
                request_id="rename", expected_revision=canvas.revision, document=document))
            canvas_changed = selection.model_copy(update={"canvas_revision": saved["revision"]})
        async with sessions() as db:
            with pytest.raises(SnapshotDenied):
                await resolve_snapshot(db, selection)
            intermediate = await resolve_snapshot(db, canvas_changed)
            assert intermediate.digest != original.digest
        async with sessions.begin() as db:
            plan = await db.get(DirectingRevision, selection.plan_id)
            payload = deepcopy(plan.payload)
            payload["units"][0]["coverage"][0]["action_scope"] = "Changed intention"
            revised = await DirectingStore(db, "p1").save_revision(selection.sequence_id, kind="plan",
                payload=payload, revision_id=plan.id, expected_version=plan.version)
            current = canvas_changed.model_copy(update={"plan_version": revised.version})
        async with sessions() as db:
            with pytest.raises(SnapshotDenied):
                await resolve_snapshot(db, selection)
            with pytest.raises(SnapshotDenied):
                await resolve_snapshot(db, canvas_changed)
            assert (await resolve_snapshot(db, current)).digest not in (original.digest, intermediate.digest)


@pytest.mark.asyncio
async def test_dirty_session_is_denied_without_autoflush(tmp_path):
    async with database(tmp_path) as sessions:
        async with sessions.begin() as db:
            selection = await seed(db)
        async with sessions() as db:
            chapter = await db.get(Chapter, "ch1")
            chapter.raw_text = "Unsaved"
            with pytest.raises(SnapshotDenied):
                await resolve_snapshot(db, selection)
            assert chapter in db.dirty
            await db.rollback()
        async with sessions() as db:
            assert (await db.get(Chapter, "ch1")).raw_text == "兄弟在店中交谈"
