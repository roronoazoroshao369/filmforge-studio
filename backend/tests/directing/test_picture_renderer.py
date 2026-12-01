"""Application renderer contracts with real fixed records and temporal marker bytes."""

from dataclasses import FrozenInstanceError, replace
from hashlib import sha256
import subprocess
import json
from pathlib import Path

import pytest
from sqlalchemy import event

from app.models.studio import FileItem
from app.services.directing.picture_manifest import ManifestDenied, resolve_picture_manifest
from app.services.directing.picture_renderer import render_local_picture
from app.services.directing.store import DirectingStore
from tests.directing.test_picture_manifest import seed
from tests.directing.test_picture_master_fixture import clip
from tests.directing.test_store import database
from tests.directing.test_temporal_reshoot_fixture import marker


async def marker_seed(db, tmp_path):
    selection, take, staged, _ = await seed(db, tmp_path)
    for shot in (1, 2):
        path = tmp_path / f'marker-{shot}.mp4'
        raw = b''.join(b''.join(bytes([value])*40 for value in marker(shot, frame))*180
                       for frame in range(50))
        subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-f', 'rawvideo',
            '-pixel_format', 'gray', '-video_size', '320x180', '-framerate', '25',
            '-i', 'pipe:0', '-vf', 'setsar=1', '-c:v', 'libx264', '-threads', '1',
            '-pix_fmt', 'yuv420p', '-n', str(path)], input=raw, check=True, timeout=30)
        key = f'video{shot}'
        staged[key] = path.read_bytes()
        (await db.get(FileItem, key)).content_hash = sha256(staged[key]).hexdigest()
    return selection, take, staged


