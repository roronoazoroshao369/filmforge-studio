# Local migrated runtime — worker candidate delivery

Date: 2026-11-30 (+07). Baseline `6ede3177e85dd2d7d0062d58d74004321c5ffd34`. #02/#46 independent technical follow-up; existing acceptance/status/dependencies unchanged. Prior [local runtime compatibility](local-runtime-sqlite-compatibility.md) covered project/chapter/scene/canvas creation, not worker execution.

## Scope and acceptance

New regression [test_migrated_worker_delivery.py](../../../backend/tests/test_migrated_worker_delivery.py) creates a disposable SQLite database through the frozen migration and seed entrypoints in fresh subprocesses; exercise uses the actual app engine and session maker, FastAPI ASGI application lifespan and Project/Chapter creation, no dependency overrides or metadata.create_all. Reuse existing fixed-record preparation (design, plan, compiled prompt, review) and actual ProductionService.shoot; these are explicitly synthetic test fixtures, not owner authorization or current-canvas adoption.

One TaskWorker instance is driven by its actual tick() scheduler, not the separate daemon run() loop/maintenance/restart logic. Real TaskService lifecycle, frozen input resolution, provider adapter, HTTP submit/poll/download, output collection, duration probing, candidate delivery and cut confirmation are exercised. Only external provider HTTP (MockTransport, exact example.invalid host and method/path assertions) and storage (in-memory head/upload/download) are substituted; no real provider, remote storage, production data or spend. A real FFmpeg synthetic 2s H264 video and reference PNG are produced locally. Actual download bytes, SHA256, size and duration are checked; no duration probe patch. No external network request is required. App engine is disposed, reopened, and exact persisted lineage verified; outer parent opens database independently and verifies integrity and foreign_key_check (not enforcement).

- Success: replay same shoot request returns same task, one POST, one GET poll and one GET content, one upload; one TaskOutput ordinal 0 with deterministic UUID5 FileItem, published/candidate_take, one unreviewed Take with exact scene, plan, prompt, unit and task associations. No ActiveCut until explicit synthetic confirmation; one cut reference and active revision; file download equals synthetic bytes, delete denied 409.
- Failure: one separate explicit task receives provider status failed, persists provider_failed; replay returns same failed task, no resubmission or output; prior Take and active cut remain. Exact output, take, reference and active cut counts each 1; success/failure count each 1. No fake prompt, B adoption, manual task status updates or new authority.
- This is regression-only: first focused run passed existing application behavior, no invented RED and no production code, API, schema, dependency or UI changes.

## Local evidence and reproduction

Frozen cache Python 3.12.16, aiosqlite 0.22.1, pytest 9.0.2, FFmpeg n8.1.3, Node 24.22.3. No root/backend/front real .env or frontend dev override observed. Focused 1 passed in 8.14s exit 0; root Node 20 passed/3.347s exit 0. Aggregate baseline, business, production, worker and new test 33 passed, 4 skipped (missing JELLYFISH_TEST_MYSQL_URL), one Alembic config warning, 42.65s exit 0.

Pylint app 10.00/10, exit 0. Full backend `pytest -q -ra`: 1531 passed, 62 skipped (61 MySQL: JELLYFISH_TEST_MYSQL_URL or JELLYFISH_DIRECTING_MYSQL_URL absent; 1 storage: JELLYFISH_TEST_STORAGE=1 not enabled), one Alembic config warning, 536.08s, exit 0. Process proc_dc4b4e47 exited; all four checks exit 0. Logs pylint.log and full.log. Exact tested test blob `7cea029aabdb1972b85018cc32fa07b56820f00e`.

Logs and copied synthetic artifacts (not committed binaries) under `.git/filmforge-s01/worker-integrated-khky3J/`: focused.log, node.log, regression.log, focused-proof.sqlite, focused-take.mp4. Focused sample FFprobe: H264, 320x180, 25/1 fps, 50 frames, duration 2.000000, 2989 bytes. SHA256 `8bcbdce8bff56457b89257892dda01d9207542da6c83d1b0a738093af2b8ea05`, matches persisted FileItem. Reopened Alembic head 174afba8895d, integrity ok, FK check empty. Synthetic IDs from preserved focused sample (other runs use fresh IDs):

| Record | ID |
|---|---|
| successful task | aacb1bb6db70447c96aea372dab786c6 |
| failed task | 9bfae341b94148cca28850880f13301f |
| output file | a065ef25735f59f7926fc5efa6965b5d |
| Take | 56e23fcd7657491791bb72836f95e4cf |
| sequence | be740def684f46f8bc1271b177f43703 |
| prompt | 07a885b4b12c44c0a6dd7612229d2ee3 |
| plan | 2e20eca0284a461d8333782b246f2389 |
| active cut | 86590a50dc614d1e842c6b53fbf40806 |

Run from repo root, after checking clean expected workspace and absence of real environment overrides; only disposable DB paths, no provider credentials.

```sh
ROOT="$PWD"
CACHE="$ROOT/.git/filmforge-s01"
RUN=$(mktemp -d "$CACHE/worker-integrated-XXXXXX")
export PATH="$CACHE/node-v24.22.3-linux-x64/bin:$PATH"
node --test scripts/*.test.mjs
cd backend
env -i HOME="$CACHE/test-home" PATH="$CACHE/ffmpeg-n8.1-latest-linux64-gpl-8.1/bin:/usr/bin:/bin" DATABASE_URL="sqlite+aiosqlite:///$RUN/studio.sqlite" AWS_EC2_METADATA_DISABLED=true PYTHONDONTWRITEBYTECODE=1 "$CACHE/venv/bin/python" -m pytest -q -ra tests/test_migrated_worker_delivery.py
```

Aggregate uses same env with separate database path and `-m pytest -q -ra tests/test_database_baseline.py tests/test_database_baseline_business.py tests/directing/test_production.py tests/services/test_task_worker.py tests/test_migrated_worker_delivery.py`. Full pytest and pylint use separate disposable paths.

## Boundaries and next slice

No live Chromium in this slice, separate worker daemon, MySQL or RustFS verification, no current Canvas-to-Take bridge, real story/rights/creative signoff, full export or deployment. The 2s artifact is a decoded synthetic provider result, not an assembled master. Public preview / and protected API returned 530 on startup and final precommit smoke; required 403 unverified. Prior local browser proof remains historical. No new provider, credentials, production services, publication or owner gate.

Next product-facing technical proof if gates remain unsigned: one active Scene Canvas media run from actual browser UI through live loopback FastAPI and one real worker daemon on migrated SQLite, with provider/storage boundary fakes only (shared disposable local storage for cross-process reads, no external network). Verify current/history FileItem lineage and replay/failure without creating a Take or B adoption. Use existing active Canvas browser/worker source and previous guarded harness; stop at concrete blocker, no standalone fixture/audit-only loop. If owner explicitly resolves B D1–D5 and all applicable real target/human/locking/GO gates, choose one authorized product slice instead. Real C0/rights and #05/#55 gates remain open. Rollback reviewed Git revert, no schema migration.
