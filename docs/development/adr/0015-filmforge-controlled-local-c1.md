---
title: FilmForge controlled-local foundation and C1 architecture
status: accepted
---

# FilmForge controlled-local foundation and C1 architecture

2026-12-01 08:01 ICT; reviewed main `6f3af900b23d4723f22b558d4689a7d460133524`. Explicit owner chat approval (not cryptographic signature or application human approval):

> Tôi phê duyệt M0-05 phương án A, Adoption B1, D2–D5 theo đề xuất, re-triage kỹ thuật C1 trước C0, thiết kế S38/S39 và ngân sách local-only USD 0.

## FF-001 / M0-05

A — retain Jellyfish for controlled local creator-owned original IP. Preserve TaskService single writer and DirectingRevision/Take/Cut/ActiveCut/TaskOutput/FileItem authority; one coordinating worker. Toonflow spike or domain extraction not justified by comparative evidence; reconsider on reproducible critical-path failure or bounded comparison showing material benefit. [Historical decision draft](../../filmforge/evidence/m0-05-foundation-decision-draft.md) and [live restart evidence](../../filmforge/evidence/local-runtime-canvas-restart.md): historical full 1531 passed/62 skipped (61 MySQL, 1 storage); restart 86 passed/14 MySQL skipped. Not production readiness.

## Accepted designs, not implemented

D1 B1: canonical Take, immutable origin discriminator and canvas provenance; genuine confirmed same-sequence plan/unit is editorial association, not generation lineage; null prompt only for B, scoped idempotent receipt, no dummy prompt/duplicate authority.
D2: private authenticated human owner, exact digest, one-time expiring challenge, scope and CSRF/origin protections as applicable; local-user is not authentication; no caller actor, worker/agent/model approval.
D3: restrictive retention independent of canvas; protect pinned usage/bytes/history, deny new use/export on unknown/revoked rights; separate legal purge policy.
D4: restricted explicit frozen graph, shared lock/writer discipline, actual disposable MySQL READ COMMITTED two-connection proof and SQLite FK proof; fail closed.
D5: additive integrity-checked migration, discriminator/constraints, consumer guards and rehearsal; no retired API/UI revival.
S38/S39 accepted design only. See [S37](../../filmforge/adoption-b-decision-packet.md), [S38](../../filmforge/micro-story-shot-planning-contract.md), [S39](../../filmforge/pinned-reference-bible-contract.md). Existing schema/glossary remain current until implemented.

## Dependency decision

#43 hard local engineering dependency 40,41 -> 05,41; ready-for-agent, original acceptance unchanged. #40 actual C0 cohort/format/budget/signoff remains required before market-validation claims and C1 exit/expansion. #37 actual rights remains #44/#45/#47 prerequisite; #44 retains #43; #46 retains #42/#43/#44. #55 blocked, no G1. M1–M6/C2 and #66/#68/#69 remain deferred. C1 exit ten distinct approved original shorts. Local-only USD 0. No actual authenticated actor, confirmed target, rights clearance or MySQL proof; Docker socket inaccessible, no escalation. Preview / and protected projects API 530/530, required 403 unverified. No provider, spend, production data, deployment, publication or creative approval.

## Rollback and next slice

Reviewed revert with owner review of decision reversal, preserve unrelated work. Future DB/media rollback needs separately tested backup/restore; no hard reset, blind downgrade or volume deletion. Next #43 private human approval boundary: service-only disabled by default, server-verifiable identity/scope and exact digest, one-time expiring challenge; deny forged/caller actor, wrong scope/digest, expiry/replay, no writes on denial. No public route, no invented human/receipt. Real human mechanism before enabling; actual target and disposable MySQL READ COMMITTED concurrency plus SQLite FK proof before enabled receipts/B. Test issuer only in isolated tests.

Root Node 24.22.3: 20 passed, 0 failed/skipped, 3329.534542 ms (summary, shell exit 0); source/link/graph review; docs-only, no new application tests. [Ticket 05](../../../.scratch/filmforge-studio/issues/05-record-foundation-go-no-go-adr.md); [handoff](../../filmforge/session-handoff.md). Delivery SHA: git log -1 -- docs/development/adr/0015-filmforge-controlled-local-c1.md.
