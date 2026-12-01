// Owner's private local QA: static production build + explicitly limited API.
import assert from 'node:assert/strict'
import { existsSync, realpathSync } from 'node:fs'
import { basename, dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { preview } from 'vite'
import { classifyRequest } from './filmforge-local-studio-policy.mjs'

const front = fileURLToPath(new URL('../', import.meta.url))
const cache = realpathSync(resolve(front, '../.git/filmforge-s01'))
const run = realpathSync(process.env.RUN || '')
assert.equal(dirname(run), cache, 'Run must be in the isolated cache')
assert.match(basename(run), /^owner-studio-[A-Za-z0-9]+$/)
assert.equal(realpathSync(resolve(run, 'studio.sqlite')), resolve(run, 'studio.sqlite'))
assert.equal(realpathSync(resolve(run, 'dist')), resolve(run, 'dist'))
assert.ok(existsSync(resolve(run, 'dist/index.html')))
const target = 'http://127.0.0.1:18890'
const server = await preview({
  configFile: false,
  root: front,
  build: {outDir: resolve(run, 'dist')},
  preview: {
    host: '127.0.0.1', port: 18889, strictPort: true, open: false, cors: false,
    proxy: {'^/api/v1/': {target}, '^/health$': {target}},
  },
  plugins: [{
    name: 'filmforge-local-owner-qa',
    configurePreviewServer(server) {
      server.middlewares.use((req, res, next) => {
        if (classifyRequest(req) === 'deny') {
          res.writeHead(403, {'Content-Type': 'application/json', 'Cache-Control': 'no-store'})
          res.end(JSON.stringify({code: 403, message: 'Disabled in local Studio QA', data: null}))
          return
        }
        res.setHeader('Cache-Control', 'no-store')
        next()
      })
    },
  }],
})
console.log('READY http://127.0.0.1:18889/ (private local QA, not public ingress)')
process.on('SIGTERM', () => server.httpServer.close(() => process.exit(0)))
