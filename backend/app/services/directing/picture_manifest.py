"""Restricted local picture planning over legacy confirmed Cut records.

Only trusted, already staged synthetic MP4 bytes are accepted. No renderer,
rights decision, authorization, storage access or transaction locking protocol.
Never use a returned manifest as permission to export or publish.
"""

import asyncio
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from fractions import Fraction
from hashlib import sha256
import json
import subprocess
from tempfile import NamedTemporaryFile
from typing import Literal

from fastapi import HTTPException
from pydantic import TypeAdapter
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.contracts.directing.common import Identity
from app.core.contracts.directing.production import ProductionPlan, Prompt, SequenceCut
from app.models.directing import CutTakeReference
from app.models.studio import FileUsage
from app.models.task import Task, TaskOutput
from app.models.types import FileUsageKind
from app.services.directing.store import DirectingStore
from app.services.studio.files import require_available_file

# Deliberately narrow engineering envelope, not a production performance target.
_FRAME_MS = 40
_MAX_FRAMES = 3000
_MAX_BYTES = 32 * 1024 * 1024
_PROFILES = {"portrait": (180, 320), "landscape": (320, 180),
             "portrait_hd": (720, 1280), "landscape_hd": (1280, 720)}
_HD_MAX_FRAMES = 250
_ID = TypeAdapter(Identity)


class ManifestDenied(ValueError):
    """Uniform denial without exposing foreign records or probe output."""

    def __init__(self):
        super().__init__("Unsupported or stale local picture context")


@dataclass(frozen=True, slots=True)
class PictureSelection:
    """Explicit pinned revision, never an implicit latest or active Cut."""

    project_id: str
    sequence_id: str
    cut_revision_id: str
    cut_version: int
    profile: Literal["portrait", "landscape", "portrait_hd", "landscape_hd"]


@dataclass(frozen=True, slots=True)
class GapSegment:
    timeline_start_frame: int
    frame_count: int
    kind: Literal["gap"] = "gap"


@dataclass(frozen=True, slots=True)
class MediaSegment:
    timeline_start_frame: int
    frame_count: int
    item_id: str
    take_id: str
    take_version: int
    prompt_revision_id: str
    plan_revision_id: str
    unit_id: str
    task_id: str
    output_ordinal: int
    file_id: str
    sha256: str
    source_frame_count: int
    source_width: int
    source_height: int
    source_start_frame: int
    kind: Literal["media"] = "media"


@dataclass(frozen=True, slots=True)
class PictureManifest:
    selection: PictureSelection
    chapter_id: str
    sequence_version: int
    cut_payload_sha256: str
    width: int
    height: int
    frame_count: int
    segments: tuple[GapSegment | MediaSegment, ...]
    schema: Literal["filmforge.picture-manifest.v1"] = "filmforge.picture-manifest.v1"
    fps: Literal[25] = 25
    fit: Literal["contain"] = "contain"
    gap_policy: Literal["black"] = "black"
    audio_policy: Literal["none"] = "none"

    @property
    def canonical_json(self) -> str:
        return _canonical(asdict(self))

    @property
    def digest(self) -> str:
        return sha256(self.canonical_json.encode()).hexdigest()


@dataclass(frozen=True, slots=True)
class _PictureSource:
    sha256: str
    frame_count: int
    width: int
    height: int


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def _require(condition):
    if not condition:
        raise ManifestDenied()


