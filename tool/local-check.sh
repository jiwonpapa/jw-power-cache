#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 tool/local-policy.py
python3 -B tool/test-local-policy.py
export G7_ROOT="${G7_ROOT:-$PWD/.local/g7}"
[[ -x "$G7_ROOT/vendor/bin/phpunit" && -x "$G7_ROOT/vendor/bin/pint" ]] || {
    echo 'G7_ROOT requires installed G7 dependencies; see CONTRIBUTING.md' >&2; exit 2;
}
[[ -d node_modules ]] || { echo 'Run npm ci first' >&2; exit 2; }
composer validate --strict --no-check-publish
find src tests database config tool -type f -name '*.php' -print0 | xargs -0 -n1 php -l >/dev/null
for script in tool/*.sh; do bash -n "$script"; done
"$G7_ROOT/vendor/bin/pint" --test src tests database tool plugin.php
npm run typecheck
npm test
bash tool/test.sh
JWPC_RELEASE_VERIFY_ONLY=1 bash tool/build-release.sh
echo 'Local verification: PASS (external DB/Redis coverage depends on configured test services)'
