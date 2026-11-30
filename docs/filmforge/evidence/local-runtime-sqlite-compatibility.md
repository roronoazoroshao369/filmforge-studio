# Local integrated Studio — migrated SQLite compatibility

Date: 2026-11-30 (+07). Baseline: `038e42ec47f0561cfdbb0a40bbb3c82ea43cbaee`. Follow-up to #01/#02 foundation runtime, one bounded fix; existing ticket states/dependencies and C1/owner gates unchanged.

## Actual failure and fix

The prior live Studio smoke used a newly migrated/seeded disposable SQLite database, FastAPI, Vite and Chromium. GETs worked, but UI project creation returned HTTP 500: `sqlite3.OperationalError: unknown function: now()`. Evidence: `.git/filmforge-s01/live-integrated-Uu1jIQ/backend.log`; the database contained zero projects, chapters and tasks. The immutable initial migration `68e14fd0c209_initial_schema.py` has 62 literal `now()` defaults; metadata-created SQLite fixture schemas instead compile `func.now()` to SQLite-compatible SQL.

Fix in `backend/app/core/db.py`: register a zero-argument SQLite connection-local `now` function on the application engine's connect event, returning UTC at second precision, including after reopen/new connections. MySQL branch and READ COMMITTED options unchanged. This is deliberately a runtime compatibility fix, not a schema rewrite or new migration: avoids rebuilding many referenced tables; raw third-party SQLite connections still lack this function. It does not establish statement-stable clock semantics, FK enforcement, production authentication, MySQL migration rehearsal or concurrency safety. The app worker shares the same engine; no live worker was started for this slice.

New regression in `backend/tests/test_database_baseline.py`: real migration and seed, full FastAPI app and actual application engine in separate subprocesses, POST project/chapter, read chapter, reopen the same database in another process and create a second project, verify UTC timestamp bounds and both persisted project identities, integrity and FK check. No dependency override or metadata.create_all for this test.

- RED: focused test 1 failed in 6.81s, exit 1, actual INSERT error `unknown function: now()`, log `runtime-red.log`.
- GREEN: database baseline 4 passed, 1 Alembic config deprecation warning, 18.10s, exit 0, log `runtime-green.log`.
- Pylint app: 10.00/10, exit 0, log `runtime-pylint.log`, process `proc_dd465d15`.
- Root Node: 20 passed, 0 failed/skipped, 3.328s, exit 0, log `runtime-node.log`.
- Full isolated backend regression: 1530 passed, 62 skipped (61 MySQL, 1 storage), 1 Alembic config warning, 543.45s, exit 0; log `runtime-full-regression.log`, process `proc_4d27d727`.

## Live browser verification

All servers bind loopback only. No mocked HTTP API, no provider configuration/submission, no production data, no storage or worker, no creative/rights approval. Browser page routing blocks external origins and non-allowlisted writes. Browser actions create project and chapter; Node HTTP requests create a manual source-bound Sequence and empty Scene Canvas through the real API, not through UI clicks. No generated storyboard, Take, Cut or master.

Fresh post-fix database `.git/filmforge-s01/live-integrated-P5CUjz/`: migration and seed success, UI Project and Chapter 201; chapter source GET 200; Sequence POST 200; duplicate POST 409; Canvas POST/GET 200; chapter GET 200, one sequence and exact original text; reload Workbench shows `1. DEMO Lantern Scene` and `DEMO Lantern Canvas`. Final process `proc_535a3a02` completed, 50 browser GET 200 and two browser POST 201, zero page errors/blocked requests. DB contains three projects/two chapters/two canvases (earlier selector attempts preserved), zero tasks. Two prior attempts exited nonzero at overly exact selectors, not application HTTP failures. Their assertions were corrected for actual accessible label/prefix without reducing the required behavior. Final run records screenshots and result JSON.

