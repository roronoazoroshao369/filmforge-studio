# S35 — Temporal reshoot-to-finishing regression (2026-11-30)

Baseline S34 `7c84d433829a844ca2fea7325bb8f0410afd9eb9`. Local and GitHub main-only clean/equal before change. S32/S33 already delivered; no repeat. Independent #42/#46 test-only regression. B adoption design remains unapproved; no product code.

## Actual proof

- New `backend/tests/directing/test_temporal_reshoot_fixture.py` (175 lines, blob `8dc91ce602aa460b7e8fa614bcba0be0989ff414`). Existing fixture render/finish helpers unchanged. Three actual local libx264 320x180 25fps 50-frame 2s source clips. Each frame encodes 6 bits of frame index and 2 bits of shot identity in eight spatial stripes (gray 48/180); decode verifies all source frames and both rendered/finished timeline frames at nine interior samples per bit, tolerance 10 gray levels. Detects off-by-one trim/shot swaps, not full-frame equality.
- FK-enabled disposable SQLite, existing setup_story confirmed fixed-record plan/prompt, fixture-seeded successful TaskOutput, real DirectingStore.register_take/idempotency, parent Cut A, child B replaces first Take only, ActiveCut unchanged until synthetic confirmation. Eight-model snapshots show all old rows retained except expected ActiveCut update; exact refs, fresh session after commit and identical snapshots after render/finish. Does not exercise real TaskService delivery here (S34 separately covers it).
- Both pinned Cut manifests preserve 200–1000 ms source trim (frames 5–24), gap 800–1200 ms (10 black frames), second Take 400–1200 ms (frames 10–29). Both portrait pictures and finished masters decoded. Final ffprobe H264/AAC 180x320, 25fps, 50 frames, video timebase 1/12800, 48kHz mono, zero starts and 2s duration; distinct master hashes. Audio per-frame RMS, 440/660Hz crossing tolerance 5Hz, peak <.5, AAC sample padding; caption bright pixels visible only frames 3–15/33–46 and inside fixture margins 10% left/right/top, 20% bottom. Synthetic ASCII DEMO A/B and tones; not platform safe-zone standard, real audio mix/ASR/Unicode/VFR/loudness or human QC.
- Source and picture SHA256 unchanged, manifest exact except new first take/file/hash, JSON sidecars round-trip exact. Artifacts temporary, not publication or committed media. Fixture trusted inputs; no atomic product export, receipt binding across stages or concurrency/CAS proof. No real provider, paid spend, private/production data, deployment, creative release, API/schema/UI/locale changes.

## Actual stdout (focused, exit 0)

```text
finished-a.mp4: sha256=39b08d3316890279aaacc4472a0c0449d7103fae327855e5f623d3735153d2b0 picture_sha256=fbeecebcfab3cb98ebb17922f0e981b297f1b0bbd36e6ca73760380dbfbf95b0
finished-b.mp4: sha256=af3bfa2ba6154563e2b2cdf13db4aac421b5875c2ca654bff00c9d034906dbb4 picture_sha256=e5790765a818363278a9bff7b962dbde86bfb8fbc5090ef9a3dbf29b926d8f72
synthetic source sha256={'video1': 'd04766b23da618ad8827adb576e0b6f5692d9573471ef4dad20b4425c80564c6', 'video2': 'bcf9189c995b689ecc62ececc936bdbfc4b1aed7c74675052a782219e68d1b28', 'video3': 'ecfffa6046ed0da904872f55c5c8be0422be11d16df32b5b20f34223966fbb6c'}
.
1 passed in 2.58s
```

Aggregate 160 passed in 44.52s, root Node 20 passed/0 failed/0 skipped in 3272.732181ms, both exit 0 (process proc_2c5d329b, terminal AGGREGATE_EXIT=0/ROOT_EXIT=0). First focused pass against unchanged helpers, regression-only, no fabricated RED. Test-only: no full backend/pylint/frontend/browser, MySQL excluded. Frozen cache versions Python 3.12.16, aiosqlite 0.22.1, pytest 9.0.2, uv 0.13.9, FFmpeg 8.1.3, Node 24.22.3; no root/backend/front .env.

## Reproduction

From repo root after verifying cache and absence of real .env:

```sh
ROOT="$PWD"
export CACHE="$ROOT/.git/filmforge-s01"
export PATH="$CACHE/node-v24.22.3-linux-x64/bin:$CACHE/uv-x86_64-unknown-linux-gnu:$CACHE/ffmpeg-n8.1-latest-linux64-gpl-8.1/bin:$PATH"
node --test scripts/*.test.mjs
env -i HOME="$CACHE/test-home" PATH="$CACHE/ffmpeg-n8.1-latest-linux64-gpl-8.1/bin:/usr/bin:/bin" UV_CACHE_DIR="$CACHE/cache" UV_PYTHON_INSTALL_DIR="$CACHE/python" UV_PROJECT_ENVIRONMENT="$CACHE/venv" DATABASE_URL="sqlite+aiosqlite:///$CACHE/test.sqlite" AWS_EC2_METADATA_DISABLED=true PYTHONDONTWRITEBYTECODE=1 "$CACHE/uv-x86_64-unknown-linux-gnu/uv" run --project "$ROOT/backend" --locked --no-sync --directory "$ROOT/backend" pytest -q -ra -x tests/directing/test_temporal_reshoot_fixture.py tests/directing/test_finishing_fixture.py tests/directing/test_picture_master_fixture.py tests/directing/test_media.py tests/directing/test_store.py tests/directing/test_retired_routes.py tests/test_filmforge_canvas_lineage.py tests/test_generation_canvas_output_context.py tests/test_generation_canvas_saved_media.py tests/test_generation_canvas_historical_content.py tests/test_generation_canvas_retirement.py tests/directing/test_scene_canvas_summaries.py tests/services/test_media_execution.py tests/services/test_task_service.py tests/services/generation/submission/test_submitter.py -k "not mysql"
```

Focused: same isolated environment, replace pytest arguments with `pytest -q -ra -x -s tests/directing/test_temporal_reshoot_fixture.py`.

## Audit and next

Preview / and /api HTTP 530; protected 403 unverified. Tracker 69 total, 7 done/4 in-progress/1 blocked/57 not-started; eligible 66,68,69; locale 3864/1359 different/2505 equal, parity true. #42 and #46 status, dependencies and acceptance unchanged. M0-05/G0-55 not approved. Next S36 fixture-only pinned picture-to-finishing receipt integrity proof, while B unapproved; no silent product authority or deployment. Rollback reviewed revert; find delivery via git log -1 -- this file.
