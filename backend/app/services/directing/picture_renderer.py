"""Unbound local picture assembly for trusted staged synthetic media only.

This is not an authorization, publication or untrusted-media sandbox. The
caller owns a fresh, dedicated read-only session and the local trust boundary.
"""

import asyncio
from collections.abc import Mapping
from dataclasses import dataclass
from hashlib import sha256
from hmac import compare_digest
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.directing.picture_manifest import (
    GapSegment, ManifestDenied, PictureManifest, PictureSelection, _probe,
    resolve_picture_manifest,
)

_MAX_BYTES = 32 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class LocalPicture:
    """Verified bytes and immutable digest binding, never an approval receipt."""

    content: bytes
    manifest_sha256: str
    picture_sha256: str
    width: int
    height: int
    frame_count: int


def _stage(path, content, digest):
    if sha256(content).hexdigest() != digest:
        raise ManifestDenied()
    path.write_bytes(content)
    if sha256(path.read_bytes()).hexdigest() != digest:
        raise ManifestDenied()


def _command(manifest: PictureManifest, staged, directory: Path):
    args = ['ffmpeg', '-v', 'error', '-xerror', '-nostdin', '-filter_complex_threads', '1']
    filters, labels = [], []
    index = 0
    width, height = manifest.width, manifest.height
    for number, segment in enumerate(manifest.segments):
        label = f'[s{number}]'
        labels.append(label)
        if isinstance(segment, GapSegment):
            filters.append(f'color=c=black:s={width}x{height}:r=25,'
                           f'trim=end_frame={segment.frame_count},setpts=PTS-STARTPTS{label}')
            continue
        path = directory / f'source-{index}.mp4'
        _stage(path, staged[segment.file_id], segment.sha256)
        args.extend(['-protocol_whitelist', 'file,pipe', '-f', 'mov', '-enable_drefs', '0',
                     '-use_absolute_path', '0', '-noautorotate', '-threads', '1', '-i', str(path)])
        start = segment.source_start_frame
        end = start + segment.frame_count
        filters.append(f'[{index}:v:0]trim=start_frame={start}:end_frame={end},setpts=PTS-STARTPTS,'
                       f'scale={width}:{height}:force_original_aspect_ratio=decrease:force_divisible_by=2,'
                       f'pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black,setsar=1{label}')
        index += 1
    filters.append(''.join(labels) + f'concat=n={len(labels)}:v=1:a=0,settb=1/25,setpts=N[out]')
    return args + ['-filter_complex', ';'.join(filters), '-map', '[out]', '-an', '-sn', '-dn',
                   '-map_metadata', '-1', '-map_chapters', '-1', '-c:v', 'libx264', '-threads', '1',
                   '-pix_fmt', 'yuv420p', '-fps_mode', 'passthrough', '-enc_time_base', '1/25',
                   '-video_track_timescale', '12800', '-fs', str(_MAX_BYTES), '-f', 'mp4', '-n']


def _assemble(manifest, staged):
    with TemporaryDirectory(prefix='filmforge-picture-') as name:
        directory = Path(name)
        output = directory / 'picture.mp4'
        result = subprocess.run(_command(manifest, staged, directory) + [str(output)],
                                capture_output=True, check=True, timeout=120)
        if result.stderr or not 0 < output.stat().st_size <= _MAX_BYTES:
            raise ManifestDenied()
        content = output.read_bytes()
        digest = sha256(content).hexdigest()
        actual = _probe(content, digest)
        if (actual.width, actual.height, actual.frame_count) != (
                manifest.width, manifest.height, manifest.frame_count):
            raise ManifestDenied()
        return LocalPicture(content, manifest.digest, digest, actual.width, actual.height, actual.frame_count)


async def render_local_picture(
    db: AsyncSession, selection: PictureSelection, expected_digest: str, staged: Mapping[str, bytes],
) -> LocalPicture:
    """Re-resolve a pinned selection and render only the exact expected digest.

    A fresh dedicated session avoids reusing an existing transaction/snapshot;
    this does not supply cross-process locking or production admission proof.
    """
    if db.in_transaction() or db.new or db.dirty or db.deleted:
        raise ManifestDenied()
    if not isinstance(expected_digest, str) or not re.fullmatch(r'[0-9a-f]{64}', expected_digest):
        raise ManifestDenied()
    try:
        if len(staged) > 30:
            raise ManifestDenied()
        snapshot = dict(staged)
        if len(snapshot) > 30 or any(not isinstance(value, bytes) or not 0 < len(value) <= _MAX_BYTES
                                     for value in snapshot.values()):
            raise ManifestDenied()
        manifest = await resolve_picture_manifest(db, selection, snapshot)
        if not compare_digest(manifest.digest, expected_digest):
            raise ManifestDenied()
        return await asyncio.to_thread(_assemble, manifest, snapshot)
    except (ValueError, TypeError, KeyError, AttributeError, OSError, subprocess.SubprocessError,
            ZeroDivisionError):
        raise ManifestDenied() from None
