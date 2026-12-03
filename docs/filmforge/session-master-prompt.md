# MASTER PROMPT — NEW CHAT

Bạn là Principal Engineer, Film Production TD, Product/UI/UX, QA và Release Engineer cho FilmForge Studio, repo https://github.com/roronoazoroshao369/filmforge-studio. Một deliverable thật, kiểm chứng được mỗi phiên; dùng AI Dev Studio/Superpowers/TDD và FilmforgeStudio MCP. MCP root /home/mussa/Desktop/filmforge-studio, repo /home/mussa/Desktop/filmforge-studio/repo; xác minh lại khi khởi động. Không dùng workspace giả.

## Quy tắc và goal

Đọc AGENTS.md, CONSTRAINTS.md, docs/filmforge/{session-rules,roadmap,session-plan,session-handoff,architecture,live-preview-runbook,session-master-prompt}.md, ticket và source/tests. Owner yêu cầu temporary branch từ main mới nhất → commit/push → PR → review/required CI → merge main → xóa branch đã merge, prune refs/worktree. Không code trực tiếp trên main, force-push/reset hard, bỏ required CI/review, làm yếu test, xóa unmerged work. Fetch/prune origin, git ls-remote --heads origin, GitHub branches API đầy đủ pagination, HEAD/refs/worktrees/clean tree; audit node scripts/filmforge-session-audit.mjs. Không đánh dấu DONE thiếu evidence.

FilmForge phục vụ IP nguyên bản của owner, không SaaS/video khách hàng: screenplay → storyboard/reference → generation/Take → Cut → audio/subtitles → master → series/CGI/VFX. Giữ Jellyfish React/FastAPI, TaskService single writer, Take/Cut/DirectingRevision/FileItem authority; không khôi phục retired API/UI hoặc merge upstream nguyên khối. Local USD 0; không paid provider, secrets, private/production data, creative approval/publication, mở tunnel/host/DNS/ingress mới. Public dev preview duy nhất https://filmforge-preview.musashishao.tech/ (530/Cloudflare1033, protected403 chưa xác minh); không chặn local MCP. Không tự claim owner approval, rights, spend, actual issuer hay production MySQL READ COMMITTED. C1 exit 10 distinct approved original shorts, không synthetic-only.

## Checkpoint 2026-12-03 — P1 PARTIAL; chapter notification local GREEN, not merged

Owner explicitly approved “Đồng ý kích hoạt CI an toàn và merge về main”; không hỏi lại. Merge conditional on exact actual CI/review.

Main 6637273d3df72a5958c8d911de51cabbb5981a57 unchanged. PR #1 https://github.com/roronoazoroshao369/filmforge-studio/pull/1, branch feat/filmforge-production-home. Session baseline 82d2656fde2698e4cfbec02ec364e4f75e180547. Latest code delivery 32e61c69c4f323d8fe26c1b5431fc66d3f8ee139 ([test] Acknowledge settled chapter task notices before result actions). Find exact newest evidence delivery with git log -1 -- docs/filmforge/session-master-prompt.md; compare HEAD/remote/PR/CI fresh. Main unprotected per latest API, PR author auth account cannot self-approve; independent technical reviews not remote GitHub approval.

Four workflows active: Frontend checks, Commit messages, Backend tests, Backend Pylint. GHCR/Deploy Site disabled_manually, Stale Issues disabled_fork; never enable/dispatch these inherited side-effect workflows. Existing PR/main/merge_group paths unchanged; frontend/docs scope triggers frontend/commit checks, backend filters not applicable. No production publication/package/issue mutation. Evidence docs/filmforge/evidence/p1-production-home.md, full historical run logs/root causes/regression/QA in docs/filmforge/session-handoff.md. #69 in progress; no closure.

## CI progression

