"""Actual TaskWorker-generated planning context; only model responses are doubled."""

import asyncio
from copy import deepcopy
from hashlib import sha256
import json
from types import SimpleNamespace

import pytest
from sqlalchemy import event

from app.models.directing import DivisionHead
from app.models.generation_canvas import GenerationCanvas, CanvasSaveReceipt
from app.models.llm import Model, Provider
from app.models.task import Task
from app.services.directing.approval_snapshot import SnapshotDenied, SnapshotSelection, resolve_snapshot
from app.schemas.generation_canvas import CanvasDocument, CanvasSave, VideoModelCard
from app.services.directing.store import DirectingStore
from app.services.directing.storyboard_prompt import writing_inputs, input_identity
from app.services.generation_canvas.store import CanvasStore
from app.task_worker import TaskWorker
from tests.directing.samples import design_sample, plan_sample
from tests.directing.test_api import client_for
from tests.directing.test_store import database, frozen
from tests.directing.test_storyboard_scope import read_data


async def worker_candidate(sessions, client, monkeypatch, placement="before"):
    """Submit, execute, review and apply a new two-shot storyboard through real services."""
    from app.services.llm.provider_bootstrap import bootstrap_builtin_providers
    bootstrap_builtin_providers()
    calls = []

    class ControlledModel:
        def __init__(self, **_kwargs):
            pass

        def invoke(self, messages):
            inputs = json.loads(messages[1].content)
            if "prompt_unit" in inputs:
                calls.append("prompt")
                assert len(inputs["designs"]) == 1 and not inputs["references"]
                result = {"segments": [{"kind": "text", "text": "DEMO static instruction"}],
                          "designs": [{"card_id": inputs["designs"][0]["card"]["id"], "placement": placement}]}
            elif "storyboard_draft" in inputs:
                calls.append("review")
                assert len(inputs["video_prompts"]) == 2
                result = {"issues": []}
            else:
                calls.append("extract")
                result = {"shots": [{"id": "first", "excerpt": "兄弟在", "estimated_seconds": 4},
                                    {"id": "second", "excerpt": "店中交谈", "estimated_seconds": 5}]}
            return SimpleNamespace(content=json.dumps(result, ensure_ascii=False))

    monkeypatch.setattr("app.task_worker.ChatOpenAI", ControlledModel)
    async with sessions.begin() as db:
        db.add_all([Provider(id="fixture-text-provider", provider_key="openai", name="fixture-text",
                            base_url="https://fixture.test/v1", api_key="test"),
                    Provider(id="fixture-video-provider", provider_key="vidu", name="fixture-video",
                            base_url="https://fixture.test/v1", api_key="test")])
        await db.flush()
        db.add_all([Model(id="text1", name="text", category="text", provider_id="fixture-text-provider"),
                    Model(id="model1", name="viduq2", category="video", provider_id="fixture-video-provider")])
    chapter = "/api/v1/studio/projects/p1/directing/chapters/ch1"
    source = await read_data(client, "GET", chapter)
    scene = await read_data(client, "POST", chapter + "/sequences", {
        "title": "DEMO scene", "position": 0, "source_version": source["source_version"],
        "span": {"start": 0, "end": 7}})
    path = chapter + "/sequences/" + scene["id"] + "/storyboards"
    task = await read_data(client, "POST", path, {"request_id": "worker-snapshot", "text_model_id": "text1",
                          "production_model_id": "model1", "mode": "complete"})
    worker = TaskWorker(sessions)
    try:
        await worker.tick()
        await asyncio.gather(*worker.jobs.values())
        done = await read_data(client, "GET", path + "/" + task["task_id"])
        assert done["status"] == "succeeded", done
        assert calls == ["extract", "prompt", "prompt", "review"]
        applied = await read_data(client, "POST", path + "/" + task["task_id"] + "/apply",
                                  {"expected_revision": 0})
    finally:
        if worker.client is not None:
            await worker.client.aclose()
        worker.text_pool.shutdown(wait=True)
    async with sessions.begin() as db:
        row = await db.get(Task, task["task_id"])
        assert row.result["prompt_state"] == "complete" and row.result["review_state"] == "passed"
        document = applied["document"]
        store = DirectingStore(db, "p1")
        design = await frozen(store, scene["id"], "design", design_sample())
        plan = plan_sample(design.id)
        plan["units"][0]["coverage"] = plan["units"][0]["coverage"][:1]
        cards = {card["id"]: card for card in document["cards"]}
        mappings = []
        for unit, shot in zip(plan["units"], document["storyboard"]["shots"], strict=True):
            model = cards[shot["model_card_ids"][0]]
            assert model["generated_prompt"]["version"] == 1
            unit["duration_ms"] = model["config"]["seconds"] * 1000
            unit["ratio"] = model["config"]["ratio"]
            mappings.append({"unit_id": unit["id"], "coverage_id": unit["coverage"][0]["id"],
                "fixed_shot_id": unit["coverage"][0]["shot_id"], "canvas_shot_id": shot["shot_id"],
                "model_card_id": model["id"]})
        draft = await store.save_revision(scene["id"], kind="plan", payload=plan)
        head = await db.get(DivisionHead, "ch1")
        selection = SnapshotSelection(project_id="p1", chapter_id="ch1", sequence_id=scene["id"],
            sequence_version=scene["version"], division_revision_id=head.revision_id,
            canvas_id=applied["id"], canvas_revision=applied["revision"], design_id=design.id,
            design_version=design.version, plan_id=draft.id, plan_version=draft.version, mappings=mappings)
    return selection, task["task_id"]


