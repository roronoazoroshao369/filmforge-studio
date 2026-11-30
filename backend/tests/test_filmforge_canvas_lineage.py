"""S20 offline candidate lineage proof; no editorial adoption or provider calls."""
from copy import deepcopy

import pytest
from fastapi import HTTPException
from sqlalchemy import select

from app.models.directing import ActiveCut, CutTakeReference, DirectingRevision, Sequence, Take
from app.models.generation_canvas import CanvasCurrentOutput, CanvasResultSet, CanvasRun, CanvasRunNode, GenerationCanvas
from app.models.studio import Chapter, FileItem, FileUsage, Project
from app.models.task import Task, TaskOutput
from app.services.directing.store import DirectingStore
from app.services.generation.media_execution import deliver_media
from app.services.task_service import TaskService, utcnow
from tests.test_generation_canvas_runs import runtime
from tests.test_generation_canvas_images import image_storage
from tests.test_generation_canvas_video import setup_video


async def complete(runtime, task_id, file_id):
    async with runtime.sessions.begin() as db:
        db.add(FileItem(id=file_id, name=file_id, type='video', storage_key=file_id + '.mp4',
                        content_type='video/mp4', duration_ms=2000))
        await db.flush()
        service = TaskService(db)
        assert await service.claim(task_id, worker_id='offline-fixture')
        assert await service.add_output(task_id, ordinal=0, file_id=file_id)
        assert (await service.finish(task_id, deliver=deliver_media)).status == 'succeeded'


async def rows(db):
    models = (Sequence, DirectingRevision, Take, ActiveCut, CutTakeReference, GenerationCanvas,
              CanvasRun, CanvasResultSet, CanvasRunNode, CanvasCurrentOutput, Task, TaskOutput, FileItem, FileUsage)
    return {model.__name__: sorted(
        (repr(tuple(deepcopy(getattr(row, col.name)) for col in model.__table__.columns))
         for row in await db.scalars(select(model)))) for model in models}


