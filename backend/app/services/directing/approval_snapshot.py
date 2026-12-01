"""Read-only, deliberately unbound C1 planning context.

This is not the complete approval digest, authenticated principal, rights
decision, render precheck or an atomic snapshot across concurrent writers.
Call only on a clean, disposable/trusted service session. Never use the
result to authorize writes; future admission must resolve again under the
verified shared locking protocol.
"""

from dataclasses import dataclass
from hashlib import sha256
import json
import re

from fastapi import HTTPException
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.contracts.directing.common import Contract, Identity, Source
from app.core.contracts.directing.design import SceneDesign
from app.core.contracts.directing.production import ProductionPlan
from app.core.contracts.directing.scene_storyboard import StoryboardReviewReport
from app.core.contracts.directing.workspace import ChapterSequences
from app.models.directing import DirectingRevision, DivisionHead, DivisionVersion, Sequence
from app.models.generation_canvas import CanvasSaveReceipt, GenerationCanvas
from app.models.llm import Model
from app.models.studio import Chapter
from app.models.task import Task, TaskInput
from app.schemas.generation_canvas import CanvasDocument, CreativeBasisCard, ShotDesignCard, VideoModelCard
from app.services.directing.shooting_explanations import scene_shooting_notes
from app.services.directing.store import DirectingStore
from app.services.directing.storyboard_prompt import input_identity, writing_inputs
from app.services.directing.workspace import WorkspaceService
from app.services.generation_canvas.document_save import fixed_source_state
from app.services.generation_canvas.graph import validate_graph
from app.services.generation_canvas.store import CanvasStore


class SnapshotDenied(ValueError):
    """Uniform failure without disclosing foreign scope or private content."""

    def __init__(self):
        super().__init__("Unsupported or stale private planning context")


class ShotMapping(Contract):
    """Explicit proposed association; no inference from names or card order."""

    unit_id: Identity
    coverage_id: Identity
    fixed_shot_id: Identity
    canvas_shot_id: Identity
    model_card_id: Identity


class SnapshotSelection(Contract):
    """Exact requested identities and versions, not an approval claim."""

    project_id: Identity
    chapter_id: Identity
    sequence_id: Identity
    sequence_version: int = Field(gt=0)
    division_revision_id: Identity
    canvas_id: Identity
    canvas_revision: int = Field(gt=0)
    design_id: Identity
    design_version: int = Field(gt=0)
    plan_id: Identity
    plan_version: int = Field(gt=0)
    mappings: list[ShotMapping] = Field(min_length=1, max_length=30)


@dataclass(frozen=True, slots=True)
class PlanningContext:
    """Safe identity/content-hash projection, not a creative approval receipt."""

    canonical_json: str
    digest: str


def _require(condition):
    if not condition:
        raise SnapshotDenied()


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _digest(value):
    return sha256(_canonical(value).encode()).hexdigest()


async def _fresh(db, model, identity):
    row = await db.get(model, identity, populate_existing=True)
    _require(row is not None)
    return row


def _source_scope(chapter, sequence):
    version = sha256(chapter.raw_text.encode()).hexdigest()
    source = Source.model_validate(sequence.source)
    _require(source.kind == "chapter" and source.reference == chapter.id and source.version == version)
    _require(not source.file_id and not source.media_range)
    start, end = sequence.source_start, sequence.source_end
    _require(start is not None and end is not None and 0 <= start < end <= len(chapter.raw_text))
    _require(sequence.source_text.strip() and sequence.source_text == chapter.raw_text[start:end])
    _require(not chapter.source_explanations and not sequence.object_preparation)
    return version


