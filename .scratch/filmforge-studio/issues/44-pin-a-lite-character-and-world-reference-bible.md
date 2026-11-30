# 44 — Pin a lite character and world reference bible

Status: needs-triage
Progress: not-started
Type: task
Phase: C1
Priority: P1
Blocked by: 37,43
Owner: unassigned
Target: main

## Goal / output
Sử dụng schema asset hiện có lưu identity, costume, voice/style ref và 4–8 sự thật truyện; tránh full event sourcing ở đây.

## Acceptance criteria
- [ ] Pinned ref revision giữ ổn định khi thay ảnh chủ nhân vật; không fork duplicate actor/character identity.
- [ ] No selling the FilmForge product or client video services; work contributes to creator-owned original channel / IP.
- [ ] Rights, spend and personal data safeguards are recorded; no “done” without owner/evidence.

## Work plan
1. Read `AGENTS.md`, [creator roadmap](../../../docs/filmforge/roadmap.md) and the relevant source/previous ticket evidence.
2. Identify source of truth, user-visible vertical slice, compatibility limits and likely files.
3. For code behavior changes write a failing contract/regression test before implementation; for content experiment capture real artifacts before conclusions.
4. Run scoped checks, inspect diff, record output and owner creative approval (if required).
5. Commit on `main` with valid subject and append actual SHA/checks in `## Comments`. Set `Progress: done` only after evidence.

## Likely scope (audit before editing)
- `backend/app/services/film/`
- `backend/tests/`
- `docs/development/design/`

## Verification
- [ ] Check dependencies and re-triage.
- [ ] Evidence specific to this ticket exists and is reproducible or externally linkable where safe.
- [ ] Code if modified: relevant `pytest`/`pylint`/`pnpm typecheck`/`pnpm build` and OpenAPI when applicable.
- [ ] Media if created: ffprobe, human story/quality/rights review; never claim unrun real provider tests.
- [ ] Owner sign-off for publications, creative positioning and spending.

## Comments
- 2026-11-23 — New Creator-First backlog after owner chose personally owned channel monetization, not SaaS or customer production. **Planning only**; no work completed.

- 2026-11-30 — S39 proposed [pinned reference bible contract](../../../docs/filmforge/pinned-reference-bible-contract.md), baseline f34eeea7119e841e6f2efce609cefed3fb51ea54. Stable asset identity vs mutable defaults, exact FileItem/usage/rights, two synthetic revision examples, CAS/receipt/retention and future TDD plan. Existing scoped SQLite regressions 65 passed/1 deselected (not mysql)/32.51s, Node 20/3.298s, exit 0; 28 file/line links verified. Not acceptance tests for #44; no new code, rights or approval. Keep needs-triage/not-started, dependencies 37,43. Locate delivery via git log -1 -- docs/filmforge/pinned-reference-bible-contract.md.
