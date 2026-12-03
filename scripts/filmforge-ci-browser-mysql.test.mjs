import assert from 'node:assert/strict'
import { test } from 'node:test'
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'

const root = fileURLToPath(new URL('..', import.meta.url))
const script = 'front/tests/run-ci-browser.sh'

// Derive the current CI assignment from the real runner: adding manifest cases
// shifts its round-robin shards without changing the wrapper's MySQL contract.
const shardCases = Array.from({ length: 16 }, (_, index) => {
  const shard = (index + 1) + '/16'
  const result = spawnSync(process.execPath, ['front/tests/run-browser.mjs', 'all', '--shard', shard, '--list'], {
    cwd: root, encoding: 'utf8',
  })
  assert.equal(result.status, 0, result.stderr)
  return { shard, cases: JSON.parse(result.stdout) }
})
const selectionShards = shardCases.flatMap(({ shard, cases }) =>
  cases.filter(item => item.name === 'generation-canvas-selection').map(() => shard))
assert.equal(selectionShards.length, 1, 'selection must belong to exactly one CI shard')
const [selectionShard] = selectionShards
const withoutSelectionShard = shardCases.find(({ cases }) =>
  !cases.some(item => item.name === 'generation-canvas-selection')).shard

// Docker is unavailable on the local MCP host. Exercise real shard selection,
// wrapper exit status and cleanup with doubles only at the external process
// boundary; GitHub's selection case supplies the actual MySQL integration proof.
function run(shard, overrides = {}) {
  const dir = mkdtempSync(join(tmpdir(), 'filmforge-ci-mysql-'))
  const trace = join(dir, 'trace')
  try {
    writeFileSync(trace, '')
    const command = (name, body) => writeFileSync(join(dir, name), '#!/bin/bash\nset -eu\n' + body + '\n', { mode: 0o700 })
    command('docker', `printf 'docker:%s\\n' "$*" >> "$TRACE"
case "$1" in
  run) printf 'fixture-container\\n';;
  port) printf '%s\\n' "\${BINDING:-127.0.0.1:33061}";;
  stop) exit 0;;
  *) exit 98;;
esac`)
    command('fixture-python', `cat >/dev/null
[[ "\${JELLYFISH_TEST_MYSQL_URL:-}" == mysql+aiomysql://browser_fixture:*@127.0.0.1:33061/jellyfish_check_browser ]]
[[ -z "\${MYSQL_ROOT_PASSWORD:-}" && -z "\${MYSQL_PASSWORD:-}" ]]
printf 'ready\\n' >> "$TRACE"
exit "\${READY_EXIT:-0}"`)
    command('pnpm', `case "\${JELLYFISH_TEST_MYSQL_URL:-}" in
  '') printf 'browser:without-mysql\\n' >> "$TRACE";;
  mysql+aiomysql://browser_fixture:*@127.0.0.1:33061/jellyfish_check_browser) printf 'browser:isolated-mysql\\n' >> "$TRACE";;
  *) exit 99;;
esac
printf 'args:%s\\n' "$*" >> "$TRACE"
exit "\${BROWSER_EXIT:-0}"`)
    const result = spawnSync('bash', [script, '/tmp/ci-browser-output'], {
      cwd: root, encoding: 'utf8',
      env: { PATH: dir + ':' + process.env.PATH, GITHUB_ACTIONS: 'true',
        TRACE: trace, BROWSER_SHARD: shard, CANVAS_TEST_PYTHON: join(dir, 'fixture-python'), ...overrides },
    })
    return { status: result.status, trace: readFileSync(trace, 'utf8'), stderr: result.stderr }
  } finally { rmSync(dir, { recursive: true, force: true }) }
}

test('a shard without parallel selection runs unchanged without starting MySQL', () => {
  const result = run(withoutSelectionShard)
  assert.equal(result.status, 0, result.stderr)
  assert.equal(result.trace, 'browser:without-mysql\nargs:--dir front run test:browser --shard ' + withoutSelectionShard + ' --output /tmp/ci-browser-output\n')
})

test('selection shard starts a loopback-only disposable database, checks readiness, runs exact shard, and stops owned container', () => {
  const result = run(selectionShard)
  assert.equal(result.status, 0, result.stderr)
  assert.equal(result.trace, [
    'docker:run --rm --detach --publish 127.0.0.1::3306 --env MYSQL_ROOT_PASSWORD --env MYSQL_PASSWORD --env MYSQL_USER=browser_fixture --env MYSQL_DATABASE=jellyfish_check_browser mysql:9.0',
    'docker:port fixture-container 3306/tcp',
    'ready',
    'browser:isolated-mysql',
    'args:--dir front run test:browser --shard ' + selectionShard + ' --output /tmp/ci-browser-output',
    'docker:stop fixture-container',
    '',
  ].join('\n'))
})

test('selection readiness failure prevents browser run and cleans up', () => {
  const result = run(selectionShard, { READY_EXIT: '23' })
  assert.equal(result.status, 23, result.stderr)
  assert.match(result.trace, /ready\ndocker:stop fixture-container\n$/)
  assert.doesNotMatch(result.trace, /browser:/)
})

test('browser failure preserves nonzero exit and cleans up', () => {
  const result = run(selectionShard, { BROWSER_EXIT: '17' })
  assert.equal(result.status, 17, result.stderr)
  assert.match(result.trace, /browser:isolated-mysql\nargs:[^\n]+\ndocker:stop fixture-container\n$/)
})

test('non-loopback database mapping is rejected before readiness and browser run', () => {
  const result = run(selectionShard, { BINDING: '0.0.0.0:33061' })
  assert.notEqual(result.status, 0)
  assert.match(result.trace, /docker:port fixture-container 3306\/tcp\ndocker:stop fixture-container\n$/)
  assert.doesNotMatch(result.trace, /ready|browser:/)
})

test('ambient target and non-CI invocation cannot launch or use a database', () => {
  for (const overrides of [{ JELLYFISH_TEST_MYSQL_URL: 'mysql+aiomysql://dummy@127.0.0.1/jellyfish_check_other' }, { GITHUB_ACTIONS: 'false' }]) {
    const result = run(selectionShard, overrides)
    assert.notEqual(result.status, 0)
    assert.equal(result.trace, '')
  }
})
