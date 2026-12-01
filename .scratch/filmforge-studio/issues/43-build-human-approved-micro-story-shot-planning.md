# 43 — Build human-approved micro-story shot planning

Status: ready-for-agent
Progress: in-progress
Type: task
Phase: C1
Priority: P1
Blocked by: 05,41
Owner: unassigned
Target: main

## Goal / output
Thêm mẫu story beats/hook cho original short; từ một ý tưởng → shot proposal có approval, không tự sinh claim hoặc ban hành paid task.

## Acceptance criteria
- [ ] Generated draft khác approved plan; test chặn render khi chưa duyệt; 2 kịch bản khác nhau không bị ép thành generic template.
- [ ] No selling the FilmForge product or client video services; work contributes to creator-owned original channel / IP.
- [ ] Rights, spend and personal data safeguards are recorded; no “done” without owner/evidence.

## Work plan
1. Read `AGENTS.md`, [creator roadmap](../../../docs/filmforge/roadmap.md) and the relevant source/previous ticket evidence.
2. Identify source of truth, user-visible vertical slice, compatibility limits and likely files.
3. For code behavior changes write a failing contract/regression test before implementation; for content experiment capture real artifacts before conclusions.
4. Run scoped checks, inspect diff, record output and owner creative approval (if required).
5. Commit on `main` with valid subject and append actual SHA/checks in `## Comments`. Set `Progress: done` only after evidence.

## Likely scope (audit before editing)
- `backend/app/core/contracts/`
- `backend/app/services/directing/`
- `backend/tests/`

## Verification
- [ ] Check dependencies and re-triage.
- [ ] Evidence specific to this ticket exists and is reproducible or externally linkable where safe.
- [ ] Code if modified: relevant `pytest`/`pylint`/`pnpm typecheck`/`pnpm build` and OpenAPI when applicable.
- [ ] Media if created: ffprobe, human story/quality/rights review; never claim unrun real provider tests.
- [ ] Owner sign-off for publications, creative positioning and spending.

## Comments
- 2026-12-01 — [ADR 0015](../../../docs/development/adr/0015-filmforge-controlled-local-c1.md): owner authorized local engineering before C0; #40 technical predecessor replaced by #05, #41 retained. #40 actual market evidence/signoff remains C1 exit/expansion gate. Original acceptance unchanged. Next #43 private human approval boundary: service-only disabled by default, server-verifiable identity/scope and exact digest, one-time expiring challenge; deny forged/caller actor, wrong scope/digest, expiry/replay, no writes on denial. No public route, no invented human/receipt. Real human mechanism before enabling; actual target and disposable MySQL READ COMMITTED concurrency plus SQLite FK proof before enabled receipts/B. Test issuer only in isolated tests. No product implementation in this decision commit.

- 2026-11-23 — New Creator-First backlog after owner chose personally owned channel monetization, not SaaS or customer production. **Planning only**; no work completed.

- 2026-11-30 — S38 proposed [micro-story shot planning contract](../../../docs/filmforge/micro-story-shot-planning-contract.md), baseline b5482b78800bb00ee090b492aad40c93c65fd356. Source-grounded current canvas vs fixed-record plan, explicit private human approval, two illustrative synthetic story/shot examples, fail-closed admission, receipt/CAS and #44 reference mapping. No runtime behavior or acceptance test added, no owner signoff. Keep needs-triage/not-started and dependencies 40,41. Locate delivery via git log -1 -- docs/filmforge/micro-story-shot-planning-contract.md.
- S38 verification: existing SQLite regression 226 passed/7 deselected (not mysql)/82.05s, Node 20/3.286s, exit 0; 26 contract file/line links validated. Not a #43 acceptance test. See current handoff and master prompt.

- 2026-12-01 — Disabled private approval primitive slice: [evidence](../../../docs/filmforge/evidence/private-human-approval-boundary.md). Baseline e71ef69f8cc811859efa805e3c0e3ed1ab108f81. Synthetic verifier only in tests, default deny, exact scope/session/digest, one-time expiring challenge, no route/receipt/DB or Task/Take/Cut effects. RED missing module exit 2; initial GREEN 29; final focused 157 passed (32 new)/17 MySQL skipped, Pylint 10/10 exit 0, Node 20 exit 0. Full backend 1563 passed/62 skipped (61 MySQL, 1 storage)/1 Alembic warning/542.98s, exit 0. Actual app SQLite foreign_keys=0; real human issuer, confirmed target, MySQL RC and durable atomic receipt remain missing. #43 in-progress, all acceptance unchecked, dependencies 05,41 unchanged. Next independent actual SQLite FK enforcement slice; no production C1/adoption enablement. Delivery via git log -1 -- docs/filmforge/evidence/private-human-approval-boundary.md.

