#!/usr/bin/env python3
"""Optional project gates. Exit 0 for PASS/WARN, 1 for a violation, 2 for a broken check."""
import argparse
import hashlib
import os
import re
import stat
import subprocess
import sys
from fnmatch import fnmatchcase
from pathlib import Path

# Adapt these boundaries once, alongside the project's approved verification rules.
SOURCES = {'.go', '.py', '.js', '.jsx', '.mjs', '.cjs', '.ts', '.tsx', '.java', '.rs', '.vue'}
TEST_DIRS = {'test', 'tests', '__tests__'}
TEST_NAMES = ('*_test.*', 'test_*.py', 'test-*.py', '*.test.*', '*.spec.*', '*Test.java')
EXCLUDED_DIRS = {'node_modules', 'vendor', 'generated', 'dist', 'coverage'}
EXCLUDED_NAMES = ('*.generated.*', '*.min.js', '*.pb.go')


def report(level, rule, issue, fix):
    guide = 'HARNESS.md §7' if rule == 'fixtures' else 'HARNESS.md §8'
    print(f'{level} [{rule}] Violation: {issue}\n  Fix: {fix}\n  See: {guide}', file=sys.stderr)


def git(*args):
    return subprocess.check_output(['git', '--no-replace-objects', '--literal-pathspecs', *args])


def count_lines(data, path):
    if b'\0' in data:
        raise ValueError(f'binary content in source: {path}')
    return len(data.splitlines())  # Include a final unterminated line.


def prior_size(base, path):
    if not base:
        return 0
    entry = git('ls-tree', '-z', base, '--', str(path))
    if not entry or not entry.startswith((b'100644 blob ', b'100755 blob ')):
        return 0  # Only regular source files at the same path carry legacy debt.
    blob = entry.split(b'\t', 1)[0].split()[-1].decode('ascii')
    return count_lines(git('cat-file', 'blob', blob), path)


def check_lines(args):
    if any(not 0 <= warn < limit for warn, limit in (args.production, args.tests)):
        raise ValueError('thresholds require 0 <= WARN < LIMIT')
    if git('rev-parse', '--show-prefix').strip():
        raise ValueError('run from the repository root')
    base = None
    if args.all:
        files = set(git('ls-files', '-z', '--cached').split(b'\0'))
        files.difference_update(git('ls-files', '-z', '--deleted').split(b'\0'))
    else:
        base = args.base if args.base is not None else git('rev-parse', '--verify', 'HEAD').decode().strip()
        if not re.fullmatch(r'[0-9a-f]{40}(?:[0-9a-f]{24})?', base) or git('cat-file', '-t', base) != b'commit\n':
            raise ValueError('invalid base, supply a full commit SHA')
        diff = git('diff', '--no-ext-diff', '--no-renames', '--diff-filter=d', '--name-only', '-z', base, '--')
        files = set(diff.split(b'\0'))
    files.update(git('ls-files', '-z', '--others', '--exclude-standard').split(b'\0'))
    checked = warnings = failures = 0
    for name in sorted(files - {b''}):
        path = Path(os.fsdecode(name))
        if path.suffix not in SOURCES or EXCLUDED_DIRS.intersection(path.parts[:-1]):
            continue
        if any(fnmatchcase(path.as_posix(), pat) for pat in (*EXCLUDED_NAMES, *args.exclude)):
            continue
        if path.resolve() != Path.cwd() / path or not path.is_file():
            raise ValueError(f'non-regular source: {path}')
        test = TEST_DIRS.intersection(path.parts[:-1]) or any(fnmatchcase(path.name, p) for p in TEST_NAMES)
        warn, limit = args.tests if test else args.production
        size = count_lines(path.read_bytes(), path)
        checked += 1
        if size <= warn:
            continue
        old = prior_size(base, path) if size > limit else None
        blocked = old is not None and size > old
        failures += blocked
        warnings += not blocked
        detail = f'{path.as_posix()!r} lines={size} warn={warn} limit={limit}'
        if old is not None:
            detail += f' baseline={old} delta={size - old:+d}'
        report('FAIL' if blocked else 'WARN', 'lines', detail,
               'Split tests by behavior or extract shared setup.' if test else
               'Review responsibilities and move new behavior into a focused module.')
    print(f'lines: base={base or "full scan"} checked={checked} warnings={warnings} failures={failures}')
    return int(bool(failures))


def snapshot(roots, *, after=False):
    files = {}

    def visit(folder):
        for path in folder.iterdir():
            mode = path.lstat().st_mode
            if stat.S_ISDIR(mode):
                visit(path)
            elif stat.S_ISREG(mode):
                digest = hashlib.sha256()
                with path.open('rb') as stream:
                    for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                        digest.update(chunk)
                files[path] = digest.digest()
            else:
                raise ValueError(f'unsupported fixture entry: {path}')

    for root in roots:
        if after and not root.exists() and not root.is_symlink():
            continue  # The diff reports all files removed with this directory.
        if (not root.parts or root.is_absolute() or '..' in root.parts
                or root.resolve() != Path.cwd() / root or not root.is_dir()):
            raise ValueError(f'missing or invalid fixture directory: {root}')
        visit(root)
    return files


def check_fixtures(args):
    command = args.command[1:] if args.command[:1] == ['--'] else args.command
    if not command:
        raise ValueError('missing test command after --')
    before = snapshot(args.root)
    status = subprocess.run(command, check=False).returncode
    after = snapshot(args.root, after=True)
    changed = 0
    for path in sorted(before.keys() | after.keys()):
        if before.get(path) == after.get(path):
            continue
        change = 'added' if path not in before else 'deleted' if path not in after else 'modified'
        changed += 1
        report('FAIL', 'fixtures', f'{change} {path.as_posix()!r}',
               'Write test output to a temporary copy. Review fixture updates separately.')
    if status:
        report('FAIL' if status == 1 else 'ERROR', 'fixtures', f'{command[0]} exited {status}',
               'Check the original test output and fix the failing command.')
    print(f'fixtures: checked={len(before)} changed={changed} test_exit={status}')
    return 2 if status not in (0, 1) else int(bool(status or changed))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='gate', required=True)
    lines = commands.add_parser('lines', help='compare changed sources to Git, including untracked files')
    scope = lines.add_mutually_exclusive_group()
    scope.add_argument('--base', help='trusted commit SHA (default: local HEAD)')
    scope.add_argument('--all', action='store_true', help='check all current files without legacy allowances')
    lines.add_argument('--production', nargs=2, type=int, default=(500, 1000), metavar=('WARN', 'LIMIT'))
    lines.add_argument('--tests', nargs=2, type=int, default=(1200, 2000), metavar=('WARN', 'LIMIT'))
    lines.add_argument('--exclude', action='append', default=[], help='repository-relative filename pattern')
    fixtures = commands.add_parser('fixtures', help='compare approved directories around the original test command')
    fixtures.add_argument('--root', type=Path, action='append', required=True)
    fixtures.add_argument('command', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    try:
        return check_lines(args) if args.gate == 'lines' else check_fixtures(args)
    except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as exc:
        report('ERROR', args.gate, str(exc), 'Check the Git base and source paths.' if args.gate == 'lines'
               else 'Check the fixture roots, file access and test command.')
        return 2


if __name__ == '__main__':
    sys.exit(main())
