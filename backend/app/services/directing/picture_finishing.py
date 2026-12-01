"""Restricted synthetic finishing over a freshly resolved local picture.

No public route, rights decision, storage, production admission or untrusted-media
sandbox. Callers own a fresh dedicated session and trusted staged source bytes.
"""

import asyncio
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from fractions import Fraction
from hashlib import sha256
from hmac import compare_digest
import json
import math
from pathlib import Path
import re
import struct
import subprocess
from tempfile import TemporaryDirectory
import wave

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.directing.picture_manifest import (
    ManifestDenied, MediaSegment, PictureSelection, resolve_picture_manifest,
)
from app.services.directing.picture_renderer import LocalPicture, render_local_picture

_FONT = Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
_FONT_SHA256 = 'b4c632e3cdf9acc7f28758fb5a323c8524d7fc6660d46904d9b6cbe2809c419c'
_MAX_BYTES = 32 * 1024 * 1024
_MAX_FRAMES = 250
_SAMPLE_RATE = 48000
_SAMPLES_PER_FRAME = 1920
_AMPLITUDE_MILLI = 160
_FONT_SIZE = 16


@dataclass(frozen=True, slots=True)
class CaptionCue:
    """Half-open frame range on the 25fps picture grid."""

    start_frame: int
    end_frame: int
    text: str


@dataclass(frozen=True, slots=True)
class FinishingRequest:
    """Pinned selection and expected source digest, not a picture or receipt."""

    picture: PictureSelection
    picture_manifest_sha256: str
    cues: tuple[CaptionCue, ...]


@dataclass(frozen=True, slots=True)
class ToneSegment:
    """Synthetic audio, zero frequency means silence."""

    start_frame: int
    frame_count: int
    frequency_hz: int


@dataclass(frozen=True, slots=True)
class FinishingManifest:
    """Exact local picture, synthetic finishing inputs and profile policy."""

    picture_manifest_sha256: str
    picture_sha256: str
    font_sha256: str
    width: int
    height: int
    frame_count: int
    cues: tuple[CaptionCue, ...]
    audio: tuple[ToneSegment, ...]
    safe_margins_px: tuple[int, int, int, int]  # left, top, right, bottom
    schema: str = 'filmforge.picture-finishing.v1'
    fps: int = 25
    audio_sample_rate: int = _SAMPLE_RATE
    audio_amplitude_milli: int = _AMPLITUDE_MILLI
    font_size: int = _FONT_SIZE
    video_codec: str = 'h264'
    audio_codec: str = 'aac'
    audio_channels: int = 1
    audio_bitrate: int = 96000

    @property
    def canonical_json(self) -> str:
        return json.dumps(asdict(self), sort_keys=True, separators=(',', ':'),
                          ensure_ascii=False, allow_nan=False)

    @property
    def digest(self) -> str:
        return sha256(self.canonical_json.encode()).hexdigest()


@dataclass(frozen=True, slots=True)
class FinishedPicture:
    """Verified finished bytes and manifest/digest; not authorization."""

    content: bytes
    manifest: FinishingManifest
    master_sha256: str


def _require(condition):
    if not condition:
        raise ManifestDenied()


def _validate_request(request):
    _require(isinstance(request, FinishingRequest))
    _require(isinstance(request.cues, tuple) and len(request.cues) <= 20)
    previous = 0
    for cue in request.cues:
        _require(isinstance(cue, CaptionCue))
        _require(isinstance(cue.start_frame, int) and not isinstance(cue.start_frame, bool)
                 and isinstance(cue.end_frame, int) and not isinstance(cue.end_frame, bool))
        _require(previous <= cue.start_frame < cue.end_frame <= _MAX_FRAMES)
        _require(isinstance(cue.text, str) and cue.text in ('DEMO A', 'DEMO B'))
        previous = cue.end_frame


def _font():
    _require(_FONT.is_file() and _FONT.stat().st_size <= 2 * 1024 * 1024)
    content = _FONT.read_bytes()
    _require(sha256(content).hexdigest() == _FONT_SHA256)
    return content


