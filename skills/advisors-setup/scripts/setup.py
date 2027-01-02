#!/usr/bin/env python3
"""Set up an advisor knowledge base (KB).

  setup.py new DIR --owner NAME [--deny TERM ...] [--set-home]   create a KB from the template
  setup.py connect DIR [--deny TERM ...] [--set-home]             wire up an existing KB
  setup.py check [DIR] [--offline]                  health check; DIR defaults to the configured KB
  setup.py sync --kb DIR --owner NAME [--check]     refresh template from a KB

The template's generic files (kb.py and its bundled PyYAML, hooks, CONVENTIONS.md, taxonomy) are
copied from a working KB by `sync`, so the KB stays the source of truth.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / 'template'
HOME_FILE = Path.home() / '.config' / 'advisors' / 'home'
OWNER = '{{OWNER}}'
SCHEMA_VERSION = 1
# Copied verbatim from a KB by `sync`; CONVENTIONS.md has its owner's name templated.
SYNCED = ['scripts/kb.py', '.githooks/pre-commit', '.githooks/commit-msg',
          '.gitignore', '.denylist.example', 'problem-types.yaml', 'CONVENTIONS.md']
VENDOR = 'scripts/_vendor'  # bundled PyYAML, synced as a whole folder
REQUIRED = ['CONVENTIONS.md', 'scripts/kb.py', 'problem-types.yaml', 'Advisor Principles.md']


def run(cmd, cwd):
    print('$', ' '.join(cmd))
    return subprocess.run(cmd, cwd=cwd).returncode


def kb(cwd, *args):
    return run([sys.executable, '-I', 'scripts/kb.py', *args], cwd)


def vendored(root):
    return sorted(str(f.relative_to(root)) for f in (root / VENDOR).rglob('*')
                  if f.is_file() and '__pycache__' not in f.parts)


def configured_home():
    if os.environ.get('ADVISORS_HOME'):
        return os.environ['ADVISORS_HOME']
    return HOME_FILE.read_text().strip() if HOME_FILE.exists() else ''


def denylist_terms(path):
    f = path / '.denylist'
    lines = f.read_text().splitlines() if f.exists() else []
    return [l.strip() for l in lines if l.strip() and not l.startswith('#')]


def add_deny_terms(path, terms):
    f = path / '.denylist'
    have = {t.lower() for t in denylist_terms(path)}
    new_terms = [t for t in terms if t.lower() not in have]
    if new_terms:
        text = f.read_text()
        f.write_text(text + ('' if text.endswith('\n') or not text else '\n')
                     + ''.join(f'{t}\n' for t in new_terms))


def write_home(path):
    old = HOME_FILE.read_text().strip() if HOME_FILE.exists() else ''
    HOME_FILE.parent.mkdir(parents=True, exist_ok=True)
    HOME_FILE.write_text(f'{path}\n')
    note = f' (was {old})' if old and old != str(path) else ''
    print(f'wrote {HOME_FILE}: {path}{note}')


def hooks(path):
    for hook in (path / '.githooks').iterdir():
        hook.chmod(0o755)
    return run(['git', 'config', 'core.hooksPath', '.githooks'], path)


def new(args):
    path = Path(args.dir).expanduser().resolve()
    if path.exists() and any(path.iterdir()):
        sys.exit(f'{path} exists and is not empty')
    missing = [f for f in [*SYNCED, f'{VENDOR}/yaml/__init__.py'] if not (TEMPLATE / f).exists()]
    if missing:
        sys.exit(f'template incomplete ({", ".join(missing)}): run sync first')
    shutil.copytree(TEMPLATE, path, dirs_exist_ok=True, ignore=shutil.ignore_patterns('__pycache__'))
    for f in path.rglob('*'):
        if f.is_file() and OWNER in (text := f.read_text()):
            f.write_text(text.replace(OWNER, args.owner))
    (path / 'People').mkdir()
    (path / 'People' / '.gitkeep').touch()
    denylist = path / '.denylist'
    shutil.copy(path / '.denylist.example', denylist)
    add_deny_terms(path, args.deny)
    if run(['git', 'init', '-q', '-b', 'main'], path) or hooks(path):
        sys.exit('git setup failed')
    if kb(path, 'build') or kb(path, 'validate'):
        sys.exit('build/validate failed')
    run(['git', 'add', '-A'], path)
    if run(['git', 'commit', '-q', '-m', 'kb: initial advisor knowledge base'], path):
        sys.exit('initial commit failed')
    if args.set_home:
        write_home(path)


def connect(args):
    path = Path(args.dir).expanduser().resolve()
    missing = [f for f in REQUIRED if not (path / f).exists()]
    if missing:
        sys.exit(f'{path} is not an advisor KB (missing {", ".join(missing)})')
    if hooks(path):
        sys.exit('git config failed: is it a git repo?')
    denylist = path / '.denylist'
    if not denylist.exists():
        shutil.copy(path / '.denylist.example', denylist)
        print(f'created {denylist} from the example')
    add_deny_terms(path, args.deny)
    if args.set_home:
        write_home(path)
    print()
    sys.exit(health(path))


def git(path, *args, **kw):
    # No terminal, so a missing credential fails instead of hanging on a prompt.
    env = dict(os.environ, GIT_TERMINAL_PROMPT='0')
    return subprocess.run(['git', *args], cwd=path, env=env, stdin=subprocess.DEVNULL,
                          start_new_session=True, capture_output=True, text=True, **kw)


def check_connected(path):
    home = configured_home()
    if not home:
        return 'FAIL', 'the plugin has no library configured', f'run /advisors-setup and connect {path}'
    if Path(home).expanduser().resolve() != path:
        return 'WARN', f'the plugin uses {home}, not {path}', f'run /advisors-setup and connect {path}'
    return 'PASS', str(path), ''


def check_schema(path):
    f = path / 'manifest.yaml'
    m = re.search(r'^schema_version: (\d+)', f.read_text(), re.M) if f.exists() else None
    if not m:
        return 'FAIL', 'manifest.yaml is missing or has no schema_version', 'run: python3 -I scripts/kb.py build'
    if int(m.group(1)) != SCHEMA_VERSION:
        return ('FAIL', f'library is version {m.group(1)}, plugin expects {SCHEMA_VERSION}',
                'update whichever of the two is older')
    return 'PASS', f'version {SCHEMA_VERSION}', ''


def check_valid(path):
    r = subprocess.run([sys.executable, '-I', 'scripts/kb.py', 'validate'], cwd=path,
                       capture_output=True, text=True)
    lines = (r.stdout + r.stderr).strip().splitlines() or ['no output']
    if "No module named 'yaml'" in lines[-1]:
        return ('FAIL', 'kb.py cannot load PyYAML, so the hooks would block every commit',
                f"this library predates the bundled copy: copy {TEMPLATE / 'scripts'} over its scripts/")
    if r.returncode:
        return 'FAIL', '\n      '.join(lines), 'fix the errors above, then check again'
    return ('WARN' if len(lines) > 1 else 'PASS'), '\n      '.join(lines), ''


def check_hooks(path):
    fix = f'run: git -C "{path}" config core.hooksPath .githooks'
    if git(path, 'rev-parse', '--git-dir').returncode:
        return 'FAIL', 'not a git repo', 'clone the library with git instead of copying the folder'
    if git(path, 'config', 'core.hooksPath').stdout.strip() != '.githooks':
        return 'FAIL', 'off, so commits are not checked', fix
    off = [h for h in ('pre-commit', 'commit-msg') if not os.access(path / '.githooks' / h, os.X_OK)]
    if off:
        return 'FAIL', f'missing or not executable: {", ".join(off)}', f'run: chmod +x "{path}"/.githooks/*'
    return 'PASS', 'on', ''


def check_denylist(path):
    if not (path / '.denylist').exists():
        return 'FAIL', 'no .denylist, so every commit is blocked', 'run /advisors-setup and connect again'
    n = len(denylist_terms(path))
    if not n:
        return 'WARN', 'empty, so client and employer names are not blocked', f'add names to {path / ".denylist"}'
    return 'PASS', f'{n} name{"s" if n > 1 else ""} blocked', ''


def check_remote(path, offline):
    if git(path, 'rev-parse', '--git-dir').returncode:
        return 'WARN', 'not checked: not a git repo', ''
    if not git(path, 'remote').stdout.strip():
        return 'PASS', 'no remote, this library is only on this machine', ''
    upstream = git(path, 'rev-parse', '--abbrev-ref', '@{u}')
    if upstream.returncode:
        return 'WARN', 'this branch does not track a remote branch', 'run: git push -u origin HEAD'
    up, note = upstream.stdout.strip(), ' (offline, as of the last fetch)'
    if not offline:
        try:
            if git(path, 'fetch', '--quiet', timeout=60).returncode:
                return 'WARN', 'could not reach the remote', f'run: git -C "{path}" fetch'
        except subprocess.TimeoutExpired:
            return 'WARN', 'the remote did not answer', f'run: git -C "{path}" fetch'
        note = ''
    counts = git(path, 'rev-list', '--left-right', '--count', f'HEAD...{up}').stdout.split()
    if len(counts) != 2:
        return 'WARN', f'could not compare with {up}', ''
    ahead, behind = map(int, counts)
    if ahead and behind:
        related = not git(path, 'merge-base', 'HEAD', up).returncode
        why = 'diverged from' if related else 'shares no history with'
        return ('FAIL', f'{why} {up}: {ahead} local-only, {behind} remote-only commits{note}',
                'compare both sides before changing anything; do not force-push'
                + ('' if related else ' or pull'))
    if behind:
        return 'WARN', f'{behind} commit{"s" * (behind > 1)} behind {up}{note}', f'run: git -C "{path}" pull --ff-only'
    if ahead:
        return 'WARN', f'{ahead} commit{"s" * (ahead > 1)} not pushed to {up}{note}', f'run: git -C "{path}" push'
    return 'PASS', f'matches {up}{note}', ''


def health(path, offline=False):
    """Print one line per check, with the fix for each problem. Returns 1 if any failed."""
    missing = [f for f in REQUIRED if not (path / f).exists()]
    if missing:
        print(f'FAIL  library: {path} is not an advisor KB (missing {", ".join(missing)})')
        print('      fix: run /advisors-setup and connect the right folder')
        return 1
    results = [('connected', check_connected(path)), ('format', check_schema(path)),
               ('validation', check_valid(path)), ('hooks', check_hooks(path)),
               ('denylist', check_denylist(path)), ('remote', check_remote(path, offline))]
    for name, (status, detail, fix) in results:
        print(f'{status}  {name}: {detail}')
        if fix:
            print(f'      fix: {fix}')
    failed = sum(r[0] == 'FAIL' for _, r in results)
    warned = sum(r[0] == 'WARN' for _, r in results)
    print(f'{failed} failed, {warned} warning(s)')
    return 1 if failed else 0


def check(args):
    target = args.dir or configured_home()
    if not target:
        print('FAIL  connected: no library configured\n      fix: run /advisors-setup')
        sys.exit(1)
    sys.exit(health(Path(target).expanduser().resolve(), args.offline))


def templated(src_kb, rel, owner):
    text = (src_kb / rel).read_text()
    if rel == 'CONVENTIONS.md':
        text = text.replace(owner, OWNER)
    return text


def sync(args):
    src = Path(args.kb).expanduser().resolve()
    stale = []
    for rel in [*SYNCED, *vendored(src)]:
        want, dest = templated(src, rel, args.owner), TEMPLATE / rel
        if dest.exists() and dest.read_text() == want:
            continue
        stale.append(rel)
        if not args.check:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(want)
    for rel in sorted(set(vendored(TEMPLATE)) - set(vendored(src))):
        stale.append(rel)
        if not args.check:
            (TEMPLATE / rel).unlink()
    verb = 'out of date' if args.check else 'updated'
    print(f'{verb}: {", ".join(stale)}' if stale else 'template in sync')
    sys.exit(1 if args.check and stale else 0)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True)
    n = sub.add_parser('new')
    n.add_argument('dir')
    n.add_argument('--owner', required=True)
    n.add_argument('--deny', nargs='*', default=[])
    n.add_argument('--set-home', action='store_true')
    c = sub.add_parser('connect')
    c.add_argument('dir')
    c.add_argument('--deny', nargs='*', default=[])
    c.add_argument('--set-home', action='store_true')
    k = sub.add_parser('check')
    k.add_argument('dir', nargs='?')
    k.add_argument('--offline', action='store_true', help='compare with the last fetch instead of fetching')
    s = sub.add_parser('sync')
    s.add_argument('--kb', required=True)
    s.add_argument('--owner', required=True, help='owner name used in the KB\'s CONVENTIONS.md')
    s.add_argument('--check', action='store_true')
    args = p.parse_args()
    {'new': new, 'connect': connect, 'check': check, 'sync': sync}[args.cmd](args)


if __name__ == '__main__':
    main()
