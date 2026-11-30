# S32 — Reshoot integration regression (2026-11-30)

Baseline e6d9211915599759d23a620c00593d5f2b20cc5b. Owner explicitly resumed FilmForgeStudio MCP with DevExpert on 2026-11-30. Local clean main fast-forwarded five commits from b92483fcfe1b26f300b83e25bada386993d40370. Remote main only. Frozen S01 cache verified: Python 3.12.16, aiosqlite 0.22.1, pytest 9.0.2, uv 0.13.9, FFmpeg n8.1.3-39-g660b5aa7db-20261123, Node 24.22.3. Root/backend/front .env absent.

## Commands and terminal evidence

```sh
git apply --check docs/filmforge/evidence/s32-reshoot-regression.patch
git apply docs/filmforge/evidence/s32-reshoot-regression.patch
git diff --check
```

Exit 0; 164 inserted lines in backend/tests/directing/test_picture_master_fixture.py, no production change. Patch blob 74ad63f7d6a0396cf0eebcb00dff936de722a560; base d9325179ecdc5a3b7ce943b6b058701ca805839a; resulting test blob fa83e5a58b36a8dfc53352920a819c72ba05a95d.

```sh
ROOT="$PWD"
CACHE="$ROOT/.git/filmforge-s01"
env -i HOME="$CACHE/test-home" PATH="$CACHE/ffmpeg-n8.1-latest-linux64-gpl-8.1/bin:/usr/bin:/bin" UV_CACHE_DIR="$CACHE/cache" UV_PYTHON_INSTALL_DIR="$CACHE/python" UV_PROJECT_ENVIRONMENT="$CACHE/venv" DATABASE_URL="sqlite+aiosqlite:///$CACHE/test.sqlite" AWS_EC2_METADATA_DISABLED=true PYTHONDONTWRITEBYTECODE=1 "$CACHE/uv-x86_64-unknown-linux-gnu/uv" run --project "$ROOT/backend" --locked --no-sync --directory "$ROOT/backend" pytest -q -ra -x -s tests/directing/test_picture_master_fixture.py::test_reshoot_preserves_pinned_cut_and_replaces_one_take
```

Actual stdout (exit 0):
```text
reshoot-a.mp4: 320x180, 25fps, 50 frames, 2s, sha256=2ac28fabfa3acfcebd9a7e858ae2a4afdddb4c5563cd26d669262cbbad197f0c
reshoot-b.mp4: 320x180, 25fps, 50 frames, 2s, sha256=b113c367f3aac2df7ac23ead3ae963d727b6270dbaaee75fd0ba9ca771178b6e
.
1 passed in 1.35s
```

Same isolated command with pytest -q -ra -x tests/directing/test_picture_master_fixture.py tests/directing/test_media.py tests/directing/test_store.py tests/directing/test_retired_routes.py tests/test_filmforge_canvas_lineage.py -k "not mysql": 78 passed in 20.37s, exit 0. Root frozen Node --test scripts/*.test.mjs: 20 passed, 0 failed, exit 0. Regression-only: implementation passed first run; no invented RED.

## Scope and limits
Real SQLite with foreign keys, committed transaction reopened in a fresh session; distinct TaskOutput and idempotent Take, no prior revision/take/file changes, exact reference index, stale CAS rejection and ActiveCut switch after synthetic confirmation, both pinned manifests. Actual FFmpeg libx264 picture-only output; ffprobe asserts one video stream, geometry/rate/frame count/duration (codec_name is not independently asserted in the test). All four center pixels per frame: 20 red/lime, 10 black, 20 blue. Source hashes unchanged; distinct output hashes and JSON sidecars verified. Synthetic solid colors cannot prove full-frame equality or temporal trim precision; manifest ranges checked. Test artifacts are temporary, not a product export or committed media. No real provider/production data/spend/deployment/owner approval. No API/schema/locale change; no full MySQL regression, frontend or full backend/pylint (test-only scope). Preview / and /api HTTP 530; 403 unverified. Tracker audit 69 total, 7 done, 4 in-progress, 1 blocked, 57 not-started; eligible 66,68,69; locale 3864 keys, 1359 different, 2505 equal, parity true. Full #46 unchanged (42,43,44); S33 authority design required. Rollback by reviewed revert.
