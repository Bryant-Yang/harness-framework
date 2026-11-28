#!/usr/bin/env python3
"""Audit an instantiated project's version drift, gate alignment, and ADR index."""
import argparse
import importlib.util
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('validator', ROOT / 'scripts/validate-instantiation.py')
validator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validator)

VERSION_STAMP = re.compile(
    r'(?:Harness Framework|Framework\s+version|^Framework)\s*(?:[：:]\s*|\s+)`?([0-9]+\.[0-9]+\.[0-9]+)`?'
)
FALSE_GREEN_PIPE = re.compile(r'\b(?:rg|grep)\b(?:(?!\|\|)[^\n])*\|\|\s*true\b')
ADR_FILE = re.compile(r'^([0-9]{4})-.+\.md$')
TABLE_SPLIT = re.compile(r'(?<!\\)\|')
ENTRY_BUDGET_BYTES = 16384


def split_row(line):
    return [c.strip() for c in TABLE_SPLIT.split(line.strip().strip('|'))]


def parse_semver(ver):
    return tuple(int(x) for x in ver.split('.'))


def classify_adr_status(raw):
    text = raw.strip().lower()
    if not text or '|' in text:
        return None
    head = re.split(r'[;；(（]', text, 1)[0].strip()
    if re.search(r'superseded|被.*(?:取代|替换)|已(?:取代|替换|废弃)|\bdeprecated\b|废弃', head):
        return 'superseded'
    if re.search(r'\brejected\b|已拒绝|驳回', head):
        return 'rejected'
    if re.search(r'\b(?:proposed|pending)\b|提议|待定|草案', head):
        return 'proposed'
    if re.search(r'\baccepted\b|已接受|已落地', head):
        if re.search(r'superseded\s+by|被.*(?:取代|替换)|已(?:取代|替换)', text):
            return 'superseded'
        return 'accepted'
    return None


def has_false_green_in_markdown(text):
    for block in re.findall(r'^[ \t]*```[^\n]*\n(.*?)^[ \t]*```', text, re.M | re.S):
        for line in block.splitlines():
            if not line.lstrip().startswith('#') and FALSE_GREEN_PIPE.search(line):
                return True
    return False


def has_false_green_in_shell(text):
    return any(
        not line.lstrip().startswith('#') and FALSE_GREEN_PIPE.search(line)
        for line in text.splitlines()
    )


def audit_adr_dir(root, errors):
    adr_dir = root / 'docs/adr'
    if not adr_dir.is_dir():
        return 0
    files = sorted(p for p in adr_dir.iterdir() if p.is_file() and ADR_FILE.match(p.name))
    if not files:
        return 0
    by_number = {}
    file_statuses = {}
    for path in files:
        num = ADR_FILE.match(path.name).group(1)
        by_number.setdefault(num, []).append(path.name)
        head = path.read_text().splitlines()[:25]
        status_val = ''
        for ln in head:
            match = re.search(r'(?:状态|status)\*?\*?\s*[：:]\*?\*?\s*(.+)$', ln, re.I)
            if match:
                status_val = match.group(1)
                break
        status = classify_adr_status(status_val)
        if not status:
            errors.append(f'docs/adr/{path.name}: missing or unrecognized status metadata')
        else:
            file_statuses[path.name] = status
    for num, names in sorted(by_number.items()):
        if len(names) > 1:
            errors.append(f'docs/adr: duplicate ADR number {num}: {", ".join(names)}')
    index_path = adr_dir / 'README.md'
    if not index_path.is_file():
        errors.append('docs/adr/README.md: missing ADR index for existing ADR files')
        return len(files)
    indexed = {}
    for line in index_path.read_text().splitlines():
        if not line.lstrip().startswith('|'):
            continue
        cells = split_row(line)
        if len(cells) < 3:
            continue
        for target in re.findall(r'\((?:\./)?([0-9]{4}-[^)\s]+\.md)\)', f'{cells[0]} {cells[1]}'):
            indexed[target] = cells[2]
    for path in files:
        if path.name not in indexed:
            errors.append(f'docs/adr/README.md: unindexed ADR file {path.name}')
            continue
        f_status = file_statuses.get(path.name)
        i_status = classify_adr_status(indexed[path.name])
        if not i_status:
            errors.append(f'docs/adr/README.md: missing or unrecognized status for {path.name}')
            continue
        if not f_status:
            continue
        if (f_status == 'proposed' and i_status != 'proposed') or (f_status != 'proposed' and i_status == 'proposed'):
            errors.append(f'docs/adr/README.md: status mismatch for {path.name} (file={f_status}, index={i_status})')
    return len(files)