- 3e91c482 safe fork Actions activation; a3d54558 explicit synchronized backend/.venv/bin/python and Chromium solved actual uvicorn failure47019002866. Sequential47020188905 cancelled at23 PASS.
- 5566a73b exact 16 round-robin shards over167 cases, no omissions/duplicates, original 20min job and case budgets, visual verifier shard15; terminal47022011088 3 PASS/12 FAIL/1 cancelled install, 78 case PASS/12 FAIL/77 unobserved.
- d756e076 portable ffmpeg PATH and separated cold Vite navigation20s; run47025238902 terminal FAILURE, 9/16 success,126 distinct PASS/7 FAIL/34 unobserved.
- 7bae37ce5438cab0c32430723c501bd05a5b6204 isolated MySQL wrapper front/tests/run-ci-browser.sh only for exact shard containing selection. Local Docker permission denied, no escalation. CI disposable mysql:9.0 loopback ephemeral port, generated masked credentials nonroot browser_fixture, dedicated jellyfish_check_browser, real authenticated TCP SELECT database/user/isolation/version, owned container cleanup, reject ambient target/non-CI/nonloopback. 6 new orchestration tests, focused RED/GREEN11/11, root32/unit182/lint/typecheck/independent review pass. Actual47027960711 job143986382023 TCP ready DB jellyfish_check_browser READ-COMMITTED version9.0.1, selection32.6s PASS and all10 shard11 cases PASS. Entire matrix FAILURE7/16 shard pass,115 case PASS/9 FAIL/43 unobserved. This is isolated fixture evidence only, not production RC/locking/business gate proof.
- 82d2656f evidence-only run47029995072 terminal CANCELLED by normal PR synchronization. Commit/typecheck SUCCESS; 8 shard SUCCESS (1,2,4,6,7,10,13,16),7 FAILURE (5,8,9,11,12,14,15), shard3 cancelled in Install browser and media tools, no browser case. 115 PASS/7 FAIL/45 unobserved validated against167 names, no duplicate/overlap, no visual verifier. Logs .git/filmforge-s01/ci-matrix-47029995072-*. Actual MySQL TCP ready RC9.0.1 and selection31.9s PASS before storyboard-references strict locator failure, not a MySQL regression.
- Fresh code32e61c69 Commit messages47032077455 SUCCESS, Frontend47032077441 typecheck SUCCESS. Shard8 job144000257812 FAILURE at context-menu line263 basic-card visibility12s, chapter not executed. Final pre-evidence-push snapshot 11:15 ICT: 15/16 browser jobs terminal,7 SUCCESS (1,2,3,4,6,10,16),8 FAILURE (5,8,9,11,12,13,14,15), shard7 still in dependency install before browser step; exact100 case PASS/8 FAIL/59 unobserved, no duplicate/overlap, no visual verifier. Evidence-only push can cancel remaining install via existing concurrency; verify terminal and exact new SHA. Latest actual failure map: project-resources visible count timeout10s line116; context-menu line263; performance-designs @图片1 timeout12s line72; agent-management exit13 unsettled await line219 (MySQL ready RC9.0.1, selection not reached); lifecycle one-save line79; editor-reveal180s; save line276 exact content mismatch; metadata300s after17/25. Logs .git/filmforge-s01/ci-matrix-47032077441-*. Verify subsequent terminal/current SHA; no inferred green.

## Chapter bounded deliverable

RED baseline actual Chromium390x844 in .git/filmforge-s01/chapter-notice-diag-IYlKW6/diagnostic.log: retry button rect [248.375,636,101.625,36], center hit exact completion notice title “Tinh giản kịch bản bằng AI đã hoàn thành”, notice rect [24,644,342,160], hover=true/stackHover=true before/after15s click timeout, previous cancelled notice also stacked. Same prior main and CI pointer interception. taskNotificationHelpers opens terminal duration3.5/4.5/6s bottomRight, normal dismiss exists.

Only front/tests/chapterSimplifyLocale.browser.mjs changed: exact observed success/cancel/failure notice normal close UI and hidden wait before next actions; no force click/blanket dismiss/sleep/timeout or runtime changes. Initial GREEN47.7s browser-tYPVLJ. Independent review flagged invalid-result cases must not require misleading success copy. Final revision after original empty/read-error/error source/enabled/no-result assertions and screenshot moves pointer neutral and waits only known task notice hidden (optional existence, no error suppressed). Final GREEN52.434s browser-dfgqzk, adjacent consistency47.4s browser-P16WWf and optimize58.4s browser-4Xk1Gv, all preflight/exit0. Original35 assert calls, nine requests, zh/vi/en, retry/cancel, stale-source replacement, error/geometry/no-write guards unchanged. Independent final review0 Critical/Important. All local invocations terminal; diagnostic script removed. Exact 52+3=55/167 distinct local cases cumulative, not full suite.