- 2026-12-01 — Actual app SQLite FK prerequisite: [evidence](../../../docs/filmforge/evidence/local-runtime-sqlite-fk-enforcement.md), baseline 4d73ed8d7f078037ee83ff52f1f2b46a528c99fd. RED 1 failed/2.54s (missing-project FK accepted); GREEN 1 passed/4.19s; real migrated/seeded app engine rejects orphan and rolls back prior valid insert, FK=1 on independent/reconnected/reopened connections, now() retained, existing project deletion cascades intended chapter only. Focused 174 passed/17 MySQL skipped/65.41s, Pylint 10/10 exit 0, Node 20 pass summary. Full backend 1564 passed/62 skipped (61 MySQL, 1 storage)/1 Alembic warning/525.59s, exit 0. No production data audit, MySQL proof, real human issuer, approved target, receipt, new C1 admission or adoption. Keep all acceptance unchecked and dependencies unchanged. Next genuine private interactive issuer if available; otherwise bounded read-only server snapshot resolver/digest, no invented mapping, receipt or public route. Delivery via git log -1 -- docs/filmforge/evidence/local-runtime-sqlite-fk-enforcement.md.

- 2026-12-01 — Restricted read-only planning context: [evidence](../../../docs/filmforge/evidence/private-approval-planning-context.md), baseline 1284baed0b3d47aad2b4a826185f1f625fe47d09. Unbound read-only resolver filmforge.plan-context.v1: exact current chapter/sequence/division, scene canvas/revision, legacy-confirmed design/draft plan, persisted succeeded storyboard review=passed and exact initial save receipt, explicit ordered unit/coverage/fixed-shot/canvas-shot/model-card mapping. Restricted unsplit static-text graph; reject unsupported media/references/generated_prompt, stale/foreign/ambiguous scope, candidate/receipt/origin/group changes and dirty session. Full document/revision hashes, deterministic SHA256, SELECT-only test, no raw screenplay/provider config returned. RED missing module exit 2; initial GREEN 30, review RED 4 then GREEN 36, review-state RED 2 then final GREEN 38/9.96s exit 0. Focused 239 passed/17 MySQL skipped/1 Alembic warning/96.93s exit 0; Pylint app 10/10 exit 0 (initial C0123 fixed), Node 20/3412.806553ms pipefail exit 0. Full backend 1602 passed/62 skipped (61 MySQL, 1 storage)/1 baseline Alembic warning/549.25s exit 0. Synthetic assembly result in real FK-enabled SQLite stores (metadata.create_all), NOT actual worker-produced video prompt; TaskWorker._write_storyboard_prompts populates generated_prompt, currently denied. No semantic equivalence, actual approved target/rights/issuer, atomic receipt or shared MySQL RC proof. No production wiring, route/API/schema/UI, provider/spend/private data/deploy/publication/creative approval. No MySQL URL verified, Docker socket inaccessible, no escalation. Preview 530/530; required protected 403 unverified. Keep all acceptance unchecked, dependencies 05,41 unchanged. Next #43: genuine private interactive issuer only if actually available with approved trust/enrollment; otherwise actual TaskWorker-produced unsplit text-only video storyboard compatibility with synthetic model replies, real persistence/candidate save and verified generated_prompt placements, prompt_inputs/input_identity/writing_inputs and exact static binding/source. Bind full content hash; deny stale/partial/foreign/unsupported graph. No write authorization/receipt/adoption or real provider. No repeated normal/restart media fixture loop. Delivery via git log -1 -- docs/filmforge/evidence/private-approval-planning-context.md.

- 2026-12-01 — [Worker context v2 evidence](../../../docs/filmforge/evidence/private-approval-worker-context.md). Baseline caff60ccf2157b1d8a68356c363e8de8bbee1154. Worker-generated read-only planning context v2: actual TaskWorker.tick and ASGI storyboard apply, synthetic model replies, isolated FK-enabled SQLite metadata.create_all. Exact baseline0/apply1/current candidate and confirmation receipt scope/history, complete prompt state/structured passed review, no repair/retry/reextract. One static shot text binding, body/before/after, no refs/edited prompt; exact writer identities plus full input/candidate/application/review hashes. v1 preserved; SELECT-only; later canvas revision denied. RED 1/1.17s exit 1; initial GREEN 46/13.76s; review RED 2 failed/17 passed/12.90s; final GREEN 57 (19 new)/20.96s exit 0. Focused 267/17 MySQL skipped/1 warning/113.82s; Pylint 10/10; Node 20/3375.361116ms exit 0. Full backend 1621 passed/62 skipped (61 MySQL, 1 storage)/1 Alembic warning/550.45s exit 0. No genuine issuer, rights-approved target, receipt authorization, MySQL RC or storage proof. No route/schema/UI/Task/Take/Cut writes, provider/spend/private data/deploy/release. #43 acceptance unchecked, dependencies unchanged. Next actual approved/enrolled private issuer if available; otherwise one independent #42 typed app picture manifest from confirmed legacy Cut/Take/FileItem and trusted staged synthetic bytes; no new authority, renderer or product release; no more fixture loop. Delivery via git log -1 -- docs/filmforge/evidence/private-approval-worker-context.md.
