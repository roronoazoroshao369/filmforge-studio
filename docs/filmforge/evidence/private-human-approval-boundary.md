# #43 — Disabled private human approval challenge primitive

**Baseline:** e71ef69f8cc811859efa805e3c0e3ed1ab108f81, 2026-12-01 ICT. Live MCP checkout and GitHub main matched, clean and main-only. [ADR 0015](../../development/adr/0015-filmforge-controlled-local-c1.md) authorizes this local engineering slice, not application-level human or creative approval. Local-only USD 0.

## Source and scope

[App](../../../backend/app/main.py) mounts CORS and API routers; [dependencies](../../../backend/app/dependencies.py) provide DB sessions; [config](../../../backend/app/config.py) has no trusted human issuer; [directing confirmation](../../../backend/app/api/v1/routes/studio/directing.py) still supplies the literal local-user actor. No authentication proof from localhost, CORS, legacy confirmation or owner chat. The repository nginx config only serves frontend content. No change to these paths.

New [service primitive](../../../backend/app/services/directing/human_approval.py) and [contract tests](../../../backend/tests/directing/test_human_approval.py) only. Source import scan shows no other application importer, no route/setting/migration/model/DB/provider dependency; the production composition root is absent and default construction denies. Synthetic credential resolver exists only in tests. An injected verifier is a trusted composition dependency, not a caller-provided actor/role/approval flag; arbitrary same-process Python code or delegated/stolen credentials are outside this primitive's trust model. Future real issuer must independently verify interactive human owner, session and scope; prove origin/CSRF as applicable, revocation and exact server-derived canonical snapshot. Neither a click nor a bearer string is proof by itself.

| Contract | Verified scope |
|---|---|
| Authorization | Reject absent/unrecognized credential, caller principal object/dict, worker/agent/model, wrong project/sequence; require verified human-owner and nonempty principal/session, project/sequence and canonical lowercase 64-hex digest. |
| Challenge | Random opaque 32-byte token, monotonic 300s expiry, 128 live pending limit (provisional internal choices); bind principal/session/exact scope/digest. Reauthorize on consume, reject forged/revoked/stale/wrong digest or scope, including a principal authorized to both scopes. Denial does not consume a valid challenge; expired entries cleaned on successful issuance. |
| Replay | One successful consume, no second consumption; two threads with barrier prove one winner within a single service instance. Not cross-process, durable or DB concurrency proof. |
| Effects | Returns no approval receipt, no model/task/Take/Cut/plan/rights/provider/release writes. No route; synthetic test only. |

A caller must resolve the digest from actual canonical snapshot server-side in a future integrated transaction; this module only checks digest format/equality, not actual plan existence or canonicalization. Challenge loss on restart is fail-closed. In-memory consumption is not transactional with plan confirmation/receipt and MUST NOT be connected to them. No actual human, target, consent, rights, approval or C1 admission exists here. No runtime feature switch. Existing legacy confirmation is unchanged and is not grandfathered C1 authority.

## Verification

Frozen S01 Python 3.12.16, Node 24.22.3, local SQLite, no root/backend/front real .env observed. Separate disposable DB paths and minimal env, no provider/storage credentials supplied. DevExpert unavailable; TDD skill and MCP equivalent.

- RED: test file first, module absent, collection ModuleNotFoundError, 1 error/0.20s, exit 2 (not an assertion failure).
- Initial GREEN: 29 passed/2.90s, exit 0. Aggregate 154 passed/17 MySQL skipped/1 warning/59.66s, exit 0. Pylint initial exit 24 (R0916/C0123 despite rounded 10/10), initial full run stopped after review, not PASS.
- Refactor: split conditions and conventional isinstance checks without suppression. Add exact cross-scope binding, capacity and caller principal object tests. Final focused aggregate 157 passed (32 new cases)/17 MySQL skipped/1 Alembic path_separator warning/54.52s, exit 0. Pylint app 10.00/10, exit 0. Node scripts 20 passed/0 failed/0 skipped/3362.297219ms, exit 0.
- Full backend 1563 passed/62 skipped (61 MySQL, 1 storage)/1 Alembic warning/542.98s, exit 0
- Final source/test blob IDs: fbe49bceb274a6c4306db88f84cb0e0a6b6b12d6 / ffcd0387af18dd58947e3b6004268cb96c82aa8b.
- No API/frontend/schema changes; OpenAPI regeneration, frontend build and new browser execution not applicable. No public deployment. Real MySQL target not verified and Docker socket not readable; no escalation. Actual preview root and protected projects API 530/530 at startup and pre-delivery, not the required 403. No provider call, actual rights or creative approval, private/production data, spend or publication.

