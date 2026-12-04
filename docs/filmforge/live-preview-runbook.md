# Shared live QA — FilmForgeStudio MCP

Owner directives 2026-12-01: use actual Studio to test new code together; rebuild/reload affected runtime after GREEN, live-test correct build, verify identity/hash and report URL + scope. No default DEMO for private owner QA. Keep old build and owner QA database; no untested deploy, automatic outside-session work, worker/provider, private/production data. No new ingress/tunnel/DNS/host. Public preview remains read-only isolated fixture with protected API403, never expose this mutable local backend.

## Current actual private Studio

[Evidence](evidence/local-owner-studio.md). Run .git/filmforge-s01/owner-studio-Uu3xN7, pointer .git/filmforge-s01/owner-studio-path. Frontend http://127.0.0.1:18889/ (current proc_b0c798ce), backend 127.0.0.1:18890 (current proc_f264e10b, replaced prior proc_f500142a on 04/12 06:47 ICT), reverify liveness after MCP reconnect. Historical frontend proc_96e6b803 was replaced at 21:23 by proc_a93ffb0b; proc_be4fd067 replaced that at 22:04; proc_b0c798ce replaced proc_be4fd067 at 22:27. 2026-12-03 15:35 ICT restored both previously stopped loopback processes with the exact existing dist and isolated QA DB after transient MCP outage (cause unproven). Fresh read-only smoke/security/hash/SQLite integrity PASS; DB hash/size/mtime unchanged, no migrate/seed/rebuild/reset/new ingress. See [P1 evidence](evidence/p1-production-home.md). Historical proc_574fc3b7/proc_74aca861 no longer current. Historical initial P0 evidence (not rerun on recovery): Root 200 no redirect, actual UI project/chapter write to isolated migrated SQLite, scene/canvas real API; browser exit0 desktop/mobile, 45 desktop API responses, no page errors, integrity OK and zero tasks. JS/CSS served exact hashes. Limited read/manual creation only. /demo available explicitly. Provider/admin/task mutations denied at gateway. Local host only; not authentication, not owner remote access. Backend direct loopback unprotected: never expose it. No worker/storage/live generation/HD UI. Original demo-only service is historical (was 302 root to demo), not to be restarted as owner Studio. Public existing https://filmforge-preview.musashishao.tech/ 530/Cloudflare1033, protected403 unverified; no verified origin/service.


**2026-12-03 21:23 ICT — historical owner preview:** frontend proc_a93ffb0b/PID6610, backend proc_f500142a/PID3068607 unchanged. SceneObjectPreparation return refresh runtime patch built and activated after two full native GREEN and adjacent regressions; exact source/test hashes in P1 evidence. Receipt .git/filmforge-s01/live-build-scene-c96e3296-MPEQr0/, backup owner-studio-Uu3xN7/dist-before-scene-S8DnAW, all12 staged/disk/served hashes verified, JS index-DgtR76WE.js SHA256 f51231b8e89dc933a0a358582d0383fece11be6560a55902d3a741d8b25ae2c9, QA DB hash/size/mtime preserved. Readonly smoke PASS on 4 viewports and 32 API GET200, 5 security GET403. Objects route mounted but object GET/retry403 expected guard; full poll race verified only on isolated native fixture. Public root/protected530, protected403 unverified. No new ingress or provider.

