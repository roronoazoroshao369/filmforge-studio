# #43 — Actual application SQLite foreign key enforcement

**Baseline:** 4d73ed8d7f078037ee83ff52f1f2b46a528c99fd, 2026-12-01 ICT. Live FilmForgeStudio MCP checkout, origin/main and GitHub main matched, clean and main-only. Owner authorized continuation, local-only USD 0 under [ADR 0015](../../development/adr/0015-filmforge-controlled-local-c1.md). This is a prerequisite repair, not C1 approval, plan receipt, render admission or B1.

## Root cause and bounded fix

[Previous evidence](private-human-approval-boundary.md) observed actual app SQLite foreign_keys=0. [Application DB engine](../../../backend/app/core/db.py) registered legacy now() but omitted FK enforcement. API [DB dependency](../../../backend/app/dependencies.py) and default [TaskWorker](../../../backend/app/task_worker.py) share this engine. Project.chapter relationship uses passive_deletes with FK CASCADE; actual [project service](../../../backend/app/services/studio/project_settings.py) deletes the project and relies on database constraints. Without enforcement, the app could admit orphans and leave dangling rows.

[New regression](../../../backend/tests/test_runtime_sqlite_foreign_keys.py) creates a disposable file database with real migration and seed entrypoints. No metadata.create_all, dependency override or test engine substitution for application operations. Two subprocesses (initial and reopen), two concurrent checked-out connections in each, and pool disposal/reconnection. Both create a valid chapter then attempt an orphan in the same transaction; SQLite must raise extended SQLITE_CONSTRAINT_FOREIGNKEY, and the earlier valid write must roll back. On RED the missing-project insert succeeds, then an assertion forces transaction rollback (no orphan committed). On GREEN both processes reject the insert, verify foreign_keys=1 on every tested physical connection and now() still works; real remove_project cascades only the target chapter. Independent final read verifies surviving chapter, no FK violations and integrity_check=ok.

Fix only the actual app engine's SQLite connect callback: preserve now(), execute PRAGMA foreign_keys=ON outside application transaction, read it back and raise if not 1, close cursor in finally. MySQL READ COMMITTED configuration, ORM models, frozen Alembic chain and migration/seed-specific engines unchanged. This proves the observed app engine behavior, not universal FK enforcement for every separate SQLite connection (e.g. migration, seed, read-only dev report, or independent tests). Existing orphan rows in old databases are not automatically repaired by enabling FK; pre-deploy integrity audit and approved recovery of inconsistent data remain necessary. No existing personal/production DB examined or modified. No new C1 rows, API, route, schema, Task writer, provider, receipt, or creative authority.

## Reproduction and results

Frozen S01 Python 3.12.16, aiosqlite 0.22.1, pytest 9.0.2, FFmpeg n8.1.3, Node 24.22.3; no real root/backend/front .env or override observed. DevExpert unavailable, TDD skill/MCP equivalent.

- RED: 1 failed in 2.54s, exit 1, exact AssertionError: SQLite accepted a missing project FK.
- GREEN: 1 passed in 4.19s, exit 0.
- Focused backend 174 passed/17 skipped (MySQL)/1 baseline Alembic warning/65.41s, exit 0. Pylint app 10/10, exit 0. Root Node summary 20 passed/0 failed/0 skipped/3356.138429ms, shell pipeline exit 0 (summary, no independent Node exit captured).
- Full backend 1564 passed/62 skipped (61 MySQL, 1 storage)/1 Alembic warning/525.59s, exit 0
- Source/test blob IDs: 11192924eedd493d987e23b1e4bfe5e720e859eb / e41fb48df6ec1b1fdfa71a31324d607f5e4e9ec5.
- No real MySQL test URL, Docker socket not readable, no escalation. No storage/provider credentials supplied; no live provider, actual rights approval, spend, private/production data, deployment, publication or creative release. No API or frontend contract change; no regeneration/build/browser required for this scope. Preview root and protected projects API 530/530 at startup and pre-delivery, required 403 unverified.

