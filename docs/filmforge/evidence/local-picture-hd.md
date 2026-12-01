# #42 — Restricted local HD profiles

Baseline `ed89f25a4aeec9d0f80c3caf66beb58f361ee5be`, 2026-12-01 ICT. FilmForgeStudio MCP and GitHub matched clean main-only. [ADR 0015](../../development/adr/0015-filmforge-controlled-local-c1.md) permits controlled-local engineering, USD 0. No genuine approved enrolled issuer identified in the inspected repository; choose only #42 independent technical slice.

## Design and scope

[Manifest](../../../backend/app/services/directing/picture_manifest.py) adds explicit `portrait_hd` (720x1280) and `landscape_hd` (1280x720), no arbitrary dimensions. Existing portrait180x320 and landscape320x180 names and canonical v1 fields unchanged. HD picture timeline <=250 frames/10s, denied by resolver before picture encode (may probe preceding segments); old picture timeline <=3000 frames unchanged. Existing renderer unchanged, contain/pad and exact source/output timestamp/geometry checks reused. [Finishing](../../../backend/app/services/directing/picture_finishing.py) derives 64px HD captions (4x existing 16px) and scales the 3px clearance to 12px; existing manifest font_size/margins fields bind policy and low-resolution filter arguments remain identical. Fixture margins 10% left/top/right, 20% portrait or 10% landscape bottom, not a platform standard. Preserves existing two-media-only tone/silence, ordered bounded ASCII DEMO A/B cues, exact source/picture/finishing digests, private temp staging and read-only session. No caller picture/manifest authority. HD inputs need not be native-resolution (existing contain semantics); the positive proof deliberately uses one native 1280x720 and one native 720x1280 source, so each output includes native matching and cross-aspect media. No artistic quality or upscale quality claim.

Decisions by agent: additive underscore profile names, 250-frame HD cap aligned with existing finishing limit, proportional caption scale. Existing bounds <=30 staged inputs/items, <=32 MiB per source/output, source probe <=3000 frames and <=1920x1920 dimensions with pixel-area <=1920x1080, 30s probe/120s picture encode/30s final encode. Not a hostile-media sandbox, worst-case benchmark or immediate cancellation proof. No new dependency, public route, UI/API/schema, DB/storage/Task/Take/Cut writes, rights/creative approval, provider/spend/private or production data, deployment/publication. Self-review, no independent reviewer.

## Actual verification

[Contract tests](../../../backend/tests/directing/test_picture_hd.py): RED 1 failed/2.40s exit 1 at resolver rejecting new profile; GREEN 6 passed/13.89s exit 0; expanded exact boundary 7 passed/14.36s exit 0. Exact v1 golden digests for fixed synthetic typed low-res manifests and finishing manifests recorded on baseline before app edits; all pass. Actual low-res master bytes in focused run match previous baseline SHA256 portrait 30ed6cc9ad9cf96d27d2dd06ae04cd34528093881953e3d307e9b9629b549d22 and landscape d4a34744d35252f643cea56c48a1bfd7084a5144b889e9a158cb57b85d5772da (same fixed toolchain, not universal guarantee). HD resolver accepts 250 and denies 251 frames while low-res accepts both, unknown profile rejected. Cross-profile picture digest denied, stale finishing digest never reaches final encode, substituted valid low-resolution picture rejected by real probe, private temp cleanup verified.

Real FK-enabled isolated SQLite, native source H264 25fps 50 frames/2s, both profiles preserve exact 50 frames/2s, zero starts, video 1/12800 and exact decoded 512-tick spacing, SAR1:1 yuv420p, AAC mono 48000Hz with 96000 timeline samples (final AAC padding allowed). Independently decode every picture and master frame: eight temporal marker bits at nine interior samples each, black 10-frame gap, cross-aspect padding, caption bright pixels visible only on frames 3–15 and 33–46, safe bounds and glyph height 35–80px (not unscaled 16px). Audio sample peak <.5, frame RMS .07–.18 on media, <.015 gap, 440/660Hz within 5Hz. SELECT-only, historical pinned Cut renders after ActiveCut replacement, eight-model DB snapshot/source/picture bytes unchanged. No persisted export authority.

