# #43 — Restricted read-only planning context (2026-12-01 ICT)

Baseline: 1284baed0b3d47aad2b4a826185f1f625fe47d09. Actual FilmForgeStudio MCP checkout, GitHub main matched and clean at start. ADR 0015 permits controlled-local engineering, not human approval or production admission. Delivery: git log -1 -- docs/filmforge/session-master-prompt.md.

## Scope and implementation

- `backend/app/services/directing/approval_snapshot.py` is an unbound read-only resolver. No route, public interface, DB migration, approval receipt, writer or consumer wiring.
- Strict explicit selection of project/chapter/current sequence and version, current division head, scene canvas/revision, legacy-confirmed fixed design, draft plan and ordered unit/coverage/fixed-shot/canvas-shot/model-card association. Server resolves existing records; no inferred mapping, dummy plan, supplied trusted digest or caller actor.
- Recompute current chapter hash and exact sequence excerpt/range; verify division snapshot and current member, current design source key, plan/design identity and version. Reject foreign or stale records, unsupported references/notes/prepared objects and dynamic sources.
- Require persisted succeeded storyboard task in exact scope, review_state=passed, matching source arguments and original candidate identity, actual initial ordinary-save receipt (base revision 0, saved revision 1), exact command hash. No TaskInput files. Current canvas remains independently validated after edits.
- Full one-to-one ordered mapping, unsplit shots, one static same-canvas shot text binding and edge per video card, matching model identity/category, duration and ratio, exact source origins and group membership. Reject extra cards, media, generated_prompt, split segments, references, dependencies, parameters and unsupported coverage. This is a proposed association, not semantic equivalence, actual generation lineage or render readiness.
- Canonical sorted JSON filmforge.plan-context.v1 with identities/versions, source span/hash, full division/canvas/design/plan hashes and receipt command hash; SHA256. No raw screenplay or provider config returned. Conservative invalidation includes cosmetic canvas edits. Dirty sessions denied, no_autoflush and refreshed reads. Multiple SELECTs are NOT a shared locking protocol or durable authorization; database errors may propagate. Resolver must not authorize writes.

## Verification

New tests: backend/tests/directing/test_approval_snapshot.py. Existing FK-enabled isolated SQLite fixture uses metadata.create_all (not actual migrated app engine). Real workspace division/sequence, scene canvas, TaskService submit/claim/finish, StoryboardAssembly/validate_storyboard and CanvasStore save, fixed design legacy confirmation and draft plan via DirectingStore; synthetic task result/review, no actual worker-generated prompt or real provider. Two shots with explicitly declared mapping. SQL event capture proves SELECT-only for resolution; repeat/reopened-session determinism, digest and privacy projection; deny wrong scope/version/mapping, duplicates/reorder, changed source/division/candidate/receipt/hash/origin/group/review, missing model, unsupported graph, confirmed plan, dirty session; real independent canvas/plan edits change digest and reject old versions.

RED absent module: 1 collection error in 0.23s exit 2. Initial GREEN 30 passed/9.99s exit 0. Initial module Pylint C0123 exit 16 (9.96/10), fixed without suppression. Review RED four missing denial checks (receipt-hash/candidate/origin/group): 4 failed/32 deselected/1.50s exit 1; then 36 passed/10.24s exit 0. Review-state RED: 2 failed/36 deselected/0.93s exit 1, require passed exactly. Final GREEN 38 passed/9.96s exit 0. Focused 239 passed/17 MySQL skipped/1 baseline Alembic warning/96.93s exit 0. Pylint app 10/10 exit 0. Root Node 20 passed/0 failed/0 skipped/3412.806553ms, pipefail exit 0. Full backend 1602 passed/62 skipped (61 MySQL, 1 storage)/1 baseline Alembic warning/549.25s exit 0.