From repository root:

```sh
ROOT="$PWD"
CACHE="$ROOT/.git/filmforge-s01"
"$CACHE/node-v24.22.3-linux-x64/bin/node" --test scripts/*.test.mjs
RUN=$(mktemp -d "$CACHE/fk-repro-XXXXXX")
cd backend
env -i HOME="$CACHE/test-home" PATH="$CACHE/ffmpeg-n8.1-latest-linux64-gpl-8.1/bin:/usr/bin:/bin" DATABASE_URL="sqlite+aiosqlite:///$RUN/regression.sqlite" AWS_EC2_METADATA_DISABLED=true PYTHONDONTWRITEBYTECODE=1 "$CACHE/venv/bin/python" -m pytest -q -ra tests/test_runtime_sqlite_foreign_keys.py tests/test_database_baseline.py tests/test_database_baseline_business.py tests/test_migrated_worker_delivery.py tests/directing/test_human_approval.py tests/directing/test_store.py tests/directing/test_retired_routes.py tests/directing/test_canvas_deletion.py tests/services/test_task_service.py tests/services/test_task_mysql.py tests/services/test_task_worker.py tests/services/studio/test_files_delete.py tests/test_file_usages.py tests/test_project_cover_api.py tests/test_project_resource_ownership_api.py tests/test_generation_canvas_runs.py tests/test_generation_canvas_images.py tests/test_generation_canvas_video.py
```

For full and lint repeat isolated env with distinct disposable RUN directories and Python args `-m pytest -q -ra` and `-m pylint app`. Logs in ignored .git/filmforge-s01/fk-focused-m2zCgz/focused.log, fk-lint-pJuz69/lint.log and fk-full-fpw82H/full.log. Do not count skipped MySQL/storage cases as verified.

Final full process proc_97fae5df exited; focused and Pylint exited. Frozen SQLite version 3.53.1. Review: 10 new local links resolved, whitespace check clean, changed-content heuristic secret scan zero matches (dedicated Gitleaks/TruffleHog unavailable). Tracker unchanged: 69/8 done/5 in-progress/1 blocked/55 not-started, eligible 43,66,68,69; locale 3864/1359 different/2505 equal/parity true.

## Remaining gates and next work

#43 remains in-progress, all ticket acceptance unchecked, dependencies #05/#41 unchanged. Actual SQLite app FK prerequisite on fresh migrated/seeded data verified; no production data audit or actual MySQL RC multi-connection locking proof. Real authenticated interactive human issuer, exact server-resolved source/canvas/design/plan/unit mapping and digest, atomic durable challenge consumption with receipt, rights and migration/consumer guards remain required. Existing in-memory challenge primitive is unbound; do not connect it to plan writes. #37/#40/#55 unchanged. C1 exit still ten distinct approved original shorts; no new creative output.

Next bounded #43 slice: inspect whether a genuine private interactive owner issuer with approved trust model and enrollment is actually available; no UID/local-user/chat/synthetic approval. If unavailable, implement only a read-only service-side approval snapshot resolver for a restricted, explicit existing fixed-record/canvas graph with real synthetic DB records, no public route or receipt. Bind server-derived scope, current source, canvas revision and exact selected mapping, confirmed design and draft plan version/ordered units and coverage; reject ambiguity, stale or foreign records and unsupported dynamic or unverified reference/rights inputs. Canonical versioned digest deterministic; relevant mutations change or invalidate it; test no writes, no invented target or approval. This is not the complete approval digest (trusted principal, rights, atomic current recheck and receipt remain required). If genuine issuer becomes available, choose one actual verified private identity slice instead, never both. No provider/paid/live asset use. No repeated audit-only or normal/restart media fixture loop. Rollback by reviewed revert (restoring FK-off reintroduces the known risk); no schema downgrade or destructive data repair.

Delivery SHA: `git log -1 -- docs/filmforge/evidence/local-runtime-sqlite-fk-enforcement.md`.