async def _source_context(db, selection):
    chapter = await _fresh(db, Chapter, selection.chapter_id)
    sequence = await _fresh(db, Sequence, selection.sequence_id)
    _require(chapter.project_id == selection.project_id and sequence.chapter_id == chapter.id)
    _require(sequence.is_current and sequence.version == selection.sequence_version)
    version = _source_scope(chapter, sequence)
    _require(not await scene_shooting_notes(db, sequence))
    head = await _fresh(db, DivisionHead, chapter.id)
    _require(head.revision_id == selection.division_revision_id)
    division = await _fresh(db, DivisionVersion, head.revision_id)
    _require(division.chapter_id == chapter.id and division.source_version == version)
    snapshot = ChapterSequences.model_validate(division.snapshot)
    _require(snapshot.chapter_id == chapter.id and snapshot.raw_text == chapter.raw_text)
    _require(snapshot.source_version == version and snapshot.current_version is not None)
    _require(snapshot.current_version.id == division.id and snapshot.current_version.number == division.number)
    members = [member for member in snapshot.sequences if member.id == sequence.id]
    _require(len(members) == 1)
    member = members[0]
    _require(member == WorkspaceService(db, chapter.project_id).sequence_read(sequence, chapter))
    return chapter, sequence, division, version


def _validate_sources(value, chapter_id, version):
    """No mutable revision/model/file sources or media evidence in this subset."""
    if isinstance(value, list):
        for item in value:
            _validate_sources(item, chapter_id, version)
    elif isinstance(value, dict):
        if {"kind", "reference", "version"} <= value.keys():
            source = Source.model_validate(value)
            _require(not source.file_id and not source.media_range)
            _require(source.kind == "human" or (
                source.kind == "chapter" and source.reference == chapter_id and source.version == version))
        for item in value.values():
            _validate_sources(item, chapter_id, version)


async def _fixed_context(db, selection, sequence, version):
    design_row = await _fresh(db, DirectingRevision, selection.design_id)
    plan_row = await _fresh(db, DirectingRevision, selection.plan_id)
    for row, kind, expected in ((design_row, "design", selection.design_version),
                                (plan_row, "plan", selection.plan_version)):
        _require(row.kind == kind and row.sequence_id == sequence.id and row.version == expected)
        _require(not row.source_task_id)
    _require(design_row.confirmed_at is not None and bool(design_row.confirmed_by))
    _require(plan_row.confirmed_at is None and plan_row.confirmed_by is None)
    _require(design_row.source_key == DirectingStore.source_key(sequence))
    design = SceneDesign.model_validate(design_row.payload)
    plan = ProductionPlan.model_validate(plan_row.payload)
    _require(plan.design_revision_id == design_row.id)
    _require(not design.style_revision_id and not design.direction.location_asset_id)
    _require(not any(participant.character_id or participant.prop_id for participant in design.participants))
    _validate_sources(design_row.payload, sequence.chapter_id, version)
    _validate_sources(plan_row.payload, sequence.chapter_id, version)
    return design_row, plan_row, design, plan


def _fixed_canvas_source(document, sequence, version):
    fixed = document.fixed_source
    _require(fixed is not None and fixed.chapter_id == sequence.chapter_id and fixed.chapter_version == version)
    _require(not fixed.source_explanations and not fixed.shooting_notes and not document.archived_sources)
    _require(not document.cover_file_id)
    cards = {card.id: card for card in document.cards}
    _require(len(cards) == len(document.cards))
    basis = cards.get(fixed.card_id)
    _require(isinstance(basis, CreativeBasisCard))
    _require((basis.text, basis.selection_start, basis.selection_end) ==
             (sequence.source_text, sequence.source_start, sequence.source_end))
    return cards


