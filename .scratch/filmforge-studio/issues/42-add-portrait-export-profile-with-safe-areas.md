# 42 — Add portrait export profile with safe areas

Status: needs-triage
Progress: in-progress
Type: task
Phase: C1
Priority: P1
Blocked by: 41
Owner: unassigned
Target: main

## Goal / output
Bổ sung preset 9:16 (và tùy chọn 16:9) vào pipeline export sẵn có; giữ frame rate, timebase, media identity và caption safe zone.

## Acceptance criteria
- [ ] Xuất MP4 9:16 test từ fixture, ffprobe width/height/audio đúng, 16:9 cũ không regression.
- [ ] No selling the FilmForge product or client video services; work contributes to creator-owned original channel / IP.
- [ ] Rights, spend and personal data safeguards are recorded; no “done” without owner/evidence.

## Work plan
1. Read `AGENTS.md`, [creator roadmap](../../../docs/filmforge/roadmap.md) and the relevant source/previous ticket evidence.
2. Identify source of truth, user-visible vertical slice, compatibility limits and likely files.
3. For code behavior changes write a failing contract/regression test before implementation; for content experiment capture real artifacts before conclusions.
4. Run scoped checks, inspect diff, record output and owner creative approval (if required).
5. Commit on `main` with valid subject and append actual SHA/checks in `## Comments`. Set `Progress: done` only after evidence.

## Likely scope (audit before editing)
- `backend/app/services/directing/`
- `backend/tests/`
- `front/src/`

## Verification
- [ ] Check dependencies and re-triage.
- [ ] Evidence specific to this ticket exists and is reproducible or externally linkable where safe.
- [ ] Code if modified: relevant `pytest`/`pylint`/`pnpm typecheck`/`pnpm build` and OpenAPI when applicable.
- [ ] Media if created: ffprobe, human story/quality/rights review; never claim unrun real provider tests.
- [ ] Owner sign-off for publications, creative positioning and spending.

## Comments
- 2026-11-23 — New Creator-First backlog after owner chose personally owned channel monetization, not SaaS or customer production. **Planning only**; no work completed.

- 2026-11-25 — S18 independent test-only re-triage: #41 done, original premise of existing active export false. Retain needs-triage for product scope; progress in-progress for completed offline proof only, original acceptance unchecked, dependency 41 unchanged. [Evidence and exact commands](../../../docs/filmforge/evidence/s18-picture-master-fixture.md). RED exit 1 missing helper, initial GREEN 11/11, final 97 scoped pytest pass in 14.33s exit 0 (12 new), root 20/20. Two real synthetic H.264 masters 180x320 and 320x180, 25fps/50 frames/2s/no audio, manifest and immutable source checks; no app/API changes, current workbench integration/audio/caption safe areas/creative signoff remain missing. #46 unchanged, no owner gate/spend/production/preview changes. Find delivery with git log -1 -- this ticket.
- 2026-11-25 — S20 independent current-workbench lineage proof: [evidence and reproduction](../../../docs/filmforge/evidence/s20-canvas-lineage-fixture.md). RED missing helper; GREEN initial 8/8, expanded 12 cases and locked SQLite regression 162 passed in 43.65s exit 0, root 20/20, locale 21/21. Candidate scope/identity/current basis/TaskOutput/FileItem/FileUsage verified; rerun preserves prior result history, no resolver writes. Synthetic metadata, not actual video bytes or worker delivery; no legitimate current canvas-to-confirmed Take/Cut bridge established. No application/API/schema/dependency change, product export or owner approval. Original acceptance and #41 dependency unchanged; retain needs-triage/in-progress. #45/#46 dependency gates unchanged. Find S20 delivery via git log -1 -- this ticket.
- 2026-11-25 — S21 independent synthetic audio/caption finishing proof: [evidence and exact reproduction](../../../docs/filmforge/evidence/s21-finishing-fixture.md). RED missing helper, initial GREEN 7/7, expanded ten cases and locked isolated regression 172 passed in 45.91s exit 0; root 20/20, locale 21/21. Actual two 2s H.264/AAC MP4s at 180x320/320x180, 25fps/50 frames, audio timing/gap and decoded caption bounds verified under fixture-only safe-area assumptions; prior Cut, source hashes and eight persisted models unchanged. ASCII synthetic tones/text only, no product export, app/API/schema change, owner approval, spend or deploy. Original acceptance unchecked, #41 dependency and #45/#46 gates unchanged; retain needs-triage/in-progress. Find S21 delivery via git log -1 -- this ticket.

