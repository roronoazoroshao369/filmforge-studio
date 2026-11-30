# Live current Scene Canvas → independent worker daemon on migrated SQLite

Date: 2026-11-30 (+07). Baseline: `1234a19580c489f71dfba0eab34d438389d48f87`. Independent #02/#46 foundation follow-up, no tracker status/dependency or production source change.

## Scope and result

PASS, regression-only against current application. Fresh migration to 174afba8895d and system seed (2 statements); real app engine and normal FastAPI dependencies; Vite and Chromium on loopback; separate process invoking actual TaskWorker.run() with normal worker signal shutdown and process_identity. Only provider HTTP (strict MockTransport) and object storage (shared disposable disk boundary) doubled. No create_all, dependency override, mocked application API, admin/control endpoints, real credentials or external provider request. Project/Chapter/Sequence/Canvas and explicit synthetic video card configuration via real HTTP setup, NOT UI creation; canonical scene source card retained and referenced through actual input binding. Actual browser click precheck and confirm, frozen compiled text matches source, task persists, worker submits/polls/downloads once each. UI reload and native video play with 320x180 dimensions. Historical result checked by real HTTP content route; UI current formal output read and playback, not a history-panel click.

First attempt `.git/filmforge-s01/live-integrated-IHicag/` (proc_e8946361) ended at Project POST 422 missing id/style; worker and API closed. Corrected fixture setup payload (required project id/style and chapter id), not application validation. Second fresh run `.git/filmforge-s01/live-integrated-X0ne4J/` proc_4e33195b terminal BROWSER_EXIT_0. Browser observed 53 GET 200, 2 POST 200, 4 GET 206, zero page errors/blocked browser requests. Replay exact UI submission payload over real API returned same receipt; deletion 409. No second submit/output. Storage API download used real range endpoint; unused loopback static boundary server also closed.

## Persisted evidence

- Project demo-project; chapter demo-chapter; source sequence ffce71f0d0704049b37c54ce69dc2ea4; scene canvas dd476f1227465a648057d5887721f2c9.
- Run 194dd21e578443c78edbd2973388e5e1; node 4215ab8ef8444991a63887dac4f8dea1; task 4838d8274a9848618f78d6752a6b2797; remote ID demo-remote-video; worker instance 9610ce837dbc4435a37d032b2b9408ee.
- File e06469ed8dde50e3b435c2745f602988; TaskOutput ordinal 0 published/canvas_history; ResultSet 80a9169789a649918b0f33c80553115a; exact current pointer and history content; no delete marker.
- One project/chapter/sequence/canvas/task/output/file/run/node/result set/current pointer/run receipt, zero occupancies and zero Take/ActiveCut/CutFrame/CutTakeReference/DirectingRevision. Independent read-only reopen integrity OK, FK check empty (not FK enforcement proof); task status succeeded, target canvas_node and matching node.
- Valid local blue MP4 H264 320x180 25 fps, 50 frames, 2s, 2989 bytes, SHA256 e5582283b53ab24e9544333b831babcc61da7037428e3623abf3af0b3d3fd40d matches file and fixture. FFmpeg decode exit 0. Fixture returned 2s despite synthetic request 5s; FileItem duration_ms is null (current source measures only directing_unit). No duration contract/quality or real provider fidelity claim.
- Screenshot SHA256: precheck.png 1e6d2acf46b46b6979588a00e7e250b3beaa8f9c9c57bb1a3b94402cf247a091; result.png 9fea2a879e5a36bd49bac9e372a617aa7b2d410469afa89bcb6b433911135004. Binary/log/database evidence stays in ignored local run directory, not Git.
- Worker log: WORKER RUN, MAINTENANCE files/, MOCK POST fixture.test, MOCK GET fixture.test, MOCK GET media.test, WORKER STOP. Worker exit 0; API shutdown complete (parent SIGTERM); both attempts' six loopback ports not listening after cleanup. Maintenance invoked with empty list double; no real deletion/orphan/restart recovery proof.

## Reproduction (fresh disposable directory only)

The [worker/API boundary harness](local-runtime-canvas-worker.py) and [browser harness](local-runtime-canvas-browser.mjs) match successful run except trailing blank-line normalization (original run git blobs c9d304b390d8db70fd9b0fba9c3b1e910802eb2b and 2ef83af1efd727201934f43c04c8b93028754c52). [Read-only verifier](local-runtime-canvas-verify.py) executed on closed successful DB, exit 0. Run from clean repo root, using frozen S01 cache, no real environment files (root/backend/front .env, .env.local, .env.development, .env.development.local), no production data/services; do not point harness at existing DB. Use disposable test HOME for Python; browser needs installed Chromium under existing HOME. No dependency install.