Source/test blobs: 4fed7e02f79ff9d843e15e8589e2d4d8f8f185bc / d6a5f1475cfe7815289ff28493b2e6c2f2670a8a. DevExpert unavailable; TDD skill/MCP equivalent.

Reproduction from repo root, existing frozen S01 cache; use a fresh disposable RUN for each backend invocation:

```sh
ROOT="$PWD"
CACHE="$ROOT/.git/filmforge-s01"
export PATH="$CACHE/node-v24.22.3-linux-x64/bin:$CACHE/uv-x86_64-unknown-linux-gnu:$CACHE/ffmpeg-n8.1-latest-linux64-gpl-8.1/bin:$PATH"
node --test scripts/*.test.mjs
RUN=$(mktemp -d "$CACHE/snapshot-repro-XXXXXX")
cd backend
env -i HOME="$CACHE/test-home" PATH="$CACHE/ffmpeg-n8.1-latest-linux64-gpl-8.1/bin:/usr/bin:/bin" DATABASE_URL="sqlite+aiosqlite:///$RUN/regression.sqlite" AWS_EC2_METADATA_DISABLED=true PYTHONDONTWRITEBYTECODE=1 "$CACHE/venv/bin/python" -m pytest -q -ra tests/directing/test_approval_snapshot.py tests/directing/test_human_approval.py tests/directing/test_store.py tests/directing/test_retired_routes.py tests/directing/test_scene_storyboard.py tests/directing/test_storyboard_basis.py tests/directing/test_storyboard_review.py tests/directing/test_canvas_deletion.py tests/test_runtime_sqlite_foreign_keys.py tests/test_database_baseline.py tests/test_database_baseline_business.py tests/test_migrated_worker_delivery.py tests/services/test_task_service.py tests/services/test_task_mysql.py tests/services/test_task_worker.py tests/test_generation_canvas_runs.py tests/test_generation_canvas_images.py tests/test_generation_canvas_video.py
```

Same isolated environment with fresh paths for full pytest -q -ra and pylint app. No MySQL URL verified, Docker socket inaccessible; no escalation. Prior migrated SQLite FK proof in [local-runtime-sqlite-fk-enforcement.md](local-runtime-sqlite-fk-enforcement.md) is historical; no existing DB audit. Preview / and protected projects API returned 530/530 at startup, required 403 unverified. No API/schema/UI/locale changes; no OpenAPI or frontend build required for unbound backend module. No new product short, provider calls, spend, secrets, private/production data, deployment, publication or creative approval. Tracker remains 69/8 done/5 in-progress/1 blocked/55 not-started; #43 all acceptance unchecked; dependencies unchanged; eligible 43,66,68,69; locale 3864/1359 different/2505 equal/parity true.

## Limitation and next slice

Current real TaskWorker._write_storyboard_prompts populates VideoModelCard.generated_prompt through storyboard_prompt.apply_video_prompt. The restricted resolver intentionally denies that field, so the assembly-only synthetic fixture does NOT prove compatibility with actual worker-produced video storyboard. No real private issuer found; legacy confirmation is not authentication, no actual approved plan/unit or rights. No shared locking/atomic receipt/MySQL proof. Do not connect this resolver or process-local challenge to writes.

Next #43: genuine private interactive issuer only if actually available with approved trust/enrollment; otherwise one compatibility slice for actual TaskWorker-produced unsplit text-only video storyboard with synthetic model replies, real task persistence and candidate save. Validate exact generated_prompt design placements and binding/source identity, prompt_inputs/input_identity and writing_inputs as applicable, reject stale/partial/foreign/unsupported dynamic evidence, bind full content hash (input_identity intentionally omits attached content). No real provider, receipt, public route, admission, rights or adoption. No repeated media normal/restart fixture loop. Before enabling require real issuer, approved target/rights/full digest, atomic challenge consumption/receipt with shared locks, actual disposable MySQL RC proof, old DB integrity preflight, migration/consumer guards. #37/#40/#55 remain gates. Rollback by reviewed revert.