Reproducible guarded browser harness [local-runtime-browser-smoke.mjs](local-runtime-browser-smoke.mjs) was then run against a **copy of the pre-fix database**, not a recreated schema. New disposable directory `.git/filmforge-s01/live-integrated-s20Sbt/` copied from `live-integrated-Uu1jIQ/studio.sqlite` with old defaults and zero projects before execution. Process `proc_64ee4cb5` completed with PASS; 48 browser GET 200, two POST 201, zero page errors/blocked requests. Result IDs project `79750641-b04b-48c9-baac-332abe3ff535`, chapter `b45933c4-bb88-467d-a01e-15a1f388274c`, sequence `5babb87b5e38459aa7b8e8884ebc1fac`, canvas `d7e4d24de3665f62aef8273c32c06e21`. One project, one chapter, one canvas, zero tasks; integrity OK, FK check empty (not proof of FK enforcement), Alembic head remains `174afba8895d`. Servers closed, ports 44825/32897 no longer listening. Browser evidence retained on local machine, not Git binaries.

Screenshot SHA-256 (copied database):
- project.png: 438597eb2ce1859a877db63c76bb5b65d6b537e8730391c4d5821506a06a0801
- chapter.png: f5306dcb666636b2914d9a7113bf09ba7102d029bc7bfc558a3c7783c6137210
- scene.png: b1c89f9c62345e80aa8bde01eaf4d59514cda1ad63980a18958d7cfeca09f499

Existing Vite warnings (Browserslist age, CSS nesting) retained. No frontend source/API/schema/catalog changes. No public deployment; preview / and protected projects API both 530 text/plain at final pre-commit smoke; expected protected 403 remains unverified.

## Reproduction

Verify live main, clean scoped files, no root/backend/front real environment files, locked S01 cache and no production services. Commands below use a new DB directory and loopback only; do not use a real DB or provider keys. Run from repo root.

```sh
ROOT="$PWD"
CACHE="$ROOT/.git/filmforge-s01"
RUN=$(mktemp -d "$CACHE/live-integrated-XXXXXX")
(
  cd backend
  env -i HOME="$CACHE/test-home" PATH=/usr/bin:/bin DATABASE_URL="sqlite+aiosqlite:///$RUN/studio.sqlite" AWS_EC2_METADATA_DISABLED=true PYTHONDONTWRITEBYTECODE=1 "$CACHE/venv/bin/python" -m app.scripts.migrate_database &&
  env -i HOME="$CACHE/test-home" PATH=/usr/bin:/bin DATABASE_URL="sqlite+aiosqlite:///$RUN/studio.sqlite" AWS_EC2_METADATA_DISABLED=true PYTHONDONTWRITEBYTECODE=1 "$CACHE/venv/bin/python" -m app.scripts.seed_system_data
) &&
(
  cd front
  env -i HOME="$HOME" PATH="$CACHE/node-v24.22.3-linux-x64/bin:/usr/bin:/bin" RUN="$RUN" AWS_EC2_METADATA_DISABLED=true node --input-type=module < ../docs/filmforge/evidence/local-runtime-browser-smoke.mjs
)
```

Focused and full test commands, in backend, use frozen Python and isolated environment:
```sh
env -i HOME="$CACHE/test-home" PATH="$CACHE/ffmpeg-n8.1-latest-linux64-gpl-8.1/bin:/usr/bin:/bin" DATABASE_URL="sqlite+aiosqlite:///$CACHE/runtime-regression.sqlite" AWS_EC2_METADATA_DISABLED=true PYTHONDONTWRITEBYTECODE=1 "$CACHE/venv/bin/python" -m pytest -q tests/test_database_baseline.py
```
Full run used the same env with `runtime-full-regression.sqlite` and `pytest -q -ra`; Pylint used separate `runtime-pylint.sqlite` and `-m pylint app`. Logs are under `.git/filmforge-s01/`.

## Boundaries and next slice

Local Studio technical readiness is not C1 acceptance. Next prove one existing fixed-record synthetic worker-to-delivery path on a migrated SQLite database with the real application engine; inspect `backend/tests/test_database_baseline_business.py` (its SQLite fixture currently uses metadata.create_all and session override), mock only provider/storage boundaries with synthetic data, verify TaskService/TaskWorker/Take/FileItem and Cut lineage. Do not introduce B adoption, approve actual story/rights, enable real provider, or invent playable media from fake bytes. Real MySQL/RustFS, private human auth, full integration/MP4 remain unverified; Docker access was denied in the previous session. Do not retry privilege escalation or change production. No new milestone/ticket closure. Rollback reviewed Git revert, no schema downgrade; reverting reintroduces the local timestamp blocker.
