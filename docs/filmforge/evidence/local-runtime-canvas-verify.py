"""Read the closed disposable migrated DB and match the browser and worker evidence."""
import collections
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

r = Path(sys.argv[1]).resolve()
assert r.parent == Path.cwd() / '.git/filmforge-s01'
assert r.name.startswith('live-integrated-')
j = json.loads((r / 'result.json').read_text())
with sqlite3.connect(f'file:{r}/studio.sqlite?mode=ro', uri=True) as c:
    c.row_factory = sqlite3.Row
    def q(sql):
        return [dict(x) for x in c.execute(sql)]
    assert q('pragma integrity_check') == [{'integrity_check': 'ok'}]
    assert q('pragma foreign_key_check') == []
    ones = ('projects', 'chapters', 'directing_sequences', 'generation_canvases', 'tasks', 'task_outputs', 'files', 'generation_canvas_runs', 'generation_canvas_run_nodes', 'generation_canvas_result_sets', 'generation_canvas_current_outputs', 'generation_canvas_run_receipts')
    zeros = ('generation_canvas_occupancies', 'directing_active_cuts', 'directing_takes', 'directing_cut_frames', 'directing_cut_take_references', 'directing_revisions')
    counts = {table: c.execute('select count(*) from ' + table).fetchone()[0] for table in ones + zeros}
    assert all(counts[t] == 1 for t in ones)
    assert all(counts[t] == 0 for t in zeros)
    a = j['accepted']
    t = q('select id,project_id,status,target_type,target_id,provider_task_id,worker_instance_id from tasks')[0]
    o = q('select * from task_outputs')[0]
    f = q('select id,storage_key,content_hash,size_bytes,duration_ms,delete_requested_at,deleted_at from files')[0]
    n = q('select id,run_id,canvas_id,card_id,task_id,status,result_set_id,current_output_updated,outputs from generation_canvas_run_nodes')[0]
    s = q('select id,node_id,canvas_id,card_id,outputs from generation_canvas_result_sets')[0]
    p = q('select * from generation_canvas_current_outputs')[0]
    g = q('select id,project_id,sequence_id,kind from generation_canvases')[0]
    assert t['id'] == a['task_ids'][0] == o['task_id'] == n['task_id']
    assert t['provider_task_id'] == 'demo-remote-video' and t['status'] == 'succeeded'
    assert t['target_type'] == 'canvas_node' and t['project_id'] == j['project']
    assert o['delivery_status'] == 'published' and o['delivery_reason'] == 'canvas_history'
    assert f['id'] == o['file_id'] == j['node']['outputs'][0]['file_id']
    assert n['id'] == s['node_id'] == j['node']['id'] == t['target_id'] and n['run_id'] == a['run_id']
    assert n['result_set_id'] == s['id'] == p['result_set_id'] and n['current_output_updated'] == 1
    assert n['canvas_id'] == s['canvas_id'] == p['canvas_id'] == g['id'] == j['canvas']
    assert g['sequence_id'] == j['sequence'] and g['project_id'] == j['project'] and g['kind'] == 'scene'
    assert n['card_id'] == s['card_id'] == p['card_id'] == 'm'
    assert json.loads(n['outputs']) == json.loads(s['outputs'])
    assert f['delete_requested_at'] is None and f['deleted_at'] is None
    assert f['storage_key'] == f"generated/{t['id']}/0"
    b = (r / 'media' / f['storage_key']).read_bytes()
    assert b == (r / 'fixture.mp4').read_bytes()
    assert hashlib.sha256(b).hexdigest() == f['content_hash'] and len(b) == f['size_bytes']
    worker = (r / 'worker.log').read_text()
    if (r/'restart.json').exists():
        restart = json.loads((r/'restart.json').read_text())
        resumed = (r/'worker-resumed.log').read_text()
        assert restart['firstExit'] == 0 and restart['firstPid'] != restart['second']['pid']
        assert restart['first'] == restart['stopped']
        assert restart['first']['id'] == restart['second']['task']['id'] == t['id']
        assert restart['first']['provider_task_id'] == restart['second']['task']['provider_task_id'] == t['provider_task_id']
        assert restart['first']['status'] == restart['second']['task']['status'] == 'running'
        assert restart['first']['last_polled_at'] != restart['second']['task']['last_polled_at']
        assert restart['first']['worker_instance_id'] != restart['second']['workerId']
        assert restart['first']['worker_instance_id'] in worker and restart['second']['workerId'] in resumed
        assert worker.count('MOCK POST') == 1 and resumed.count('MOCK POST') == 0
        assert worker.count('MOCK GET media.test') == 0 and resumed.count('MOCK GET media.test') == 1
        assert 'MOCK RUNNING' in worker and 'MOCK RUNNING' in resumed and 'WORKER STOP' in resumed
        assert 'MOCK GET fixture.test /v1/contents/generations/tasks/demo-remote-video' in resumed
        assert t['worker_instance_id'] == restart['first']['worker_instance_id']
    else:
        assert t['worker_instance_id'] in worker and worker.count('MOCK POST') == 1 and worker.count('MOCK GET') == 2
    assert 'WORKER STOP' in worker and j['errors'] == j['blocked'] == []
    summary = {'counts': counts, 'task': t, 'output': o, 'file': f, 'node': {k: v for k, v in n.items() if k != 'outputs'}, 'result_set': s['id'], 'canvas': g, 'network': dict(collections.Counter(str(x['status']) + ' ' + x['method'] for x in j['requests'])), 'integrity': 'ok', 'foreign_key_check': [], 'alembic': q('select version_num from alembic_version')}
    assert summary['alembic'] == [{'version_num': '174afba8895d'}]
c.close()
print(json.dumps(summary, indent=2))
(r / 'verify.json').write_text(json.dumps(summary, indent=2))
