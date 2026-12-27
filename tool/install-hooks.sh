#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -c 'import re, subprocess; v=tuple(map(int,re.search(r"(\d+)\.(\d+)",subprocess.check_output(["git","--version"],text=True)).groups())); assert v >= (2,54), "Git 2.54+ required for configuration-based hooks"'
for event in pre-commit pre-push; do
    for field in event command; do
        expected="$event"
        [[ "$field" != command ]] || expected='bash tool/local-check.sh'
        current="$(git config --local --get "hook.jwpc-$event.$field" || true)"
        if [[ -n "$current" && "$current" != "$expected" ]]; then
            echo "Existing jwpc hook differs; refusing overwrite" >&2
            exit 1
        fi
        git config --local "hook.jwpc-$event.$field" "$expected"
    done
done
python3 tool/local-policy.py
