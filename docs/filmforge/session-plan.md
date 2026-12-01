# FilmForge session-sized implementation plan

> **For agentic workers:** Use Superpowers writing-plans/executing-plans and DevExpert; native MCP execution, main-only, one bounded deliverable per session. Create the detailed test-first mini-plan for the next slice from live source before coding.

**Goal:** Từ screenplay nguyên gốc đến master phim chỉnh sửa được, qua từng slice nhỏ có bằng chứng.
**Architecture:** Giữ Jellyfish React/FastAPI/TaskService/Take/Cut; tích hợp engine qua adapter, không merge app nguyên khối.
**Tech stack:** React/Vite, Python/FastAPI/SQLAlchemy, MySQL/RustFS, FFmpeg/ffprobe; engine tùy chọn sau audit.
**Spec:** [roadmap](roadmap.md), [architecture](architecture.md), [session rules](session-rules.md).

## Global constraints

Main-only; no secret/paid provider/private IP egress by default; fixture-first dev preview; preserve existing task/media ownership and licenses. Each session owns one independently verifiable result and closes with project audit/handoff. Scope is ≤5 source files where practical, not a limit on necessary tests/docs. Do not promise fixed session count for unknown implementation.


## Owner-directed acceleration — 2026-11-28

Prioritize C1 editorial/finishing vertical slice, then module-level localization and later roadmap gates. Defer #68/#69 infrastructure recovery and small #66 slices; no gate/status waiver or unchecked runtime merge. The first independent technical target is the #46 reshoot-to-new-cut regression in the [current handoff](session-handoff.md); #42/#43/#44 remain blockers for full #46 acceptance. GitHub main-only delivery; owner 2026-11-30 explicitly resumed FilmForgeStudio MCP execution with DevExpert. S32 regression delivered at c007570ece1d15f3d3bbe89dc10390abefb71898. S33 [proposed current-canvas adoption authority contract](current-canvas-adoption-contract.md) and existing isolated regressions verified (129 backend, 20 root Node); design approval still required for production writes. S34 [real-delivery boundary regression](evidence/s34-delivery-authority-boundary.md) passed (19 focused, 149 aggregate, 20 Node). S35 [temporal reshoot-to-finishing regression](evidence/s35-temporal-reshoot-finishing.md) passed (1 focused, 160 aggregate, 20 Node). Owner 2026-11-30 approved product-first critical-path direction after S36: finish tested delivery, close adoption B decisions, advance #43/#44 and #42 prerequisites, then full #46 assembly, #42/#45 finishing integration and #47 end-to-end. This is priority ordering, not dependency removal or formal GO. S36 [receipt evidence](evidence/s36-picture-finishing-receipt.md): RED 1, focused 12, aggregate 161, Node 20, green exit 0. Stop repeating standalone fixture slices; next S37 decision-ready B design closure, then smallest authorized product change with TDD. Detailed B representation/actor/retention/consumer migration/current-read locking still open. #42/#43/#44 must precede full #46; #05 unsigned, #55 blocked; C1 exit requires 10 distinct approved original shorts. See [master prompt](session-master-prompt.md).

S37 [decision packet](adoption-b-decision-packet.md) delivered as proposed design: B1 recommended, owner D1–D5 decisions and real local-human/target/locking proof pending, no application changes. Existing regressions 161 SQLite/20 Node pass. Next independent S38 #43 draft/approved shot-plan contract while blocked, unless B and applicable GO explicitly recorded; no dependency or gate override.

S38 [micro-story shot planning contract](micro-story-shot-planning-contract.md): proposed #43 source mapping, real human approval and admission gate, two synthetic design examples, #44 reference/rights requirements. #43 still blocked by #40; no product implementation approval. S39 choose atomic B receipt only with explicit D1–D5 and all gates/target/locking proof; otherwise #43 approval receipt only after dependencies, mapping, human boundary and GO; if neither is authorized, #44 independent pinned reference/rights design contract based on live source (no dependency removal), then return to owner gates. Avoid repeated fixtures or governance-only work.

S39 [pinned reference bible contract](pinned-reference-bible-contract.md): proposed #44 stable identity, immutable selected media, rights and retention; existing focused SQLite 65/Node 20 pass, no new product behavior. S37–39 design slices complete within proposed scope. S40 return to owner gates, not another speculative design/fixture. Resolve actual #40 evidence/signoff, #37 rights evidence, applicable #05 GO, B D1–D5, #43/#44 proposal and human/locking boundaries; execute only one authorized next slice. Independent offline lock proof is allowed only with a defined approved design target and disposable runner; no production write or bypass. #55 separately gates provider.