@pytest.mark.asyncio
@pytest.mark.parametrize("placement", ["before", "body", "after"])
async def test_actual_worker_generated_prompt_resolves_without_writes(tmp_path, monkeypatch, placement):
    async with database(tmp_path) as sessions, client_for(sessions) as client:
        selection, task_id = await worker_candidate(sessions, client, monkeypatch, placement)
        async with sessions() as db:
            statements = []
            engine = db.get_bind()

            def capture(_conn, _cursor, sql, _params, _context, _many):
                statements.append(sql)

            event.listen(engine, "before_cursor_execute", capture)
            try:
                result = await resolve_snapshot(db, selection)
                assert result == await resolve_snapshot(db, selection)
            finally:
                event.remove(engine, "before_cursor_execute", capture)
            assert statements and all(sql.lstrip().upper().startswith("SELECT") for sql in statements)
            assert result.digest == sha256(result.canonical_json.encode()).hexdigest()
            assert "DEMO static instruction" not in result.canonical_json
            manifest = json.loads(result.canonical_json)
            assert manifest["schema"] == "filmforge.plan-context.v2"
            evidence = manifest["worker_evidence"]
            task = await db.get(Task, task_id)
            document = CanvasDocument.model_validate(task.result["document"])
            for card in document.cards:
                if isinstance(card, VideoModelCard):
                    inputs = writing_inputs(document, card, task.input_snapshot["run_args"])
                    expected = sha256(json.dumps(inputs, ensure_ascii=False, sort_keys=True,
                        separators=(",", ":"), allow_nan=False).encode()).hexdigest()
                    assert evidence["prompt_inputs"][card.id] == {
                        "writer_identity": task.result["prompt_inputs"][card.id],
                        "full_inputs_sha256": expected}
                    if placement != "body":
                        changed = deepcopy(inputs)
                        changed["designs"][0]["card"]["visible_result"]["text"] = "Edited attachment"
                        generated = card.generated_prompt.model_dump(mode="json")
                        assert input_identity(changed, generated) == input_identity(inputs, generated)
                        assert sha256(json.dumps(changed, ensure_ascii=False, sort_keys=True,
                            separators=(",", ":"), allow_nan=False).encode()).hexdigest() != expected
        async with sessions() as db:
            assert await resolve_snapshot(db, selection) == result


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["partial", "identity", "placement", "body", "receipt", "review", "attached"])
async def test_worker_snapshot_denies_changed_evidence(tmp_path, monkeypatch, change):
    async with database(tmp_path) as sessions, client_for(sessions) as client:
        selection, task_id = await worker_candidate(sessions, client, monkeypatch)
        async with sessions.begin() as db:
            task = await db.get(Task, task_id)
            canvas = await db.get(GenerationCanvas, selection.canvas_id)
            receipt = await db.get(CanvasSaveReceipt, (canvas.id, "storyboard:" + task_id))
            result = deepcopy(task.result)
            document = deepcopy(canvas.document)
            card = next(item for item in document["cards"] if item["type"] == "model.video")
            if change == "partial":
                result["prompt_state"] = "pending"
            elif change == "identity":
                result["prompt_inputs"][card["id"]] = "0" * 64
            elif change == "review":
                result["review"] = {"issues": [{"kind": "warning"}]}
            elif change == "receipt":
                receipt.request_hash = "0" * 64
            elif change == "placement":
                card["generated_prompt"]["designs"][0]["card_id"] = "foreign"
            elif change == "body":
                card["prompt"]["segments"][0]["text"] = "Changed prompt"
            else:
                source = next(item for item in document["cards"] if item["id"] == card["generated_prompt"]["designs"][0]["card_id"])
                source["visible_result"]["text"] = "Changed attached content"
            task.result = result
            canvas.document = document
        async with sessions() as db:
            with pytest.raises(SnapshotDenied):
                await resolve_snapshot(db, selection)


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["receipt-scope", "baseline-scope", "history", "unknown-placement",
                                    "duplicate-placement", "edit-confirmed", "empty-prose", "partial-model"])
