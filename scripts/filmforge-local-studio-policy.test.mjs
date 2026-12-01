import assert from 'node:assert/strict'
import {test} from 'node:test'
import {classifyRequest} from '../front/scripts/filmforge-local-studio-policy.mjs'
const host='127.0.0.1:18889', origin='http://'+host
const request=(method,url,headers={})=>classifyRequest({method,url,headers:{host,...headers}})
const post={origin,'content-type':'application/json'}
const chapter='/api/v1/studio/projects/p1/directing/chapters/c1'
test('real home and projects are served, never redirected to demo',()=>{
 for(const path of ['/','/projects','/projects/p1','/demo','/assets/index.js']) assert.equal(request('GET',path),'static')
})
test('only known harmless reads and manual creations reach local API',()=>{
 for(const path of ['/api/v1/studio/projects?page=1','/api/v1/studio/home/recent-canvases','/api/v1/studio/chapters/c1',chapter,chapter+'/sequences/s1/canvases','/api/v1/film/tasks','/health']) assert.equal(request('GET',path),'api')
 for(const path of ['/api/v1/studio/projects','/api/v1/studio/chapters',chapter+'/sequences',chapter+'/sequences/s1/canvases']) assert.equal(request('POST',path,post),'api')
})
test('no admin, generation, task submission, deletion or traversal',()=>{
 for(const [method,path] of [['GET','/api/v1/llm/providers'],['GET','/docs'],['GET','/openapi.json'],['POST',chapter+'/sequences/s1/storyboards'],['POST','/api/v1/film/tasks'],['DELETE','/api/v1/studio/projects/p1'],['POST','/api/v1/studio/projects/../projects'],['GET','/api%2fv1/studio/projects'],['GET','//api/v1/studio/projects'],['GET','/api/v1/studio/projects%2f..'],['GET','/api/v1/studio/projects/../chapters']]) assert.equal(request(method,path,post),'deny',method+' '+path)
})
test('reject other host and cross-origin or non-JSON writes',()=>{
 assert.equal(request('GET','/',{host:'example.com'}),'deny')
 assert.equal(request('GET','/',{host:'localhost:18889'}),'static')
 assert.equal(request('POST','/api/v1/studio/projects'),'deny')
 assert.equal(request('POST','/api/v1/studio/projects',{...post,origin:'https://example.com'}),'deny')
 assert.equal(request('POST','/api/v1/studio/projects',{...post,'content-type':'text/plain'}),'deny')
 assert.equal(request('GET','/api/v1/studio/projects',{origin:'https://example.com'}),'deny')
})
