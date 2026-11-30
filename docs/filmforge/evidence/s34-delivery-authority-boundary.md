# S34 — Real-delivery authority boundary (2026-11-30)

Baseline `7690dc91f8811625ccdd5fcaa0742db21254fa3e` (S33), main=origin/main=remote; clean before changes. Independent #46 test-only slice; [S33 proposed contract](../current-canvas-adoption-contract.md) remains unapproved. No production behavior/API/schema/UI/locale change. Frozen S01 checked Python 3.12.16, aiosqlite 0.22.1, pytest 9.0.2, uv 0.13.9, FFmpeg 8.1.3, Node 24.22.3; root/backend/front .env absent.

## Actual proof
- `backend/tests/test_filmforge_canvas_lineage.py`: existing ASGI canvas save/precheck/run admission and actual TaskService claim/add_output/finish with deliver_media callback. Persisted terminal TaskOutput published/canvas_history, current pointer/result/node/task/ordinal/file and project-scoped history usage. No prompt_revision_id in canvas snapshot. Rerun with identical basis hash advances result identity while preserving earlier history.
- Comparison uses real GenerationEntityGate and GenerationSubmitter for directing_unit with a synthetic service-confirmed design/plan/prompt in the same sequence; TaskService actual delivery registers exactly one unreviewed Take, published/candidate_take and directing_take FileUsage. No Cut change until synthetic explicit confirmation. A later attempt to register canvas output against that unrelated confirmed prompt rejects exact "task prompt revision mismatch"; all columns of 13 models unchanged across transaction and fresh read, including Task/input snapshot, existing Take, pinned Cut/ActiveCut and reference index.
- Read-only fixture `backend/tests/filmforge_canvas_lineage_fixture.py` now requires expected sequence/result IDs, current sequence, exact observed result pointer and published/canvas_history status/reason. Six added negative cases: same-project wrong scene, retired scene, same-basis rerun old result, missing delivery, wrong reason, wrong status. Existing twelve cases retained and upgraded to real callback. Negative fixtures deliberately modify disposable DB rows only. All 18 resolver cases plus comparison test = 19.
- Test blobs: helper 7b14cf719ae4a5731705ea19d4ef83509c1b7744; suite 9b4be788e3d1cf31a66b53b0f1f380d91d412cab. Exact reviewed diff +135/-9 across two test files.

Limits: SQLite runtime fixture (not independently FK-enabled), scene association directly seeded; mock storage and synthetic metadata, no video byte/probe proof in this slice. Directing comparison exercises lower-level gate/submitter, not full ProductionService.shoot review/action authorization. Human confirmation is synthetic; no actor/auth/rights proof. Expected sequence/result checks are not full revision/source/config CAS, atomic write/locking or concurrency proof. No new adoption writer, no MySQL, provider/worker download, production data, paid call or real creative approval. Do not interpret the comparison as approval of B or universal register_take security proof.

## Actual terminal results and reproduction

RED: focused wrong-scene case before helper update, TypeError unexpected expected_sequence_id, 1 failed in 1.04s, exit 1. GREEN: 19 passed in 8.83s, exit 0 (proc_f3ea27e4). Aggregate: 149 passed in 40.36s, exit 0 (proc_073e0409), no reported skips, MySQL excluded. Root Node: 20 passed, 0 failed/skipped, exit 0 (3243.51599 ms). Whitespace-only EOF cleanup between focused and aggregate; no weakened assertion. No full backend/pylint/frontend build (test-only scope).

From repo root after cache/no .env verification:

```sh
ROOT="$PWD"
CACHE="$ROOT/.git/filmforge-s01"
"$CACHE/node-v24.22.3-linux-x64/bin/node" --test scripts/*.test.mjs
env -i HOME="$CACHE/test-home" PATH="$CACHE/ffmpeg-n8.1-latest-linux64-gpl-8.1/bin:/usr/bin:/bin" UV_CACHE_DIR="$CACHE/cache" UV_PYTHON_INSTALL_DIR="$CACHE/python" UV_PROJECT_ENVIRONMENT="$CACHE/venv" DATABASE_URL="sqlite+aiosqlite:///$CACHE/test.sqlite" AWS_EC2_METADATA_DISABLED=true PYTHONDONTWRITEBYTECODE=1 "$CACHE/uv-x86_64-unknown-linux-gnu/uv" run --project "$ROOT/backend" --locked --no-sync --directory "$ROOT/backend" pytest -q -ra -x tests/directing/test_picture_master_fixture.py tests/directing/test_media.py tests/directing/test_store.py tests/directing/test_retired_routes.py tests/test_filmforge_canvas_lineage.py tests/test_generation_canvas_output_context.py tests/test_generation_canvas_saved_media.py tests/test_generation_canvas_historical_content.py tests/test_generation_canvas_retirement.py tests/directing/test_scene_canvas_summaries.py tests/services/test_media_execution.py tests/services/test_task_service.py tests/services/generation/submission/test_submitter.py -k 'not mysql'
```

Focused uses same env with pytest -q -ra -x tests/test_filmforge_canvas_lineage.py. Preview / and /api both HTTP 530; protected 403 unverified; no deployment/ingress changes. Tracker and original #46 acceptance/dependencies untouched. Rollback reviewed revert. Locate delivery via git log -1 -- this file.

## Next slice
S35: while B is unapproved, shift to #42/#46 independent temporal reshoot-to-finishing regression, not repeat solid-color S32 or standalone S21. Use local synthetic time-varying frame markers (distinguishable source positions) and pinned A/B Cuts to prove actual trim and preserved unaffected frames plus aligned tone/caption timing in a single portrait finished master per Cut. Use existing helpers where valid; don't weaken tests, introduce product export or claim human acceptance. If B approved and actor/retention/consumer/lock design settled, prioritize bounded atomic authority receipt implementation instead. Full #42/#46 dependencies and original acceptance remain.