def _probe(content: bytes, digest: str) -> _PictureSource:
    """Decode timestamps from a bounded, internally staged, trusted MOV/MP4 input."""
    with NamedTemporaryFile(suffix=".mp4") as stream:
        stream.write(content)
        stream.flush()
        result = subprocess.run([
            "ffprobe", "-v", "error", "-protocol_whitelist", "file,pipe",
            "-f", "mov", "-enable_drefs", "0", "-use_absolute_path", "0",
            "-show_streams", "-show_format", "-show_frames",
            "-show_entries", "stream=index,codec_type,codec_name,pix_fmt,width,height,"
            "sample_aspect_ratio,time_base,start_pts,duration_ts,avg_frame_rate,r_frame_rate:"
            "stream_disposition:stream_side_data:frame=media_type,stream_index,best_effort_timestamp,"
            "width,height,pix_fmt,sample_aspect_ratio,interlaced_frame:"
            "format=duration,start_time", "-of", "json", stream.name,
        ], capture_output=True, check=True, timeout=30)
    _require(not result.stderr)
    data = json.loads(result.stdout)
    _require(len(data["streams"]) == 1)
    video = data["streams"][0]
    _require(video["codec_type"] == "video" and video["codec_name"] == "h264")
    _require(video["pix_fmt"] == "yuv420p" and video["sample_aspect_ratio"] == "1:1")
    _require(not video.get("side_data_list") and not video["disposition"].get("attached_pic"))
    width, height = video["width"], video["height"]
    _require(0 < width <= 1920 and 0 < height <= 1920 and width * height <= 1920 * 1080)
    _require(width % 2 == 0 and height % 2 == 0)
    _require(Fraction(video["avg_frame_rate"]) == Fraction(video["r_frame_rate"]) == 25)
    time_base = Fraction(video["time_base"])
    _require(time_base > 0 and video["start_pts"] == 0)
    frames = data["frames"]
    count = len(frames)
    _require(0 < count <= _MAX_FRAMES)
    for index, frame in enumerate(frames):
        _require(frame["media_type"] == "video" and frame["stream_index"] == video["index"])
        _require(frame["best_effort_timestamp"] * time_base == Fraction(index, 25))
        _require((frame["width"], frame["height"]) == (width, height))
        _require(frame["pix_fmt"] == "yuv420p" and frame["sample_aspect_ratio"] == "1:1")
        _require(frame["interlaced_frame"] == 0)
    _require(video["duration_ts"] * time_base == Fraction(count, 25))
    _require(Fraction(data["format"]["start_time"]) == 0)
    _require(Fraction(data["format"]["duration"]) == Fraction(count, 25))
    return _PictureSource(digest, count, width, height)


async def _source(db, file_id, staged, cache):
    """Verify bytes against current immutable file identity before probing once."""
    file = await require_available_file(db, file_id=file_id, expected_type="video", lock=False)
    content = staged.get(file_id)
    _require(isinstance(content, bytes) and 0 < len(content) <= _MAX_BYTES)
    digest = sha256(content).hexdigest()
    _require(file.content_hash == digest)
    _require(file.size_bytes is None or file.size_bytes == len(content))
    if file_id not in cache:
        cache[file_id] = await asyncio.to_thread(_probe, content, digest)
    source = cache[file_id]
    _require(source.sha256 == digest and file.duration_ms == source.frame_count * _FRAME_MS)
    _require(file.width is None or file.width == source.width)
    _require(file.height is None or file.height == source.height)
    return source


async def _take_context(store, sequence, take_id):
    """Revalidate the legacy registered take, prompt, plan, task and exact file usage."""
    db = store.db
    take = await store.take(take_id, sequence_id=sequence.id)
    prompt_row = await store.revision(take.prompt_revision_id, kind="prompt",
                                      sequence_id=sequence.id, confirmed=True)
    plan_row = await store.revision(take.plan_revision_id, kind="plan",
                                    sequence_id=sequence.id, confirmed=True)
    _require(bool(prompt_row.confirmed_by and plan_row.confirmed_by))
    prompt = Prompt.model_validate(prompt_row.payload)
    plan = ProductionPlan.model_validate(plan_row.payload)
    _require((prompt.plan_revision_id, prompt.unit_id) == (take.plan_revision_id, take.unit_id))
    _require(any(unit.id == take.unit_id for unit in plan.units))
    # Read only the necessary task projection, not result/provider data.
    task = (await db.execute(select(
        Task.project_id, Task.status, Task.kind, Task.target_type, Task.target_id,
        Task.input_snapshot["prompt_revision_id"].as_string().label("prompt_id"),
    ).where(Task.id == take.task_id))).first()
    _require(task is not None and task.project_id == store.project_id)
    _require(task.status == "succeeded" and task.kind == "video" and task.prompt_id == prompt_row.id)
    _require((task.target_type, task.target_id) in ((None, None), ("directing_unit", prompt_row.id)))
    output = await db.get(TaskOutput, (take.task_id, take.output_ordinal), populate_existing=True)
    _require(output is not None and output.file_id == take.file_id)
    usage = await db.scalar(select(FileUsage.id).where(
        FileUsage.file_id == take.file_id, FileUsage.project_id == store.project_id,
        FileUsage.chapter_id == sequence.chapter_id, FileUsage.usage_kind == FileUsageKind.directing_take,
        FileUsage.source_ref == take.id))
    _require(usage is not None)
    return take