## Local integrated runtime checkpoint — 2026-11-30

Owner directed local live Studio verification rather than further isolated fixtures/design loops. [SQLite runtime compatibility follow-up](evidence/local-runtime-sqlite-compatibility.md) resolves actual Project POST failure after migration, with regression and live Chromium Project/Chapter plus real API Sequence/Canvas and UI reread. Existing gates and ticket dependencies unchanged. Next independently authorized technical slice: existing synthetic fixed-record worker delivery on migrated SQLite with actual engine, inspect database business baseline and mock provider/storage boundaries, validate Task/Take/FileItem/Cut; no new adoption authority, real provider, creative approval or new C1 feature. Keep #05/#37/#40/#43/#44/#55 gate requirements; product-first order remains B, #43/#44 and #42 prerequisites, #46, #42/#45, #47 when explicitly authorized. Do not claim full export from test media.

[Migrated-runtime worker candidate delivery](evidence/local-runtime-worker-delivery.md) verifies existing fixed-record TaskWorker scheduler, actual app-engine persistence and synthetic media with boundary doubles; no new authority or product feature. Next if applicable owner gates remain unsigned: one active Scene Canvas media run via real loopback browser/API and one worker daemon on migrated SQLite; no session override, no mock app routes, no B adoption or new Take, no provider egress. If B/GO/target/human/lock gates genuinely resolved, smallest approved product slice instead. No repeated standalone fixture loop or speculative design.


[Live current Scene Canvas media run](evidence/local-runtime-canvas-worker.md) PASS: actual browser precheck/run, separate TaskWorker.run, migrated DB, strict MockTransport/storage doubles, exact current/history, reload/playback and replay/retention guard. Next approved C1 slice only when actual gates met; otherwise one concrete daemon graceful restart/resume same persisted remote ID in the live harness, one total submit and no worker overlap, no new authority or standalone fixture loop. See master prompt for acceptance and commands.

[Live Scene Canvas graceful restart](evidence/local-runtime-canvas-restart.md) PASS: two sequential real worker daemons on migrated DB, persisted remote ID survives SIGTERM, new daemon polls and delivers without duplicate submit, browser reload/playback and replay/retention. Stop synthetic normal/restart refinement; next actual owner decisions and prerequisite evidence, then one genuinely approved product-critical slice. No assumed GO, D1–D5 or rights approval; no unrelated fixtures or speculative design.

## Owner-approved C1 activation — 2026-12-01

[ADR 0015](../development/adr/0015-filmforge-controlled-local-c1.md) supersedes unsigned decisions: #05 done; #43 ready-for-agent depends 05,41; #40 remains market gate before C1 exit/expansion, #37/#55 unchanged. Next #43 private human approval boundary: service-only disabled by default, server-verifiable identity/scope and exact digest, one-time expiring challenge; deny forged/caller actor, wrong scope/digest, expiry/replay, no writes on denial. No public route, no invented human/receipt. Real human mechanism before enabling; actual target and disposable MySQL READ COMMITTED concurrency plus SQLite FK proof before enabled receipts/B. Test issuer only in isolated tests. No further fixture loop. See master prompt; earlier next goals historical.