def _derive(picture_manifest, picture, cues, font):
    _require(picture_manifest.digest == picture.manifest_sha256)
    _require(sha256(picture.content).hexdigest() == picture.picture_sha256)
    _require(0 < picture.frame_count <= _MAX_FRAMES)
    _require((picture.width, picture.height, picture.frame_count) ==
             (picture_manifest.width, picture_manifest.height, picture_manifest.frame_count))
    media = tuple(s for s in picture_manifest.segments if isinstance(s, MediaSegment))
    _require(len(media) == 2)
    for cue in cues:
        _require(any(s.timeline_start_frame <= cue.start_frame < cue.end_frame <=
                     s.timeline_start_frame + s.frame_count for s in media))
    tones = {s.timeline_start_frame: hz for s, hz in zip(media, (440, 660))}
    audio = tuple(ToneSegment(s.timeline_start_frame, s.frame_count,
                              tones.get(s.timeline_start_frame, 0)) for s in picture_manifest.segments)
    width, height = picture.width, picture.height
    margins = (width//10, height//10, width//10, height//5 if height > width else height//10)
    return FinishingManifest(picture.manifest_sha256, picture.picture_sha256,
                             sha256(font).hexdigest(), width, height, picture.frame_count, cues, audio, margins,
                             font_size=_FONT_SIZE * (min(width, height)//180))


async def _prepare(db, request, staged):
    _validate_request(request)
    _require(len(staged) <= 30)
    snapshot = dict(staged)
    font = await asyncio.to_thread(_font)
    picture = await render_local_picture(db, request.picture, request.picture_manifest_sha256, snapshot)
    # Dedicated session, re-resolve exact typed segment identities; no concurrent writer proof.
    manifest = await resolve_picture_manifest(db, request.picture, snapshot)
    return _derive(manifest, picture, request.cues, font), picture, font


def _write_pcm(path, manifest):
    samples = bytearray()
    for segment in manifest.audio:
        for index in range(segment.frame_count * _SAMPLES_PER_FRAME):
            value = round(_AMPLITUDE_MILLI / 1000 * 32767 *
                          math.sin(2 * math.pi * segment.frequency_hz * index / _SAMPLE_RATE))
            samples.extend(struct.pack('<h', value))
    _require(len(samples) == manifest.frame_count * _SAMPLES_PER_FRAME * 2)
    with path.open('xb') as stream, wave.Wave_write(stream) as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(_SAMPLE_RATE)
        wav.writeframes(samples)


def _filters(manifest):
    bottom = manifest.safe_margins_px[3]
    clearance = 3 * manifest.font_size // _FONT_SIZE
    return ','.join(
        f"drawtext=fontfile=font.ttf:text={cue.text}:expansion=none:fontsize={manifest.font_size}:fontcolor=white:"
        f"x=(w-tw)/2:y=h-{bottom}-th-{clearance}:enable='between(n,{cue.start_frame},{cue.end_frame-1})'"
        for cue in manifest.cues) or 'null'


def _verify_video(video, frames, manifest):
    _require(video['codec_name'] == 'h264' and video['pix_fmt'] == 'yuv420p')
    _require(video['sample_aspect_ratio'] == '1:1' and not video.get('side_data_list'))
    _require(not video['disposition'].get('attached_pic'))
    _require((video['width'], video['height']) == (manifest.width, manifest.height))
    _require(Fraction(video['avg_frame_rate']) == Fraction(video['r_frame_rate']) == 25)
    _require(video['time_base'] == '1/12800' and video['start_pts'] == 0)
    _require(video['duration_ts'] == manifest.frame_count * 512)
    _require(len(frames) == manifest.frame_count)
    for index, frame in enumerate(frames):
        _require(frame['best_effort_timestamp'] == index * 512)
        _require((frame['width'], frame['height']) == (manifest.width, manifest.height))
        _require(frame['pix_fmt'] == 'yuv420p' and frame['sample_aspect_ratio'] == '1:1')
        _require(frame['interlaced_frame'] == 0)


def _verify_audio(audio, frames, manifest):
    _require(audio['codec_name'] == 'aac' and audio['sample_rate'] == '48000' and audio['channels'] == 1)
    _require(audio['time_base'] == '1/48000' and audio['start_pts'] == 0)
    expected = manifest.frame_count * _SAMPLES_PER_FRAME
    _require(audio['duration_ts'] == expected)
    cursor = 0
    for frame in frames:
        _require(frame['best_effort_timestamp'] == cursor)
        _require(0 < frame['nb_samples'] <= 1024 and frame['channels'] == 1)
        cursor += frame['nb_samples']
    # AAC may decode one padded final packet; track duration must still be exact.
    _require(expected <= cursor < expected + 1024)


def _verify_output(path, manifest):
    result = subprocess.run([
        'ffprobe', '-v', 'error', '-protocol_whitelist', 'file,pipe', '-f', 'mov',
        '-enable_drefs', '0', '-use_absolute_path', '0', '-show_streams', '-show_frames',
        '-show_format', '-of', 'json', str(path),
    ], capture_output=True, check=True, timeout=30)
    _require(not result.stderr)
    data = json.loads(result.stdout)
    _require(len(data['streams']) == 2)
    video, audio = data['streams']
    _require(video['codec_type'] == 'video' and audio['codec_type'] == 'audio')
    _require(all(f['stream_index'] in (video['index'], audio['index']) for f in data['frames']))
    _verify_video(video, [f for f in data['frames'] if f['stream_index'] == video['index']], manifest)
    _verify_audio(audio, [f for f in data['frames'] if f['stream_index'] == audio['index']], manifest)
    _require(Fraction(data['format']['start_time']) == 0)
    _require(Fraction(data['format']['duration']) == Fraction(manifest.frame_count, 25))


def _finish(manifest: FinishingManifest, picture: LocalPicture, font: bytes):
    with TemporaryDirectory(prefix='filmforge-finishing-') as name:
        directory = Path(name)
        (directory/'picture.mp4').write_bytes(picture.content)
        (directory/'font.ttf').write_bytes(font)
        _require(sha256((directory/'picture.mp4').read_bytes()).hexdigest() == manifest.picture_sha256)
        _require(sha256((directory/'font.ttf').read_bytes()).hexdigest() == manifest.font_sha256)
        _write_pcm(directory/'audio.wav', manifest)
        result = subprocess.run([
            'ffmpeg', '-v', 'error', '-xerror', '-nostdin', '-filter_threads', '1',
            '-protocol_whitelist', 'file,pipe', '-f', 'mov', '-enable_drefs', '0',
            '-use_absolute_path', '0', '-noautorotate', '-i', 'picture.mp4',
            '-protocol_whitelist', 'file,pipe', '-f', 'wav', '-i', 'audio.wav',
            '-map', '0:v:0', '-map', '1:a:0', '-map_metadata', '-1', '-map_chapters', '-1',
            '-vf', _filters(manifest), '-c:v', 'libx264', '-threads', '1', '-pix_fmt', 'yuv420p',
            '-fps_mode:v', 'passthrough', '-enc_time_base:v', '1/25', '-video_track_timescale', '12800',
            '-c:a', 'aac', '-b:a', '96k', '-ar', '48000', '-ac', '1',
            '-fs', str(_MAX_BYTES), '-f', 'mp4', '-n', 'finished.mp4',
        ], cwd=directory, capture_output=True, check=True, timeout=30)
        output = directory/'finished.mp4'
        _require(not result.stderr and 0 < output.stat().st_size <= _MAX_BYTES)
        _verify_output(output, manifest)
        content = output.read_bytes()
        return FinishedPicture(content, manifest, sha256(content).hexdigest())


async def plan_local_finishing(
    db: AsyncSession, request: FinishingRequest, staged: Mapping[str, bytes],
) -> FinishingManifest:
    """Preview exact digest from a real internally rendered picture, not caller output."""
    try:
        manifest, _, _ = await _prepare(db, request, staged)
        return manifest
    except (ValueError, TypeError, KeyError, AttributeError, OSError, subprocess.SubprocessError,
            ZeroDivisionError):
        raise ManifestDenied() from None


async def render_local_finishing(
    db: AsyncSession, request: FinishingRequest, staged: Mapping[str, bytes], expected_digest: str,
) -> FinishedPicture:
    """Fresh re-resolution and exact digest gate before final encode; no persisted effects."""
    try:
        _require(isinstance(expected_digest, str) and re.fullmatch(r'[0-9a-f]{64}', expected_digest))
        manifest, picture, font = await _prepare(db, request, staged)
        _require(compare_digest(manifest.digest, expected_digest))
        return await asyncio.to_thread(_finish, manifest, picture, font)
    except (ValueError, TypeError, KeyError, AttributeError, OSError, subprocess.SubprocessError,
            ZeroDivisionError):
        raise ManifestDenied() from None
