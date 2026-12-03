#!/usr/bin/env bash
# Hosted CI only: create MySQL for the shard that actually contains selection.
set -euo pipefail
if [[ ${GITHUB_ACTIONS:-} != true || $# != 1 || -z ${BROWSER_SHARD:-} ]]; then
  echo 'Expected a GitHub Actions browser shard and output directory' >&2
  exit 2
fi
if [[ -n ${JELLYFISH_TEST_MYSQL_URL:-} ]]; then
  echo 'Refusing an ambient MySQL target in CI' >&2
  exit 2
fi

cases=$(node front/tests/run-browser.mjs --shard "$BROWSER_SHARD" --list)
needs_mysql=$(node -p 'JSON.parse(process.argv[1]).some(item => item.name === "generation-canvas-selection")' "$cases")
if [[ $needs_mysql != true ]]; then
  exec pnpm --dir front run test:browser --shard "$BROWSER_SHARD" --output "$1"
fi

# Never use repository credentials, owner databases or an externally bound port.
export MYSQL_ROOT_PASSWORD MYSQL_PASSWORD
MYSQL_ROOT_PASSWORD=$(openssl rand -hex 24)
MYSQL_PASSWORD=$(openssl rand -hex 24)
printf '::add-mask::%s\n' "$MYSQL_ROOT_PASSWORD" "$MYSQL_PASSWORD"
container=$(docker run --rm --detach --publish 127.0.0.1::3306 --env MYSQL_ROOT_PASSWORD --env MYSQL_PASSWORD --env MYSQL_USER=browser_fixture --env MYSQL_DATABASE=jellyfish_check_browser mysql:9.0)
trap 'docker stop "$container" >/dev/null' EXIT
binding=$(docker port "$container" 3306/tcp)
if [[ ! $binding =~ ^127\.0\.0\.1:[0-9]+$ ]]; then
  echo 'Refusing a non-loopback MySQL port mapping' >&2
  exit 2
fi
export JELLYFISH_TEST_MYSQL_URL="mysql+aiomysql://browser_fixture:$MYSQL_PASSWORD@$binding/jellyfish_check_browser"
printf '::add-mask::%s\n' "$JELLYFISH_TEST_MYSQL_URL"
unset MYSQL_ROOT_PASSWORD MYSQL_PASSWORD

# Readiness is a real authenticated TCP query with the same driver/isolation
# as the browser fixture, not just a container health or port-open check.
"$CANVAS_TEST_PYTHON" - <<'PY'
import asyncio
import os
from sqlalchemy import text
from sqlalchemy.exc import InterfaceError, OperationalError
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

async def main():
    engine = create_async_engine(
        os.environ["JELLYFISH_TEST_MYSQL_URL"],
        isolation_level="READ COMMITTED", poolclass=NullPool,
        connect_args={"connect_timeout": 3},
    )
    try:
        async with asyncio.timeout(75):
            while True:
                try:
                    async with engine.connect() as connection:
                        row = (await connection.execute(text(
                            "SELECT DATABASE(), CURRENT_USER(), @@transaction_isolation, VERSION()"
                        ))).one()
                    break
                except (OperationalError, InterfaceError):
                    await asyncio.sleep(1)
        database, user, isolation, version = row
        assert database == "jellyfish_check_browser" and user.split("@")[0] == "browser_fixture"
        assert isolation == "READ-COMMITTED", isolation
        print(f"Disposable MySQL TCP ready: database={database}; isolation={isolation}; version={version}")
    finally:
        await engine.dispose()

asyncio.run(main())
PY

pnpm --dir front run test:browser --shard "$BROWSER_SHARD" --output "$1"