@pytest.mark.asyncio
@pytest.mark.parametrize('case, reason', [
    ('valid', None), ('rerun', None), ('foreign-project', 'Canvas not found'), ('foreign-scene', 'scene scope required'),
    ('stale', 'stale or unavailable video'), ('missing-pointer', 'missing current result'),
    ('missing-position', 'missing or ambiguous position'), ('withdrawn', 'stale or unavailable video'),
    ('non-video', 'stale or unavailable video'), ('foreign-usage', 'missing scoped history usage'),
    ('wrong-output', 'task output mismatch'), ('foreign-result', 'foreign result'),
    ('wrong-scene', 'scene identity mismatch'), ('retired-scene', 'scene retired'),
    ('observed-result', 'current result changed'), ('missing-delivery', 'invalid canvas delivery'),
    ('wrong-delivery', 'invalid canvas delivery'), ('wrong-delivery-status', 'invalid canvas delivery'),
])
async def test_current_candidate_lineage_is_read_only(runtime, image_storage, case, reason):
    from tests.filmforge_canvas_lineage_fixture import resolve_candidate

    async with runtime.sessions.begin() as db:
        db.add(Project(id='foreign', name='Foreign fixture', style='真人都市'))
        db.add(Chapter(id='fixture-chapter', project_id=runtime.project_id, index=1,
                       title='Synthetic scene', raw_text='Synthetic action'))
        await db.flush()
        scene = await DirectingStore(db, runtime.project_id).create_sequence(
            chapter_id='fixture-chapter', title='Synthetic scene', position=0)
        (await db.get(GenerationCanvas, runtime.canvas_id)).sequence_id = scene.id
    accepted, _ = await setup_video(runtime)
    task_id = accepted['task_ids'][0]
    file_id = 'candidate-video'
    await complete(runtime, task_id, file_id)
    state = (await runtime.client.get(runtime.url + '/runtime')).json()['data']
    current = state['current_outputs']['v'][0]
    node = state['runs'][0]['nodes'][0]
    assert current['basis_current'] and current['available']
    assert node['result_set_id'] == current['result_set_id']
    observed_result = node['result_set_id']
    if case in ('rerun', 'observed-result'):
        async with runtime.sessions() as db:
            prior = await rows(db)
        old_run, old_node, old_result = accepted['run_id'], node['id'], node['result_set_id']
        preview = (await runtime.client.post(runtime.url + '/precheck', json={'card_id': 'v'})).json()['data']
        assert preview['can_run']
        response = await runtime.client.post(runtime.url + '/runs', json={'request_id': 'rerun',
            'preview_token': preview['preview_token']})
        assert response.status_code == 200, response.text
        accepted = response.json()['data']
        task_id, file_id = accepted['task_ids'][0], 'replacement-video'
        await complete(runtime, task_id, file_id)
        state = (await runtime.client.get(runtime.url + '/runtime')).json()['data']
        node = next(run for run in state['runs'] if run['id'] == accepted['run_id'])['nodes'][0]
        assert node['result_set_id'] != old_result
        async with runtime.sessions() as db:
            assert (await db.get(CanvasRunNode, old_node)).basis_hash == (await db.get(CanvasRunNode, node['id'])).basis_hash
        assert state['current_outputs']['v'][0]['result_set_id'] == node['result_set_id']
        historical = await runtime.client.get(runtime.url + f'/runs/{old_run}/nodes/{old_node}/outputs/0/content')
        assert historical.status_code == 200, historical.text
        card = historical.json()['data']
        assert (card['type'], card['file_id'], card['origin']['node_id']) == ('content.video', 'candidate-video', old_node)
        async with runtime.sessions() as db:
            after = await rows(db)
            for model in ('CanvasRun', 'CanvasResultSet', 'CanvasRunNode', 'Task', 'TaskOutput', 'FileItem', 'FileUsage'):
                assert set(prior[model]) <= set(after[model])
    if case == 'stale':
        document = (await runtime.client.get(runtime.url)).json()['data']['document']
        document['cards'][-1]['config']['seed'] = 19
        response = await runtime.client.put(runtime.url, json={'request_id': 'new-seed',
            'expected_revision': 2, 'document': document})
        assert response.status_code == 200, response.text
        assert not (await runtime.client.get(runtime.url + '/runtime')).json()['data']['current_outputs']['v'][0]['basis_current']
    async with runtime.sessions.begin() as db:
        file = await db.get(FileItem, file_id)
        if case == 'missing-pointer':
            await db.delete(await db.get(CanvasCurrentOutput, (runtime.canvas_id, 'v')))
        elif case == 'withdrawn':
            file.delete_requested_at = utcnow()
        elif case == 'non-video':
            file.type = 'image'
        elif case == 'foreign-scene':
            db.add(Chapter(id='foreign-chapter', project_id='foreign', index=1, title='Foreign scene'))
            await db.flush()
            foreign_scene = await DirectingStore(db, 'foreign').create_sequence(
                chapter_id='foreign-chapter', title='Foreign scene', position=0)
            (await db.get(GenerationCanvas, runtime.canvas_id)).sequence_id = foreign_scene.id
        elif case == 'wrong-scene':
            other = await DirectingStore(db, runtime.project_id).create_sequence(
                chapter_id='fixture-chapter', title='Another scene', position=1)
            (await db.get(GenerationCanvas, runtime.canvas_id)).sequence_id = other.id
        elif case == 'retired-scene':
            (await db.get(Sequence, scene.id)).is_current = False
        elif case in ('missing-delivery', 'wrong-delivery', 'wrong-delivery-status'):
            output = await db.get(TaskOutput, (task_id, 0))
            assert (output.delivery_status, output.delivery_reason) == ('published', 'canvas_history')
            if case == 'missing-delivery':
                output.delivery_status = output.delivery_reason = None
            elif case == 'wrong-delivery':
                output.delivery_reason = 'candidate_take'
            else:
                output.delivery_status = 'skipped'
        elif case == 'foreign-usage':
            usage = await db.scalar(select(FileUsage).where(FileUsage.file_id == file.id,
                FileUsage.project_id == runtime.project_id, FileUsage.usage_kind == 'canvas_history'))
            assert usage is not None
            usage.project_id = 'foreign'
        elif case == 'foreign-result':
            (await db.get(CanvasResultSet, node['result_set_id'])).card_id = 'foreign-card'
        elif case == 'wrong-output':
            # Deliberate corruption in disposable SQLite, never a supported writer.
            db.add(FileItem(id='different', name='different', type='video', storage_key='different.mp4'))
            await db.flush()
            (await db.get(TaskOutput, (task_id, 0))).file_id = 'different'
    async with runtime.sessions() as db:
        before = await rows(db)
        project = 'foreign' if case == 'foreign-project' else runtime.project_id
        expected = dict(expected_sequence_id=scene.id,
                        expected_result_set_id=observed_result if case == 'observed-result' else node['result_set_id'])
        if case in ('valid', 'rerun'):
            candidate = await resolve_candidate(db, project, runtime.canvas_id, 'v', 0, **expected)
            output = await db.get(TaskOutput, (task_id, 0))
            assert (output.delivery_status, output.delivery_reason) == ('published', 'canvas_history')
            assert 'prompt_revision_id' not in (await db.get(Task, task_id)).input_snapshot
            assert candidate == dict(project_id=project, sequence_id=scene.id, canvas_id=runtime.canvas_id,
                card_id='v', run_id=accepted['run_id'], node_id=node['id'], task_id=task_id,
                result_set_id=node['result_set_id'], ordinal=0, file_id=file_id)
        else:
            with pytest.raises(HTTPException) as error:
                await resolve_candidate(db, project, runtime.canvas_id, 'v', 1 if case == 'missing-position' else 0, **expected)
            assert error.value.detail == reason
        assert not db.new and not db.dirty and not db.deleted
        assert await rows(db) == before
        assert not any(before[model] for model in ('DirectingRevision', 'Take', 'ActiveCut', 'CutTakeReference'))


