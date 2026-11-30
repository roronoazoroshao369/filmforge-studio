import assert from 'node:assert/strict'
import {spawn,execFileSync} from 'node:child_process'
import {once} from 'node:events'
import {createServer as netServer} from 'node:net'
import {createServer as httpServer} from 'node:http'
import {writeFile,appendFile,realpath,readFile} from 'node:fs/promises'
import {existsSync} from 'node:fs'
import {basename,dirname} from 'node:path'
import {createHash} from 'node:crypto'
import {chromium} from 'playwright'
import {createServer} from 'vite'
import {openCanvasCard,closeCanvasDetails,closePrecheck} from './tests/generationCanvasWorkbench.browser-helpers.mjs'
const root=await realpath(process.cwd()+'/..'),cache=root+'/.git/filmforge-s01',run=await realpath(process.env.RUN)
assert.equal(dirname(run),cache);assert.match(basename(run),/^live-integrated-[A-Za-z0-9]+$/)
for(const dir of ['','backend/','front/'])for(const f of ['.env','.env.local','.env.development','.env.development.local'])assert.ok(!existsSync(root+'/'+dir+f))
const port=()=>new Promise((ok,no)=>{const s=netServer();s.on('error',no);s.listen(0,'127.0.0.1',()=>{const p=s.address().port;s.close(()=>ok(p))})})
const bp=await port(),fp=await port(),mp=await port(),api='http://127.0.0.1:'+bp,origin='http://127.0.0.1:'+fp,media='http://127.0.0.1:'+mp
const env={HOME:cache+'/test-home',PATH:cache+'/ffmpeg-n8.1-latest-linux64-gpl-8.1/bin:/usr/bin:/bin',PYTHONPATH:root+'/backend',RUN:run,DATABASE_URL:'sqlite+aiosqlite:///'+run+'/studio.sqlite',CORS_ORIGINS:origin,S3_PUBLIC_BASE_URL:media,AWS_EC2_METADATA_DISABLED:'true',PYTHONDONTWRITEBYTECODE:'1'}
const processes=[],errors=[],blocked=[],requests=[]
let server,browser,page,objectServer
const python=cache+'/venv/bin/python'
const launch=(role,args)=>{const p=spawn(python,[run+'/runtime.py',role,...args],{cwd:root+'/backend',env,stdio:['ignore','pipe','pipe']});processes.push(p);for(const s of [p.stdout,p.stderr])s.on('data',d=>{void appendFile(run+'/'+role+'.log',d)});return p}
const call=async(path,method='GET',body,expected=200)=>{const r=await fetch(api+path,{method,headers:{'Content-Type':'application/json'},...(body?{body:JSON.stringify(body)}:{})});const j=await r.json();assert.equal(r.status,expected,method+' '+path+' '+JSON.stringify(j).slice(0,800));console.log('HTTP',method,path,r.status);return j.data}
try{
execFileSync(python,[run+'/runtime.py','seed'],{cwd:root+'/backend',env,stdio:'inherit'})
objectServer=httpServer(async(req,res)=>{try{assert.match(req.url,/^\/generated\/[a-zA-Z0-9-]+\/0$/);assert.ok(['GET','HEAD'].includes(req.method));const data=await readFile(run+'/media'+req.url);res.setHeader('Content-Type','video/mp4');res.setHeader('Access-Control-Allow-Origin',origin);res.setHeader('Content-Length',data.length);res.end(req.method==='HEAD'?undefined:data)}catch{res.writeHead(404);res.end()}})
await new Promise(ok=>objectServer.listen(mp,'127.0.0.1',ok))
const backend=launch('api',[String(bp)]),worker=launch('worker',[])
let ready=false;for(let i=0;i<80;i++){try{if((await fetch(api+'/health')).ok){ready=true;break}}catch{};if(backend.exitCode!==null||worker.exitCode!==null)break;await new Promise(r=>setTimeout(r,200))}
assert.ok(ready)
process.env.VITE_BACKEND_URL=api
server=await createServer({root:process.cwd(),cacheDir:run+'/vite-cache',server:{host:'127.0.0.1',port:fp,strictPort:true,open:false,hmr:false,watch:{ignored:['**/*']}}});await server.listen()
console.log('LIVE',origin,api,media)
const studio='/api/v1/studio',raw='DEMO Lantern glows in a still courtyard.'
const project=await call(studio+'/projects','POST',{id:'demo-project',name:'DEMO Live Canvas',style:'真人都市'},201)
const chapter=await call(studio+'/chapters','POST',{id:'demo-chapter',project_id:project.id,title:'DEMO Chapter',raw_text:raw,index:0},201)
const cp=studio+'/projects/'+project.id+'/directing/chapters/'+chapter.id
const seq=await call(cp+'/sequences','POST',{title:'DEMO Lantern Scene',position:0,source_version:createHash('sha256').update(raw).digest('hex'),span:{start:0,end:raw.length}})
const canvas=await call(cp+'/sequences/'+seq.id+'/canvases','POST',{name:'DEMO Canvas Video',request_id:'live-canvas'})
const base=studio+'/generation-canvases/'+canvas.id, url=(suffix='')=>base+suffix+'?project_id='+project.id
const basis=canvas.document.cards[0];assert.equal(basis.text,raw)
const source={canvas_id:canvas.id,card_id:basis.id,port_id:'text',position:0}
const model={id:'m',type:'model.video',model_id:'demo-live-video',config:{ratio:'16:9',seconds:5,seed:7},input_bindings:[{id:'source-binding',source,input_port:'text'}],prompt:{segments:[{id:'source-reference',kind:'reference',binding_id:'source-binding'}]}}
const document={...canvas.document,cards:[basis,model],edges:[{id:'source-edge',source_card:basis.id,source_port:'text',target_card:'m',target_port:'text'}],input_order:{m:{text:['source-edge']}}}
await call(url(),'PUT',{request_id:'live-config',expected_revision:canvas.revision,document})
browser=await chromium.launch({headless:true})
const context=await browser.newContext({viewport:{width:1440,height:960},locale:'zh-CN',serviceWorkers:'block'})
await context.addInitScript(()=>localStorage.setItem('jellyfish_language','zh-CN'))
page=await context.newPage();page.setDefaultTimeout(15000);page.on('pageerror',e=>errors.push(e.message))
await page.route('**/*',r=>{const q=r.request(),u=new URL(q.url()),m=q.method();const allowed=[api,origin,media].includes(u.origin)&&(['GET','HEAD','OPTIONS'].includes(m)||(u.origin===api&&m==='POST'&&[base+'/precheck',base+'/runs'].includes(u.pathname)));if(!allowed){blocked.push(m+' '+u.origin+u.pathname);return r.abort()}return r.continue()})
page.on('response',r=>{if(r.url().startsWith(api+'/api/')||r.url().startsWith(media))requests.push({method:r.request().method(),path:new URL(r.url()).pathname,status:r.status()})})
await page.goto(origin+'/projects/'+project.id+'/chapters/'+chapter.id+'/sequences/'+seq.id+'/canvas-workbench?canvas='+canvas.id)
const detail=await openCanvasCard(page,'m')
const check=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname===base+'/precheck')
await detail.getByRole('button',{name:'预检运行',exact:true}).click()
const checkResp=await check;assert.equal(checkResp.status(),200)
const preview=(await checkResp.json()).data;assert.ok(preview.can_run,JSON.stringify(preview.diagnostics));assert.equal(preview.input.text,raw)
const modal=page.getByRole('region',{name:'运行预检',exact:true})
await modal.waitFor();await page.screenshot({path:run+'/precheck.png',fullPage:true})
const submitted=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname===base+'/runs')
await modal.getByRole('button',{name:'确认执行',exact:true}).click()
const sr=await submitted;assert.equal(sr.status(),200,await sr.text());const accepted=(await sr.json()).data
const replay=sr.request().postDataJSON()
console.log('UI RUN',JSON.stringify(accepted))
await writeFile(run+'/admission.json',JSON.stringify({project:project.id,chapter:chapter.id,sequence:seq.id,canvas:canvas.id,accepted},null,2))
let state,node
for(let i=0;i<80;i++){state=await call(url('/runtime'));node=state.runs.find(r=>r.id===accepted.run_id)?.nodes[0];if(['succeeded','failed','cancelled'].includes(node?.status))break;await new Promise(r=>setTimeout(r,500))}
assert.equal(node.status,'succeeded',JSON.stringify(node));assert.ok(node.current_output_updated);assert.equal(node.outputs.length,1);assert.equal(state.current_outputs.m[0].file_id,node.outputs[0].file_id)
assert.deepEqual(await call(url('/runs'),'POST',replay),accepted)
const file=node.outputs[0].file_id
await call(studio+'/files/'+file,'DELETE',null,409)
const historical=await call(url('/runs/'+accepted.run_id+'/nodes/'+node.id+'/outputs/0/content'))
assert.equal(historical.file_id,file)
await page.reload();await page.locator('[data-card-id="m"]').waitFor()
const reloaded=await openCanvasCard(page,'m')
const video=reloaded.getByRole('region',{name:'当前正式输出',exact:true}).locator('video')
await video.waitFor({timeout:20000});await video.evaluate(async e=>{e.muted=true;await e.play()})
assert.ok(await video.evaluate(e=>e.videoWidth===320&&e.videoHeight===180))
await page.screenshot({path:run+'/result.png',fullPage:true})
assert.deepEqual(errors,[]);assert.deepEqual(blocked,[]);assert.ok(requests.every(r=>[200,206].includes(r.status)),JSON.stringify(requests))
await writeFile(run+'/result.json',JSON.stringify({project:project.id,chapter:chapter.id,sequence:seq.id,canvas:canvas.id,accepted,node,current:state.current_outputs.m,errors,blocked,requests},null,2))
console.log('PASS current canvas UI to worker and reload')
}catch(e){console.error(e);if(page){console.log('PAGE',page.url(),(await page.locator('body').innerText()).slice(0,2500));await page.screenshot({path:run+'/failure.png',fullPage:true})}throw e}
finally{await browser?.close();await server?.close();if(objectServer)await new Promise(ok=>objectServer.close(ok));for(const p of processes.reverse()){if(p.exitCode===null&&p.signalCode===null){const closed=once(p,'close');p.kill('SIGTERM');await closed}console.log('STOP',p.pid,p.exitCode,p.signalCode)}await writeFile(run+'/network.json',JSON.stringify({errors,blocked,requests},null,2))}