async def test_worker_context_rejects_inconsistent_scoped_or_prompt_evidence(tmp_path, monkeypatch, change):
    async with database(tmp_path) as sessions, client_for(sessions) as client:
        selection, task_id = await worker_candidate(sessions, client, monkeypatch)
        async with sessions.begin() as db:
            task = await db.get(Task, task_id)
            canvas = await db.get(GenerationCanvas, selection.canvas_id)
            receipt = await db.get(CanvasSaveReceipt, (canvas.id, "storyboard:" + task_id))
            result, response, snapshot = deepcopy(task.result), deepcopy(receipt.response), deepcopy(task.input_snapshot)
            doc = deepcopy(canvas.document)
            card = next(item for item in doc["cards"] if item["type"] == "model.video")
            if change == "receipt-scope":
                response["scene_canvas"]["scene"]["sequence_id"] = "foreign"
            elif change == "baseline-scope":
                snapshot["baseline"]["scene"]["chapter_id"] = "foreign"
            elif change == "history":
                response["source_history"]["after"]["task_id"] = "foreign"
            else:
                generated = card["generated_prompt"]
                if change == "unknown-placement":
                    generated["designs"][0]["placement"] = "reference"
                elif change == "duplicate-placement":
                    generated["designs"].append(deepcopy(generated["designs"][0]))
                elif change == "edit-confirmed":
                    generated["edit_confirmed"] = True
                elif change == "empty-prose":
                    card["prompt"]["segments"][0]["text"] = " "
                else:
                    card.pop("generated_prompt")
                # Correlate all document copies: validation cannot rely on equality alone.
                result["document"] = doc
                response["scene_canvas"]["document"] = doc
                canvas.document = doc
            task.result, task.input_snapshot, receipt.response = result, snapshot, response
        async with sessions() as db:
            with pytest.raises(SnapshotDenied):
                await resolve_snapshot(db, selection)


@pytest.mark.asyncio
async def test_worker_snapshot_requires_original_application_revision(tmp_path, monkeypatch):
    async with database(tmp_path) as sessions, client_for(sessions) as client:
        selection, _ = await worker_candidate(sessions, client, monkeypatch)
        async with sessions() as db:
            await resolve_snapshot(db, selection)
        async with sessions.begin() as db:
            canvas = await db.get(GenerationCanvas, selection.canvas_id)
            document = deepcopy(canvas.document)
            document["name"] = "DEMO edit after apply"
            saved = await CanvasStore(db, "p1").save(canvas.id, CanvasSave(
                request_id="rename-worker", expected_revision=canvas.revision, document=document))
        async with sessions() as db:
            for chosen in (selection, selection.model_copy(update={"canvas_revision": saved["revision"]})):
                with pytest.raises(SnapshotDenied):
                    await resolve_snapshot(db, chosen)
