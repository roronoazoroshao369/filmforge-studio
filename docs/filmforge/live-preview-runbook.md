# Shared live QA — FilmForgeStudio MCP

Owner directive 2026-12-01: after each code slice passes its required tests, rebuild/reload the affected runtime, live-test the new version, report the actual URL, artifact identity, scope and blockers. Do not serve failing or unreviewed changes as an accepted preview. Keep prior builds and owner test data; no automatic updates outside an active agent session. A backend-only unbound service is not exposed by a frontend rebuild; test its actual application integration and report the missing UI/API.

## Current evidence (2026-12-01)

- Workspace /home/mussa/Desktop/filmforge-studio/repo. Baseline ed89f25a4aeec9d0f80c3caf66beb58f361ee5be plus the tested HD slice. No frontend source changes. Node 24.22.3, corepack pnpm 9.15.9 from front/; existing locked dependencies. Root corepack default unexpectedly fetched pnpm 12.23.0, not used to build.
- TypeScript + Vite build exit 0, proc_a190293d, .git/filmforge-s01/owner-live-preview-PweMws/build.log. Existing CSS and large-chunk warnings. Fresh dist in that run directory, prior front/dist preserved.
- Local DEMO http://127.0.0.1:18889/demo, proc_7c3c2419, verify liveness before reuse. Loopback only, read-only synthetic demo, no backend or worker, not a full Studio. Root 302 to /demo; demo 200 text/html; local protected API 403; MP4 200 video/mp4, PNG 200 image/png. HTTP asset hashes equal build: JS 978b6a970459d281f705cc50cdcf5cf865bdcdbec5b31052bd4e8a8b6d835428, CSS e856864e13c072eca4fefc4381113a3bf19f82be3735fd408b2f089896ce3cf7, MP4 c88c98e6c0a41956fd76416a52786b36da5f86cb0c4716e02082f2794443c149, PNG da065e2fedac0239495d616d54ba422b9400e10ed1fa9342caf380befed07718.
- Existing browser suite against actual served build exit 0, proc_cd4d7eab: desktop/mobile, media playback, missing project/media error, zero forbidden requests/page errors/overflow. Local screenshot/logs in run directory; no owner visual signoff.
- Public existing https://filmforge-preview.musashishao.tech/ and /api/v1/studio/projects 530; root body Cloudflare error 1033. Historical filmforge-preview-frontend.service and filmforge-preview-tunnel.service not-found; no matching registered units observed. Public origin/service identity not verified, public 403 unverified. Port 18090 is another service; do not alter it. No new host/tunnel/DNS/ingress, paid provider, private data or production changes.

## Rebuild and smoke

From repo root, verify Git, environment file absence, port ownership, locked toolchain, no unrelated changes. Do not reuse a production database. Use a fresh run directory; stop only the previously verified owned preview process when switching. Example build:

```sh
ROOT="$PWD"
CACHE="$ROOT/.git/filmforge-s01"
RUN=$(mktemp -d "$CACHE/owner-live-preview-XXXXXX")
export PATH="$CACHE/node-v24.22.3-linux-x64/bin:$PATH"
export COREPACK_ENABLE_NETWORK=0
cd front
corepack pnpm --version # must be 9.15.9
corepack pnpm exec tsc && corepack pnpm exec vite build --outDir "$RUN/dist"
```

Serve the new dist only after exit 0. Use FilmForgeStudio process_start from front with RUN exported and the following Vite preview middleware, only on verified free loopback port 18889; no API proxy, no public exposure. Keep previous dist for rollback. Do not start a second listener or kill unrelated services.

```js
import {preview} from 'vite';
const server=await preview({root:process.cwd(),build:{outDir:process.env.RUN+'/dist'},preview:{host:'127.0.0.1',port:18889,strictPort:true,open:false},plugins:[{name:'owner-demo-only',configurePreviewServer(s){s.middlewares.use((req,res,next)=>{const p=new URL(req.url,'http://127.0.0.1:18889').pathname;if(!['GET','HEAD'].includes(req.method)||p==='/api'||p.startsWith('/api/')){res.statusCode=403;res.end('Forbidden');return;}if(p==='/'){res.statusCode=302;res.setHeader('Location','/demo');res.end();return;}if(p==='/demo'||p.startsWith('/demo/')||p.startsWith('/assets/')||p.startsWith('/demo-media/')||p==='/env.js'||p==='/logo.svg'){next();return;}res.statusCode=404;res.end('Demo only');});}}]});
console.log('READY http://127.0.0.1:18889/demo');
process.on('SIGTERM',()=>server.httpServer.close(()=>process.exit(0)));
```

Run Node with --input-type=module via stdin; preserve process ID. Verify HTTP status/MIME and compare served JS/CSS/MP4/PNG SHA256 to fresh dist. Then from front/:

```sh
FILMFORGE_DEMO_ORIGIN=http://127.0.0.1:18889 JELLYFISH_BROWSER_OUTPUT="$RUN/browser" node tests/filmforgeDemo.browser.mjs
```

For actual backend UI/API tests, use fresh migrated/seeded isolated runtime documented in [SQLite compatibility](evidence/local-runtime-sqlite-compatibility.md) and [Canvas worker](evidence/local-runtime-canvas-worker.md). Keep provider/storage boundary doubles and no real provider; local-user is not production authentication. Never expose admin or isolated mutable backend publicly. Public recovery is prioritized when the existing authorized origin/service is verifiable; deploy only through that existing approved path and verify public 200, MIME, exact hashes, same browser suite and protected 403. No changes to ingress or credentials as a workaround. If blocked, report actual local scope and public blocker; continue one authorized product slice per session.
