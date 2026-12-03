# Shared live QA — FilmForgeStudio MCP

Owner directives 2026-12-01: use actual Studio to test new code together; rebuild/reload affected runtime after GREEN, live-test correct build, verify identity/hash and report URL + scope. No default DEMO for private owner QA. Keep old build and owner QA database; no untested deploy, automatic outside-session work, worker/provider, private/production data. No new ingress/tunnel/DNS/host. Public preview remains read-only isolated fixture with protected API403, never expose this mutable local backend.

## Current actual private Studio

[Evidence](evidence/local-owner-studio.md). Run .git/filmforge-s01/owner-studio-Uu3xN7, pointer .git/filmforge-s01/owner-studio-path. Frontend http://127.0.0.1:18889/ (current proc_a93ffb0b), backend 127.0.0.1:18890 (proc_f500142a), reverify liveness after MCP reconnect. Historical frontend proc_96e6b803 was replaced in the 21:23 rebuild below. 2026-12-03 15:35 ICT restored both previously stopped loopback processes with the exact existing dist and isolated QA DB after transient MCP outage (cause unproven). Fresh read-only smoke/security/hash/SQLite integrity PASS; DB hash/size/mtime unchanged, no migrate/seed/rebuild/reset/new ingress. See [P1 evidence](evidence/p1-production-home.md). Historical proc_574fc3b7/proc_74aca861 no longer current. Historical initial P0 evidence (not rerun on recovery): Root 200 no redirect, actual UI project/chapter write to isolated migrated SQLite, scene/canvas real API; browser exit0 desktop/mobile, 45 desktop API responses, no page errors, integrity OK and zero tasks. JS/CSS served exact hashes. Limited read/manual creation only. /demo available explicitly. Provider/admin/task mutations denied at gateway. Local host only; not authentication, not owner remote access. Backend direct loopback unprotected: never expose it. No worker/storage/live generation/HD UI. Original demo-only service is historical (was 302 root to demo), not to be restarted as owner Studio. Public existing https://filmforge-preview.musashishao.tech/ 530/Cloudflare1033, protected403 unverified; no verified origin/service.


**2026-12-03 21:23 ICT — current rebuilt owner preview:** frontend proc_a93ffb0b/PID6610, backend proc_f500142a/PID3068607 unchanged. SceneObjectPreparation return refresh runtime patch built and activated after two full native GREEN and adjacent regressions; exact source/test hashes in P1 evidence. Receipt .git/filmforge-s01/live-build-scene-c96e3296-MPEQr0/, backup owner-studio-Uu3xN7/dist-before-scene-S8DnAW, all12 staged/disk/served hashes verified, JS index-DgtR76WE.js SHA256 f51231b8e89dc933a0a358582d0383fece11be6560a55902d3a741d8b25ae2c9, QA DB hash/size/mtime preserved. Readonly smoke PASS on 4 viewports and 32 API GET200, 5 security GET403. Objects route mounted but object GET/retry403 expected guard; full poll race verified only on isolated native fixture. Public root/protected530, protected403 unverified. No new ingress or provider.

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