async def _storyboard_context(db, canvas, document, sequence, version):
    story = document.storyboard
    _require(story is not None and story.source_version == version)
    _require(not story.objects and not story.visual_continuity and not story.continuity_check_task_id)
    row = (await db.execute(select(
        Task.id, Task.input_snapshot["chapter_id"].as_string().label("chapter_id"),
        Task.input_snapshot["canvas_id"].as_string().label("canvas_id"),
        Task.input_snapshot["run_args"].label("run_args"),
        Task.result["review_state"].as_string().label("review"),
        Task.result["document"].label("candidate"),
        Task.result["base_revision"].as_integer().label("base_revision"),
        Task.result["review"].label("report"),
        Task.result["prompt_state"].as_string().label("prompt_state"),
        Task.result["prompt_inputs"].label("prompt_inputs"),
        Task.result["prompt_repair"].label("prompt_repair"),
        Task.result["review_repair"].label("review_repair"),
        Task.result["repair_details"].label("repair_details"),
        Task.result["structure_history"].label("structure_history"),
        Task.input_snapshot["baseline"].label("baseline"),
        Task.input_snapshot["storyboard_request"].label("request"),
        Task.input_snapshot["reextract_canvas_id"].as_string().label("reextract"),
        Task.input_snapshot["review_retry_from"].as_string().label("review_retry"),
        Task.retry_of_task_id,

    ).where(Task.id == story.task_id, Task.kind == "directing_storyboard",
            Task.status == "succeeded", Task.project_id == canvas.project_id,
            Task.target_type == "directing_sequence", Task.target_id == sequence.id))).first()
    _require(row is not None)
    _require(row.review == "passed")
    _require(row.canvas_id == canvas.id and row.chapter_id == sequence.chapter_id)
    args = row.run_args
    _require((args.get("source_version"), args.get("script_text"), args.get("source_start")) ==
             (version, sequence.source_text, sequence.source_start))
    _require(args.get("mode") == story.mode and args.get("objects") == [])
    _require(args.get("scene_object_sequence_id") == sequence.id)
    _require(args.get("source_explanations") == [] and args.get("shooting_notes") == [])
    _require(not await db.scalar(select(TaskInput.file_id).where(TaskInput.task_id == story.task_id).limit(1)))
    receipt = await _fresh(db, CanvasSaveReceipt, (canvas.id, "storyboard:" + story.task_id))
    if (receipt.response.get("scene_canvas") is not None or row.prompt_state is not None
            or row.prompt_inputs or any(isinstance(card, VideoModelCard) and card.generated_prompt
                                       for card in document.cards)):
        worker = _worker_application(row, receipt, canvas, document)
    else:
        _validate_initial_application(row, receipt, canvas, story)
        worker = None
    return story, receipt, worker


def _validate_initial_application(row, receipt, canvas, story):
    """Only the exact original candidate ordinary-save receipt is supported."""
    _require(row.base_revision == 0 and isinstance(row.candidate, dict))
    candidate = CanvasDocument.model_validate(row.candidate)
    _require(candidate.id == canvas.id and candidate.project_id == canvas.project_id)
    _require(candidate.storyboard is not None and candidate.storyboard.task_id == story.task_id)
    _require(candidate.storyboard.source_version == story.source_version)
    _require(not any(isinstance(card, VideoModelCard) and card.generated_prompt for card in candidate.cards))
    command = {"expected_revision": 0, "document": row.candidate}
    _require(receipt.request_hash == CanvasStore.command_digest(command))
    _require(receipt.response.get("request_id") == receipt.request_id)
    _require(receipt.response.get("canvas_id") == canvas.id)
    revision = receipt.response.get("revision")
    _require(isinstance(revision, int) and not isinstance(revision, bool))
    _require(revision == 1 and revision <= canvas.revision)