- 2026-11-30 — S35 [temporal reshoot-to-finishing regression](../../../docs/filmforge/evidence/s35-temporal-reshoot-finishing.md): S35 regression-only PASS: focused 1 passed/2.58s; aggregate 160 passed/44.52s; root Node 20 passed/3.27s, all exit 0. Test-only temporal markers and portrait finishing, no production logic/API/schema/UI/locale change. Real synthetic temporal frame markers and two portrait H264/AAC 2s masters from pinned A/B, exact source ranges, unaffected gap/shot, audio/caption timing and source hashes, committed SQLite history/refs verified. No full product export, real provider, owner approval or dependency/acceptance change. Next S36 fixture-only pinned picture receipt boundary.

- 2026-11-30 — S36 [pinned picture/finishing receipt](../../../docs/filmforge/evidence/s36-picture-finishing-receipt.md): fixture RED 1 failed/2.85s, GREEN 12/14.27s, aggregate 161/53.45s, Node 20/8.52s, green exit 0. Reject cross-cut and mutated manifest/picture before output, preserve prior target/sources/SQLite records. Trusted in-memory binding only; no product export or new authority. Original status, dependencies, acceptance unchanged. Owner approved product-first ordering; next resolve detailed adoption B design blockers, not more standalone fixture iterations. No implied GO/provider/creative approval. Delivery SHA via git log on evidence file.

- 2026-12-01 — [Typed local picture manifest evidence](../../../docs/filmforge/evidence/local-picture-manifest.md). Baseline 1004de16d30b6b1cd15fbf89ffd1b469c2cc01d1. Typed local picture manifest v1: real app service and real FFprobe on trusted staged synthetic MP4 bytes, existing FK-enabled SQLite fixed-record stores, no renderer/route/DB writes. Exact pinned legacy Cut/version/Take/Prompt/plan/task/output/file/usage/index, source SHA256 and actual duration, exact decoded timestamps and stable frame geometry/pix_fmt/SAR/progressive, 25fps/40ms, black gap/contain/pad, portrait180x320/landscape320x180, deterministic immutable typed segments, SELECT-only; explicit historical Cut retained after ActiveCut change. RED missing module 1 error/0.20s exit2; GREEN27/11.52s, expanded36/15.44s; review RED midstream geometry 1 failed/0.88s then fix; final GREEN37/16.07s exit0. Focused206/3 MySQL skipped/69.66s; Pylint10/10; Node20/3402.473275ms all exit0. Exact final blob contract 37 passed/15.55s exit 0. Full backend 1658 passed/62 skipped (61 MySQL, 1 storage)/1 baseline Alembic warning/573.75s exit 0. No genuine issuer/rights-approved target/actual MySQL RC/storage/old DB proof, no real provider/spend/private data/deploy/publication. #42 needs-triage/in-progress scoped re-triage only, #43 in-progress; acceptance/dependencies unchanged. Next real enrolled issuer if available; otherwise #42 unbound restricted picture renderer from resolved manifest, fresh exact digest/bytes, temporary files, output probe + frame markers + output digest, no DB/storage/public route or approval. Delivery via git log -1 -- docs/filmforge/evidence/local-picture-manifest.md.

- 2026-12-01 — [Restricted local picture renderer](../../../docs/filmforge/evidence/local-picture-renderer.md). Unbound application service, clean fresh session, snapshot trusted staged bytes, resolve exact pinned manifest/digest, pre/post-stage SHA256, private temporary paths, actual FFmpeg H264 video-only contain/pad/black gaps and exact decoded FFprobe, frozen LocalPicture bytes/manifest/output digest. Both profiles 180x320/320x180, 50 frames/2s/25fps, zero start, exact 1/12800 PTS and all temporal markers, prior Cut/ActiveCut/source history and SELECT-only. RED 1 collection error/0.21s exit2; initial 7 passed/2 failed/4.86s exit1 (old marker SAR absent), corrected synthetic fixture GREEN9/5.43s; expanded18/9.86s, focused224/3 MySQL skipped/80.18s, Pylint10/10, Node20/3284.218861ms all exit0. Full backend 1676 passed/62 skipped (61 MySQL, 1 storage)/1 baseline Alembic warning/580.12s exit0. Exact blobs 347fec01067934542d2ebb93a5c0a7d864e39283 / b0514231a3ead35135f785d1d45795d63a32210b. No real private issuer/rights-approved target/MySQL RC/storage/old DB proof; trusted synthetic bytes only, no untrusted sandbox, locking or cancellation termination proof, no provider/spend/private data/DB write/deploy/publication. Preview 530/530, 403 unverified. #42 needs-triage/in-progress, #43 in-progress, original acceptance/dependencies unchanged. Next genuine approved enrolled issuer if available; otherwise one #42 restricted application finishing slice from internally fresh-rendered picture, exact typed digest and synthetic cues/audio, no route/DB/storage/adoption/approval or #45/#46 dependency waiver. Delivery via git log -1 -- docs/filmforge/evidence/local-picture-renderer.md. Rollback reviewed revert.
