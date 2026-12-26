#!/usr/bin/env python3
"""Set up an advisor knowledge base (KB).

  setup.py new DIR --owner NAME [--deny TERM ...] [--set-home]   create a KB from the template
  setup.py connect DIR [--set-home]                               wire up an existing KB
  setup.py sync --kb DIR --owner NAME [--check]     refresh template from a KB

The template's generic files (kb.py, hooks, CONVENTIONS.md, taxonomy) are
copied from a working KB by `sync`, so the KB stays the source of truth.
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / 'template'
HOME_FILE = Path.home() / '.config' / 'advisors' / 'home'
OWNER = '{{OWNER}}'
# Copied verbatim from a KB by `sync`; CONVENTIONS.md has its owner's name templated.
SYNCED = ['scripts/kb.py', '.githooks/pre-commit', '.githooks/commit-msg',
          '.gitignore', '.denylist.example', 'problem-types.yaml', 'CONVENTIONS.md']
REQUIRED = ['CONVENTIONS.md', 'scripts/kb.py', 'problem-types.yaml', 'Advisor Principles.md']


def run(cmd, cwd):
    print('$', ' '.join(cmd))
    return subprocess.run(cmd, cwd=cwd).returncode


def kb(cwd, *args):
    return run([sys.executable, '-I', 'scripts/kb.py', *args], cwd)


def need_yaml():
    try:
        import yaml  # noqa: F401
    except ImportError:
        sys.exit('PyYAML is missing: pip install pyyaml (kb.py needs it)')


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
    need_yaml()
    path = Path(args.dir).expanduser().resolve()
    if path.exists() and any(path.iterdir()):
        sys.exit(f'{path} exists and is not empty')
    missing = [f for f in SYNCED if not (TEMPLATE / f).exists()]
    if missing:
        sys.exit(f'template incomplete ({", ".join(missing)}): run sync first')
    shutil.copytree(TEMPLATE, path, dirs_exist_ok=True)
    for f in path.rglob('*'):
        if f.is_file() and OWNER in (text := f.read_text()):
            f.write_text(text.replace(OWNER, args.owner))
    (path / 'People').mkdir()
    (path / 'People' / '.gitkeep').touch()
    denylist = path / '.denylist'
    shutil.copy(path / '.denylist.example', denylist)
    if args.deny:
        with denylist.open('a') as fh:
            fh.write(''.join(f'{t}\n' for t in args.deny))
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
    need_yaml()
    path = Path(args.dir).expanduser().resolve()
    missing = [f for f in REQUIRED if not (path / f).exists()]
    if missing:
        sys.exit(f'{path} is not an advisor KB (missing {", ".join(missing)})')
    if hooks(path):
        sys.exit('git config failed: is it a git repo?')
    denylist = path / '.denylist'
    if not denylist.exists():
        shutil.copy(path / '.denylist.example', denylist)
        print(f'created {denylist} from the example: add client and employer names')
    status = kb(path, 'validate')
    if args.set_home:
        write_home(path)
    sys.exit(status)


def templated(src_kb, rel, owner):
    text = (src_kb / rel).read_text()
    if rel == 'CONVENTIONS.md':
        text = text.replace(owner, OWNER)
    return text


def sync(args):
    src = Path(args.kb).expanduser().resolve()
    stale = []
    for rel in SYNCED:
        want, dest = templated(src, rel, args.owner), TEMPLATE / rel
        if dest.exists() and dest.read_text() == want:
            continue
        stale.append(rel)
        if not args.check:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(want)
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
    c.add_argument('--set-home', action='store_true')
    s = sub.add_parser('sync')
    s.add_argument('--kb', required=True)
    s.add_argument('--owner', required=True, help='owner name used in the KB\'s CONVENTIONS.md')
    s.add_argument('--check', action='store_true')
    args = p.parse_args()
    {'new': new, 'connect': connect, 'sync': sync}[args.cmd](args)


if __name__ == '__main__':
    main()