[Disabled private human approval primitive (#43)](evidence/private-human-approval-boundary.md) implements only an unbound process-local challenge validator with synthetic verifier tests, not a real authenticated human boundary or atomic receipt. Actual app SQLite foreign_keys=0 observed on disposable DB. #43 in-progress, dependencies unchanged. Next independently fix actual app SQLite FK enforcement under TDD and migrated/seeded runtime/reconnect/orphan rejection/legacy regressions; no new receipt/route/provider. Then real private interactive issuer and actual MySQL RC restricted graph proof before enabled receipt/admission/B1; #37/#40/#55 remain gates. No repeated normal/restart media fixture or speculative design loop.

[Actual SQLite runtime FK enforcement (#43)](evidence/local-runtime-sqlite-fk-enforcement.md): RED missing-project insert accepted; GREEN app engine FK ON verified on multiple physical connections/reconnect/reopen, true FK rejection/rollback and valid deletion cascade, now() preserved. Fresh migrated/seeded DB only; no old DB integrity audit or MySQL proof. Next one actual private human issuer slice if genuine approved mechanism available; otherwise read-only server-derived approval snapshot/digest for restricted exact existing records, no fake actor/rights/target, no receipt or enabled C1/B. #43 remains in-progress; gate dependencies unchanged.

## Execution queue — ordered by evidence, not ticket ID

| Session goal | Existing ticket(s) | Acceptance / boundary |
|---|---|---|
| S00 — session infrastructure | 67 | Read-only audit CLI detects invalid tracker dependencies/key parity, reports counts; rules, plan, handoff, master prompt discoverable; no application changes. |
| S01 — short-film path audit | 41 | Source-map exact scene/Take/Cut/media/API capabilities; classify supported/partial/missing; demo local FFmpeg probe using generated fixture; identify smallest assembly contract, no paid request. |
| S02 — public fixture project | 68 | Browser opens public preview with clearly labeled synthetic project, scenes/assets/takes; mock or isolated allowlisted API only; no admin or external calls. Desktop/mobile screenshots, no JS page errors. |
| S03 — Chapter vi-VN slice | 66 | AST + dynamic TASK_COPY audit, RED/GREEN, locale parity, browser switch/reload and creator text preserved. Continue 66 in later small groups until complete. |
| S04 — Directing/storyboard vi-VN slice | 66 | Approved terms, dynamic keys, errors, browser desktop/mobile and zh/en regression. |
| S05 — Canvas/remaining vi-VN slices | 66 | Separate nodes/inspector/media/settings/dialog groups; explicit exceptions; full regression, public QA and ticket close only when all criteria met. |
| S06 — direct-main CI design and validation | 02 follow-up / scoped ticket | Verify main trigger/path filters in controlled runner, no unapproved compute spend, no workflow bypass. |
| S07 — editorial contract | 46, 18, 33 | Re-triage before coding; map existing Cut to immutable local-media assembly manifest; reject invalid durations/order/missing media, preserve source. |
| S08 — minimal picture master | 42, 46, 18 | Synthetic clips, ordered trims, reproducible MP4, ffprobe duration/resolution; replace one shot non-destructively. |
| S09 — sound/subtitle | 45, 33 | Local dialogue/music/captions, timing, track separation, export, fixture rights. |
| S10 — editorial workspace | 46 | Shot list/take selection/trim/reorder preview, undo or versioned edits; local fixtures, browser tests. |
| S11 — short-film release proof | 47, 18, 35 | 60–90s synthetic or authorized original master, 9:16/16:9 profiles, manifest and QC; distinguish technical export from human-approved film. |
| S12+ — generation and scale | 55–65, 06–35, 48–53 | Safe provider contracts and dry-runs when allowed; approved live generation only after actual entitlement/rights/budget; episode/canon/Blender/OTIO later as roadmap gates pass. |

S labels are scheduling suggestions, not new tracker tickets or claims of completion. S01 #41 audit done (65 scoped backend tests; see [audit](short-film-path-audit.md)). S02 #68 is a scoped synthetic demo independent of owner business/creative decision; downstream product/provider gates unchanged. Alternate production critical-path and localization slices; do not wait for all translations or channel revenue to perform offline technical audits. C0 creator experiments run independently.

## Mini-plan template for each session

1. Read handoff, git fetch, audit; choose ticket and inspect actual files/interfaces.
2. Write exact acceptance and out-of-scope; identify test file and failing assertions (or source/link checks for docs).
3. Run RED; implement minimal change; GREEN and affected regression; review security, rights, provider cost, compatibility.
4. Verify artifact/live browser where applicable; record actual results; commit/push tested slice; safely clean merged branches.
5. Audit whole project, update ticket, handoff and copy-ready master prompt; commit/push and verify final SHA/clean tree. End the user-facing report with the full New Chat master prompt, even if partial/blocked. Next session starts from newly observed facts, not this schedule alone.

## Review focus

Dirty/diverged main: preserve user commits. Stale handoff: verify against source. Dependency cycle/missing ticket: audit fails rather than hiding it. Equal locale values: not automatically missing or translated. Public preview with API forbidden: label fixture and retain admin denial. Failed tests: do not call green. No credentials or GPU: use synthetic local pipeline, no false live-provider claims.
