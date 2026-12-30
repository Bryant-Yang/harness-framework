#!/usr/bin/env python3
"""Compare lexical scanner findings as a multiset; never hide scanner errors."""
import argparse
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path


def report(level, issue, fix):
    print(f'{level} [baseline] Violation: {issue}\n  Fix: {fix}\n  See: docs/harness-controls.md §9', file=sys.stderr)


def approved_counts(commit, path):
    """Read the exact baseline blob approved by CI, never a fallback from the PR."""
    if not re.fullmatch(r'[0-9a-f]{40}(?:[0-9a-f]{24})?', commit):
        raise ValueError('--base requires a full trusted commit SHA')
    if path.is_absolute() or '..' in path.parts or path.resolve() != Path.cwd() / path:
        raise ValueError('expected a repository-relative baseline without symlinks')
    git = ['git', '--no-replace-objects', '--literal-pathspecs']
    if subprocess.check_output([*git, 'rev-parse', '--show-prefix']).strip():
        raise ValueError('run --base from the repository root')
    if subprocess.check_output([*git, 'cat-file', '-t', commit]).strip() != b'commit':
        raise ValueError('expected a base commit')
    entry = subprocess.check_output([*git, 'ls-tree', '-z', commit, '--', str(path)])
    if not entry.startswith((b'100644 blob ', b'100755 blob ')) or entry.count(b'\0') != 1:
        raise ValueError(f'missing or non-regular approved baseline: {path}')
    blob = entry.split(b'\t', 1)[0].split()[-1].decode('ascii')
    content = subprocess.check_output([*git, 'cat-file', 'blob', blob], text=True)
    print(f'BASE: rules={commit} baseline={path} blob={blob}')
    return Counter(content.splitlines())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', help='check only: use approved Git commit as the upper bound')
    parser.add_argument('mode', choices=['capture', 'check', 'tighten'])
    parser.add_argument('baseline', type=Path)
    parser.add_argument('command', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ['--'] else args.command
    if not command:
        raise ValueError('scanner command is required after --')
    if args.base is not None:
        if args.mode != 'check':
            raise ValueError('--base only supports check')
        approved = approved_counts(args.base, args.baseline)
    if args.mode != 'capture':
        baseline = Counter(args.baseline.read_text().splitlines())
        if args.base is not None and baseline - approved:
            report('FAIL', f'{args.baseline}: baseline exceeds approved counts',
                   'Restore approved counts or submit the change for independent review.')
            return 1
    result = subprocess.run(command, text=True, capture_output=True, check=False)
    if result.stderr:
        print(result.stderr, file=sys.stderr, end='')
    if result.returncode not in (0, 1):
        raise ValueError(f'scanner exited {result.returncode}')
    if result.returncode == 1 and (result.stdout or result.stderr):
        raise ValueError('no-match exit status with output / diagnostics; unsupported scanner')
    if result.returncode == 0 and not result.stdout:
        raise ValueError('match exit status without findings; unsupported scanner')
    # Require file:line:content, remove only the line number. Keep duplicate findings.
    findings = []
    for line in result.stdout.splitlines():
        match = re.match(r'^(.+?):[0-9]+:(.*)$', line)
        if not match:
            raise ValueError(f'unsupported scanner output: {line}')
        findings.append(f'{match[1]}:{match[2]}')
    current = Counter(findings)
    if args.mode == 'capture':
        if args.baseline.exists():
            raise ValueError('baseline exists; tighten or replace only with explicit review')
        args.baseline.parent.mkdir(parents=True, exist_ok=True)
        args.baseline.write_text(''.join(f'{x}\n' for x in sorted(findings)))
        print(f'CAPTURED: {len(findings)} findings; approve this baseline before use')
        return 0
    added = current - baseline
    if added:
        for finding, count in sorted(added.items()):
            report('FAIL', f'+{count} {finding}', 'Resolve the new finding and rerun the same scan.')
        return 1
    if args.mode == 'tighten':
        removed = sum((baseline - current).values())
        if removed:
            args.baseline.write_text(''.join(f'{x}\n' for x in sorted(findings)))
            print(f'TIGHTENED: removed {removed} resolved findings ({len(findings)} remaining)')
        else:
            print(f'PASS: baseline already minimal ({len(findings)} findings)')
        return 0
    print('PASS: no new findings against supplied baseline')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        report('ERROR', exc, 'Check the baseline path, approved commit and scanner output.')
        sys.exit(2)
