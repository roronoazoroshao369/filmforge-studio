import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

const workflows = {
  'frontend-checks': ['front/**', 'backend/**'],
  'backend-tests': ['backend/**'],
  'backend-pylint': ['backend/**'],
};

for (const [name, paths] of Object.entries(workflows)) {
  test(`${name} runs on relevant main pushes as well as PRs and merge groups`, () => {
    const file = `.github/workflows/${name}.yml`;
    const source = readFileSync(new URL(`../${file}`, import.meta.url), 'utf8');
    // This repository uses block-style workflow event mappings. Check only that
    // top-level block, not occurrences of "push" in job commands or comments.
    const events = /^on:\n((?:[ \t].*\n|\n)*)/m.exec(source)?.[1];
    assert.ok(events, `${file}: missing event block`);
    const expectedPaths = [...paths, file].map(path => `      - "${path}"`).join('\n');
    assert.equal(events.trimEnd(), [
      '  push:',
      '    branches:',
      '      - main',
      '    paths:',
      expectedPaths,
      '  pull_request:',
      '    paths:',
      expectedPaths,
      '  merge_group:',
    ].join('\n'), `${file}: expected main push with existing PR path filters`);
  });
}

test('frontend browser CI uses the synchronized backend Python and installed Chromium', () => {
  const source = readFileSync(new URL('../.github/workflows/frontend-checks.yml', import.meta.url), 'utf8');
  const browser = /^  workbench-browser:\n([\s\S]*)/m.exec(source)?.[1];
  assert.ok(browser, 'missing browser job');
  const env = /^    env:\n((?:      [^\n]+\n)+)/m.exec(browser)?.[1];
  assert.ok(env, 'missing browser job environment');
  const python = '      CANVAS_TEST_PYTHON: ${{ github.workspace }}/backend/.venv/bin/python';
  assert.ok(env.includes(python), 'direct Python fixtures must use the backend uv environment');
  assert.match(env, /^      PLAYWRIGHT_CHANNEL: chromium$/m);
  assert.match(browser, /working-directory: backend\n        run: uv sync --group dev/);
  assert.match(browser, /playwright install --with-deps chromium/);
});

test('frontend browser CI schedules every shard and retains the visual evidence step', () => {
  const source = readFileSync(new URL('../.github/workflows/frontend-checks.yml', import.meta.url), 'utf8');
  const browser = /^  workbench-browser:\n([\s\S]*)/m.exec(source)?.[1];
  assert.ok(browser, 'missing browser job');
  const matrix = /^        shard: \[([^\]]+)\]$/m.exec(browser)?.[1];
  assert.ok(matrix, 'missing browser shard matrix');
  assert.deepEqual(matrix.split(',').map(Number), Array.from({ length: 16 }, (_, i) => i + 1));
  assert.match(browser, /^      fail-fast: false$/m);
  assert.match(browser, /^      BROWSER_SHARD: \$\{\{ matrix\.shard \}\}\/16$/m);
  assert.match(browser, /run: bash front\/tests\/run-ci-browser\.sh "/);
  assert.match(browser, /--shard "\$BROWSER_SHARD" --list/);
  assert.match(browser, /generation-canvas-four-card-acceptance/);
  assert.match(browser, /node front\/scripts\/visual-evidence.mjs/);
  assert.match(browser, /name: workbench-browser-evidence-\$\{\{ matrix\.shard \}\}/);
});

test('backend pytest CI installs media tools and requires media preflight before running the full suite', () => {
  const source = readFileSync(new URL('../.github/workflows/backend-tests.yml', import.meta.url), 'utf8');
  const steps = /^    steps:\n([\s\S]*)/m.exec(source)?.[1];
  assert.ok(steps, 'missing pytest job steps');
  assert.match(steps, /run: uv sync --group dev\n\n      - name: Install media tools\n        run: \|\n          sudo apt-get update\n          sudo apt-get install -y ffmpeg\n\n      - name: Check test environment\n        run: uv run python -m tests\.preflight --media\n\n      - name: Run tests\n        run: uv run pytest -q\s*$/, 'install ffmpeg (including ffprobe), require media preflight, then run unfiltered pytest');
  assert.doesNotMatch(source, /^\s+continue-on-error:/m);
});
