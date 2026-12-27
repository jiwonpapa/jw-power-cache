#!/usr/bin/env python3
import importlib.util
import pathlib
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('policy', pathlib.Path(__file__).with_name('local-policy.py'))
policy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(policy)


class PolicyRegression(unittest.TestCase):
    def test_normal_and_refusal(self):
        source = pathlib.Path(__file__).resolve().parent.parent
        original = (source / '.github/workflows/release.yml').read_text()
        hooks = {f'hook.jwpc-{event}.{field}': value
                 for event in ['pre-commit', 'pre-push']
                 for field, value in [('event', event), ('command', 'bash tool/local-check.sh')]}
        with tempfile.TemporaryDirectory(prefix='jwpc-policy-') as tmp:
            root = pathlib.Path(tmp)
            folder = root / '.github/workflows'
            folder.mkdir(parents=True)
            release = folder / 'release.yml'
            release.write_text(original)
            policy.check(root, hooks)
            for event in ['push', 'pull_request', 'schedule', 'workflow_run', 'repository_dispatch']:
                with self.subTest(event=event):
                    release.write_text(original.replace('on:\n', f'on:\n  {event}:\n', 1))
                    with self.assertRaises(AssertionError):
                        policy.check(root, hooks)
            release.write_text(original)
            for key in hooks:
                missing = dict(hooks)
                del missing[key]
                with self.subTest(hook=key), self.assertRaises(AssertionError):
                    policy.check(root, missing)
            for marker in ['--verify-tag', 'git merge-base --is-ancestor HEAD origin/main',
                           'refs/tags/$RELEASE_TAG^{commit}', 'ref: ${{ inputs.tag }}']:
                release.write_text(original.replace(marker, 'REMOVED'))
                with self.subTest(marker=marker), self.assertRaises(AssertionError):
                    policy.check(root, hooks)
            release.write_text(original)
            (folder / 'quality.yml').write_text('on: push\n')
            with self.assertRaises(AssertionError):
                policy.check(root, hooks)


if __name__ == '__main__':
    unittest.main()
