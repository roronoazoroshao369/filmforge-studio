import asyncio, os, sys, signal, json, socket
from pathlib import Path
from datetime import UTC, datetime
from botocore.exceptions import ClientError
import httpx
from app.core import storage
from app.core.db import async_session_maker, close_db
from app.bootstrap import bootstrap_all_registries
from app.models.llm import Provider, Model
from app.task_worker import TaskWorker
from app.core.dev_runtime import process_identity

run = Path(os.environ['RUN']).resolve()
assert run.parent == Path.cwd().parent / '.git/filmforge-s01'
assert run.name.startswith('live-integrated-')
assert os.environ['DATABASE_URL'] == 'sqlite+aiosqlite:///' + str(run / 'studio.sqlite')
original_connect = socket.socket.connect
def connect(sock, address):
    if sock.family in (socket.AF_INET, socket.AF_INET6) and address[0] not in ('127.0.0.1', '::1'):
        raise AssertionError('non-loopback socket denied')
    return original_connect(sock, address)
socket.socket.connect = connect
media = run / 'media'
media.mkdir(exist_ok=True)
def path(key):
    p = (media / key).resolve()
    assert p.is_relative_to(media)
    return p
async def upload(*, key, data, content_type, extra_args=None):
    p = path(key)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data.read() if hasattr(data,'read') else data)
    p.with_suffix('.meta').write_text(json.dumps({'content_type': content_type, 'extra': extra_args or {}}))
async def head(*, key):
    p = path(key)
    if not p.exists():
        raise ClientError({'Error': {'Code': 'NoSuchKey'}}, 'HeadObject')
    meta = json.loads(p.with_suffix('.meta').read_text())
    return storage.StoredFileInfo(key=key,url='unused',size=p.stat().st_size,content_type=meta['content_type'],extra=meta['extra'])
async def download(*, key, max_bytes=None):
    value=path(key).read_bytes()
    assert max_bytes is None or len(value)<=max_bytes
    return value
async def list_page(*, prefix, cursor=None, limit=100):
    print('MAINTENANCE',prefix,flush=True)
    return [],None
async def delete(*,key):
    raise AssertionError('unexpected storage delete')
storage.upload_file,storage.get_file_info,storage.download_file=upload,head,download
storage.list_files_page,storage.delete_file=list_page,delete
def provider(request):
    method,host,route=request.method,request.url.host,request.url.path
    print('MOCK',method,host,route,flush=True)
    if (method,host,route)==('POST','fixture.test','/v1/contents/generations/tasks'):
        body=json.loads(request.content)
        assert body['model']=='doubao-seedance'
        assert any('DEMO Lantern' in item.get('text','') for item in body['content'])
        return httpx.Response(200,json={'id':'demo-remote-video'})
    if (method,host,route)==('GET','fixture.test','/v1/contents/generations/tasks/demo-remote-video'):
        if os.environ.get('CANVAS_RESTART') == '1' and not (run/'release-provider').exists():
            print('MOCK RUNNING',flush=True)
            return httpx.Response(200,json={'status':'running'})
        return httpx.Response(200,json={'status':'succeeded','content':{'video_url':'https://media.test/output.mp4'}})
    if (method,host,route)==('GET','media.test','/output.mp4'):
        return httpx.Response(200,content=(run/'fixture.mp4').read_bytes(),headers={'Content-Type':'video/mp4'})
    raise AssertionError('unexpected provider request')
async def seed():
    bootstrap_all_registries()
    async with async_session_maker.begin() as db:
        db.add(Provider(id='demo-live-provider',provider_key='volcengine',name='DEMO local fixture',base_url='https://fixture.test/v1',api_key='test'))
        await db.flush()
        db.add(Model(id='demo-live-video',name='doubao-seedance',category='video',provider_id='demo-live-provider'))
    await close_db()
async def work():
    bootstrap_all_registries()
    async with httpx.AsyncClient(transport=httpx.MockTransport(provider),trust_env=False) as client:
        worker=TaskWorker(client=client)
        for sig in (signal.SIGTERM,signal.SIGINT):
            asyncio.get_running_loop().add_signal_handler(sig,worker.stopping.set)
        with process_identity('worker',worker_id=worker.worker_id):
            print('WORKER RUN',os.getpid(),worker.worker_id,flush=True)
            await worker.run()
        print('WORKER STOP',flush=True)
    await close_db()
if sys.argv[1]=='seed':
    asyncio.run(seed())
elif sys.argv[1]=='worker':
    asyncio.run(work())
else:
    import uvicorn
    from app.main import app
    uvicorn.run(app,host='127.0.0.1',port=int(sys.argv[2]))