**2026-12-03 22:06 ICT — historical rebuilt owner preview:** Actual local Studio frontend http://127.0.0.1:18889/ proc_be4fd067 PID181165, backend http://127.0.0.1:18890/health proc_f500142a PID3068607 unchanged. Exact staged tsc/vite exit0, verified candidate hashes before/after, full12-file staged and last-good manifests. Controlled stop only old proc_a93ffb0b PID6610, last-good backup owner-studio-Uu3xN7/dist-before-guidance-6cL5Bj; activated new staged dist, same documented loopback gateway, no backend restart. Receipt .git/filmforge-s01/live-build-guidance-6f73302a-WZZHUO/; 22:04 ICT HTTP smoke 12/12 served=disk=staged, JS index-DxM3Aop9.js SHA256 6bf50f1580da6541bae55635c5ec09badf7fbebf738a63c098103c5b6cf42a0a, CSS/env unchanged. 5 basic GET200 + 5 security GET403. Initial browser smoke desktop PASS then closed-page error (cause unproven; no full PASS); short unique TMPDIR retry 22:05:23 ICT exit0 5.689s, four zh1440/en768/vi768/vi390 root200/no redirect, 32 API GET200, zero errors/overflow/mutations/external, contexts closed. Existing guarded objects route summary200, objects GET/retry403 expected error (3 API200+2 expected403). Browser receipt browser-live/retry-short-tmp/. Guarded real canvas shell 22:06:06 ICT exit0 1.733s; 4 discovery GET200, real list200/document403, root200/no redirect, guard error/empty doc visible, UI API2×200+1×403, graphMounted=false/fullEditorExercised=false, no pageerrors/mutations/external, contexts closed. Receipt browser-live/canvas-shell/result.json. Full closed-tooltip behavior exercised in isolated native, not owner gateway. Post-browser 22:06:23–24 ICT PID/identity and 12/12 hashes/5 GET200/5 security GET403 again; QA DB immutable ro integrityOK/FK0/tasks0 SHA256 43c77b296a30a061afaa4a8c1602979529a01273b5d9cdaa97f3a6313bff54dc size999424 mtime1796111743 unchanged. Public https://filmforge-preview.musashishao.tech/ root/protected530, public403 unverified. GET-only, no fresh POST probe/no new ingress/provider/DB mutation; no rollback needed.

**2026-12-03 22:28 ICT — current rebuilt owner preview:** Actual loopback QA frontend http://127.0.0.1:18889/ proc_b0c798ce PID263021 (replaced verified proc_be4fd067 PID181165 only after GREEN), backend http://127.0.0.1:18890/health proc_f500142a PID3068607 unchanged. Receipt .git/filmforge-s01/live-build-context-menu-69caa839-4ZLq31/; backup owner-studio-Uu3xN7/dist-before-context-menu-qd1Z0d. Exact staged=disk=served12/12, JS index-LYEHS52L.js SHA256 4dc153d647e9c70386c0b6ab4ed7ce0de351b256b99c1e33c4df7808dcfda144, CSS/env unchanged. HTTP5 basic GET200/5 security GET403. Fresh 22:27:55–22:28:02 ICT 4 viewport/locale roots200/no redirect, 32 API GET200, zero overflows/errors/external/mutation; guarded actual objects summary200/object+retry403; guarded canvas list200/document403, graphMounted=false/fullEditorExercised=false. Full context menu exercised in isolated native fixture only. Post-browser22:28:19 exact process/hash/guard/DB and old backup preservation verified; SQLite immutable readonly integrityOK/FK0/tasks0 SHA256 43c77b296a30a061afaa4a8c1602979529a01273b5d9cdaa97f3a6313bff54dc size999424 mtime1796111743 unchanged. Public root/protected530; 403 unverified. GET-only, no fresh POST probe/new ingress/provider/DB write/rollback.

**New backend-only restart — 04/12/2026 06:48:15–20 ICT: backend-only activation after full pytest1712/62skip/0fail and Pylint10/10; verified old proc_f500142a PID3068607 stopped and absent, same authorized loopback 18890 and exact source hash 3d98fbd849a83cabbf891503aab2ce05e0638e39971dcd59054cc2c902b29fc0, new proc_f264e10b PID1499575 running/startup complete. Frontend proc_b0c798ce PID263021 unchanged, no dist swap. Independent receipt .git/filmforge-s01/post-backend-restart-readonly-FIB9WB/: 5 GET200/5 guarded GET403 before and after actual 4084ms Chromium, zh1440/en768/vi768/vi390 root200/no redirect, real project+3 links,32 API GET200, no error/overflow/external/mutation; all contexts/browser closed, service workers blocked. Live disk/served/prior staged12/12, last-good12/12; JS index-LYEHS52L.js SHA256 4dc153d647e9c70386c0b6ab4ed7ce0de351b256b99c1e33c4df7808dcfda144. QA DB SHA256 43c77b296a30a061afaa4a8c1602979529a01273b5d9cdaa97f3a6313bff54dc size999424 mtimeNs1796111743792052607 unchanged, immutable integrityOK/FK0/tasks/input/output0. Public root/protected530, protected403 unverified. No fresh POST/owner DB write/provider/ingress. Full editor/SSE write lock verified only isolated tests; readonly live smoke is not that behavior.**

## Initial private QA setup (fresh isolated DB only)

From verified repo root /home/mussa/Desktop/filmforge-studio/repo. Ensure no real .env or override in root/backend/front, check port ownership, frozen cache and clean source. Do not reuse production DB. Stop only previously verified owned processes, not unrelated service port18090. Keep last-known-good build.

