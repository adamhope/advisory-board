"""Tests for the KB template: setup.py creates a KB, kb.py enforces CONVENTIONS.md.

Run: python3 -m unittest discover tests
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parent.parent
SETUP = PLUGIN / 'skills' / 'advisors-setup' / 'scripts' / 'setup.py'
GIT_ENV = {'GIT_AUTHOR_NAME': 'Test', 'GIT_AUTHOR_EMAIL': 'test@example.com',
           'GIT_COMMITTER_NAME': 'Test', 'GIT_COMMITTER_EMAIL': 'test@example.com'}

PROFILE = """---
name: 'Ada Example'
role: 'Fictional advisor used in tests.'
problem_types:
  primary: comms-storytelling
  secondary: [strategy]
sources:
  - type: article
    title: 'On Testing'
    url: 'https://example.com/on-testing'
    date_added: 2026-01-01
last_updated: 2026-01-01
---

# Ada Example

## Core principles

1. **Say the point first** — lead with the conclusion. *Apply:* open every update with the decision needed. *(source: [[2026-01-01-on-testing]])* ^p01
2. **Show the stakes** — say why it matters to the reader. *Apply:* name what the reader gains. *(source: [[2026-01-01-on-testing]])* ^p02
"""

NOTE = """---
type: article
title: 'On Testing'
url: 'https://example.com/on-testing'
channel: 'example.com'
speakers: ['Ada Example']
published: 2026-01-01
retrieved: 2026-01-01
synthesis: claude
attribution: clear
transcript: n/a
feeds_principles: [p01, p02]
tags: [advisor-source]
---

