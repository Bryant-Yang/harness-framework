#!/usr/bin/env python3
"""Adversarial probes for shipped lexical scanners and baseline comparison."""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COUNT = 0


def run(command, cwd, status, diagnostic=None, env=None):
    global COUNT
    result = subprocess.run(command, cwd=cwd, text=True, capture_output=True, env=env, check=False)
    assert result.returncode == status, (command, result.returncode, result.stdout, result.stderr)
    if diagnostic:
        assert diagnostic in result.stdout + result.stderr, (diagnostic, result.stdout, result.stderr)
    if status and Path(command[1]).name != 'install-githooks.sh':
        output = result.stdout + result.stderr
        assert all(field in output for field in ('Violation:', 'Fix:', 'See:')), output
    COUNT += 1
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--with-toolchains', action='store_true')
    args = parser.parse_args()
    sample = ROOT / 'examples/node-orders-api'
    with tempfile.TemporaryDirectory(prefix='harness-enforcement-') as name:
        project = Path(name) / 'project'
        shutil.copytree(sample, project)
        script = project / 'scripts/check-redlines.sh'
        original = script.read_text()
        command = ['bash', str(script)]
        run(command, project, 0, 'PASS')
        cases = [
            ('R1', 'domain', "import { PrismaClient } from '@prisma/client'"),
            ('R2', 'services', "import x from '@acme/monolith'"),
            ('R3', 'domain', 'const x = {} as any'),
            ('R4', 'services', 'const x = process.env.TOKEN'),
            ('R5', 'services', "console.log('x')"),
            ('R6', 'routes', "const sql = 'SELECT id FROM orders'"),
        ]
        for rule, folder, code in cases:
            probe = project / f'src/{folder}/probe.ts'
            probe.write_text(code)
            result = run(command, project, 1, f'FAIL [{rule}]')
            assert 'probe.ts:1:' in result.stdout and f'See: HARNESS-redlines.md {rule}' in result.stdout
            probe.unlink()
        run(command, project, 0)
        script.write_text(original.replace('check "R2"', '# check "R2"'))
        run(command, project, 2, 'ERROR [R2]')
        script.write_text('\n'.join('check \"R1\" \"bad regex\" \"[\" src/domain' if line.startswith('check \"R1\"') else line for line in original.splitlines()) + '\n')
        run(command, project, 2, 'ERROR [R1]')
        script.write_text(original)
        shutil.rmtree(project / 'src/domain')
        run(command, project, 2, 'missing search path')
        (project / 'src/domain').mkdir()
        fake_bin = Path(name) / 'bin'
        fake_bin.mkdir()
        (fake_bin / 'grep').write_text('#!/bin/sh\necho scanner-error >&2\nexit 2\n')
        (fake_bin / 'grep').chmod(0o755)
        run(command, project, 2, 'scanner-error', env={**os.environ, 'PATH': str(fake_bin) + os.pathsep + os.environ['PATH']})
        template = (ROOT / 'templates/enforcement/scripts/check-redlines.sh').read_text()
        script.write_text(template)
        run(command, project, 2, 'no rules configured')
        # The lexical skeleton works across configured extensions, without claiming AST coverage.
        for ext in ('ts', 'py', 'java'):
            configured = template.replace('EXPECTED_IDS=()', 'EXPECTED_IDS=(R1)')
            configured = configured.replace("--include='*.ts'", f"--include='*.{ext}'")
            script.write_text(configured.replace('\nfinish\n', '\ncheck "R1" "forbidden literal" "legacy_marker" src\nfinish\n'))
            probe = project / f'src/domain/probe.{ext}'
            probe.write_text('safe_marker\n')
            run(command, project, 0)
            probe.write_text('legacy_marker\n')
            run(command, project, 1, 'FAIL [R1]')
            probe.unlink()
        baseline = Path(name) / 'baseline.txt'
        source = Path(name) / 'source.ts'
        source.write_text('legacy_marker\n')
        scanner = ['grep', '-nH', 'legacy_marker', str(source)]
        base_cmd = [sys.executable, str(ROOT / 'scripts/check-baseline.py')]
        run(base_cmd + ['capture', str(baseline), '--'] + scanner, project, 0)
        run(base_cmd + ['check', str(baseline), '--'] + scanner, project, 0)
        source.write_text('\n\nlegacy_marker\n')
        run(base_cmd + ['check', str(baseline), '--'] + scanner, project, 0)
        source.write_text('legacy_marker\nlegacy_marker\n')
        run(base_cmd + ['check', str(baseline), '--'] + scanner, project, 1, '+1')
        # tighten must refuse to overwrite when new violations exist, and shrink only when clean.
        run(base_cmd + ['tighten', str(baseline), '--'] + scanner, project, 1, '+1')
        assert len(baseline.read_text().splitlines()) == 1
        run(base_cmd + ['capture', str(baseline), '--'] + scanner, project, 2, 'baseline exists')
        run(base_cmd + ['check', str(baseline), '--', 'grep', '-nH', '[', str(source)], project, 2)
        run(base_cmd + ['check', str(baseline), '--', 'grep', '-nH', 'legacy_marker', str(source) + '.missing'], project, 2)
        source.write_text('legacy_marker\n')
        run(base_cmd + ['tighten', str(baseline), '--'] + scanner, project, 0, 'already minimal')
        source.write_text('safe\n')
        run(base_cmd + ['check', str(baseline), '--'] + scanner, project, 0)
        run(base_cmd + ['tighten', str(baseline), '--'] + scanner, project, 0, 'TIGHTENED: removed 1')
        assert baseline.read_text() == ''
        source.write_text('legacy_marker\n')
        run(base_cmd + ['check', str(baseline), '--'] + scanner, project, 1, '+1')
        source.write_text('safe\n')
        run(base_cmd + ['check', str(baseline), '--', sys.executable, '-c', 'pass'], project, 2, 'without findings')
        run(base_cmd + ['check', str(baseline), '--', sys.executable, '-c', 'import sys; print(\"error\", file=sys.stderr); sys.exit(1)'], project, 2, 'diagnostics')

        # Local zero-Node Git hooks: install-githooks.sh, pre-commit, and commit-msg.
        repo = Path(name) / 'hook-repo'
        shutil.copytree(sample, repo, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        shutil.copy2(ROOT / 'templates/enforcement/scripts/install-githooks.sh', repo / 'scripts/install-githooks.sh')
        installer = ['bash', str(repo / 'scripts/install-githooks.sh')]
        run(installer, Path(name), 2, 'not inside a Git worktree')
        run(['git', 'init', '--quiet'], repo, 0)
        run(['git', 'config', 'user.name', 'Harness Probe'], repo, 0)
        run(['git', 'config', 'user.email', 'probe@example.invalid'], repo, 0)
        run(installer, Path(name), 2, 'missing hooks directory')
        (repo / '.githooks').mkdir()
        run(installer, Path(name), 2, 'no supported hooks')
        shutil.rmtree(repo / '.githooks')
        shutil.copytree(ROOT / 'templates/enforcement/githooks', repo / '.githooks', ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        # Invoking from outside `repo` still wires `repo`'s .git/config, not caller $PWD.
        run(installer, Path(name), 0, 'wired core.hooksPath=.githooks')
        run(['git', 'config', '--local', 'core.hooksPath', 'custom-hooks'], repo, 0)
        run(installer, repo, 2, 'pass --force')
        run(installer + ['--force'], repo, 0, 'wired core.hooksPath=.githooks')
        commit_msg_hook = [sys.executable, '-B', str(repo / '.githooks/commit-msg')]
        run(commit_msg_hook, repo, 2, 'required')
        run(commit_msg_hook + [str(repo / 'missing-msg.txt')], repo, 2, 'cannot read')
        crlf_msg = Path(name) / 'crlf.txt'
        crlf_msg.write_bytes(b'feat: crlf message\r\n')
        run(commit_msg_hook + [str(crlf_msg)], repo, 1, 'CRLF')
        verbose_msg = Path(name) / 'verbose.txt'
        verbose_msg.write_bytes(
            b'feat(@acme/ui): wire t()\n\n'
            b'# ------------------------ >8 ------------------------\n'
            b'diff --git a/a.ts b/a.ts\r\n+' + (b'x' * 140) + b'\r\n'
        )
        run(commit_msg_hook + [str(verbose_msg)], repo, 0)
        for bad_msg, reason in (
            ('update', 'invalid header'),
            ('fix 优化样式', 'invalid header'),
            ('fix: ends with period.', 'punctuation'),
            ('fix: 修复门禁。', 'punctuation'),
            ('fix: ' + 'x' * 73, '72 chars'),
            ('feat: header\nno blank line before body', 'blank line'),
            ('feat: header\n\n' + ('x' * 101), 'exceeds 100 chars'),
        ):
            run(['git', 'commit', '--allow-empty', '-m', bad_msg], repo, 1, reason)
        probe_bad = repo / 'src/domain/bad.ts'
        probe_bad.write_text('const leak = {} as any\n')
        run(['git', 'commit', '--allow-empty', '-m', 'feat(domain): attempt commit with redline hit'], repo, 1, 'FAIL [R3]')
        probe_bad.unlink()
        redlines_script = repo / 'scripts/check-redlines.sh'
        good_redlines = redlines_script.read_text()
        redlines_script.unlink()
        run(['bash', str(repo / '.githooks/pre-commit')], repo, 2, 'missing scripts/check-redlines.sh')
        redlines_script.write_text(template)
        # Git normalizes non-zero pre-commit exit status to 1; verify direct hook exit 2 and git block.
        run(['bash', str(repo / '.githooks/pre-commit')], repo, 2, 'no rules configured')
        run(['git', 'commit', '--allow-empty', '-m', 'feat(domain): scanner misconfigured'], repo, 1, 'no rules configured')
        redlines_script.write_text(good_redlines)
        for valid_msg in (
            'feat(domain): add order validation',
            'feat(@acme/ui): 文案接入 t()',
            'feat: header\n\nSee: https://example.com/' + ('x' * 100),
            'Revert "feat(domain): add order validation"',
            'fixup! feat(domain): add order validation',
            "Merge branch 'feature/orders'",
        ):
            run(['git', 'commit', '--allow-empty', '-m', valid_msg], repo, 0)
    print(f'PASS: {COUNT} lexical / error / baseline / git-hook probes')
    if args.with_toolchains:
        subprocess.run(['npm', 'test', '--prefix', str(ROOT / 'tests/enforcement/ts')], check=True)
    else:
        print('NOT RUN: TypeScript / commitlint; use --with-toolchains after npm ci')


if __name__ == '__main__':
    main()