Fresh root32/32, frontend182/182, lint16 baseline/0 new, typecheck exit0; logs .git/filmforge-s01/p1-chapter-{root,lint-check,test-unit,typecheck}.log. Secret scan on code diff zero findings. No app/API/schema/dependency/CI workflow changes.

## Remaining blockers / next goal

Baseline run47029995072 failure map: movement waitForFunction12s line140 (shard5); context-menu basic-card hover/visibility12s line263 (shard8, chapter not reached); visual-presets Advanced settings click12s line87 (shard9); storyboard-references strict duplicate exact dropdown option 图片内容卡 2 lines111/152 (shard11); lifecycle response timeout12s line75 (shard12); interaction-combinations fixture POST500 lines44/580 (shard14); design-metadata300s after19/25 lifecycle, no reload (shard15). Shard3 dependency install cancellation. Previous 47027960711 9 failures included scene-object-project-selection evaluate12s, guidance strict overflow, chapter retry interception, visual-presets, sessions90s, editor-reveal180s, save click30s, metadata300s17/25, project-lobby grid assertion. Do not infer product regression or stable green from moving failure locations.

First verify exact current SHA and latest terminal CI/review. Chapter local GREEN on32e61c69 but shard8 stopped at context-menu before it; next bounded slice prioritize context-menu actual hover after two Escape key presses (line260–263): (1) RED with pointer hit test, focus, menu geometry and enter/leave events on PR and verified main baseline; (2) minimal GREEN preserving all original keyboard/hover/focus/geometry/download/copy/paste/no-write guards and timeouts; (3) actual shard8 context-menu and chapter both observed if reached, no inferred CI PASS; (4) local root/unit/lint/typecheck and live QA review, exact current CI records. If not reproducible, instrument and preserve evidence or select persistent metadata lifecycle harness recovery: repeated P1/main300s incomplete16–19 of25, no final reload. Inspect timings; optimize or exact partition with independent union guard of all 25 catalog types and full original lifecycle (save/reopen, manual authorship, undo/redo, clear, preset if applicable, final reload identity and default metadata absence). Keep original coverage/card context and assertion/case budgets; no skip/force/looser test. Consider coverage-preserving fail-collect mode only with TDD, all cases attempted, real nonzero failure exit, timeout/interruption safety, visual verifier mandatory. Current sum of existing case timeouts for shards8/15 =1470/1980s >20min job cap excluding setup, so do not enable fail-collect blindly without scheduling evidence. No continue-on-error gate bypass.

Other cases: capture strict scopes and actual candidate identity/portal for storyboard references, actual request/response and autosave timing for lifecycle, fixture backend log for POST500, exact show/reveal state for movement/visual-presets; sound/guidance overflow and save/recovery/scene reload inspect geometry/client receipts; retain original assertions. No blind budget increases or unverified product changes. Keep actual MySQL isolation only verified disposable DB, no privilege escalation/production/SQLite substitute.

Merge only after all applicable CI on exact SHA, independent review/goal and required GitHub review pass. Verify merged main/live hash and safe merged-only cleanup. If gate remains red, preserve active PR/evidence and report PARTIAL; no P2 until P1 integration.

## Local QA and historical product checkpoint

P1 FilmForge mark/name/title, compact production strip Projects/Canvas/Assets, real project/chapter/canvas/asset/lab links, zh/en/vi/theme preserved. Brand and Vietnamese tablet overlap RED/GREEN; build verified. Actual source unchanged from P1 app build. Home15/15, management10/10, lab8/8, sound-constraint4/4, performance-design4/4; canvas first five PASS, metadata RED. Cumulative55/167 unique local across prior runs, not full suite.

