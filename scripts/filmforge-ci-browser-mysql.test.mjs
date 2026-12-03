import assert from 'node:assert/strict'
import { test } from 'node:test'
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'

const root = fileURLToPath(new URL('..', import.meta.url))
const script = 'front/tests/run-ci-browser.sh'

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
  const result = run('2/16')
  assert.equal(result.status, 0, result.stderr)
  assert.equal(result.trace, 'browser:without-mysql\nargs:--dir front run test:browser --shard 2/16 --output /tmp/ci-browser-output\n')
})

test('selection shard starts a loopback-only disposable database, checks readiness, runs exact shard, and stops owned container', () => {
  const result = run('11/16')
  assert.equal(result.status, 0, result.stderr)
  assert.match(result.trace, /^docker:run --rm --detach --publish 127\.0\.0\.1::3306 --env MYSQL_ROOT_PASSWORD --env MYSQL_PASSWORD --env MYSQL_USER=browser_fixture --env MYSQL_DATABASE=jellyfish_check_browser mysql:9\.0\ndocker:port fixture-container 3306\/tcp\nready\nbrowser:isolated-mysql\nargs:--dir front run test:browser --shard 11\/16 --output \/tmp\/ci-browser-output\ndocker:stop fixture-container\n$/)
})

test('selection readiness failure prevents browser run and cleans up', () => {
  const result = run('11/16', { READY_EXIT: '23' })
  assert.equal(result.status, 23, result.stderr)
  assert.match(result.trace, /ready\ndocker:stop fixture-container\n$/)
  assert.doesNotMatch(result.trace, /browser:/)
})

test('browser failure preserves nonzero exit and cleans up', () => {
  const result = run('11/16', { BROWSER_EXIT: '17' })
  assert.equal(result.status, 17, result.stderr)
  assert.match(result.trace, /browser:isolated-mysql\nargs:[^\n]+\ndocker:stop fixture-container\n$/)
})

test('non-loopback database mapping is rejected before readiness and browser run', () => {
  const result = run('11/16', { BINDING: '0.0.0.0:33061' })
  assert.notEqual(result.status, 0)
  assert.match(result.trace, /docker:port fixture-container 3306\/tcp\ndocker:stop fixture-container\n$/)
  assert.doesNotMatch(result.trace, /ready|browser:/)
})

test('ambient target and non-CI invocation cannot launch or use a database', () => {
  for (const overrides of [{ JELLYFISH_TEST_MYSQL_URL: 'mysql+aiomysql://dummy@127.0.0.1/jellyfish_check_other' }, { GITHUB_ACTIONS: 'false' }]) {
    const result = run('11/16', overrides)
    assert.notEqual(result.status, 0)
    assert.equal(result.trace, '')
  }
})