def audit_gates(root, direction_doc, controls_doc, errors):
    for doc in (direction_doc, controls_doc):
        if doc and doc.is_file() and has_false_green_in_markdown(doc.read_text()):
            errors.append(f'{doc.relative_to(root)}: scanner command uses "|| true" (violates EXP-GATE-001)')
    declared = set()
    if direction_doc and direction_doc.is_file():
        for line in direction_doc.read_text().splitlines():
            if not line.lstrip().startswith('|'):
                continue
            cells = split_row(line)
            rule_id = cells[0].strip('` ') if cells else ''
            if len(cells) < 3 or not re.fullmatch(r'R[0-9A-Za-z_-]+', rule_id):
                continue
            gate_text = ' '.join(cells[2:4])
            if re.search(r'未实现|待实现|观察模式|not\s+implemented|pending|observation', gate_text, re.I):
                continue
            if 'check-redlines.sh' in gate_text or re.search(rf'\bcheck\s+["\']?{re.escape(rule_id)}["\']?', gate_text):
                declared.add(rule_id)
    script = root / 'scripts/check-redlines.sh'
    if not script.is_file():
        if declared and direction_doc:
            errors.append(
                f'{direction_doc.relative_to(root)}: lexical redlines {sorted(declared)} '
                'declared, but scripts/check-redlines.sh is missing'
            )
        return 0
    text = script.read_text()
    if has_false_green_in_shell(text):
        errors.append('scripts/check-redlines.sh: scanner uses "|| true" (violates EXP-GATE-001)')
    match = re.search(r'^\s*EXPECTED_IDS=\(([^)]*)\)', text, re.M | re.S)
    expected_ids = set()
    if match:
        cleaned = '\n'.join(ln.split('#', 1)[0] for ln in match.group(1).splitlines())
        expected_ids = {tok.strip('\'"') for tok in cleaned.split() if tok.strip('\'"')}
    if not expected_ids:
        errors.append('scripts/check-redlines.sh: missing or empty EXPECTED_IDS')
    if 'exit 2' not in text:
        errors.append('scripts/check-redlines.sh: missing exit 2 scanner-error path')
    if direction_doc and direction_doc.is_file() and expected_ids and declared != expected_ids:
        errors.append(
            f'{direction_doc.relative_to(root)}: lexical redlines {sorted(declared)} '
            f'!= scripts/check-redlines.sh EXPECTED_IDS {sorted(expected_ids)}'
        )
    return len(expected_ids)


def extract_version_stamps(doc):
    stamps = set()
    for line in doc.read_text().splitlines():
        prefix = re.split(r'(?:本地差异|项目差异|升级策略|local\s+delta|upgrade\s+policy)\s*[：:]', line, maxsplit=1, flags=re.I)[0]
        stamps.update(VERSION_STAMP.findall(prefix))
    return stamps


def audit(root, profile='minimal', legacy=False, owners=None, allow_version_lag=False):
    root = root.resolve()
    if not root.is_dir():
        raise ValueError(f'missing project directory: {root}')
    owners = dict(validator.DEFAULT_OWNERS if owners is None else owners)
    errors, doc_count = validator.validate(root, profile, legacy, owners)
    advisories = []
    for entry in [root / 'AGENTS.md'] + validator.find_sub_entries(root):
        if entry.is_file() and entry.stat().st_size > ENTRY_BUDGET_BYTES:
            advisories.append(
                f'{entry.relative_to(root)} is {entry.stat().st_size} bytes (> {ENTRY_BUDGET_BYTES}); '
                'keep entry thin and move detailed rules into Owner Docs'
            )
    raw_dir = (root / owners['direction']).resolve()
    raw_ctrl = (root / owners['controls']).resolve()
    direction_doc = raw_dir if raw_dir.is_relative_to(root) else None
    controls_doc = raw_ctrl if raw_ctrl.is_relative_to(root) else None
    current_version = (ROOT / 'VERSION').read_text().strip()
    stamps = set()
    for doc in (direction_doc, controls_doc):
        if doc and doc.is_file():
            stamps.update(extract_version_stamps(doc))
    if direction_doc and controls_doc:
        if not stamps:
            errors.append('missing Framework version stamp in HARNESS / Controls')
        elif len(stamps) > 1:
            errors.append(f'inconsistent Framework versions across contract docs: {", ".join(sorted(stamps))}')
        else:
            declared = next(iter(stamps))
            if declared != current_version:
                relation = 'lag' if parse_semver(declared) < parse_semver(current_version) else 'mismatch (newer than auditor)'
                msg = f'framework version {relation}: project declares {declared}, current framework is {current_version}'
                (advisories if allow_version_lag and relation == 'lag' else errors).append(msg)
    redline_count = audit_gates(root, direction_doc, controls_doc, errors)
    adr_count = audit_adr_dir(root, errors)
    hooks_dir = root / '.githooks'
    if hooks_dir.is_dir():
        for hook_name in ('pre-commit', 'commit-msg'):
            hook_file = hooks_dir / hook_name
            if hook_file.is_file() and not os.access(hook_file, os.X_OK):
                advisories.append(f'.githooks/{hook_name} is not executable; run bash scripts/install-githooks.sh')
        if (root / '.git').exists():
            proc = subprocess.run(['git', '-C', str(root), 'config', '--get', 'core.hooksPath'], text=True, capture_output=True)
            if proc.returncode not in (0, 1):
                raise ValueError(proc.stderr.strip() or f'git config exited {proc.returncode}')
            configured = proc.stdout.strip()
            if not configured or (root / configured).resolve() != hooks_dir.resolve():
                advisories.append(
                    f'local git hooks in .githooks are not active (core.hooksPath={configured or "<unset>"}); '
                    'run bash scripts/install-githooks.sh'
                )
    return errors, advisories, {'docs': doc_count, 'redlines': redline_count, 'adrs': adr_count}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('--profile', choices=['minimal', 'product'], default='minimal')
    parser.add_argument('--legacy', action='store_true')
    parser.add_argument('--allow-version-lag', action='store_true')
    parser.add_argument('--owner', action='append', default=[], metavar='ROLE=PATH')
    args = parser.parse_args()
    owners = validator.parse_owners(args.owner, parser)
    try:
        errors, advisories, stats = audit(args.project, args.profile, args.legacy, owners, args.allow_version_lag)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        return 2
    for note in advisories:
        print(f'ADVISORY: {note}')
    if errors:
        print('\n'.join(f'FAIL: {x}' for x in errors))
        return 1
    print(
        f'PASS: {args.profile} harness audit '
        f'({stats["docs"]} docs, {stats["redlines"]} lexical redlines, {stats["adrs"]} ADRs)'
    )
    return 0


if __name__ == '__main__':
    sys.exit(main())
