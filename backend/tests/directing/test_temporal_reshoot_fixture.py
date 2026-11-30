"""S35: synthetic fixed-record temporal trim through portrait finishing."""
import json
import struct
import subprocess
from copy import deepcopy

import pytest
from sqlalchemy import select

from app.models.directing import ActiveCut, CutTakeReference, Take
from app.models.studio import FileItem
from app.models.task import TaskOutput
from app.services.directing.store import DirectingStore
from tests.directing.finishing_fixture import finish_master
from tests.directing.picture_master_fixture import build_manifest, render_picture
from tests.directing.test_finishing_fixture import CUES, decode, rms, snapshot
from tests.directing.test_picture_master_fixture import clip, digest
from tests.directing.test_store import database, frozen, output, setup_story


def marker(shot, frame):
    # Six frame-index bits and two shot-identity bits, low/high gray below captions.
    return tuple(180 if (frame | (shot << 6)) & (1 << bit) else 48 for bit in range(8))


def make_source(path, shot):
    raw = b''.join(b''.join(bytes([value]) * 40 for value in marker(shot, frame)) * 180
                   for frame in range(50))
    subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-f', 'rawvideo',
                    '-pixel_format', 'gray', '-video_size', '320x180', '-framerate', '25',
                    '-i', 'pipe:0', '-c:v', 'libx264', '-threads', '1',
                    '-pix_fmt', 'yuv420p', '-n', str(path)], input=raw, check=True, timeout=30)


