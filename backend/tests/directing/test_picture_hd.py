"""Native-HD synthetic picture and finishing contracts; no publication authority."""

from dataclasses import replace
from hashlib import sha256
import json
import struct
import subprocess
import tempfile
from time import monotonic

import pytest
from sqlalchemy import event

from app.models.studio import FileItem
from app.services.directing.picture_finishing import (
    CaptionCue, FinishingManifest, FinishingRequest, ToneSegment,
    plan_local_finishing, render_local_finishing,
)
from app.services.directing.picture_manifest import (
    GapSegment, ManifestDenied, MediaSegment, PictureManifest, PictureSelection,
    resolve_picture_manifest,
)
from app.services.directing.picture_renderer import render_local_picture
from app.services.directing.store import DirectingStore
from tests.directing.test_finishing_fixture import decode, rms, snapshot
from tests.directing.test_picture_manifest import seed
from tests.directing.test_picture_master_fixture import clip
from tests.directing.test_store import database
from tests.directing.test_temporal_reshoot_fixture import marker


CUES = (CaptionCue(3, 16, 'DEMO A'), CaptionCue(33, 47, 'DEMO B'))
SIZES = {1: (1280, 720), 2: (720, 1280)}
PROFILES = [('portrait_hd', 720, 1280), ('landscape_hd', 1280, 720)]


async def native_seed(db, tmp_path):
    selection, take, staged, _ = await seed(db, tmp_path)
    for shot, (w, h) in SIZES.items():
        path = tmp_path / f'native-{shot}.mp4'
        raw = b''.join(b''.join(bytes([v])*(w//8) for v in marker(shot, frame))*h
                       for frame in range(50))
        subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-f', 'rawvideo',
                        '-pixel_format', 'gray', '-video_size', f'{w}x{h}', '-framerate', '25',
                        '-i', 'pipe:0', '-vf', 'setsar=1', '-c:v', 'libx264', '-threads', '1',
                        '-pix_fmt', 'yuv420p', '-n', str(path)],
                       input=raw, check=True, timeout=30)
        key = f'video{shot}'
        staged[key] = path.read_bytes()
        row = await db.get(FileItem, key)
        row.content_hash, row.width, row.height = sha256(staged[key]).hexdigest(), w, h
        row.size_bytes = len(staged[key])
    return selection, take, staged


