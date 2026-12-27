#!/usr/bin/env python3
"""Fail closed on automatic workflows or missing local enforcement."""
import json
import pathlib
import subprocess
import sys


def check(root, hooks):
    files = sorted((root / '.github/workflows').glob('*'))
    assert [p.name for p in files] == ['release.yml'], 'Only manual release workflow is allowed'
    raw = files[0].read_text()
    try:
        doc = json.loads(subprocess.check_output([
            'ruby', '-rjson', '-ryaml', '-e',
            'puts JSON.generate(YAML.load_file(ARGV[0]))', str(files[0])], text=True, stderr=subprocess.PIPE))
    except subprocess.CalledProcessError as error:
        raise AssertionError('Invalid workflow YAML') from error
    events = doc.get('on', doc.get('true'))
    assert set(events) == {'workflow_dispatch'}, 'Automatic workflow event forbidden'
    tag = events['workflow_dispatch']['inputs']['tag']
    assert tag['required'] is True and tag['type'] == 'string'
    for marker in ['ref: ${{ inputs.tag }}', 'RELEASE_TAG: ${{ inputs.tag }}',
                   'git merge-base --is-ancestor HEAD origin/main',
                   'refs/tags/$RELEASE_TAG^{commit}', 'plugin.json', '--verify-tag',
                   'tool/build-release.sh "$RELEASE_TAG"',
                   '"$GITHUB_EVENT_NAME" == workflow_dispatch']:
        assert marker in raw, 'Missing release safety: ' + marker
    assert '$GITHUB_REF_NAME' not in raw and '$GITHUB_SHA' not in raw
    for event in ['pre-commit', 'pre-push']:
        assert hooks.get('hook.jwpc-' + event + '.event') == event, 'Missing hook: ' + event
        assert hooks.get('hook.jwpc-' + event + '.command') == 'bash tool/local-check.sh', 'Missing harness'


if __name__ == '__main__':
    try:
        root = pathlib.Path(__file__).resolve().parent.parent
        data = subprocess.check_output(['git', 'config', '--get-regexp', r'^hook\.jwpc-'], text=True)
        check(root, dict(line.split(' ', 1) for line in data.splitlines()))
        print('Local workflow and hook policy: PASS')
    except (AssertionError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        sys.exit('Local workflow/hook policy refused: ' + str(error))