@pytest.mark.asyncio
@pytest.mark.parametrize('profile,width,height', [('portrait', 180, 320), ('landscape', 320, 180)])
async def test_render_pinned_picture(tmp_path, monkeypatch, profile, width, height):
    async with database(tmp_path) as sessions:
        async with sessions.begin() as db:
            selection, take, staged = await marker_seed(db, tmp_path)
        selection = replace(selection, profile=profile)
        async with sessions() as db:
            manifest = await resolve_picture_manifest(db, selection, staged)
        async with sessions.begin() as db:
            store = DirectingStore(db, 'p1')
            draft = await store.save_revision(selection.sequence_id, kind='cut',
                parent_id=selection.cut_revision_id, payload={'items': [clip('new', take, 800, 1200)]})
            new = await store.confirm_revision(draft.id, expected_version=draft.version, actor_id='author')
            active_id = new.id
        before = dict(staged)
        import tempfile
        temp = tmp_path / 'renderer-temp'
        temp.mkdir()
        monkeypatch.setattr(tempfile, 'tempdir', str(temp))
        async with sessions() as db:
            statements = []
            def capture(_conn, _cursor, sql, _params, _context, _many):
                statements.append(sql)
            engine = db.get_bind()
            event.listen(engine, 'before_cursor_execute', capture)
            try:
                result = await render_local_picture(db, selection, manifest.digest, staged)
            finally:
                event.remove(engine, 'before_cursor_execute', capture)
            assert statements and all(s.lstrip().upper().startswith('SELECT') for s in statements)
            assert not db.new and not db.dirty and not db.deleted
        assert not list(temp.iterdir())
        assert result.manifest_sha256 == manifest.digest
        assert result.picture_sha256 == sha256(result.content).hexdigest()
        assert (result.width, result.height, result.frame_count) == (width, height, 50)
        with pytest.raises(FrozenInstanceError):
            result.content = b''
        path = tmp_path / 'result.mp4'
        path.write_bytes(result.content)
        probe = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams',
            '-show_format', '-show_frames', '-of', 'json', str(path)], timeout=30))
        assert len(probe['streams']) == 1
        video = probe['streams'][0]
        assert (video['codec_name'], video['width'], video['height'], video['time_base'],
                video['start_pts'], video['duration_ts'], video['avg_frame_rate']) == (
                    'h264', width, height, '1/12800', 0, 25600, '25/1')
        assert [f['best_effort_timestamp'] for f in probe['frames']] == list(range(0, 25600, 512))
        assert float(probe['format']['duration']) == 2
        raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(path), '-f', 'rawvideo',
            '-pix_fmt', 'gray', '-'], timeout=30)
        expected = [(1, i) for i in range(20)] + [None]*10 + [(2, i) for i in range(10, 30)]
        assert len(raw) == width*height*50
        for i, identity in enumerate(expected):
            frame = raw[i*width*height:(i+1)*width*height]
            if identity is None:
                assert max(frame) <= 8, i
                continue
            for bit, value in enumerate(marker(*identity)):
                x = (2*bit+1)*width//16
                assert abs(frame[height//2*width+x] - value) <= 10, (i, bit)
            if profile == 'portrait':
                assert max(frame[:width*100]) <= 8
                assert max(frame[-width*100:]) <= 8
        assert staged == before
        async with sessions() as db:
            assert (await DirectingStore(db, 'p1').active_cut(selection.sequence_id)).id == active_id
            assert await resolve_picture_manifest(db, selection, staged) == manifest


@pytest.mark.asyncio
@pytest.mark.parametrize('case', ['digest', 'foreign', 'bytes', 'manifest', 'dirty', 'transaction', 'subprocess', 'bad-output', 'wrong-output', 'timeout',
    'stale-db', 'mutable-bytes', 'invalid-digest', 'too-many'])
async def test_denial_and_cleanup(tmp_path, monkeypatch, case):
    async with database(tmp_path) as sessions:
        async with sessions.begin() as db:
            selection, _, staged, _ = await seed(db, tmp_path)
        async with sessions() as db:
            manifest = await resolve_picture_manifest(db, selection, staged)
        digest = manifest.digest
        from app.services.directing import picture_renderer
        temp = tmp_path / 'renderer-temp'
        temp.mkdir()
        import tempfile
        monkeypatch.setattr(tempfile, 'tempdir', str(temp))
        if case == 'digest':
            digest = '0'*64
        elif case == 'foreign':
            selection = replace(selection, project_id='p2')
        elif case == 'bytes':
            staged['video1'] = staged['video2']
        elif case == 'manifest':
            selection = manifest
        elif case == 'stale-db':
            async with sessions.begin() as db:
                (await db.get(FileItem, 'video1')).content_hash = '0'*64
        elif case == 'mutable-bytes':
            staged['video1'] = bytearray(staged['video1'])
        elif case == 'invalid-digest':
            digest = manifest.digest.upper()
        elif case == 'too-many':
            staged.update({f'extra{i}': b'x' for i in range(29)})
        elif case in ('subprocess', 'bad-output', 'wrong-output', 'timeout'):
            original = subprocess.run
            def fault(args, **kwargs):
                if args[0] == 'ffmpeg':
                    if case == 'subprocess':
                        raise subprocess.CalledProcessError(1, args)
                    if case == 'timeout':
                        raise subprocess.TimeoutExpired(args, 120)
                    Path(args[-1]).write_bytes(staged['video1'] if case == 'wrong-output' else b'corrupt')
                    return subprocess.CompletedProcess(args, 0, b'', b'')
                return original(args, **kwargs)
            monkeypatch.setattr(picture_renderer.subprocess, 'run', fault)
        async with sessions() as db:
            if case == 'dirty':
                (await db.get(FileItem, 'video1')).name = 'unsaved'
            if case == 'transaction':
                await db.get(FileItem, 'video1')
            with pytest.raises(ManifestDenied):
                await render_local_picture(db, selection, digest, staged)
            assert not list(temp.iterdir())


@pytest.mark.asyncio
async def test_snapshot_survives_mutation_of_caller_mapping(tmp_path, monkeypatch):
    from app.services.directing import picture_renderer
    async with database(tmp_path) as sessions:
        async with sessions.begin() as db:
            selection, _, staged, _ = await seed(db, tmp_path)
        async with sessions() as db:
            manifest = await resolve_picture_manifest(db, selection, staged)
        async def resolve_and_mutate(db, selection, snapshot):
            result = await resolve_picture_manifest(db, selection, snapshot)
            staged['video1'] = b'changed after resolution'
            return result
        monkeypatch.setattr(picture_renderer, 'resolve_picture_manifest', resolve_and_mutate)
        async with sessions() as db:
            result = await render_local_picture(db, selection, manifest.digest, staged)
        assert staged['video1'] == b'changed after resolution'
        assert result.manifest_sha256 == manifest.digest
        assert result.frame_count == 50


@pytest.mark.asyncio
async def test_rechecks_resolved_source_digest_at_encode_boundary(tmp_path, monkeypatch):
    from app.services.directing import picture_renderer
    async with database(tmp_path) as sessions:
        async with sessions.begin() as db:
            selection, _, staged, _ = await seed(db, tmp_path)
        async with sessions() as db:
            manifest = await resolve_picture_manifest(db, selection, staged)
        async def resolve_and_corrupt(db, selection, snapshot):
            result = await resolve_picture_manifest(db, selection, snapshot)
            snapshot['video1'] = snapshot['video2']
            return result
        monkeypatch.setattr(picture_renderer, 'resolve_picture_manifest', resolve_and_corrupt)
        async with sessions() as db:
            with pytest.raises(ManifestDenied):
                await render_local_picture(db, selection, manifest.digest, staged)