def _worker_application(row, receipt, canvas, document):
    """Support only an untouched, first worker candidate and exact apply receipt.

    The existing ordinary-save branch remains separate. The actual application
    command hashes confirmation choices, not the candidate document.
    """
    _require(row.base_revision == 0 and canvas.revision == 1)
    _require(row.prompt_state == "complete" and isinstance(row.prompt_inputs, dict))
    _require(StoryboardReviewReport.model_validate(row.report).state == "passed")
    _require(not row.retry_of_task_id and not row.reextract and not row.review_retry)
    _require(not row.prompt_repair and not row.review_repair and not row.repair_details)
    _require(not row.structure_history and not row.run_args.get("structure_resume"))
    _require(not row.run_args.get("correction_notes") and isinstance(row.request, dict))
    _require(row.request.get("production_model_id") == row.run_args.get("production_model_id"))
    _require(row.request.get("mode") == row.run_args.get("mode"))
    _require(row.candidate == canvas.document)
    _require(receipt.request_hash == CanvasStore.command_digest(
        {"expected_revision": 0, "overwrite_card_ids": []}))
    response = receipt.response
    _require(response.get("request_id") == "storyboard:" + row.id)
    _require(response.get("canvas_id") == canvas.id and response.get("revision") == 1)
    _require(not response.get("review_history"))
    applied = response["scene_canvas"]
    _require(applied["id"] == canvas.id and applied["project_id"] == canvas.project_id)
    _require(applied["revision"] == 1 and applied["document"] == row.candidate)
    _require(applied["source_changed"] is False)
    _require(applied["scene"] == _worker_scene_scope(row, canvas))
    _validate_worker_baseline(row, canvas, document, response["source_history"])
    inputs = _worker_prompt_inputs(row, document)
    return {"candidate_sha256": _digest(row.candidate), "application_sha256": _digest(response),
            "prompt_inputs": inputs, "review_sha256": _digest(row.report)}


def _worker_scene_scope(row, canvas):
    return {"chapter_id": row.chapter_id, "sequence_id": canvas.sequence_id, "is_current": True}


def _validate_worker_baseline(row, canvas, document, history):
    baseline = row.baseline
    _require(baseline["id"] == canvas.id and baseline["project_id"] == canvas.project_id)
    _require(baseline["revision"] == 0 and baseline["source_changed"] is False)
    _require(baseline["scene"] == _worker_scene_scope(row, canvas))
    previous = CanvasDocument.model_validate(baseline["document"])
    _require(previous.id == canvas.id and previous.project_id == canvas.project_id)
    _require(previous.storyboard is None and len(previous.cards) == 1 and not previous.edges)
    _require(not previous.archived_sources and not previous.groups)
    sources = fixed_source_state(document)
    _require(fixed_source_state(previous) == sources)
    _require(history == {"before": {"sources": sources, "task_id": None},
                         "after": {"sources": sources, "task_id": row.id}})


def _worker_prompt_inputs(row, document):
    """Recompute writer identity and separately hash all attached content."""
    models = [card for card in document.cards if isinstance(card, VideoModelCard)]
    _require(models and set(row.prompt_inputs) == {card.id for card in models})
    evidence = {}
    for card in models:
        _require(card.model_id == row.run_args.get("production_model_id"))
        generated = card.generated_prompt
        _require(generated is not None and not generated.edit_confirmed)
        inputs = writing_inputs(document, card, row.run_args)
        _require(len(inputs["designs"]) == 1 and not inputs["references"])
        source = inputs["designs"][0]
        _require(source["card"]["type"] == "direction.shot" and len(generated.designs) == 1)
        placement = generated.designs[0]
        _require(placement.card_id == source["card"]["id"])
        _require(placement.placement in ("body", "before", "after"))
        _require(card.prompt.segments and all(segment.kind == "text" for segment in card.prompt.segments))
        _require(any(segment.text.strip() for segment in card.prompt.segments))
        _require(not any(re.search(r"(?<!\\)@", segment.text) for segment in card.prompt.segments))
        identity = input_identity(inputs, generated.model_dump(mode="json"))
        _require(row.prompt_inputs[card.id] == identity)
        evidence[card.id] = {"writer_identity": identity, "full_inputs_sha256": _digest(inputs)}
    return evidence


