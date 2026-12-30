#!/usr/bin/env python3
"""Framework integrity and executable probes; structural checks do not prove semantics."""
import argparse
import importlib.util
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--with-toolchains', action='store_true')
    args = parser.parse_args()
    require(__debug__, 'Python assertions disabled; run without -O or PYTHONOPTIMIZE')
    version = (ROOT / 'VERSION').read_text().strip()
    require(version == '2.7.0', f'unexpected version: {version}')
    for name in (
        'README.md',
        'docs/HARNESS-ENGINEERING.md',
        'templates/HARNESS.template.md',
        'templates/docs/harness-controls.template.md',
        'templates/minimal/docs/harness-controls.template.md',
    ):
        require(version in (ROOT / name).read_text(), f'version drift: {name}')
    for name in ('CLAUDE.md', 'GEMINI.md', '.github/copilot-instructions.md', '.cursor/rules/000-agents.mdc'):
        text = (ROOT / 'templates' / name).read_text()
        require('AGENTS.md' in text and len(text.splitlines()) <= 20 and '\n## ' not in text, f'not a thin pointer: {name}')
    skill = (ROOT / 'SKILL.md').read_text()
    require(skill.startswith('---\nname: harness-framework\n') and len(skill.splitlines()) < 500, 'invalid Skill entry')
    for link in ('AI-ADOPTION-PROTOCOL.md', 'docs/HARNESS-ENGINEERING.md', 'docs/experience-learning.md', 'docs/change-verification.md', 'scripts/audit-project.py'):
        require(link in skill, f'Skill missing resource: {link}')
    for name, marker in (
        ('AI-ADOPTION-PROTOCOL.md', 'harness:maintenance-routing=delta-impact'),
        ('AI-ADOPTION-PROTOCOL.md', 'harness:ai-assets-audit=conditional'),
        ('docs/HARNESS-ENGINEERING.md', 'harness:boundary-sensor=producer-contract-consumer'),
        ('templates/AGENTS.template.md', 'harness:controls-read-policy=on-demand'),
        ('templates/docs/SPEC.template.md', 'harness:behaviour-evidence=canonical-source'),
        ('templates/docs/harness-controls.template.md', 'harness:behaviour-evidence=spec-reference-only'),
    ):
        require(marker in (ROOT / name).read_text(), f'missing routing / owner contract: {name}: {marker}')
    ci = (ROOT / '.github/workflows/check-framework.yml').read_text()
    require('bash scripts/check-framework.sh --with-toolchains' in ci and 'npm ci' in ci, 'CI must execute locked toolchains')
    spec = importlib.util.spec_from_file_location('validator', ROOT / 'scripts/validate-instantiation.py')
    validator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(validator)
    audit_spec = importlib.util.spec_from_file_location('auditor', ROOT / 'scripts/audit-project.py')
    auditor = importlib.util.module_from_spec(audit_spec)
    audit_spec.loader.exec_module(auditor)
    # Source templates link to future renamed files; instantiated template probes cover those.
    documents = list(ROOT.glob('*.md')) + list((ROOT / 'docs').glob('*.md')) + list((ROOT / 'examples').rglob('*.md'))
    for doc in documents:
        text = validator.strip_code(doc.read_text())
        for raw in validator.LINK.findall(text):
            parsed = urlsplit(raw.strip().split(' "', 1)[0].strip('<>'))
            if parsed.scheme or parsed.netloc or '<' in raw or '>' in raw:
                continue
            target = (doc.parent / unquote(parsed.path)).resolve() if parsed.path else doc
            require(target.exists(), f'broken source link: {doc.relative_to(ROOT)}: {raw}')
            if parsed.fragment and target.is_file() and target.suffix == '.md':
                require(unquote(parsed.fragment) in validator.anchors(target.read_text()), f'broken source anchor: {doc.relative_to(ROOT)}: {raw}')
    for sample_file in (ROOT / 'examples/node-orders-api').rglob('*'):
        if not sample_file.is_file():
            continue
        sample_text = sample_file.read_text()
        bad = (
            auditor.has_false_green_in_markdown(sample_text)
            if sample_file.suffix == '.md'
            else auditor.has_false_green_in_shell(sample_text)
        )
        require(not bad, f'example contains pre-2.3 false-green scanner pattern: {sample_file.relative_to(ROOT)}')
    commands = [
        [sys.executable, 'scripts/test-instantiation.py'],
        [sys.executable, 'scripts/test-project-audit.py'],
        [sys.executable, 'scripts/test-enforcement.py'] + (['--with-toolchains'] if args.with_toolchains else []),
        [sys.executable, 'scripts/test-verification.py'],
        [sys.executable, 'examples/experience-loop/replay.py'],
        [sys.executable, 'scripts/test-skill-install.py'],
    ]
    for command in commands:
        subprocess.run(command, cwd=ROOT, check=True)
    print(f'PASS: Harness Framework {version} integrity and executable probes; model Skill A/B not run')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        sys.exit(1)
