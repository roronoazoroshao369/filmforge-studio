// Live owner QA against the existing guarded local build. Synthetic data only.
import assert from 'node:assert/strict'
import {writeFile, realpath} from 'node:fs/promises'
import {basename, dirname} from 'node:path'
import {chromium} from 'playwright'
const run=await realpath(process.env.RUN)
assert.match(basename(run),/^owner-studio-[A-Za-z0-9]+$/)
assert.equal(dirname(run),await realpath('../.git/filmforge-s01'))
const origin='http://127.0.0.1:18889'
const errors=[], blocked=[], requests=[]
const call=async(path,method='GET',body,expected=200)=>{
 const r=await fetch(origin+path,{method,headers:{Origin:origin,'Content-Type':'application/json'},...(body?{body:JSON.stringify(body)}:{})})
 const j=await r.json();assert.equal(r.status,expected,method+' '+path+' '+JSON.stringify(j).slice(0,300));return j.data
}
const browser=await chromium.launch({headless:true})
let context,page
try{
 context=await browser.newContext({viewport:{width:1440,height:900},locale:'zh-CN',serviceWorkers:'block'})
 await context.addInitScript(()=>localStorage.setItem('jellyfish_language','zh-CN'))
 page=await context.newPage();page.setDefaultTimeout(12000);page.on('pageerror',e=>errors.push(e.message))
 await page.route('**/*',r=>{const q=r.request(),u=new URL(q.url());if(u.origin!==origin){blocked.push(u.origin);return r.abort()}return r.continue()})
 page.on('response',r=>{if(r.url().startsWith(origin+'/api/')) requests.push({method:r.request().method(),path:new URL(r.url()).pathname,status:r.status()})})
 const first=await page.goto(origin+'/');assert.equal(first.status(),200);assert.equal(new URL(page.url()).pathname,'/')
 await page.getByRole('heading',{name:'工作概览'}).waitFor()
 assert.equal(await page.getByRole('heading',{name:/DEMO — FilmForge Studio/}).count(),0)
 const name='QA — Lantern Project',title='QA — Chapter One',raw='A traveler lights a lantern. A stranger crosses the bridge.'
 await page.goto(origin+'/projects');await page.getByRole('button',{name:/新建项目/}).click()
 const dialog=page.getByRole('dialog',{name:'新建短剧项目'});await dialog.getByRole('textbox',{name:/项目名称/}).fill(name)
 const prPromise=page.waitForResponse(r=>new URL(r.url()).pathname==='/api/v1/studio/projects'&&r.request().method()==='POST')
 await dialog.getByRole('button',{name:'创建并进入'}).click()
 const pr=await prPromise;assert.equal(pr.status(),201,await pr.text());const project=(await pr.json()).data
 await page.waitForURL(u=>u.pathname==='/projects/'+project.id);await page.screenshot({path:run+'/project.png',fullPage:true})
 await page.goto(origin+'/projects/'+project.id+'?tab=chapters');await page.getByRole('button',{name:/新建章节/}).click()
 await page.getByRole('textbox',{name:'章节名称',exact:true}).fill(title);await page.getByRole('textbox',{name:'章节原文',exact:true}).fill(raw)
 const crPromise=page.waitForResponse(r=>new URL(r.url()).pathname==='/api/v1/studio/chapters'&&r.request().method()==='POST')
 await page.getByRole('button',{name:/创建并继续/}).click()
 const cr=await crPromise;assert.equal(cr.status(),201,await cr.text());const chapter=(await cr.json()).data
 const cp='/api/v1/studio/projects/'+project.id+'/directing/chapters/'+chapter.id
 const source=await call(cp)
 const body={title:'QA Lantern Scene',position:0,source_version:source.source_version,span:{start:0,end:raw.length}}
 const scene=await call(cp+'/sequences','POST',body);await call(cp+'/sequences','POST',body,409)
 const canvas=await call(cp+'/sequences/'+scene.id+'/canvases','POST',{name:'QA Lantern Canvas',request_id:'owner-local-canvas-01'})
 const summaries=await call(cp+'/sequences/'+scene.id+'/canvases');assert.equal(summaries.canvases[0].id,canvas.id)
 const persisted=await call('/api/v1/studio/chapters/'+chapter.id);assert.equal(persisted.raw_text,raw);assert.equal(persisted.sequence_count,1)
 await page.goto(origin+'/projects/'+project.id+'?tab=chapters');const row=page.getByRole('row').filter({hasText:title});await row.waitFor()
 await row.getByRole('button',{name:/工作台管理/}).click();await page.waitForURL('**/workbench-management**');await page.getByText('1. QA Lantern Scene',{exact:true}).first().waitFor();await page.getByText('QA Lantern Canvas',{exact:true}).first().waitFor()
 await page.screenshot({path:run+'/scene.png',fullPage:true})
 await page.goto(origin+'/');await page.getByRole('link',{name}).first().waitFor();await page.screenshot({path:run+'/home.png',fullPage:true})
 assert.deepEqual(errors,[]);assert.deepEqual(blocked,[]);assert.ok(requests.every(r=>[200,201].includes(r.status)),JSON.stringify(requests.filter(r=>![200,201].includes(r.status))))
 const desktopOverflow=await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth)
 const mobile=await browser.newContext({viewport:{width:390,height:844},locale:'vi-VN',serviceWorkers:'block'})
 await mobile.addInitScript(()=>localStorage.setItem('jellyfish_language','vi-VN'))
 const mp=await mobile.newPage();mp.on('pageerror',e=>errors.push(e.message));await mp.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort())
 await mp.goto(origin+'/');await mp.getByRole('link',{name}).first().waitFor();await mp.screenshot({path:run+'/home-vi-mobile.png',fullPage:true})
 const mobileOverflow=await mp.evaluate(()=>document.documentElement.scrollWidth>innerWidth)
 assert.deepEqual(errors,[]);await mobile.close()
 await writeFile(run+'/browser-result.json',JSON.stringify({project:project.id,chapter:chapter.id,scene:scene.id,canvas:canvas.id,errors,blocked,requests,desktopOverflow,mobileOverflow},null,2))
 console.log('PASS real home, project/chapter browser creation, sequence/canvas real API, reload',JSON.stringify({desktopOverflow,mobileOverflow,requests:requests.length}))
}catch(e){console.error(e);if(page)await page.screenshot({path:run+'/failure.png',fullPage:true});throw e}
finally{await browser.close()}
