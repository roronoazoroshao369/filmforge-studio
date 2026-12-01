"""Actual local application finishing, not a release or rights approval."""

from dataclasses import FrozenInstanceError, replace
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import tempfile

import pytest
from sqlalchemy import event

from app.models.studio import FileItem
from app.services.directing.picture_manifest import ManifestDenied, resolve_picture_manifest
from app.services.directing.picture_renderer import render_local_picture
from app.services.directing.picture_finishing import (
    CaptionCue, FinishingRequest, plan_local_finishing, render_local_finishing,
)
from app.services.directing.store import DirectingStore
from tests.directing.test_finishing_fixture import decode, rms, snapshot
from tests.directing.test_picture_master_fixture import clip
from tests.directing.test_picture_renderer import marker_seed
from tests.directing.test_store import database
from tests.directing.test_temporal_reshoot_fixture import marker


CUES = (CaptionCue(3, 16, 'DEMO A'), CaptionCue(33, 47, 'DEMO B'))


async def request_for(sessions, selection, staged):
    async with sessions() as db:
        manifest = await resolve_picture_manifest(db, selection, staged)
    return FinishingRequest(selection, manifest.digest, CUES)


def check_output(path, width, height):
    probe = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams',
        '-show_format', '-show_frames', '-of', 'json', str(path)], timeout=30))
    video, audio = probe['streams']
    assert (video['codec_name'], video['width'], video['height'], video['time_base'],
            video['start_pts'], video['duration_ts'], video['avg_frame_rate']) == (
                'h264', width, height, '1/12800', 0, 25600, '25/1')
    assert (audio['codec_name'], audio['sample_rate'], audio['channels'], audio['time_base'],
            audio['start_pts'], audio['duration_ts']) == ('aac', '48000', 1, '1/48000', 0, 96000)
    assert float(probe['format']['duration']) == 2
    frames = [f for f in probe['frames'] if f['media_type'] == 'video']
    assert [f['best_effort_timestamp'] for f in frames] == list(range(0, 25600, 512))
    raw = decode(path, '-map', '0:v:0', '-f', 'rawvideo', '-pix_fmt', 'gray')
    expected = [(1, i) for i in range(20)] + [None]*10 + [(2, i) for i in range(10, 30)]
    assert len(raw) == width*height*50
    for i, identity in enumerate(expected):
        pixels = raw[i*width*height:(i+1)*width*height]
        if identity is None:
            assert max(pixels) <= 8
        else:
            for bit, value in enumerate(marker(*identity)):
                x = (2*bit+1)*width//16
                for y in (height//2-4, height//2, height//2+4):
                    for dx in (-2, 0, 2):
                        assert abs(pixels[y*width+x+dx]-value) <= 10, (i, bit)
        bright = [j for j, p in enumerate(pixels) if p > 220]
        assert bool(bright) == (3 <= i < 16 or 33 <= i < 47), i
        if bright:
            xs, ys = [j % width for j in bright], [j // width for j in bright]
            assert min(xs) >= width//10 and max(xs) < width-width//10
            assert min(ys) >= height//10
            assert max(ys) < height-(height//5 if height>width else height//10)
    samples = [v[0] for v in struct.iter_unpack('<f', decode(path, '-map', '0:a:0',
        '-f', 'f32le', '-ac', '1', '-ar', '48000'))]
    assert 96000 <= len(samples) <= 97024
    assert max(abs(x) for x in samples) < .5
    for frame in range(50):
        level = rms(samples[frame*1920:(frame+1)*1920])
        assert (level < .015 if 20 <= frame < 30 else .07 < level < .18), (frame, level)
    for start, end, hz in [(100, 700, 440), (1300, 1900, 660)]:
        window = samples[start*48:end*48]
        crossings = sum(a <= 0 < b for a, b in zip(window, window[1:]))
        assert abs(crossings / ((end-start)/1000) - hz) < 5


@pytest.mark.asyncio
@pytest.mark.parametrize('profile,width,height', [('portrait',180,320), ('landscape',320,180)])
async def test_local_finishing_pinned_history(tmp_path, monkeypatch, profile, width, height):
    async with database(tmp_path) as sessions:
        async with sessions.begin() as db:
            selection, take, staged = await marker_seed(db, tmp_path)
        selection = replace(selection, profile=profile)
        request = await request_for(sessions, selection, staged)
        async with sessions() as db:
            picture = await render_local_picture(db, selection, request.picture_manifest_sha256, staged)
        async with sessions() as db:
            plan = await plan_local_finishing(db, request, staged)
        assert plan.picture_sha256 == sha256(picture.content).hexdigest()
        assert plan.picture_manifest_sha256 == request.picture_manifest_sha256
        assert plan.digest == sha256(plan.canonical_json.encode()).hexdigest()
        assert plan.cues == CUES
        assert [(s.start_frame,s.frame_count,s.frequency_hz) for s in plan.audio] == [
            (0,20,440),(20,10,0),(30,20,660)]
        assert (plan.width,plan.height,plan.frame_count) == (width,height,50)
        with pytest.raises(FrozenInstanceError):
            plan.width = 0
        async with sessions.begin() as db:
            store = DirectingStore(db,'p1')
            draft = await store.save_revision(selection.sequence_id,kind='cut',
                parent_id=selection.cut_revision_id,payload={'items':[clip('new',take,800,1200)]})
            new = await store.confirm_revision(draft.id,expected_version=draft.version,actor_id='author')
            active_id = new.id
        async with sessions() as db:
            before = await snapshot(db)
        source_before = dict(staged)
        temp = tmp_path/'finish-temp'
        temp.mkdir()
        monkeypatch.setattr(tempfile,'tempdir',str(temp))
        async with sessions() as db:
            statements = []
            def capture(_conn,_cursor,sql,_params,_context,_many):
                statements.append(sql)
            engine = db.get_bind()
            event.listen(engine,'before_cursor_execute',capture)
            try:
                result = await render_local_finishing(db,request,staged,plan.digest)
            finally:
                event.remove(engine,'before_cursor_execute',capture)
            assert statements and all(sql.lstrip().upper().startswith('SELECT') for sql in statements)
            assert not db.new and not db.dirty and not db.deleted
        assert not list(temp.iterdir())
        assert result.manifest == plan
        assert result.master_sha256 == sha256(result.content).hexdigest()
        assert sha256(picture.content).hexdigest() == plan.picture_sha256
        assert result.master_sha256 != plan.picture_sha256
        with pytest.raises(FrozenInstanceError):
            result.content = b''
        path = tmp_path/'finished.mp4'
        path.write_bytes(result.content)
        check_output(path,width,height)
        assert staged == source_before
        async with sessions() as db:
            assert await snapshot(db) == before
            assert (await DirectingStore(db,'p1').active_cut(selection.sequence_id)).id == active_id


@pytest.mark.asyncio
@pytest.mark.parametrize('case', ['digest','changed-cue','foreign','bytes','picture-digest',
    'cross-cut','caller-picture','caller-plan','overlap','gap','out-of-range','off-grid',
    'text','mutable-cues','bool-frame','dirty','existing-transaction','stale-db',
    'encode-failure','timeout','bad-output','wrong-output','short-audio','font','one-media'])
async def test_finishing_denies_and_cleans(tmp_path, monkeypatch, case):
    from app.services.directing import picture_finishing as service
    async with database(tmp_path) as sessions:
        async with sessions.begin() as db:
            selection, take, staged = await marker_seed(db,tmp_path)
        request = await request_for(sessions,selection,staged)
        async with sessions() as db:
            plan = await plan_local_finishing(db,request,staged)
        expected = plan.digest
        temp = tmp_path/'finish-temp'
        temp.mkdir()
        monkeypatch.setattr(tempfile,'tempdir',str(temp))
        if case == 'digest':
            expected = '0'*64
        elif case == 'changed-cue':
            request = replace(request,cues=(CaptionCue(4,16,'DEMO A'),CUES[1]))
        elif case == 'foreign':
            request = replace(request,picture=replace(selection,project_id='p2'))
        elif case == 'bytes':
            staged['video1'] = staged['video2']
        elif case == 'picture-digest':
            request = replace(request,picture_manifest_sha256='0'*64)
        elif case == 'cross-cut':
            async with sessions.begin() as db:
                store = DirectingStore(db,'p1')
                draft = await store.save_revision(selection.sequence_id,kind='cut',
                    parent_id=selection.cut_revision_id,payload={'items':[
                        clip('a',take,200,1000),clip('b',take,400,1200,1200)]})
                new = await store.confirm_revision(draft.id,expected_version=draft.version,actor_id='author')
                other = replace(selection,cut_revision_id=new.id,cut_version=new.version)
            request = await request_for(sessions,other,staged)
        elif case == 'caller-picture':
            async with sessions() as db:
                request = await render_local_picture(db,selection,request.picture_manifest_sha256,staged)
        elif case == 'caller-plan':
            request = plan
        elif case in ('overlap','gap','out-of-range','off-grid','text','mutable-cues','bool-frame'):
            cues = {
                'overlap': (CaptionCue(3,16,'DEMO A'),CaptionCue(15,19,'DEMO B')),
                'gap': (CaptionCue(19,21,'DEMO A'),),
                'out-of-range': (CaptionCue(33,51,'DEMO B'),),
                'off-grid': (CaptionCue(3.5,16,'DEMO A'),),
                'text': (CaptionCue(3,16,"DEMO A:fontfile=x"),),
                'mutable-cues': list(CUES),
                'bool-frame': (CaptionCue(True,16,'DEMO A'),),
            }[case]
            request = replace(request,cues=cues)
            async with sessions() as db:
                with pytest.raises(ManifestDenied):
                    await plan_local_finishing(db,request,staged)
        elif case == 'stale-db':
            async with sessions.begin() as db:
                (await db.get(FileItem,'video1')).content_hash = '0'*64
        elif case == 'one-media':
            async with sessions.begin() as db:
                store = DirectingStore(db,'p1')
                draft = await store.save_revision(selection.sequence_id,kind='cut',
                    parent_id=selection.cut_revision_id,payload={'items':[clip('a',take)]})
                new = await store.confirm_revision(draft.id,expected_version=draft.version,actor_id='author')
                other = replace(selection,cut_revision_id=new.id,cut_version=new.version)
            request = replace(await request_for(sessions,other,staged),cues=())
            async with sessions() as db:
                with pytest.raises(ManifestDenied):
                    await plan_local_finishing(db,request,staged)
        elif case == 'font':
            monkeypatch.setattr(service,'_FONT',tmp_path/'missing.ttf')
        elif case in ('encode-failure','timeout','bad-output','wrong-output','short-audio'):
            original = subprocess.run
            def fault(args,**kwargs):
                if args[0] == 'ffmpeg' and args[-1] == 'finished.mp4':
                    if case == 'encode-failure':
                        raise subprocess.CalledProcessError(1,args)
                    if case == 'timeout':
                        raise subprocess.TimeoutExpired(args,30)
                    if case == 'short-audio':
                        result = original(args,**kwargs)
                        cwd = Path(kwargs['cwd'])
                        original(['ffmpeg','-v','error','-nostdin','-i','finished.mp4',
                            '-map','0:v:0','-map','0:a:0','-c:v','copy',
                            '-af','atrim=end_sample=94080','-c:a','aac','-n','short.mp4'],
                            cwd=cwd,capture_output=True,check=True,timeout=30)
                        probe = json.loads(subprocess.check_output(['ffprobe','-v','error',
                            '-show_streams','-of','json',str(cwd/'short.mp4')],timeout=30))
                        assert probe['streams'][0]['duration_ts'] == 25600
                        assert probe['streams'][1]['duration_ts'] == 94080
                        (cwd/'short.mp4').replace(cwd/'finished.mp4')
                        return result
                    (Path(kwargs['cwd'])/args[-1]).write_bytes(
                        staged['video1'] if case == 'wrong-output' else b'corrupt')
                    return subprocess.CompletedProcess(args,0,b'',b'')
                return original(args,**kwargs)
            monkeypatch.setattr(service.subprocess,'run',fault)
        async with sessions() as db:
            if case == 'dirty':
                (await db.get(FileItem,'video1')).name = 'unsaved'
            if case == 'existing-transaction':
                await db.get(FileItem,'video1')
            with pytest.raises(ManifestDenied):
                await render_local_finishing(db,request,staged,expected)
        assert not list(temp.iterdir())


@pytest.mark.asyncio
async def test_stale_finishing_digest_never_reaches_final_encode(tmp_path, monkeypatch):
    from app.services.directing import picture_finishing as service
    async with database(tmp_path) as sessions:
        async with sessions.begin() as db:
            selection, _, staged = await marker_seed(db,tmp_path)
        request = await request_for(sessions,selection,staged)
        async with sessions() as db:
            plan = await plan_local_finishing(db,request,staged)
        changed = replace(request,cues=(CaptionCue(4,16,'DEMO A'),CUES[1]))
        async with sessions() as db:
            new = await plan_local_finishing(db,changed,staged)
        assert new.picture_sha256 == plan.picture_sha256
        assert new.digest != plan.digest
        def unexpected(*args,**kwargs):
            pytest.fail('stale digest reached final encode')
        monkeypatch.setattr(service,'_finish',unexpected)
        async with sessions() as db:
            with pytest.raises(ManifestDenied):
                await render_local_finishing(db,changed,staged,plan.digest)