def _source_indices(document, cards, sequence, version):
    """Check every explicit origin against the fixed excerpt, not a title."""
    origins = document.storyboard.origins
    _require(set(origins) == set(cards) - {document.fixed_source.card_id})
    for origin in origins.values():
        _require(origin.sources and origin.applicability is None)
        for item in origin.sources:
            _require(item.card_id == document.fixed_source.card_id and item.source_version == version)
            start, end = item.start, item.end
            _require(start is not None and end is not None and 0 <= start < end <= len(sequence.source_text))
            _require(item.excerpt == sequence.source_text[start:end] and item.segment_id is None)


def _validate_unit(unit, design_shot, mapping, shot, cards):
    _require(len(unit.coverage) == 1 and not unit.references and not unit.dependencies and not unit.parameters)
    _require(unit.capability.evidence is None)
    coverage = unit.coverage[0]
    _require((unit.id, coverage.id, coverage.shot_id) == (mapping.unit_id, mapping.coverage_id, mapping.fixed_shot_id))
    _require(coverage.beat_ids and set(coverage.beat_ids) <= set(design_shot.beat_ids))
    _require(set(coverage.event_ids) <= set(design_shot.event_ids))
    _require(not coverage.staging_activity_ids and not coverage.performance_action_ids and not coverage.continuity_change_ids)
    _require(not shot.segments and not shot.object_ids and not shot.reference_uses and not shot.reference_overrides)
    _require(shot.model_card_ids == [mapping.model_card_id])
    shot_card, model = cards.get(shot.card_id), cards.get(mapping.model_card_id)
    _require(isinstance(shot_card, ShotDesignCard) and shot_card.shot_id == shot.shot_id)
    _require(isinstance(model, VideoModelCard) and model.model_id == unit.model_id)
    _require(model.config.seconds is not None and model.config.seconds * 1000 == unit.duration_ms)
    _require(model.config.ratio == unit.ratio and model.config.seed is None)
    return shot_card, model


def _static_cards(document, shot_card, model):
    """Only one explicit same-canvas static text adoption, no runtime resolution."""
    _require(not shot_card.input_bindings and not shot_card.examples)
    _require(all(field.document is None for field in (
        shot_card.narrative_role, shot_card.visible_result, shot_card.estimated_duration)))
    _require(not model.detached_results and not model.design_media_uses)
    _require(all(segment.kind == "text" for segment in model.prompt.segments))
    _require(len(model.input_bindings) == 1)
    binding = model.input_bindings[0]
    source = binding.source
    _require((source.canvas_id, source.card_id, source.port_id, source.position) ==
             (document.id, shot_card.id, "text", 0))
    _require(source.object_id is None and binding.input_port == "text" and binding.subject_name is None)
    edges = [edge for edge in document.edges if edge.target_card == model.id]
    _require(len(edges) == 1)
    edge = edges[0]
    _require((edge.id, edge.source_card, edge.source_port, edge.target_port) ==
             (binding.id, shot_card.id, "text", "text"))
    _require(edge.result_scope is None and edge.order_anchor is None)


def _shot_origin(document, shot, shot_card, model):
    """A static model must actually belong to this shot and its source excerpt."""
    origins = document.storyboard.origins
    shot_sources = origins[shot_card.id].sources
    model_sources = origins[model.id].sources
    _require(len(model_sources) == 1)
    primary = shot_sources[0]
    adopted = model_sources[0]
    _require((primary.start, primary.end, primary.excerpt) ==
             (adopted.start, adopted.end, adopted.excerpt))
    groups = [group for group in document.groups if group.id == shot.group_id]
    _require(len(groups) == 1 and groups[0].kind == "group" and model.id in groups[0].card_ids)
    return primary.start, primary.end



