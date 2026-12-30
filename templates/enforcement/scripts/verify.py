#!/usr/bin/env python3
"""Run the project's mandatory checks plus checks affected by this change."""
import argparse
import os
import subprocess
import sys

# Copy only if the project has no equivalent entry. Keep commands here, never in diff text.
# ID, fixed argv, included files/directories, excluded files/directories. Empty include = required.
CHECKS = [
    ('redlines', ('bash', 'scripts/check-redlines.sh'), (), ()),
    # ('orders', ('pnpm', 'test:orders'), ('src/orders/', 'packages/schema/'), ('src/orders/docs/',)),
    # ('checkout', ('pnpm', 'smoke:checkout'), ('src/ui/', 'packages/schema/'), ()),
]


def git(*args):
    return subprocess.check_output(['git', '--no-replace-objects', *args])


def changed_paths(base):
    if not base:
        raise ValueError('empty comparison commit')
    if git('rev-parse', '--show-prefix').strip():
        raise ValueError('run verify.py from the repository root')
    sha = git('rev-parse', '--verify', '--end-of-options', base + '^{commit}').decode().strip()
    # Include both ends of a rename, staged + unstaged work and non-ignored new files.
    tracked = git('diff', '--no-ext-diff', '--no-renames', '--name-only', '-z', sha, '--')
    new = git('ls-files', '--others', '--exclude-standard', '-z')
    paths = {os.fsdecode(path) for path in (tracked + new).split(b'\0') if path}
    print(f'CHANGE base={sha} head={git("rev-parse", "HEAD").decode().strip()} paths={len(paths)}')
    return paths


def matches(path, patterns):
    return any(path.startswith(p) if p.endswith('/') else path == p for p in patterns)


def select_checks(checks, paths):
    """None selects all checks. Empty paths select just the required checks."""
    plan = {}
    ids = set()
    for name, command, include, exclude in checks:
        if not name or name in ids or not command or (not include and exclude):
            raise ValueError(f'invalid check or duplicate ID: {name}')
        ids.add(name)
        for group in (command, include, exclude):
            if not isinstance(group, tuple) or not all(isinstance(x, str) and x for x in group):
                raise ValueError(f'expected a tuple of nonempty strings: {name}')
        for path in include + exclude:
            if any(c in path for c in '*?') or set(path.removesuffix('/').split('/')) & {'', '.', '..'}:
                raise ValueError(f'expected a literal repository-relative path: {path}')
        reason = 'required' if not include else 'all'
        if include and paths is not None:
            hit = min((p for p in paths if matches(p, include) and not matches(p, exclude)), default=None)
            if hit is None:
                continue
            reason = repr(hit)
        plan[name] = (command, reason)
    if not any(not include for _, _, include, _ in checks):
        raise ValueError('declare at least one required check')
    return plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument('--base', default='HEAD', help='compare worktree to this commit (default HEAD)')
    scope.add_argument('--all', action='store_true', help='run all configured checks without Git')
    parser.add_argument('--plan', action='store_true', help='print selection only, never run checks')
    args = parser.parse_args()
    plan = select_checks(CHECKS, None if args.all else changed_paths(args.base))
    for name, (command, reason) in plan.items():
        print(f'{"PLAN" if args.plan else "RUN"} [{name}] {reason}', flush=True)
        if args.plan:
            continue
        result = subprocess.run(command, check=False)
        if result.returncode:
            status = 1 if result.returncode == 1 else 2
            print(f'{"FAIL" if status == 1 else "ERROR"} [{name}] Violation: {command[0]} exited {result.returncode}\n'
                  f'  Fix: resolve the reported {name} failure and rerun this check.\n  See: HARNESS.md §6', file=sys.stderr)
            return status
        print(f'PASS [{name}]')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f'ERROR [verify] Violation: {exc}\n  Fix: check the base, routes and commands.\n  See: HARNESS.md §6',
              file=sys.stderr)
        sys.exit(2)
