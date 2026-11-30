# 46 — Reuse takes and cuts for editable short assembly

Status: needs-triage
Progress: not-started
Type: task
Phase: C1
Priority: P1
Blocked by: 42,43,44
Owner: unassigned
Target: main

## Goal / output
Dùng Jellyfish Take và clip adoption để lắp bản dựng ngắn, tái render một shot mà không phá approved cut và history.

## Acceptance criteria
- [ ] Test reshoot one shot leaves previous take + prior cut immutable; export checksum and source lineage recorded.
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

- 2026-11-28 — S31 docs-only re-triage: owner requests critical-path acceleration and GitHub-only; full #46 remains needs-triage/not-started and dependencies 42,43,44 unchanged. Independent offline regression next, using existing fixed-record Take/Cut services and synthetic media; see [current handoff](../../../docs/filmforge/session-handoff.md). Source confirms explicit candidate registration, draft/confirmation CAS and canvas_history vs candidate_take split. No runtime implementation, test run, product acceptance, or approval in this session.

- 2026-11-28 — S32 prepared [unapplied regression patch](../../../docs/filmforge/evidence/s32-reshoot-regression.patch) against 0261608d86c8f1c65afb0b694c59163edcfa6a8e; source context checked, no executable checkout (git DNS exit 128), no dispatch action. No test executed, no actual render, no product acceptance, no owner gate. Keep original status/progress/dependencies; next session apply/check/run focused and aggregate before main test-file delivery. See [handoff](../../../docs/filmforge/session-handoff.md).

- 2026-11-28 — S32 continuation: [renderer-only smoke](../../../docs/filmforge/evidence/s32-renderer-smoke.md) exit 0, verified source blob, two local synthetic H264 masters 320x180/25fps/50 frames/2s, all center-pixel colors, unchanged source SHA256 and mismatched hash rejection. No ORM/build_manifest/CAS/ActiveCut proof, no integration pytest or product acceptance. Existing patch unchanged and unapplied; #46 status/dependencies/acceptance unchanged. No real provider/cost/publication/owner approval.

- 2026-11-28 17:46+07 — S32 integration still blocked: baseline 85fb236efb9fa4ddc2a938d84e08df184d25b49f, unchanged patch exact context (3 old/167 new lines), Git DNS exit 128, no checkout, aiosqlite missing and offline uv dry-run exit 1, baseline Actions runs 0. No pytest/render/product change; original status, acceptance and dependencies untouched. See [handoff](../../../docs/filmforge/session-handoff.md). Retain patch for executable checkout.

- 2026-11-28 21:50+07 — S32 remains blocked at baseline c407c701b126e7ad1241d8e260e8f20c66332e5b: local Git DNS exit 128, checkout absent, `import aiosqlite` exit 1, baseline Actions runs 0 and no dispatch action. Patch/test base blobs unchanged; no test run, patch application, new render, product change or approval. Original status, acceptance and dependencies unchanged. See [handoff](../../../docs/filmforge/session-handoff.md). Resume only with an executable locked environment; do not repeat audit-only work.

- 2026-11-30 — S32 regression-only PASS in real MCP checkout: focused 1, aggregate 78, root Node 20, all exit 0. [Evidence](../../../docs/filmforge/evidence/s32-reshoot-integration.md). No application change or full ticket acceptance; status and dependencies unchanged. Next S33 current-canvas adoption authority contract; no fabricated prompt lineage.

- 2026-11-30 — S32 delivered at c007570ece1d15f3d3bbe89dc10390abefb71898; S33 [proposed adoption contract](../../../docs/filmforge/current-canvas-adoption-contract.md) maps source/current basis, authority, idempotency, transaction/CAS, retention/migration and negative matrix. Existing isolated regressions 129 passed/36.00s, root Node 20 passed, exit 0. Recommend separate approved adoption provenance integrated with one Take identity; no design approval or production bridge. Next S34 test-only real-delivery proof unless authority approved. Original status, progress, dependencies 42,43,44 and acceptance unchanged; no provider/spend/production/creative release.

- 2026-11-30 — S34 [delivery authority boundary regression](../../../docs/filmforge/evidence/s34-delivery-authority-boundary.md): RED 1 failed (missing helper argument), GREEN 19 passed, aggregate 149 passed, Node 20 passed, exit 0 for greens. Actual delivery callback distinguishes canvas_history vs candidate_take; ordinary canvas registration with unrelated confirmed prompt rejected, prior Cut/ActiveCut and 13 model snapshots unchanged. Six additional negative resolver cases; no production bridge or design approval, no provider/spend. Original acceptance and dependencies 42,43,44 unchanged. Next S35 independent temporal reshoot-to-finishing proof.

- 2026-11-30 — S35 [temporal reshoot-to-finishing regression](../../../docs/filmforge/evidence/s35-temporal-reshoot-finishing.md): S35 regression-only PASS: focused 1 passed/2.58s; aggregate 160 passed/44.52s; root Node 20 passed/3.27s, all exit 0. Test-only temporal markers and portrait finishing, no production logic/API/schema/UI/locale change. Real synthetic temporal frame markers and two portrait H264/AAC 2s masters from pinned A/B, exact source ranges, unaffected gap/shot, audio/caption timing and source hashes, committed SQLite history/refs verified. No full product export, real provider, owner approval or dependency/acceptance change. Next S36 fixture-only pinned picture receipt boundary.

- 2026-11-30 — S36 [pinned picture/finishing receipt](../../../docs/filmforge/evidence/s36-picture-finishing-receipt.md): fixture RED 1 failed/2.85s, GREEN 12/14.27s, aggregate 161/53.45s, Node 20/8.52s, green exit 0. Reject cross-cut and mutated manifest/picture before output, preserve prior target/sources/SQLite records. Trusted in-memory binding only; no product export or new authority. Original status, dependencies, acceptance unchanged. Owner approved product-first ordering; next resolve detailed adoption B design blockers, not more standalone fixture iterations. No implied GO/provider/creative approval. Delivery SHA via git log on evidence file.

- 2026-11-30 — S37 [Adoption B decision packet](../../../docs/filmforge/adoption-b-decision-packet.md), docs-only: recommend B1 discriminator, one canonical Take, confirmed plan/unit editorial-only association, immutable provenance/receipt, private human boundary, retention and supported-subset lock protocol. MySQL READ COMMITTED correction; project deletion lock coordination, actor, target and consumer changes require owner approval and implementation proof. Existing 161 SQLite/52.41s, 20 Node/3.547s exit 0; no new adoption tests or application changes. Full #46 remains needs-triage/not-started, dependencies and acceptance unchanged. Next independent #43 product-critical contract unless B decisions and applicable GO recorded. No provider/spend/production/creative approval. Find delivery via git log -1 -- this ticket.

- 2026-11-30 — [Local migrated-runtime worker delivery](../../../docs/filmforge/evidence/local-runtime-worker-delivery.md), independent test-only follow-up: actual app engine and migration/seed, TaskWorker tick, synthetic success/failure, exact persisted TaskOutput/FileItem/Take/Cut lineage and decoded video, idempotency and file-delete denial. Focused 1, aggregate 33 passed/4 MySQL skipped, Node 20, Pylint 10/10, exit 0; Full backend 1531 passed/62 skipped (61 MySQL, 1 storage)/1 Alembic config warning/536.08s, exit 0. No new production behavior or owner/creative gate, no full #46 acceptance, no actual MySQL/RustFS/daemon/browser proof in this slice; state/dependencies unchanged. Delivery via git log -1 -- this ticket.
