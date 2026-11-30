# S36 — Pinned picture-to-finishing receipt integrity

2026-11-30; baseline `1c4a6a5523117a247be06468db4a640f3ce50a1e` (S35). Test-only #42/#46, no production authority or product export. Owner subsequently approved product-first execution ordering; no implicit M0-05/G0-55, creative or detailed adoption authorization.

## RED/GREEN and verification

RED: `tests/directing/test_finishing_fixture.py::test_pinned_receipt_rejects_raw_hash_cross_cut` rendered two distinct pinned cuts; passing A manifest, B picture and its valid hash did not raise the expected ValueError (1 failed in 2.85s, exit 1). This is a trusted fixture contract gap, not evidence of a production vulnerability.

GREEN: frozen in-memory PictureReceipt binds SHA256 of full deterministic JSON manifest (sort_keys=True, compact separators, UTF-8, allow_nan=False; ordered arrays preserved) to SHA256 of successful picture output. Finish validates receipt type, manifest and picture hash before writing. Existing lower-level invalid cue/segment/hash/no-overwrite assertions retained via private helper; all successful finishing callers use receipt. S35 sidecars additionally record manifest hash.

One new integration test checks raw hash, cross-cut receipt and bytes, changed trim/revision version/project, reordered segments, tampered/missing picture, frozen receipt and existing target preservation. Both genuine receipts succeed even with reordered dictionary keys; ffprobe H264/AAC, 180x320, 50 frames/2s and sampled first-shot red/blue identity. Committed SQLite reopen, eight-model snapshot, source and picture hashes preserved. S35 temporal marker regression retained. Not ten new tests.

- Focused: 12 passed in 14.27s, exit 0 (proc_00eb63fa).
- Aggregate: 161 passed in 53.45s, AGGREGATE_EXIT=0 (proc_f8c02a81, terminal exited).
- Root Node: 20 passed, zero failed/skipped, ROOT_EXIT=0, 8515.85167ms (same process).
- Verified exact tested Git blobs on delivery continuation: picture_master_fixture.py 788bd85144a35a8cd5cafdd9078ae399d9ed05a2; finishing_fixture.py b8bded4ddd3eed9fef7cb4f42d2108d2448253f8; test_finishing_fixture.py a905d1e5ebec1c609845963afcb8d1a691938585; test_temporal_reshoot_fixture.py 8c637a0d1fc07faa7a4063f599ab050e2819d0b3. No code changed after tests; no redundant rerun.

Focused run SHA256 (manifest / picture / finished):
- A: 8f417de12935bc61235a00ac7cd705a9f70ca2f89d125e8b3987c2047937fc15 / 5aebe3bc1570fc97309efad2a91f6d35670fe9677da90fd26e849523c677bec3 / d6492baa4b267d23f65d3fdb3ffc85fd48f7e4380e13667a06e74a78a3f5d6d1
- B: 0e989b47f0eb7fbd9bee9331db7d1f1870a014ab378d8490eb482e94c1b05e68 / 4640b181f71c99d6d11d7ec0c3c78ca6f2bccf965adee3763d9d8acc944472a2 / ccaecbd2472efd7ffde17d24b4d53e13bf6085088f73f8b35160b7258fe3459d
Manifest hashes include generated revision identities, not cross-run stable constants.

## Reproduction

Frozen S01 cache, root/backend/front .env absent at execution. Python 3.12.16, aiosqlite 0.22.1, pytest 9.0.2, uv 0.13.9, FFmpeg 8.1.3, Node 24.22.3. From root, use exact aggregate command in session-master-prompt.md section 4. For focused replace pytest arguments with `pytest -q -ra -x -s tests/directing/test_finishing_fixture.py tests/directing/test_temporal_reshoot_fixture.py`. Historical RED ran the named test above before receipt implementation, not a failure expected on current main.

## Limits and roadmap

Receipt is a trusted in-memory dataclass, not signed/authenticated/unforgeable or persisted; manual construction possible, no TOCTOU/concurrency/atomic publish proof. No application/API/schema/UI/locale change, no full backend/MySQL/pylint/frontend/browser run, no real provider/spend/production data/deploy/creative release. Preview / and /api both HTTP 530 on delivery continuation; protected 403 unverified. Tracker 69/7 done/4 in-progress/1 blocked/57 not-started, eligible 66,68,69 deferred; locale 3864/1359 different/2505 equal, parity true. #42/#46 original acceptance/dependencies unchanged. Stop further fixture-only refinement unless necessary to enable a specific product change. S37 targets decision-ready adoption B design closure; retain roadmap gate and dependency order. Rollback reviewed revert. Find delivery via git log -1 -- docs/filmforge/evidence/s36-picture-finishing-receipt.md.
