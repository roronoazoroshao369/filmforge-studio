import assert from 'node:assert/strict'
import {spawn} from 'node:child_process'
import {once} from 'node:events'
import {createServer as netServer} from 'node:net'
import {writeFile,appendFile,realpath} from 'node:fs/promises'
import {existsSync} from 'node:fs'
import {basename,dirname} from 'node:path'
import {chromium} from 'playwright'
import {createServer} from 'vite'
// Run from front/ via stdin, only against an explicitly prepared disposable database.
const root=await realpath(process.cwd()+'/..')
const cache=await realpath(root+'/.git/filmforge-s01')
assert.ok(process.env.RUN, 'RUN must name a disposable test directory')
const run=await realpath(process.env.RUN)
assert.equal(dirname(run),cache)
assert.match(basename(run),/^live-integrated-[A-Za-z0-9]+$/)
assert.equal(await realpath(run+'/studio.sqlite'),run+'/studio.sqlite')
for(const file of ['.env','backend/.env','front/.env','front/.env.local','front/.env.development','front/.env.development.local']) {
  assert.equal(existsSync(root+'/'+file),false,'Refusing real environment file: '+file)
}
const port=()=>new Promise((ok,no)=>{const s=netServer();s.on('error',no);s.listen(0,'127.0.0.1',()=>{const p=s.address().port;s.close(()=>ok(p))})})
const bp=await port(), fp=await port(), api='http://127.0.0.1:'+bp, origin='http://127.0.0.1:'+fp
let backend,server,browser
const errors=[],blocked=[],requests=[]
const call=async(path,method='GET',body,expected=200)=>{const r=await fetch(api+path,{method,headers:{'Content-Type':'application/json'},...(body?{body:JSON.stringify(body)}:{})});const j=await r.json();assert.equal(r.status,expected,method+' '+path+' '+JSON.stringify(j).slice(0,500));console.log('HTTP',method,path,r.status);return j.data}
try {
backend=spawn(cache+'/venv/bin/python',['-m','uvicorn','app.main:app','--host','127.0.0.1','--port',String(bp)],{cwd:root+'/backend',env:{HOME:cache+'/test-home',PATH:'/usr/bin:/bin',DATABASE_URL:'sqlite+aiosqlite:///'+run+'/studio.sqlite',CORS_ORIGINS:origin,AWS_EC2_METADATA_DISABLED:'true',PYTHONDONTWRITEBYTECODE:'1'},stdio:['ignore','pipe','pipe']})
for(const s of [backend.stdout,backend.stderr])s.on('data',d=>{void appendFile(run+'/backend.log',d)})
let ready=false;for(let i=0;i<80;i++){try{if((await fetch(api+'/health')).ok){ready=true;break}}catch{};if(backend.exitCode!==null)break;await new Promise(r=>setTimeout(r,200))}
assert.ok(ready,'backend readiness')
process.env.VITE_BACKEND_URL=api
server=await createServer({root:process.cwd(),cacheDir:run+'/vite-cache',server:{host:'127.0.0.1',port:fp,strictPort:true,open:false,hmr:false,watch:{ignored:['**/*']}}});await server.listen()
console.log('LIVE',origin,api)
browser=await chromium.launch({headless:true})
const context=await browser.newContext({viewport:{width:1440,height:900},locale:'zh-CN',serviceWorkers:'block'})
await context.addInitScript(()=>localStorage.setItem('jellyfish_language','zh-CN'))
const page=await context.newPage();page.setDefaultTimeout(12000);page.on('pageerror',e=>errors.push(e.message))
await page.route('**/*',r=>{const q=r.request(),u=new URL(q.url()); const m=q.method();const allowedWrite=u.origin===api&&m==='POST'&&['/api/v1/studio/projects','/api/v1/studio/chapters'].includes(u.pathname);if(![api,origin].includes(u.origin)||(!['GET','HEAD','OPTIONS'].includes(m)&&!allowedWrite)){blocked.push(m+' '+u.origin+u.pathname);return r.abort()}return r.continue()})
page.on('response',r=>{if(r.url().startsWith(api+'/api/')) requests.push({method:r.request().method(),path:new URL(r.url()).pathname,status:r.status()})})
const name='DEMO Live Lantern Verified',title='DEMO Chapter One',raw='A traveler lights a lantern. A stranger crosses the bridge.'
await page.goto(origin+'/projects');await page.getByRole('button',{name:/新建项目/}).click()
const dialog=page.getByRole('dialog',{name:'新建短剧项目'});await dialog.getByRole('textbox',{name:/项目名称/}).fill(name)
const projectResp=page.waitForResponse(r=>r.url()===api+'/api/v1/studio/projects'&&r.request().method()==='POST')
await dialog.getByRole('button',{name:'创建并进入'}).click();const pr=await projectResp;assert.equal(pr.status(),201,await pr.text());const project=(await pr.json()).data
await page.waitForURL(u=>u.pathname==='/projects/'+project.id);await page.screenshot({path:run+'/project.png',fullPage:true})
console.log('UI PROJECT CREATED',project.id)
await page.goto(origin+'/projects/'+project.id+'?tab=chapters');await page.getByRole('button',{name:/新建章节/}).click()
await page.getByRole('textbox',{name:'章节名称',exact:true}).fill(title);await page.getByRole('textbox',{name:'章节原文',exact:true}).fill(raw)
const chapterResp=page.waitForResponse(r=>r.url()===api+'/api/v1/studio/chapters'&&r.request().method()==='POST')
await page.getByRole('button',{name:/创建并继续/}).click();const cr=await chapterResp;assert.equal(cr.status(),201,await cr.text());const chapter=(await cr.json()).data
console.log('UI CHAPTER CREATED',chapter.id)
const base='/api/v1/studio/projects/'+project.id+'/directing', cp=base+'/chapters/'+chapter.id
const source=await call(cp)
const body={title:'DEMO Lantern Scene',position:0,source_version:source.source_version,span:{start:0,end:raw.length}}
const scene=await call(cp+'/sequences','POST',body)
await call(cp+'/sequences','POST',body,409)
const canvas=await call(cp+'/sequences/'+scene.id+'/canvases','POST',{name:'DEMO Lantern Canvas',request_id:'live-smoke-canvas-02'})
const summaries=await call(cp+'/sequences/'+scene.id+'/canvases')
assert.equal(summaries.canvases.length,1);assert.equal(summaries.canvases[0].id,canvas.id)
const persisted=await call('/api/v1/studio/chapters/'+chapter.id);assert.equal(persisted.raw_text,raw);assert.equal(persisted.sequence_count,1)
await page.goto(origin+'/projects/'+project.id+'?tab=chapters');const row=page.getByRole('row').filter({hasText:title});await row.waitFor();await row.getByRole('button',{name:/工作台管理/}).waitFor();await page.screenshot({path:run+'/chapter.png',fullPage:true})
await row.getByRole('button',{name:/工作台管理/}).click();await page.waitForURL('**/workbench-management**');await page.getByText('1. DEMO Lantern Scene',{exact:true}).first().waitFor();await page.getByText('DEMO Lantern Canvas',{exact:true}).first().waitFor();await page.screenshot({path:run+'/scene.png',fullPage:true})
assert.deepEqual(errors,[]);assert.deepEqual(blocked,[]);assert.equal(requests.filter(r=>r.method==='POST'&&r.status===201).length,2);assert.ok(requests.every(r=>[200,201].includes(r.status)));console.log('PASS UI project+chapter; API scene+canvas; duplicate conflict; browser reload')
await writeFile(run+'/result.json',JSON.stringify({project:project.id,chapter:chapter.id,scene:scene.id,canvas:canvas.id,errors,blocked,requests},null,2))
} catch(e) { console.error(e); const p=browser?.contexts()[0]?.pages()[0]; if(p){console.log('PAGE',p.url(),(await p.locator('body').innerText()).slice(0,2500)); await p.screenshot({path:run+'/failure.png',fullPage:true})} throw e } finally {await browser?.close();await server?.close();if(backend&&backend.exitCode===null&&backend.signalCode===null){const closed=once(backend,'close');backend.kill('SIGTERM');await closed}console.log('CLEANUP',backend?.exitCode,backend?.signalCode);await writeFile(run+'/network.json',JSON.stringify({errors,blocked,requests},null,2))}