| Artifact | Size bytes | Actual SHA256 |
|---|---:|---|
| Native landscape source | 7197 | 6ad3518e87286264bbe1c05301c58b271308e03f33642e2498ca0159a5fcebf2 |
| Native portrait source | 10096 | 074e492dabee51c60de8f1b0e70c097ca4dad3b32f6d8c4951a9e1556847d4f8 |
| Portrait HD picture | 8287 | e7ab05d05ed5295b92b1f816587965ddb83456315e84b807986f47187ac2aca6 |
| Landscape HD picture | 7097 | 262d25d56732872fc136775feaa867b95466e1aed3ff25efb9b34e8d1f1ee2d9 |
| Portrait HD master | 35580 | 4abaf46572826a363f905db1d9bc5a8db2418dcec79e1c79f1e5a2cb728d014d |
| Landscape HD master | 34454 | 6d0aafedcc0252f3e3b886c68c94f9ec9dd2e4ec1c57633e89080245ba92c13e |

Actual elapsed times (expanded contract isolated run, one 2s simple synthetic timeline): portrait picture 0.683s, plan 0.808s, final render 1.453s; landscape picture 0.727s, plan 0.843s, final render 1.538s. Final render includes re-resolution/re-render and final FFmpeg/probe; not pure encode speed or benchmark. Three observed master runs matched SHA; no media committed. Focused 259 passed/3 MySQL skipped/128.34s exit 0; full backend 1711 passed, 62 skipped (61 MySQL, 1 storage), 1 warning, 636.52s, exit 0 (proc_1bb06f86, terminal verified). App Pylint 10/10 exit 0; root Node 20 passed, 3518.217509ms exit 0. Exact tested manifest/finishing/test blobs `ac8c36b840d2c8c8de4e81c32f73d0a456fd4e6a` / `1c4bc5ce394ce272983c576689856dd8bdb262a3` / `d2037266b3cf05c9093184952f5916f178175c9f`.

Frozen S01 local toolchain, no root/backend/front/frontend .env or common compose dev/override found; Docker socket inaccessible, no verified disposable MySQL URL. Preview root/protected API 530/530, required protected 403 unverified. No real rights or issuer, MySQL RC/storage/old DB proof, new approved original short or deployment. Logs under .git/filmforge-s01: picture-hd-red-GHtGEj/red.log, picture-hd-green-VEmcNO/green.log, picture-hd-contract-WkMGkp/contract.log, picture-hd-node-WdfKSB/node.log, picture-hd-focused-hFgolh/focused.log, picture-hd-full-fUS2HS/full.log, picture-hd-app-lint-5zQ9es/app-lint.log.

## Reproduce

From repo root (verify no real .env/override; fresh isolated RUN per invocation):

```sh
ROOT="$PWD"
CACHE="$ROOT/.git/filmforge-s01"
export PATH="$CACHE/node-v24.22.3-linux-x64/bin:$CACHE/uv-x86_64-unknown-linux-gnu:$CACHE/ffmpeg-n8.1-latest-linux64-gpl-8.1/bin:$PATH"
node --test scripts/*.test.mjs
RUN=$(mktemp -d "$CACHE/picture-hd-repro-XXXXXX")
cd backend
env -i HOME="$CACHE/test-home" PATH="$CACHE/ffmpeg-n8.1-latest-linux64-gpl-8.1/bin:/usr/bin:/bin" DATABASE_URL="sqlite+aiosqlite:///$RUN/regression.sqlite" AWS_EC2_METADATA_DISABLED=true PYTHONDONTWRITEBYTECODE=1 "$CACHE/venv/bin/python" -m pytest -q -ra tests/directing/test_picture_hd.py tests/directing/test_picture_finishing.py tests/directing/test_picture_renderer.py tests/directing/test_picture_manifest.py tests/directing/test_picture_master_fixture.py tests/directing/test_finishing_fixture.py tests/directing/test_temporal_reshoot_fixture.py tests/directing/test_media.py tests/directing/test_contracts.py tests/directing/test_store.py tests/directing/test_retired_routes.py tests/directing/test_worker_approval_snapshot.py tests/directing/test_approval_snapshot.py tests/test_runtime_sqlite_foreign_keys.py tests/test_migrated_worker_delivery.py tests/services/test_task_service.py tests/services/test_task_mysql.py
```

Same isolated environment/fresh RUN for `-m pytest -q -ra` and `-m pylint app`. No frontend/API change, no regeneration/browser/build required. Rollback reviewed Git revert, no migration or storage removal. Delivery SHA via `git log -1 -- docs/filmforge/session-master-prompt.md`.

#42 needs-triage/in-progress, original acceptance and dependencies unchanged. #43 in-progress; #37/#40/#55 and #44/#45/#46 gates remain. Next genuine enrolled private issuer if actually approved/available; otherwise one independent #42 multi-shot finishing application slice, 3–8 media segments with bounded synthetic tone/cue policy, preserve two-media v1 digests and 250-frame HD cap, exact native-HD temporal/QC proof, no new rights or runtime authority. No standalone fixture loop or gate waiver.