def check_picture_frames(path, width, height, captions):
    raw = decode(path, '-map', '0:v:0', '-f', 'rawvideo', '-pix_fmt', 'gray')
    expected = [(1, i) for i in range(20)] + [None]*10 + [(2, i) for i in range(10, 30)]
    size = width*height
    assert len(raw) == size*50
    threshold = bytes([0]*221 + [1]*35)
    for i, identity in enumerate(expected):
        pixels = raw[i*size:(i+1)*size]
        if identity is None:
            assert max(pixels) <= 8, i
        else:
            sw, sh = SIZES[identity[0]]
            fitted_w = min(width, height*sw//sh)//2*2
            fitted_h = min(height, width*sh//sw)//2*2
            offset_x = (width-fitted_w)//2
            for bit, value in enumerate(marker(*identity)):
                x = offset_x + (2*bit+1)*fitted_w//16
                for y in (height//2-4, height//2, height//2+4):
                    for dx in (-2, 0, 2):
                        assert abs(pixels[y*width+x+dx]-value) <= 10, (i, bit)
            if fitted_w < width:
                assert max(pixels[height//2*width:height//2*width+16]) <= 8
                assert max(pixels[(height//2+1)*width-16:(height//2+1)*width]) <= 8
            if fitted_h < height:
                assert max(pixels[:width*16]) <= 8
                assert max(pixels[-width*16:]) <= 8
        mask = pixels.translate(threshold)
        first, last = mask.find(b'\x01'), mask.rfind(b'\x01')
        visible = captions and (3 <= i < 16 or 33 <= i < 47)
        assert (first >= 0) == visible, i
        if visible:
            top, bottom = first//width, last//width
            rows = [mask[y*width:(y+1)*width] for y in range(top,bottom+1)]
            left = min(row.find(b'\x01') for row in rows if b'\x01' in row)
            right = max(row.rfind(b'\x01') for row in rows)
            assert left >= width//10 and right < width-width//10
            assert top >= height//10 and bottom < height-(height//5 if height>width else height//10)
            assert 35 <= bottom-top+1 <= 80, (i, top, bottom)  # 64px font, not 16px


def check_streams(path, width, height, finished):
    data = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams',
        '-show_format', '-show_frames', '-of', 'json', str(path)], timeout=30))
    assert len(data['streams']) == (2 if finished else 1)
    video = data['streams'][0]
    assert (video['codec_name'],video['width'],video['height'],video['time_base'],
            video['start_pts'],video['duration_ts'],video['avg_frame_rate'],
            video['sample_aspect_ratio'],video['pix_fmt']) == (
                'h264',width,height,'1/12800',0,25600,'25/1','1:1','yuv420p')
    assert [f['best_effort_timestamp'] for f in data['frames'] if f['media_type']=='video'] == list(range(0,25600,512))
    assert float(data['format']['duration']) == 2
    if finished:
        audio = data['streams'][1]
        assert (audio['codec_name'],audio['sample_rate'],audio['channels'],audio['time_base'],
                audio['start_pts'],audio['duration_ts']) == ('aac','48000',1,'1/48000',0,96000)
        samples = [v[0] for v in struct.iter_unpack('<f',decode(path,'-map','0:a:0',
            '-f','f32le','-ac','1','-ar','48000'))]
        assert 96000 <= len(samples) < 97024
        assert max(abs(v) for v in samples) < .5
        for i in range(50):
            level = rms(samples[i*1920:(i+1)*1920])
            assert (.07 < level < .18) if not 20 <= i < 30 else level < .015
        for start,end,hz in [(100,700,440),(1300,1900,660)]:
            window = samples[start*48:end*48]
            crossings = sum(a <= 0 < b for a,b in zip(window,window[1:]))
            assert abs(crossings/((end-start)/1000)-hz) < 5


@pytest.mark.asyncio
@pytest.mark.parametrize('profile,width,height',PROFILES)
async def test_native_hd_picture_to_finishing(tmp_path,monkeypatch,profile,width,height):
    async with database(tmp_path) as sessions:
        async with sessions.begin() as db:
            selection,take,staged = await native_seed(db,tmp_path)
        selection = replace(selection,profile=profile)
        async with sessions() as db:
            manifest = await resolve_picture_manifest(db,selection,staged)
            old = await resolve_picture_manifest(db,replace(selection,profile=profile[:-3]),staged)
        assert (manifest.width,manifest.height,manifest.frame_count) == (width,height,50)
        assert manifest.schema == old.schema == 'filmforge.picture-manifest.v1'
        assert [(s.source_width,s.source_height) for s in manifest.segments if isinstance(s,MediaSegment)] == list(SIZES.values())
        assert manifest.segments == old.segments and manifest.digest != old.digest
        request = FinishingRequest(selection,manifest.digest,CUES)
        async with sessions() as db:
            with pytest.raises(ManifestDenied):
                await render_local_picture(db,selection,old.digest,staged)
        async with sessions() as db:
            start = monotonic()
            picture = await render_local_picture(db,selection,manifest.digest,staged)
            picture_elapsed = monotonic()-start
        assert (picture.width,picture.height,picture.frame_count) == (width,height,50)
        assert picture.picture_sha256 == sha256(picture.content).hexdigest()
        picture_path = tmp_path/'hd-picture.mp4'
        picture_path.write_bytes(picture.content)
        check_streams(picture_path,width,height,False)
        check_picture_frames(picture_path,width,height,False)
        async with sessions() as db:
            start = monotonic()
            plan = await plan_local_finishing(db,request,staged)
            plan_elapsed = monotonic()-start
        assert plan.font_size == 64
        assert plan.safe_margins_px == (width//10,height//10,width//10,height//5 if height>width else height//10)
        assert plan.picture_sha256 == picture.picture_sha256
        assert plan.picture_manifest_sha256 == manifest.digest
        async with sessions.begin() as db:
            store = DirectingStore(db,'p1')
            draft = await store.save_revision(selection.sequence_id,kind='cut',
                parent_id=selection.cut_revision_id,payload={'items':[clip('new',take)]})
            new = await store.confirm_revision(draft.id,expected_version=draft.version,actor_id='author')
            active_id = new.id
        async with sessions() as db:
            before = await snapshot(db)
        sources = dict(staged)
        temp = tmp_path/'private-temp'
        temp.mkdir()
        monkeypatch.setattr(tempfile,'tempdir',str(temp))
        async with sessions() as db:
            statements = []
            engine = db.get_bind()
            def capture(_conn,_cursor,sql,_params,_context,_many):
                statements.append(sql)
            event.listen(engine,'before_cursor_execute',capture)
            try:
                start = monotonic()
                result = await render_local_finishing(db,request,staged,plan.digest)
                elapsed = monotonic()-start
            finally:
                event.remove(engine,'before_cursor_execute',capture)
            assert statements and all(s.lstrip().upper().startswith('SELECT') for s in statements)
        assert not list(temp.iterdir())
        assert result.manifest == plan
        assert result.master_sha256 == sha256(result.content).hexdigest()
        path = tmp_path/'hd-master.mp4'
        path.write_bytes(result.content)
        check_streams(path,width,height,True)
        check_picture_frames(path,width,height,True)
        assert staged == sources and picture_path.read_bytes() == picture.content
        async with sessions() as db:
            assert await snapshot(db) == before
            assert (await DirectingStore(db,'p1').active_cut(selection.sequence_id)).id == active_id
        print(f'{profile}: picture={len(picture.content)}B/{picture_elapsed:.3f}s '
              f'{picture.picture_sha256}; plan={plan_elapsed:.3f}s; master={len(result.content)}B/'
              f'{elapsed:.3f}s {result.master_sha256}')


@pytest.mark.asyncio
@pytest.mark.parametrize('frame_count',[250,251])
async def test_hd_timeline_limit_preserves_low_resolution_contract(tmp_path,frame_count):
    async with database(tmp_path) as sessions:
        async with sessions.begin() as db:
            selection,take,staged,_ = await seed(db,tmp_path)
            store = DirectingStore(db,'p1')
            draft = await store.save_revision(selection.sequence_id,kind='cut',
                parent_id=selection.cut_revision_id,payload={'items':[
                    clip('a',take),clip('b',take,0,800,frame_count*40-800)]})
            cut = await store.confirm_revision(draft.id,expected_version=draft.version,actor_id='author')
            selection = replace(selection,cut_revision_id=cut.id,cut_version=cut.version)
        async with sessions() as db:
            low = await resolve_picture_manifest(db,selection,staged)
            assert low.frame_count == frame_count
            for profile,_,_ in PROFILES:
                high = replace(selection,profile=profile)
                if frame_count == 250:
                    assert (await resolve_picture_manifest(db,high,staged)).frame_count == 250
                else:
                    with pytest.raises(ManifestDenied):
                        await resolve_picture_manifest(db,high,staged)
            with pytest.raises(ManifestDenied):
                await resolve_picture_manifest(db,replace(selection,profile='1080x1920'),staged)


@pytest.mark.asyncio
async def test_hd_stale_finishing_digest_and_wrong_geometry(tmp_path,monkeypatch):
    from app.services.directing import picture_finishing, picture_renderer
    async with database(tmp_path) as sessions:
        async with sessions.begin() as db:
            selection,_,staged,_ = await seed(db,tmp_path)
        async with sessions() as db:
            low = await resolve_picture_manifest(db,selection,staged)
            high = await resolve_picture_manifest(db,replace(selection,profile='portrait_hd'),staged)
        async with sessions() as db:
            old_plan = await plan_local_finishing(db,FinishingRequest(selection,low.digest,CUES),staged)
        assert old_plan.font_size == 16
        def unexpected(*args,**kwargs):
            pytest.fail('cross-profile finishing digest reached final encode')
        monkeypatch.setattr(picture_finishing,'_finish',unexpected)
        async with sessions() as db:
            with pytest.raises(ManifestDenied):
                await render_local_finishing(db,FinishingRequest(high.selection,high.digest,CUES),staged,old_plan.digest)
        async with sessions() as db:
            old_picture = await render_local_picture(db,selection,low.digest,staged)
        original = subprocess.run
        def wrong_geometry(args,**kwargs):
            if args[0]=='ffmpeg' and str(args[-1]).endswith('/picture.mp4'):
                from pathlib import Path
                Path(args[-1]).write_bytes(old_picture.content)
                return subprocess.CompletedProcess(args,0,b'',b'')
            return original(args,**kwargs)
        monkeypatch.setattr(picture_renderer.subprocess,'run',wrong_geometry)
        temp = tmp_path/'private-temp'
        temp.mkdir()
        monkeypatch.setattr(tempfile,'tempdir',str(temp))
        async with sessions() as db:
            with pytest.raises(ManifestDenied):
                await render_local_picture(db,high.selection,high.digest,staged)
        assert not list(temp.iterdir())


@pytest.mark.parametrize('profile,width,height,picture_digest,finish_digest',[
    ('portrait',180,320,'edb35cb88b812e1cc28fc75f1ecfd357d805b32105df569ec0b4eee8d1c2f18d',
     '0edf8fe3ce1058e8ef390551507ca630ad4093189bc47243d083a9dfba014d1c'),
    ('landscape',320,180,'9dd8ba6cb8097ea90b9c7a9b726c729381d4922f5e4b19ba4ff43f35a506c760',
     'e6b733e9af9a6d162efc19698b23c4f9f120b24da114c29fc1cacad725c1e194')])
def test_low_resolution_v1_golden_digest(profile,width,height,picture_digest,finish_digest):
    # Recorded against baseline ed89f25a before any app edit, independent of encoder.
    manifest = PictureManifest(PictureSelection('p','seq','cut',2,profile),'ch',1,'a'*64,width,height,50,(
        MediaSegment(0,20,'a','take1',1,'prompt1','plan','u1','task1',0,'file1','b'*64,50,320,180,0),
        GapSegment(20,10),
        MediaSegment(30,20,'b','take2',1,'prompt2','plan','u2','task2',0,'file2','c'*64,50,320,180,10)))
    plan = FinishingManifest(manifest.digest,'d'*64,'e'*64,width,height,50,CUES,
        (ToneSegment(0,20,440),ToneSegment(20,10,0),ToneSegment(30,20,660)),
        (width//10,height//10,width//10,height//5 if height>width else height//10))
    assert manifest.digest == picture_digest
    assert plan.font_size == 16 and plan.digest == finish_digest