def check_frames(path, width, height, expected, captions=False):
    raw = decode(path, '-map', '0:v:0', '-f', 'rawvideo', '-pix_fmt', 'gray')
    size = width * height
    assert len(raw) == size * len(expected)
    for index, identity in enumerate(expected):
        pixels = raw[index*size:(index+1)*size]
        if identity is None:
            assert max(pixels) <= 8, index
        else:
            for bit, value in enumerate(marker(*identity)):
                x = (2*bit+1)*width//16
                # Multiple interior samples, away from scale transitions and caption band.
                for y in (height//2-4, height//2, height//2+4):
                    for dx in (-2, 0, 2):
                        actual = pixels[y*width+x+dx]
                        assert abs(actual-value) <= 10, (index, identity, bit, actual, value)
        bright = [i for i, value in enumerate(pixels) if value > 220]
        visible = captions and (3 <= index < 16 or 33 <= index < 47)
        assert bool(bright) == visible, index
        if bright:
            xs, ys = [i % width for i in bright], [i // width for i in bright]
            assert min(xs) >= width//10 and max(xs) < width-width//10
            assert min(ys) >= height//10 and max(ys) < height-height//5


def check_finished(path):
    probe = json.loads(subprocess.check_output(['ffprobe', '-v', 'error',
        '-show_streams', '-show_format', '-of', 'json', str(path)], timeout=30))
    assert len(probe['streams']) == 2
    video, audio = probe['streams']
    assert (video['codec_name'], video['width'], video['height'], video['r_frame_rate'],
            video['time_base'], int(video['nb_frames'])) == ('h264', 180, 320, '25/1', '1/12800', 50)
    assert (audio['codec_name'], audio['sample_rate'], audio['channels']) == ('aac', '48000', 1)
    assert float(video['start_time']) == float(audio['start_time']) == 0
    assert float(video['duration']) == float(audio['duration']) == float(probe['format']['duration']) == 2.0
    raw = decode(path, '-map', '0:a:0', '-f', 'f32le', '-ac', '1', '-ar', '48000')
    samples = [v[0] for v in struct.iter_unpack('<f', raw)]
    assert 96000 <= len(samples) <= 97024
    assert max(abs(x) for x in samples) < 0.5
    for frame in range(50):
        level = rms(samples[frame*1920:(frame+1)*1920])
        assert (level < 0.015 if 20 <= frame < 30 else 0.07 < level < 0.18), (frame, level)
    for start, end, hz in [(100, 700, 440), (1300, 1900, 660)]:
        window = samples[start*48:end*48]
        crossings = sum(a <= 0 < b for a, b in zip(window, window[1:]))
        assert abs(crossings / ((end-start)/1000) - hz) < 5


@pytest.mark.asyncio
async def test_temporal_reshoot_through_portrait_finishing(tmp_path):
    paths, hashes, take_ids = {}, {}, []
    async with database(tmp_path) as sessions:
        async with sessions.begin() as db:
            store, sequence, _, _, prompts = await setup_story(db)

            async def add_source(shot, prompt):
                fid, tid = f'video{shot}', f'task{shot}'
                path = tmp_path / f'{fid}.mp4'
                make_source(path, shot)
                check_frames(path, 320, 180, [(shot, i) for i in range(50)])
                paths[fid], hashes[fid] = path, digest(path)
                file = await db.get(FileItem, fid)
                if file is None:
                    file = FileItem(id=fid, type='video', name='synthetic reshoot',
                                    storage_key='files/reshoot.mp4')
                    db.add(file)
                file.duration_ms, file.content_hash = 2000, hashes[fid]
                await db.flush()
                await output(db, prompt, tid, fid)
                take = await store.register_take(prompt_revision_id=prompt, task_id=tid, output_ordinal=0)
                assert (take.task_id, take.output_ordinal, take.file_id) == (tid, 0, fid)
                assert (await db.get(TaskOutput, (tid, 0))).file_id == fid
                assert (await store.register_take(prompt_revision_id=prompt, task_id=tid,
                                                  output_ordinal=0)).id == take.id
                take_ids.append(take.id)
                return take

            first = await add_source(1, prompts[0])
            second = await add_source(2, prompts[1])
            a = await frozen(store, sequence, 'cut', {'items': [
                clip('a', first.id, 200, 1000, 0), clip('b', second.id, 400, 1200, 1200)]})
            a_id, a_payload = a.id, deepcopy(a.payload)
            a_manifest = await build_manifest(store, sequence, a_id, paths, 180, 320)
            before = await snapshot(db)
            replacement = await add_source(3, prompts[0])
            assert (replacement.sequence_id, replacement.prompt_revision_id, replacement.plan_revision_id,
                    replacement.unit_id) == (first.sequence_id, first.prompt_revision_id,
                                             first.plan_revision_id, first.unit_id)
            assert (await db.get(ActiveCut, sequence, populate_existing=True)).revision_id == a_id
            payload = deepcopy(a_payload)
            payload['items'][0]['take_id'] = replacement.id
            b = await store.save_revision(sequence, kind='cut', payload=payload, parent_id=a_id)
            assert b.parent_id == a_id and b.confirmed_at is None
            assert (await db.get(ActiveCut, sequence, populate_existing=True)).revision_id == a_id
            b = await store.confirm_revision(b.id, expected_version=b.version, actor_id='author')
            b_id = b.id
            assert b_id != a_id and b.payload == payload
            after = await snapshot(db)
            for model, rows in before.items():
                if model != 'ActiveCut':
                    assert set(rows) <= set(after[model]), model

        async with sessions() as db:
            store = DirectingStore(db, 'p1')
            assert await snapshot(db) == after
            assert (await db.get(ActiveCut, sequence)).revision_id == b_id
            assert set(await db.scalars(select(Take.id))) == set(take_ids)
            refs = set((await db.execute(select(CutTakeReference.revision_id, CutTakeReference.take_id))).all())
            assert refs == {(a_id, take_ids[0]), (a_id, take_ids[1]),
                            (b_id, take_ids[2]), (b_id, take_ids[1])}
            manifests = [await build_manifest(store, sequence, rid, paths, 180, 320) for rid in (a_id, b_id)]
            assert manifests[0] == a_manifest
            segments = manifests[0]['segments']
            assert [(s['kind'], s['timeline_start_ms'], s['duration_ms']) for s in segments] == [
                ('media', 0, 800), ('gap', 800, 400), ('media', 1200, 800)]
            assert [(s['source_in_ms'], s['source_out_ms']) for s in (segments[0], segments[2])] == [(200, 1000), (400, 1200)]
            assert manifests[1]['segments'] == [dict(segments[0], take_id=take_ids[2],
                file_id='video3', sha256=hashes['video3']), *segments[1:]]
            masters = []
            for label, shot, manifest in zip(('a', 'b'), (1, 3), manifests):
                expected = [(shot, i) for i in range(5, 25)] + [None]*10 + [(2, i) for i in range(10, 30)]
                picture, master = tmp_path/f'picture-{label}.mp4', tmp_path/f'finished-{label}.mp4'
                receipt = render_picture(manifest, paths, picture)
                check_frames(picture, 180, 320, expected)
                picture_hash = digest(picture)
                finish_master(manifest, picture, receipt, CUES, master)
                check_frames(master, 180, 320, expected, captions=True)
                check_finished(master)
                assert digest(picture) == picture_hash
                assert receipt.picture_sha256 == picture_hash
                record = dict(manifest, manifest_sha256=receipt.manifest_sha256,
                              picture_sha256=picture_hash, master_sha256=digest(master))
                sidecar = master.with_suffix('.json')
                sidecar.write_text(json.dumps(record, indent=2), encoding='utf-8')
                assert json.loads(sidecar.read_text(encoding='utf-8')) == record
                masters.append(digest(master))
                print(f'{master.name}: sha256={masters[-1]} picture_sha256={picture_hash}')
            assert masters[0] != masters[1]
            assert {fid: digest(path) for fid, path in paths.items()} == hashes
            assert len(set(hashes.values())) == 3
            assert await snapshot(db) == after
            assert not db.dirty and not db.new and not db.deleted
            print(f'synthetic source sha256={hashes}')
