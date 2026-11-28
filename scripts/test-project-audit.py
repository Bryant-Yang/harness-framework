#!/usr/bin/env python3
"""Adversarial probes for scripts/audit-project.py."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDITOR = [sys.executable, str(ROOT / 'scripts/audit-project.py')]
VERSION = (ROOT / 'VERSION').read_text().strip()
COUNT = 0


def run(args, status, diagnostic=None):
    global COUNT
    proc = subprocess.run(AUDITOR + args, text=True, capture_output=True)
    assert proc.returncode == status, (args, proc.returncode, proc.stdout, proc.stderr)
    if diagnostic:
        assert diagnostic in proc.stdout + proc.stderr, (diagnostic, proc.stdout, proc.stderr)
    COUNT += 1
    return proc


def build_minimal(root):
    facts = {
        'PROJECT': 'demo-mono',
        'BASELINE': 'initial packages',
        'MISSION': 'keep shared domain pure',
        'EVIDENCE': 'domain contract tests',
        'OWNER': 'maintainer',
        'CONTROLS': '| R1 | forbid `a \\| b` | `check "R1"` | grep |\n',
        'SCENE': 'packages/domain/**',
        'OUTPUT': 'code + tests',
        'SOURCE_SHA': '7f74728',
        'LOCAL_DELTA': '无本地差异（基于 2.2.0 迁移）',
        'LEGACY_STATUS': 'none',
    }
    for source in (ROOT / 'templates/minimal').rglob('*.template.md'):
        dest = root / str(source.relative_to(ROOT / 'templates/minimal')).replace('.template', '')
        dest.parent.mkdir(parents=True, exist_ok=True)
        text = source.read_text()
        for k, v in facts.items():
            text = text.replace(f'<{k}>', v)
        dest.write_text(text)
    (root / 'src').mkdir()
    (root / 'src/ok.ts').write_text('export const ok = 1\n')
    (root / 'scripts').mkdir()
    template = (ROOT / 'templates/enforcement/scripts/check-redlines.sh').read_text()
    configured = template.replace('EXPECTED_IDS=()', 'EXPECTED_IDS=("R1")').replace(
        '\nfinish\n', '\ncheck "R1" "forbidden import" "legacy-lib" src\nfinish\n'
    )
    (root / 'scripts/check-redlines.sh').write_text(configured)


def main():
    with tempfile.TemporaryDirectory(prefix='harness-audit-') as tmp:
        base = Path(tmp)
        run([str(base / 'missing-dir')], 2, 'missing project directory')

        project = base / 'project'
        project.mkdir()
        build_minimal(project)
        run([str(project)], 0, 'PASS: minimal harness audit')

        # Out-of-project --owner binding returns FAIL (exit 1), not an uncaught ValueError (exit 2).
        outside = base / 'outside.md'
        outside.write_text('# Outside\n')
        run([str(project), '--owner', 'direction=../outside.md'], 1, 'outside project')

        # Version lag vs --allow-version-lag, newer version mismatch, and cross-file conflict.
        controls = project / 'docs/harness-controls.md'
        orig_controls = controls.read_text()
        controls.write_text(orig_controls.replace(VERSION, '2.2.0'))
        run([str(project)], 1, 'framework version lag: project declares 2.2.0')
        run([str(project), '--allow-version-lag'], 0, 'ADVISORY: framework version lag')
        controls.write_text(orig_controls.replace(VERSION, '9.0.0'))
        run([str(project), '--allow-version-lag'], 1, 'newer than auditor')
        harness = project / 'HARNESS.md'
        orig_harness = harness.read_text()
        harness.write_text(f'> Harness Framework：{VERSION}\n\n' + orig_harness)
        controls.write_text(orig_controls.replace(VERSION, '2.4.0'))
        run([str(project)], 1, 'inconsistent Framework versions')
        harness.write_text(orig_harness)
        controls.write_text(orig_controls)

        # False-green "|| true": prose warnings and shell comments pass; runnable commands with "|" fail.
        controls.write_text(orig_controls + '\n注意：禁止写 `rg -n "a|b" src || true` 吞错。\n')
        run([str(project)], 0, 'PASS')
        controls.write_text(orig_controls + '\n```bash\nrg -n "foo|bar" src 2>/dev/null || true\n```\n')
        run([str(project)], 1, 'EXP-GATE-001')
        controls.write_text(orig_controls)
        redlines = project / 'scripts/check-redlines.sh'
        orig_redlines = redlines.read_text()
        redlines.write_text(orig_redlines + '\n# never use grep -rnE "a|b" src || true\n')
        run([str(project)], 0, 'PASS')
        redlines.write_text(orig_redlines + '\ngrep -rnE "a|b" src 2>/dev/null || true\n')
        run([str(project)], 1, 'EXP-GATE-001')
        redlines.write_text(orig_redlines)

        # Redline table <-> check-redlines.sh presence and EXPECTED_IDS symmetry.
        redlines.unlink()
        run([str(project)], 1, 'scripts/check-redlines.sh is missing')
        redlines.write_text(orig_redlines)
        harness.write_text(orig_harness + '\n| R2 | second rule | `check "R2"` | grep |\n')
        run([str(project)], 1, 'lexical redlines')
        harness.write_text(orig_harness.replace('`check "R1"`', 'not implemented: CI'))
        run([str(project)], 1, 'lexical redlines []')
        harness.write_text(orig_harness + '\n| R2 | pending rule | 未实现：待接 CI | CI |\n')
        run([str(project)], 0, 'PASS')
        harness.write_text(orig_harness)

        # ADR hygiene: bold "**状态**：已接受", title-cell link, active-voice "拟取代" on proposed ADR,
        # unedited template pipe status, missing index status, duplicate ID, unindexed file.
        adr_dir = project / 'docs/adr'
        adr_dir.mkdir(parents=True)
        shutil.copy2(ROOT / 'templates/docs/adr/_template.md', adr_dir / '_template.md')
        (adr_dir / '0001-init.md').write_text('# ADR-0001: Init\n\n**状态：** 已接受\n')
        (adr_dir / '0002-old-path.md').write_text('# ADR-0002: Old Path\n\n- **Status:** Accepted (was Proposed)\n')
        (adr_dir / '0003-new-path.md').write_text('# ADR-0003: New Path\n\n- 状态：Proposed (replaces deprecated v1)\n')
        good_index = (
            '# ADR Index\n\n'
            '| 编号 | 标题 | 状态 |\n| --- | --- | --- |\n'
            '| ADR-0001 | [Init](0001-init.md) | 已接受 |\n'
            '| [ADR-0002](0002-old-path.md) | Old | 部分被 ADR-0003 取代 |\n'
            '| [ADR-0003](0003-new-path.md) | New | 提议 |\n'
        )
        (adr_dir / 'README.md').write_text(good_index)
        run([str(project)], 0, '3 ADRs')

        shutil.copy2(ROOT / 'templates/docs/adr/_template.md', adr_dir / '0004-unfilled.md')
        (adr_dir / 'README.md').write_text(good_index + '| [ADR-0004](0004-unfilled.md) | Raw | Proposed |\n')
        run([str(project)], 1, '0004-unfilled.md: missing or unrecognized status metadata')
        (adr_dir / '0004-unfilled.md').write_text('# ADR-0004: Orphan\n\n- 状态：Proposed\n')
        (adr_dir / 'README.md').write_text(good_index + '| [ADR-0004](0004-unfilled.md) | Raw | — |\n')
        run([str(project)], 1, 'missing or unrecognized status for 0004-unfilled.md')
        (adr_dir / '0004-unfilled.md').unlink()
        (adr_dir / 'README.md').write_text(good_index)

        (adr_dir / '0003-duplicate.md').write_text('# ADR-0003: Dup\n\n**状态**：已接受\n')
        (adr_dir / 'README.md').write_text(good_index + '| [ADR-0003b](0003-duplicate.md) | Dup | 已接受 |\n')
        run([str(project)], 1, 'duplicate ADR number 0003')
        (adr_dir / '0003-duplicate.md').unlink()
        (adr_dir / 'README.md').write_text(good_index)

        (adr_dir / '0004-unindexed.md').write_text('# ADR-0004: Orphan\n\n**状态**：已接受\n')
        run([str(project)], 1, 'unindexed ADR file 0004-unindexed.md')
        (adr_dir / 'README.md').write_text(good_index + '| [ADR-0004](0004-unindexed.md) | Orphan | 提议 |\n')
        run([str(project)], 1, 'status mismatch for 0004-unindexed.md')
        (adr_dir / '0004-unindexed.md').write_text('# ADR-0004: Orphan\n\n- 状态：Proposed\n')
        run([str(project)], 0, '4 ADRs')

        # Sub-package AGENTS.md size budget, non-executable hook, and unwired .githooks advisories.
        sub_agents = project / 'packages/ui/AGENTS.md'
        sub_agents.parent.mkdir(parents=True)
        sub_agents.write_text('# ui\n\n' + ('x' * 17000) + '\n')
        subprocess.run(['git', 'init', '--quiet'], cwd=project, check=True)
        (project / '.githooks').mkdir()
        non_exec_hook = project / '.githooks/pre-commit'
        non_exec_hook.write_text('#!/usr/bin/env bash\nexit 0\n')
        non_exec_hook.chmod(0o644)
        res = run([str(project)], 0, 'ADVISORY: packages/ui/AGENTS.md is')
        assert 'ADVISORY: .githooks/pre-commit is not executable' in res.stdout
        assert 'ADVISORY: local git hooks in .githooks are not active' in res.stdout

    print(f'PASS: {COUNT} project audit / version / gate / ADR / hook probes')


if __name__ == '__main__':
    main()