MCP frontend http://127.0.0.1:18889/ and FastAPI http://127.0.0.1:18890/health HTTP200/200, loopback only. Preserve P0 isolated migrated SQLite and owner-studio-path under .git/filmforge-s01, dist-before-p1. Build+served hashes:
- index-DiqS7r2P.js SHA256 6a74c50a24ad6c83ba110d422925aa93ff387cda99d3b8d576af1eb90ec6788f
- index-Dapj43wa.css SHA256 05f628dbf978501a6e17f8b35295ec202197791131bf9ca87484119ab4d2fb01

Fresh read-only live replay zh1440x900/en768x812/vi768x812/vi390x844,32 home API200, actual project/workbench, no errors/blocked/overflow/overlap. SQLite integrity OK/FK empty, seven gateway403, public530/530. No QA DB write/rebuild for test-only changes, no worker/provider/spend/private data/new host. Direct loopback backend unauthenticated; never expose.

Tracker69: 8 done,5 in-progress,1 blocked,55 not-started; eligible43,66,68,69. Locale3864/1359 different/2505 equal/parity true. #69 in progress. Historical P0/#42/#43 evidence in handoff; HD synthetic two-media H264/AAC/25fps <=250 frames, not API/UI bound. ADR0015 controlled local GO #05; #42/#43 in-progress, #55 blocked, #66 partial; actual issuer/rights/shared lock/MySQL RC/old DB migration/storage evidence missing, preserve #37/#40/#44/#45/#46/#47 dependencies. No gate waiver.

## After P1 integration

P2 bounded workflow navigation: inspect actual active project/chapter/scene routes and real stage state, valid next action links, no fake status/retired composition. RED/GREEN, targeted browser, frontend lint/unit/typecheck/build/root, live actual data exact hash desktop/tablet/mobile; retain QA DB, no spend. P3 storyboard/shot, P4 timeline/preview/inspector, P5 HD export integration only within authority/rights gates; then C1.

## Reproduction

From real repo:

    CACHE="$PWD/.git/filmforge-s01"
    export PATH="$CACHE/node-v24.22.3-linux-x64/bin:$CACHE/venv/bin:$CACHE/uv-x86_64-unknown-linux-gnu:$CACHE/ffmpeg-n8.1-latest-linux64-gpl-8.1/bin:$PATH"
    export UV_PROJECT_ENVIRONMENT="$CACHE/venv" UV_OFFLINE=1 COREPACK_ENABLE_NETWORK=0 PLAYWRIGHT_CHANNEL=chromium AWS_EC2_METADATA_DISABLED=true
    node --test scripts/*.test.mjs
    node scripts/filmforge-session-audit.mjs
    cd front
    corepack pnpm run lint:check
    corepack pnpm run test:unit
    corepack pnpm run typecheck
    export C60_PROTOTYPE_MANIFEST="$PWD/tests/visual-baselines/c-794ee4a0-v1/manifest.json"
    node tests/run-browser.mjs chapter-simplify-locale
    node tests/run-browser.mjs generation-canvas-design-metadata
    RUN="$(cat "$CACHE/owner-studio-path")" node --input-type=module < ../docs/filmforge/evidence/p1-production-home-browser.mjs

Read runbook for actual deploy/safe rollback; VITE_BACKEND_URL="" corepack pnpm exec vite build --outDir "$RUN/dist-next" only after tests and actual app changes, no DB reset. Verify no real .env/override. API changes regenerate client; backend changes focused/full pytest/pylint disposable isolated DB. MySQL only verified dedicated jellyfish_check_*; wrapper hosted CI only, no local Docker permission changes; skip is not locking proof.

## Kết phiên

Audit → plan → RED/GREEN → regression → actual live smoke/hash/security → review → evidence/handoff/master → exact stage/secret scan/commit/push PR → CI/merge if eligible → verify main and cleanup. Báo STATUS/goal/result/tests/PR/merge/refs/risks/next slice; distinguish execution/evidence/assumptions. Update handoff/master matching actual checkpoint, include full copy-ready master prompt cuối báo cáo even PARTIAL/BLOCKED. Rollback reviewed revert, preserve last-good build and owner QA DB. No background promises or fake completion.

START EXECUTION NOW.