async def _mapping_context(db, selection, document, cards, design, plan):
    shots = document.storyboard.shots
    design_shots = {shot.id: shot for shot in design.direction.shots}
    _require(len(shots) == len(plan.units) == len(selection.mappings) == len(design_shots))
    _require([item.canvas_shot_id for item in selection.mappings] == [shot.shot_id for shot in shots])
    _require(len({shot.shot_id for shot in shots}) == len(shots))
    _require({item.fixed_shot_id for item in selection.mappings} == set(design_shots))
    allowed_cards = {document.fixed_source.card_id}
    models = set()
    last_end = 0
    for mapping, unit, shot in zip(selection.mappings, plan.units, shots, strict=True):
        shot_card, model = _validate_unit(unit, design_shots[mapping.fixed_shot_id], mapping, shot, cards)
        _require(shot_card.id not in allowed_cards and model.id not in allowed_cards)
        allowed_cards.update((shot_card.id, model.id))
        models.add(unit.model_id)
        _static_cards(document, shot_card, model)
        start, end = _shot_origin(document, shot, shot_card, model)
        _require(start >= last_end)
        last_end = end
    _require(allowed_cards == set(cards) and len(document.edges) == len(shots))
    validate_graph(document)
    existing = set(await db.scalars(select(Model.id).where(Model.id.in_(models), Model.category == "video")))
    _require(existing == models)


def _revision_projection(row):
    return {"id": row.id, "version": row.version, "parent_id": row.parent_id,
            "payload_sha256": _digest(row.payload)}


async def _resolve(db, selection):
    chapter, sequence, division, version = await _source_context(db, selection)
    design_row, plan_row, design, plan = await _fixed_context(db, selection, sequence, version)
    canvas = await _fresh(db, GenerationCanvas, selection.canvas_id)
    _require((canvas.project_id, canvas.sequence_id, canvas.kind, canvas.revision) ==
             (chapter.project_id, sequence.id, "scene", selection.canvas_revision))
    document = CanvasDocument.model_validate(canvas.document)
    _require(document.id == canvas.id and document.project_id == chapter.project_id)
    cards = _fixed_canvas_source(document, sequence, version)
    story, receipt, worker = await _storyboard_context(db, canvas, document, sequence, version)
    _source_indices(document, cards, sequence, version)
    await _mapping_context(db, selection, document, cards, design, plan)
    manifest = {
        "schema": "filmforge.plan-context.v1",
        "project_id": chapter.project_id, "chapter_id": chapter.id, "sequence_id": sequence.id,
        "sequence_version": sequence.version, "division_id": division.id, "division_number": division.number,
        "division_snapshot_sha256": _digest(division.snapshot),
        "source": {"chapter_sha256": version, "start": sequence.source_start, "end": sequence.source_end,
                   "sequence_source_key": DirectingStore.source_key(sequence)},
        "canvas": {"id": canvas.id, "revision": canvas.revision, "document_sha256": _digest(canvas.document),
                   "storyboard_task_id": story.task_id, "application_request_hash": receipt.request_hash},
        "design": _revision_projection(design_row), "plan": _revision_projection(plan_row),
        "mappings": [mapping.model_dump() for mapping in selection.mappings],
    }
    if worker is not None:
        manifest["schema"] = "filmforge.plan-context.v2"
        manifest["worker_evidence"] = worker
    canonical = _canonical(manifest)
    return PlanningContext(canonical, sha256(canonical.encode()).hexdigest())


async def resolve_snapshot(db: AsyncSession, selection: SnapshotSelection) -> PlanningContext:
    """Read only the restricted planning graph; reject unsupported or stale facts.

    Multiple SELECTs are not a locking protocol or a durable authorization.
    A caller with a dirty session is denied, even when autoflush is disabled.
    """
    if db.new or db.dirty or db.deleted:
        raise SnapshotDenied()
    try:
        # Revalidate even a model_copy constructed without validation.
        selection = SnapshotSelection.model_validate(selection.model_dump())
        with db.no_autoflush:
            return await _resolve(db, selection)
    except (ValueError, TypeError, KeyError, AttributeError, HTTPException):
        raise SnapshotDenied() from None