async def _segments(store, sequence, items, staged, max_frames):
    cache = {}
    segments = []
    cursor = 0
    for item in sorted(items, key=lambda row: row.timeline_start_ms):
        _require(item.kind == "media")
        start, end, at = item.media_range.source_in_ms, item.media_range.source_out_ms, item.timeline_start_ms
        _require(not any(value % _FRAME_MS for value in (start, end, at)))
        start, end, at = (value // _FRAME_MS for value in (start, end, at))
        _require(at >= cursor and at + end - start <= max_frames)
        take = await _take_context(store, sequence, item.take_id)
        source = await _source(store.db, take.file_id, staged, cache)
        _require(end <= source.frame_count)
        if at > cursor:
            segments.append(GapSegment(cursor, at - cursor))
        segments.append(MediaSegment(
            at, end - start, item.id, take.id, take.version, take.prompt_revision_id,
            take.plan_revision_id, take.unit_id, take.task_id, take.output_ordinal, take.file_id,
            source.sha256, source.frame_count, source.width, source.height, start))
        cursor = at + end - start
    return tuple(segments), cursor


async def _resolve(db, selection, staged):
    _require(isinstance(selection, PictureSelection) and selection.profile in _PROFILES)
    _require(isinstance(selection.cut_version, int) and not isinstance(selection.cut_version, bool))
    _require(selection.cut_version > 0)
    for identity in (selection.project_id, selection.sequence_id, selection.cut_revision_id):
        _ID.validate_python(identity, strict=True)
    store = DirectingStore(db, selection.project_id)
    sequence = await store.sequence(selection.sequence_id)
    _require(sequence.is_current)
    cut = await store.revision(selection.cut_revision_id, kind="cut",
                               sequence_id=sequence.id, confirmed=True)
    _require(cut.version == selection.cut_version and bool(cut.confirmed_by))
    items = SequenceCut.model_validate(cut.payload).items
    _require(0 < len(items) <= 30 and all(item.kind == "media" for item in items))
    refs = set(await db.scalars(select(CutTakeReference.take_id).where(
        CutTakeReference.revision_id == cut.id)))
    _require(refs == {item.take_id for item in items})
    width, height = _PROFILES[selection.profile]
    max_frames = _HD_MAX_FRAMES if min(width, height) == 720 else _MAX_FRAMES
    segments, count = await _segments(store, sequence, items, staged, max_frames)
    return PictureManifest(selection, sequence.chapter_id, sequence.version,
                           sha256(_canonical(cut.payload).encode()).hexdigest(),
                           width, height, count, segments)


async def resolve_picture_manifest(
    db: AsyncSession, selection: PictureSelection, staged: Mapping[str, bytes],
) -> PictureManifest:
    """Read-only local planning; use a clean trusted session, no concurrent writer proof.

    Explicit historical confirmed cuts remain selectable within a current sequence.
    No path or external URL inputs; this is not a public untrusted-media sandbox.
    """
    if db.new or db.dirty or db.deleted:
        raise ManifestDenied()
    try:
        with db.no_autoflush:
            return await _resolve(db, selection, staged)
    except (ValueError, TypeError, KeyError, AttributeError, HTTPException,
            OSError, subprocess.SubprocessError, ZeroDivisionError):
        raise ManifestDenied() from None