# On Testing
"""


def run(cmd, cwd, home=None, **kw):
    env = dict(os.environ, **GIT_ENV)
    env.pop('KB_ROOT', None)
    env.pop('ADVISORS_HOME', None)
    if home:
        env['HOME'] = str(home)
    return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, **kw)


class KBTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix='kb-test-'))
        cls.base = cls.tmp / 'base'
        r = run([sys.executable, '-I', str(SETUP), 'new', str(cls.base),
                 '--owner', 'Test Owner', '--deny', 'Acme Corp'], cls.tmp)
        assert r.returncode == 0, r.stdout + r.stderr

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        self.kb = self.tmp / self.id().rsplit('.', 1)[-1]
        shutil.copytree(self.base, self.kb, symlinks=True)

    def kb_cmd(self, *args):
        return run([sys.executable, '-I', 'scripts/kb.py', *args], self.kb)

    def add_advisor(self, profile=PROFILE, note=NOTE):
        (self.kb / 'People' / 'Ada-Example.md').write_text(profile)
        sources = self.kb / 'People' / 'Ada-Example' / 'sources'
        sources.mkdir(parents=True, exist_ok=True)
        (sources / '2026-01-01-on-testing.md').write_text(note)

    def assertValid(self, build=True):
        if build:
            self.assertEqual(self.kb_cmd('build').returncode, 0)
        r = self.kb_cmd('validate')
        self.assertEqual(r.returncode, 0, r.stdout)
        return r.stdout

    def assertInvalid(self, message, build=True):
        if build:
            self.kb_cmd('build')
        r = self.kb_cmd('validate')
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn(message, r.stdout)


class TestSetup(KBTestCase):
    def test_new_kb_is_committed_and_valid(self):
        log = run(['git', 'log', '--oneline'], self.kb).stdout
        self.assertEqual(len(log.splitlines()), 1)
        self.assertEqual(run(['git', 'config', 'core.hooksPath'], self.kb).stdout.strip(), '.githooks')
        self.assertIn('0 error(s), 0 warning(s)', self.assertValid(build=False))

    def test_owner_is_filled_in_and_placeholder_gone(self):
        self.assertIn('Test Owner', (self.kb / 'CONVENTIONS.md').read_text())
        for f in self.kb.rglob('*'):
            if f.is_file() and '.git' not in f.parts:
                self.assertNotIn('{{OWNER}}', f.read_text(errors='ignore'), f)

    def test_denylist_holds_terms_and_is_not_committed(self):
        self.assertIn('Acme Corp', (self.kb / '.denylist').read_text())
        tracked = run(['git', 'ls-files'], self.kb).stdout.split()
        self.assertNotIn('.denylist', tracked)

    def test_new_refuses_non_empty_dir(self):
        r = run([sys.executable, '-I', str(SETUP), 'new', str(self.kb), '--owner', 'X'], self.tmp)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('not empty', r.stderr)

    def test_connect_rejects_non_kb(self):
        empty = self.tmp / 'not-a-kb'
        empty.mkdir(exist_ok=True)
        r = run([sys.executable, '-I', str(SETUP), 'connect', str(empty)], self.tmp)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('not an advisor KB', r.stderr)

    def test_connect_creates_missing_denylist(self):
        (self.kb / '.denylist').unlink()
        r = run([sys.executable, '-I', str(SETUP), 'connect', str(self.kb)], self.tmp)
        self.assertTrue((self.kb / '.denylist').exists(), r.stdout)


    def test_kb_needs_no_installed_packages(self):
        r = run([sys.executable, '-I', '-S', 'scripts/kb.py', 'validate'], self.kb)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class TestCheck(KBTestCase):
    def setUp(self):
        super().setUp()
        self.home = self.tmp / f'{self.kb.name}-home'
        self.home.mkdir()

    def setup_cmd(self, *args):
        return run([sys.executable, '-I', str(SETUP), *args], self.tmp, home=self.home)

    def connect(self, *args):
        return self.setup_cmd('connect', str(self.kb), '--set-home', *args)

    def add_remote(self):
        """Give the KB an upstream, and return a second clone that can push to it."""
        bare, other = self.tmp / f'{self.kb.name}.git', self.tmp / f'{self.kb.name}-other'
        run(['git', 'clone', '-q', '--bare', str(self.kb), str(bare)], self.tmp)
        run(['git', 'remote', 'add', 'origin', str(bare)], self.kb)
        run(['git', 'fetch', '-q'], self.kb)
        run(['git', 'branch', '-q', '-u', 'origin/main'], self.kb)
        run(['git', 'clone', '-q', str(bare), str(other)], self.tmp)
        return other

    def commit(self, repo):
        r = run(['git', 'commit', '-q', '--allow-empty', '--no-verify', '-m', f'change in {repo.name}'], repo)
        self.assertEqual(r.returncode, 0, r.stderr)

    def assertCheck(self, code, message):
        r = self.setup_cmd('check')
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        self.assertIn(message, r.stdout)

    def test_connect_sets_up_a_fresh_clone_in_one_go(self):
        run(['git', 'config', '--unset', 'core.hooksPath'], self.kb)
        (self.kb / '.denylist').unlink()
        r = self.connect('--deny', 'Acme Corp', 'Globex')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('0 failed, 0 warning(s)', r.stdout)
        self.assertIn('2 names blocked', r.stdout)

    def test_connect_does_not_duplicate_denylist_terms(self):
        self.connect('--deny', 'acme corp')
        self.assertEqual((self.kb / '.denylist').read_text().lower().count('acme corp'), 1)

    def test_nothing_configured(self):
        self.assertCheck(1, 'no library configured')

    def test_configured_folder_has_moved(self):
        self.connect()
        self.kb.rename(self.tmp / f'{self.kb.name}-moved')
        self.assertCheck(1, 'is not an advisor KB')

    def test_hooks_off(self):
        self.connect()
        run(['git', 'config', '--unset', 'core.hooksPath'], self.kb)
        self.assertCheck(1, 'FAIL  hooks: off')

    def test_validation_errors_are_shown(self):
        self.connect()
        self.add_advisor()
        self.assertCheck(1, 'manifest.yaml out of date')

    def test_wrong_format_version(self):
        self.connect()
        m = self.kb / 'manifest.yaml'
        m.write_text(m.read_text().replace('schema_version: 1', 'schema_version: 2'))
        self.assertCheck(1, 'library is version 2')

    def test_in_sync_then_behind_remote(self):
        self.connect()
        other = self.add_remote()
        self.assertCheck(0, 'PASS  remote: matches origin/main')
        self.commit(other)
        run(['git', 'push', '-q'], other)
        self.assertCheck(0, '1 commit behind origin/main')

    def test_diverged_from_remote(self):
        self.connect()
        other = self.add_remote()
        self.commit(other)
        run(['git', 'push', '-q'], other)
        self.commit(self.kb)
        self.assertCheck(1, 'diverged from origin/main')

    def test_remote_history_was_rewritten(self):
        self.connect()
        other = self.add_remote()
        run(['git', 'checkout', '-q', '--orphan', 'fresh'], other)
        self.commit(other)
        run(['git', 'push', '-q', '--force', 'origin', 'fresh:main'], other)
        self.assertCheck(1, 'shares no history with origin/main')

    def test_unreachable_remote_warns(self):
        self.connect()
        self.add_remote()
        shutil.rmtree(self.tmp / f'{self.kb.name}.git')
        self.assertCheck(0, 'could not reach the remote')


class TestValidate(KBTestCase):
    def test_valid_advisor_passes_and_routes(self):
        self.add_advisor()
        self.assertValid()
        index = (self.kb / 'Advisor Principles.md').read_text()
        self.assertIn('[[People/Ada-Example\\|Ada Example]]', index)

    def test_stale_manifest(self):
        self.add_advisor()
        self.assertInvalid('manifest.yaml out of date', build=False)

    def test_missing_citation(self):
        self.add_advisor(PROFILE.replace(' *(source: [[2026-01-01-on-testing]])* ^p02', ' ^p02'))
        self.assertInvalid('no (source: ...) citation on p02')

    def test_citation_must_resolve_to_own_note(self):
        self.add_advisor(PROFILE.replace('[[2026-01-01-on-testing]])* ^p02', '[[2026-01-01-missing]])* ^p02'))
        self.assertInvalid('cites [[2026-01-01-missing]]')

    def test_missing_block_id(self):
        self.add_advisor(PROFILE.replace(' ^p02', ''), NOTE.replace('[p01, p02]', '[p01]'))
        self.assertInvalid('principle 2 has no ^pNN block ID')

    def test_duplicate_ids(self):
        self.add_advisor(PROFILE.replace('^p02', '^p01'), NOTE.replace('[p01, p02]', '[p01]'))
        self.assertInvalid('duplicate principle IDs')

    def test_unknown_problem_type(self):
        self.add_advisor(PROFILE.replace('primary: comms-storytelling', 'primary: nonsense'))
        self.assertInvalid('problem type `nonsense` not in problem-types.yaml', build=False)

    def test_filename_must_match_name(self):
        self.add_advisor(PROFILE.replace("name: 'Ada Example'", "name: 'Ada Other'"))
        self.assertInvalid('filename should be Ada-Other.md')

    def test_feeds_unknown_principle(self):
        self.add_advisor(note=NOTE.replace('[p01, p02]', '[p01, p09]'))
        self.assertInvalid('feeds_principles `p09` not a principle')

    def test_bad_synthesis_value(self):
        self.add_advisor(note=NOTE.replace('synthesis: claude', 'synthesis: guess'))
        self.assertInvalid('synthesis `guess`')

    def test_word_budget_warns(self):
        long = 'word ' * 130
        self.add_advisor(PROFILE.replace('lead with the conclusion.', long))
        self.assertIn('budget is 120', self.assertValid())

    def test_hard_cap(self):
        lines = ''.join(f'{n}. **P{n}** — x. *(source: [[2026-01-01-on-testing]])* ^p{n:02d}\n'
                        for n in range(3, 14))
        self.add_advisor(PROFILE + lines)
        self.assertInvalid('13 principles, cap is 12')

    def test_denylisted_term_in_profile(self):
        self.add_advisor(PROFILE.replace('open every update', 'open every Acme Corp update'))
        self.assertInvalid('contains denylisted term `Acme Corp`')

    def test_denylist_ignores_sources(self):
        self.add_advisor(note=NOTE + '\nMentions Acme Corp.\n')
        self.assertValid()

    def test_orphan_sources_folder(self):
        (self.kb / 'People' / 'Nobody' / 'sources').mkdir(parents=True)
        self.assertInvalid('People/Nobody: no matching profile')


class TestHooks(KBTestCase):
    def test_commit_msg_hook_blocks_denylisted_term(self):
        self.add_advisor()
        self.kb_cmd('build')
        run(['git', 'add', '-A'], self.kb)
        r = run(['git', 'commit', '-q', '-m', 'advisor(ada-example): add for Acme Corp'], self.kb)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('denylisted term', r.stdout + r.stderr)

    def test_pre_commit_hook_checks_staged_tree(self):
        self.add_advisor()
        self.kb_cmd('build')
        run(['git', 'add', '-A'], self.kb)
        (self.kb / 'People' / 'Ada-Example.md').write_text('broken')  # unstaged; must not matter
        r = run(['git', 'commit', '-q', '-m', 'advisor(ada-example): add'], self.kb)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_pre_commit_hook_blocks_invalid_commit(self):
        self.add_advisor()  # no build: generated files stale
        run(['git', 'add', '-A'], self.kb)
        r = run(['git', 'commit', '-q', '-m', 'advisor(ada-example): add'], self.kb)
        self.assertNotEqual(r.returncode, 0)


if __name__ == '__main__':
    unittest.main()