### Reproduction (from repo root)

```sh
ROOT="$PWD"
CACHE="$ROOT/.git/filmforge-s01"
"$CACHE/node-v24.22.3-linux-x64/bin/node" --test scripts/*.test.mjs
RUN=$(mktemp -d "$CACHE/approval-repro-XXXXXX")
cd backend
env -i HOME="$CACHE/test-home" PATH="$CACHE/ffmpeg-n8.1-latest-linux64-gpl-8.1/bin:/usr/bin:/bin" DATABASE_URL="sqlite+aiosqlite:///$RUN/regression.sqlite" AWS_EC2_METADATA_DISABLED=true PYTHONDONTWRITEBYTECODE=1 "$CACHE/venv/bin/python" -m pytest -q -ra tests/directing/test_human_approval.py tests/directing/test_store.py tests/directing/test_retired_routes.py tests/services/test_task_service.py tests/services/test_task_mysql.py tests/services/test_task_worker.py tests/test_database_baseline.py tests/test_database_baseline_business.py tests/test_migrated_worker_delivery.py tests/test_generation_canvas_runs.py tests/test_generation_canvas_images.py tests/test_generation_canvas_video.py
```

For full and lint, repeat the env with separate fresh RUN directories and replace the Python arguments with `-m pytest -q -ra` and `-m pylint app`. Logs in ignored .git/filmforge-s01: approval-focused-Qkheaj/node.log, approval-v2-focused-5iAFUg/focused.log, approval-v2-lint-cW6EAv/lint.log, approval-v2-full-uGJUZz/full.log. Do not infer skipped MySQL tests passed or change them to hide failures.

Final full process proc_ea228c3f exited; final focused and lint processes exited. Tracker audit after #43 progress update: 69/8 done/5 in-progress/1 blocked/55 not-started, eligible 43,66,68,69; locale 3864/1359 different/2505 equal/parity true. Source/links/secret review: 12 new local links resolved, no whitespace errors, no matches in changed-content heuristic secret scan (dedicated Gitleaks/TruffleHog unavailable). No acceptance checkbox closed.

## New actual SQLite FK blocker

On a fresh disposable DB, real app engine `PRAGMA foreign_keys` returned **0**, shell exit 0 (read-only probe, not an orphan write or schema migration):

```python
import asyncio
from sqlalchemy import text
from app.core.db import engine

async def probe():
    try:
        async with engine.connect() as connection:
            print("actual app SQLite foreign_keys:", await connection.scalar(text("PRAGMA foreign_keys")))
    finally:
        await engine.dispose()

asyncio.run(probe())
```

Run under the isolated env above with a new SQLite path. [Runtime DB engine](../../../backend/app/core/db.py) registers now() for SQLite but not FK enforcement; [test_store](../../../backend/tests/directing/test_store.py) enables FK on a separate test engine, not app runtime. Empty foreign_key_check in prior fixtures is not enforcement. MySQL READ COMMITTED is configured in source, not live proof. Do not enable #43 durable receipts/admission or B1 until actual app SQLite FK enforcement, disposable MySQL RC two-connection proof, trusted interactive human identity, confirmed plan/unit and additive migration/consumer guards are established. A future real issuer must not be inferred from this primitive.

Next independent #43 prerequisite: TDD actual app SQLite engine FK enforcement, with fresh migrated/seeded DB, reconnect/multiple connections, invalid FK insert rejected and no orphan, existing now() and legacy writes/worker/deletion regressions unchanged. Verify migration and seed path; fail closed if incompatible, do not blindly modify frozen migration or turn off tests. Then return to trusted private human issuer and atomic durable receipt. No further synthetic normal/restart media loop. #40 market gate, #37 rights gate and #55 provider gate unchanged. #43 acceptance remains incomplete; no new approved original short/master. Rollback scoped reviewed revert, no schema downgrade.

Delivery SHA: `git log -1 -- docs/filmforge/evidence/private-human-approval-boundary.md`.