```sh
set -eu
ROOT="$PWD"
CACHE="$ROOT/.git/filmforge-s01"
E="$ROOT/docs/filmforge/evidence"
RUN=$(mktemp -d "$CACHE/live-integrated-XXXXXX")
cp "$E/local-runtime-canvas-worker.py" "$RUN/runtime.py"
export PATH="$CACHE/node-v24.22.3-linux-x64/bin:$CACHE/ffmpeg-n8.1-latest-linux64-gpl-8.1/bin:$PATH"
ffmpeg -hide_banner -loglevel error -f lavfi -i color=c=blue:s=320x180:r=25:d=2 -c:v libx264 -pix_fmt yuv420p -movflags +faststart "$RUN/fixture.mp4"
(
  cd backend
  env -i HOME="$CACHE/test-home" PATH=/usr/bin:/bin DATABASE_URL="sqlite+aiosqlite:///$RUN/studio.sqlite" AWS_EC2_METADATA_DISABLED=true PYTHONDONTWRITEBYTECODE=1 "$CACHE/venv/bin/python" -m app.scripts.migrate_database
  env -i HOME="$CACHE/test-home" PATH=/usr/bin:/bin DATABASE_URL="sqlite+aiosqlite:///$RUN/studio.sqlite" AWS_EC2_METADATA_DISABLED=true PYTHONDONTWRITEBYTECODE=1 "$CACHE/venv/bin/python" -m app.scripts.seed_system_data
) > "$RUN/migrate-seed.log" 2>&1
(
  cd front
  env -i HOME="$HOME" PATH="$CACHE/node-v24.22.3-linux-x64/bin:/usr/bin:/bin" RUN="$RUN" AWS_EC2_METADATA_DISABLED=true node --input-type=module < "$E/local-runtime-canvas-browser.mjs"
) > "$RUN/browser.log" 2>&1
"$CACHE/venv/bin/python" "$E/local-runtime-canvas-verify.py" "$RUN" > "$RUN/verify.log"
ffprobe -v error -select_streams v:0 -count_frames -show_entries stream=codec_name,width,height,r_frame_rate,nb_read_frames,duration -of json "$RUN/fixture.mp4"
ffmpeg -v error -i "$RUN/fixture.mp4" -f null -
```

Browser allowlist only loopback API/Vite/storage origins, GET/HEAD/OPTIONS plus exact Canvas precheck/run POST. Setup/replay/retention calls separate explicit Node HTTP requests to API. Python socket.connect guard denies nonloopback INET/INET6 connections, MockTransport strict host/path/method, storage fake, no actual provider egress observed. This is not an OS firewall or proof against all socket/DNS mechanisms; no production auth claim. No real S3/RustFS or MySQL.

## Regression and review

Root Node 20 passed, no fail/skip, 6.385s exit 0. Focused existing backend regression proc_bc198fae terminal FOCUSED_EXIT_0: 74 passed, 14 skipped (all require JELLYFISH_TEST_MYSQL_URL for isolated MySQL), one baseline Alembic path_separator warning, 76.37s. Logs node.log/focused.log. No production backend/frontend/API/schema/catalog changes; full backend 1531 passed/62 skipped and Pylint 10/10 are historical from baseline 1234a195, not rerun or new PASS. Existing Vite Browserslist and CSS nesting warnings. No new RED required for unchanged runtime; first failed harness setup retained. No weakening tests. No new dependencies.

```sh
node --test scripts/*.test.mjs
(
 cd backend
 env -i HOME="$CACHE/test-home" PATH="$CACHE/ffmpeg-n8.1-latest-linux64-gpl-8.1/bin:/usr/bin:/bin" DATABASE_URL="sqlite+aiosqlite:///$RUN/regression.sqlite" AWS_EC2_METADATA_DISABLED=true PYTHONDONTWRITEBYTECODE=1 "$CACHE/venv/bin/python" -m pytest -q -ra tests/test_database_baseline.py tests/test_database_baseline_business.py tests/test_migrated_worker_delivery.py tests/test_generation_canvas_runs.py tests/test_generation_canvas_images.py tests/test_generation_canvas_video.py
)
```

Final preview / and protected /api/v1/studio/projects HTTP 530; expected 403 unverified. No deployment, tunnel/ingress, real provider, paid cost, private data, production migration, creative approval or new authority. Tracker 69/7 done/4 in-progress/1 blocked/57 not-started; locale 3864/1359 different/2505 equal/parity true; eligible 66,68,69 deferred. No ticket closure. Rollback reviewed revert of harness/docs, no schema downgrade. Next product-first if real gates approved; otherwise one concrete daemon restart/resume remote-ID integration gap on the same current live Scene Canvas route, no repeated standalone fixtures or design loop.