@pytest.mark.asyncio
async def test_delivery_keeps_canvas_history_distinct_from_confirmed_unit_take(runtime, image_storage):
    """Real admission/settlement services, synthetic media; no provider or adoption writer."""
    from app.core.contracts.generation import GenerationCommand
    from app.services.generation.gate import GenerationEntityGate
    from app.services.generation.submission import GenerationSubmitter
    from tests.directing.samples import SOURCE, design_sample, plan_sample
    from tests.directing.test_store import frozen
    from tests.filmforge_canvas_lineage_fixture import resolve_candidate

    async with runtime.sessions.begin() as db:
        db.add(Chapter(id='fixture-chapter', project_id=runtime.project_id, index=1,
                       title='Synthetic scene', raw_text='Synthetic action'))
        await db.flush()
        store = DirectingStore(db, runtime.project_id)
        scene = await store.create_sequence(chapter_id='fixture-chapter', title='Synthetic scene', position=0)
        (await db.get(GenerationCanvas, runtime.canvas_id)).sequence_id = scene.id
        design = await frozen(store, scene.id, 'design', design_sample())
        payload = plan_sample(design.id)
        for unit in payload['units']:
            unit['model_id'] = runtime.model_id
        plan = await frozen(store, scene.id, 'plan', payload)
        prompt = await frozen(store, scene.id, 'prompt', {
            'plan_revision_id': plan.id, 'unit_id': 'u2', 'format_version': 'fixture-1',
            'text': '弟弟先停手再看门。', 'sources': [SOURCE],
            'decisions': [{'section_path': '/direction/viewpoint', 'disposition': 'text',
                           'explanation': '保留观察视点', 'text_excerpt': '弟弟先停手再看门'}],
        })

    admitted, _ = await setup_video(runtime)
    canvas_task_id = admitted['task_ids'][0]
    await complete(runtime, canvas_task_id, 'canvas-video')

    async with runtime.sessions.begin() as db:
        command = GenerationCommand.model_validate({
            'modality': 'video', 'operation': 'video_generation', 'delivery': 'async_polling',
            'target': {'kind': 'directing_unit', 'entity_id': prompt.id},
            'request': {'model_id': runtime.model_id, 'execution_prompt': prompt.payload['text'],
                        'operation_input': {'kind': 'video_generation', 'ratio': '16:9', 'seconds': 3}},
        })
        accepted = await GenerationSubmitter(entity_gate=GenerationEntityGate()).submit_async(db, command)
        directing_task_id = accepted.task_id
    await complete(runtime, directing_task_id, 'unit-video')

    async with runtime.sessions.begin() as db:
        canvas_task = await db.get(Task, canvas_task_id)
        unit_task = await db.get(Task, directing_task_id)
        assert (canvas_task.target_type, canvas_task.status) == ('canvas_node', 'succeeded')
        assert 'prompt_revision_id' not in canvas_task.input_snapshot
        assert (unit_task.target_type, unit_task.target_id, unit_task.status) == (
            'directing_unit', prompt.id, 'succeeded')
        assert unit_task.input_snapshot['prompt_revision_id'] == prompt.id
        assert unit_task.project_id == canvas_task.project_id == runtime.project_id
        for task_id, file_id, reason in [(canvas_task_id, 'canvas-video', 'canvas_history'),
                                         (directing_task_id, 'unit-video', 'candidate_take')]:
            output = await db.get(TaskOutput, (task_id, 0))
            assert (output.file_id, output.delivery_status, output.delivery_reason) == (file_id, 'published', reason)
        pointer = await db.get(CanvasCurrentOutput, (runtime.canvas_id, 'v'))
        candidate = await resolve_candidate(db, runtime.project_id, runtime.canvas_id, 'v', 0,
                                            expected_sequence_id=scene.id, expected_result_set_id=pointer.result_set_id)
        assert candidate['task_id'] == canvas_task_id and candidate['file_id'] == 'canvas-video'
        takes = list(await db.scalars(select(Take)))
        assert len(takes) == 1
        take = takes[0]
        assert (take.sequence_id, take.prompt_revision_id, take.plan_revision_id, take.unit_id,
                take.task_id, take.output_ordinal, take.file_id) == (
            scene.id, prompt.id, plan.id, 'u2', directing_task_id, 0, 'unit-video')
        assert take.annotation['review_status'] == 'unreviewed'
        usage = await db.scalar(select(FileUsage).where(FileUsage.file_id == take.file_id,
            FileUsage.project_id == runtime.project_id, FileUsage.chapter_id == 'fixture-chapter',
            FileUsage.usage_kind == 'directing_take', FileUsage.source_ref == take.id))
        assert usage is not None
        assert await db.get(ActiveCut, scene.id) is None
        store = DirectingStore(db, runtime.project_id)
        cut = await frozen(store, scene.id, 'cut', {'items': [
            {'kind': 'media', 'id': 'clip', 'take_id': take.id, 'timeline_start_ms': 0,
             'media_range': {'source_in_ms': 0, 'source_out_ms': 1000}},
        ]})
        cut_id, take_id = cut.id, take.id

    async with runtime.sessions.begin() as db:
        before = await rows(db)
        store = DirectingStore(db, runtime.project_id)
        with pytest.raises(ValueError, match='^task prompt revision mismatch$'):
            await store.register_take(prompt_revision_id=prompt.id, task_id=canvas_task_id, output_ordinal=0)
        assert not db.new and not db.dirty and not db.deleted
        assert await rows(db) == before
    async with runtime.sessions() as db:
        assert await rows(db) == before
        assert (await db.get(ActiveCut, scene.id)).revision_id == cut_id
        assert await db.get(CutTakeReference, (cut_id, take_id)) is not None