```sh
ROOT="$PWD"
CACHE="$ROOT/.git/filmforge-s01"
RUN=$(mktemp -d "$CACHE/owner-studio-XXXXXX")
printf '%s\n' "$RUN" > "$CACHE/owner-studio-path"
(
  cd backend
  env -i HOME="$CACHE/test-home" PATH=/usr/bin:/bin DATABASE_URL="sqlite+aiosqlite:///$RUN/studio.sqlite" AWS_EC2_METADATA_DISABLED=true PYTHONDONTWRITEBYTECODE=1 "$CACHE/venv/bin/python" -m app.scripts.migrate_database &&
  env -i HOME="$CACHE/test-home" PATH=/usr/bin:/bin DATABASE_URL="sqlite+aiosqlite:///$RUN/studio.sqlite" AWS_EC2_METADATA_DISABLED=true PYTHONDONTWRITEBYTECODE=1 "$CACHE/venv/bin/python" -m app.scripts.seed_system_data
)
(
  cd front
  env -i HOME="$HOME" PATH="$CACHE/node-v24.22.3-linux-x64/bin:/usr/bin:/bin" COREPACK_ENABLE_NETWORK=0 VITE_BACKEND_URL="" corepack pnpm exec tsc &&
  env -i HOME="$HOME" PATH="$CACHE/node-v24.22.3-linux-x64/bin:/usr/bin:/bin" COREPACK_ENABLE_NETWORK=0 VITE_BACKEND_URL="" corepack pnpm exec vite build --outDir "$RUN/dist"
)
```

Run two MCP process_start commands with explicit repo cwd, after build and migration exit0. Backend:

```sh
cd /home/mussa/Desktop/filmforge-studio/repo
CACHE="$PWD/.git/filmforge-s01"
RUN=$(cat "$CACHE/owner-studio-path")
cd backend
exec env -i HOME="$CACHE/test-home" PATH="$CACHE/ffmpeg-n8.1-latest-linux64-gpl-8.1/bin:/usr/bin:/bin" DATABASE_URL="sqlite+aiosqlite:///$RUN/studio.sqlite" CORS_ORIGINS="http://127.0.0.1:18889,http://localhost:18889" AWS_EC2_METADATA_DISABLED=true PYTHONDONTWRITEBYTECODE=1 "$CACHE/venv/bin/python" -m uvicorn app.main:app --host 127.0.0.1 --port 18890
```

Frontend:

```sh
cd /home/mussa/Desktop/filmforge-studio/repo
CACHE="$PWD/.git/filmforge-s01"
RUN=$(cat "$CACHE/owner-studio-path")
export RUN
exec "$CACHE/node-v24.22.3-linux-x64/bin/node" front/scripts/filmforge-local-studio.mjs
```

Gateway [policy](../../front/scripts/filmforge-local-studio-policy.mjs) tested by root Node suite. No auth, no tunnel; do not use as public ingress. Check both listener owners and HTTP; /, /projects 200 HTML, /health and project API200 JSON, provider/admin/task POST403, wrong host/foreign origin403. Compare served JS/CSS hashes to actual build. For fresh disposable run only, browser smoke from front/:

```sh
RUN="$RUN" "$CACHE/node-v24.22.3-linux-x64/bin/node" --input-type=module < ../docs/filmforge/evidence/local-owner-studio-browser.mjs
```

## Future rebuild/reload

Use existing verified QA database; never migrate/seed/reset it blindly. For new frontend code build to a separate dist-next directory in same run; after test green stop only verified preview process, rename dist to unique backup and dist-next to dist, restart, verify HTTP/hash and relevant live browser. Keep backup, restore if smoke fails. Rebuild only affected runtime; backend-only change restart verified backend after compatibility/DB backup checks, actual relevant live integration. For repeat write-heavy regression use separate fresh isolated run and controlled downtime or separately verified isolated ports (do not collide with owner instance). Do not claim new service is wired into UI when unbound.

Public recovery only through verified existing authorized origin/service, protected API403; do not route this mutable runtime publicly. Private remote owner access needs actual authenticated/trusted transport evidence and authorization, not just a loopback address. If blocked report explicitly, continue one product-critical owner-visible slice with local live test. For historical read-only demo evidence see #68 ticket and prior handoff. No paid calls/production data.
