#!/usr/bin/env python3
"""Real Gate replay plus illustrative lifecycle / retrieval probes; no model A/B."""
import hashlib
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def bad_regex(source):
    changed, count = re.subn(r'^check "R1" .*$', 'check "R1" "bad regex" "[" src/domain', source, flags=re.MULTILINE)
    if count != 1:
        raise ValueError('expected exactly one R1 to reproduce EXP-GATE-001')
    return changed


def probe(project, source, code):
    script = project / 'scripts/check.sh'
    script.write_text(source)
    (project / 'src/domain/order.ts').write_text(code + '\n')
    return subprocess.run(['bash', str(script)], cwd=project, text=True, capture_output=True, check=False)


def evaluate(project, name, source):
    # Only the first case represents an incident. Synthetic controls never inflate recall.
    cases = [
        ('EXP-GATE-001', 'incident', bad_regex(source), '', 2, 'ERROR [R1]: grep exited'),
        ('valid-order', 'clean', source, 'export const id = "order-1"', 0, 'PASS:'),
        ('valid-import', 'clean', source, "import x from './prisma-types'", 0, 'PASS:'),
        ('R1-import', 'violation', source, "import x from '@prisma/client'", 1, 'FAIL [R1]'),
    ]
    failures = []
    invalid_controls = 0
    for key, group, script, code, expected, diagnostic in cases:
        result = probe(project, script, code)
        output = result.stdout + result.stderr
        if result.returncode != expected or diagnostic not in output:
            failures.append(group)
            if group == 'clean' and (result.returncode != 1 or 'FAIL [' not in output):
                invalid_controls += 1
            print(f'MISMATCH [{name}/{key}] expected {expected} {diagnostic}, got {result.returncode}: {output.strip()}')
    for group in ('incident', 'clean', 'violation'):
        total = sum(case[1] == group for case in cases)
        missed = failures.count(group)
        if group == 'clean':
            usable = total - invalid_controls
            score = f'{missed - invalid_controls}/{usable}' if usable else 'not-run'
            print(f'EVAL [{name}] clean_rejected={score} invalid={invalid_controls}')
        else:
            print(f'EVAL [{name}] {group}_detected={total - missed}/{total}')
    return not failures


def load_record():
    rows = [line.strip().strip('|').split('|') for line in (HERE / 'index.md').read_text().splitlines() if line.startswith('| EXP-GATE-001 |')]
    assert len(rows) == 1, 'experience ID must have exactly one index row'
    identifier, state, triggers, excluded, link = [column.strip() for column in rows[0]]
    target = re.search(r'\]\(([^)]+)\)', link)
    assert target, 'index must link to the evidence entry'
    entry_path = (HERE / target[1]).resolve()
    assert entry_path.is_relative_to(HERE) and entry_path.is_file(), 'entry link must resolve inside this sample'
    entry = entry_path.read_text()
    assert entry.startswith(f'# {identifier}'), 'index ID must match entry'
    assert f'- 状态：{state}；' in entry, 'index and entry state drift'
    assert state in {'candidate', 'evaluated', 'active', 'retired', 'rejected'}, 'unknown state'
    return {'state': state, 'triggers': {x.strip() for x in triggers.split(',')},
            'excluded': {x.strip() for x in excluded.split(',')}}


def recalled(record, task, purpose='execution'):
    if task in record['excluded'] or task not in record['triggers']:
        return False
    if record['state'] == 'active':
        return True
    return purpose == 'maintenance-evaluation' and record['state'] in {'candidate', 'evaluated'}


def promote(state, evaluation_passed, authorized):
    if state != 'evaluated' or not evaluation_passed or not authorized:
        raise ValueError('evaluation and corresponding authority are required')
    return 'active'


def main():
    with tempfile.TemporaryDirectory(prefix='harness-replay-') as name:
        project = Path(name)
        (project / 'scripts').mkdir()
        for folder in ('domain', 'services', 'routes'):
            (project / 'src' / folder).mkdir(parents=True)
        old = (HERE / 'fixtures/pre-2.3-check-redlines.sh').read_text()
        if hashlib.sha256(old.encode()).hexdigest() != 'b873cc8acf1ffa2d5d99d03df0561b6645d11f7026d182010a048ac5470d72ba':
            raise ValueError('EXP-GATE-001 frozen 2.2.0 fixture drift')
        escaped = probe(project, bad_regex(old), '')
        if escaped.returncode != 0 or '红线全部清零' not in escaped.stdout:
            raise ValueError('EXP-GATE-001: old false green not reproduced')
        print('REPLAY: EXP-GATE-001 invalid regex: old=PASS (escape)')
        sample = (ROOT / 'examples/node-orders-api/scripts/check-redlines.sh').read_text()
        template = (ROOT / 'templates/enforcement/scripts/check-redlines.sh').read_text()
        rule = next(line for line in sample.splitlines() if line.startswith('check "R1"'))
        configured = template.replace('EXPECTED_IDS=()', 'EXPECTED_IDS=(R1)').replace('\nfinish\n', f'\n{rule}\nfinish\n')
        results = [evaluate(project, name, source) for name, source in [('sample', sample), ('template', configured)]]
        if not all(results):
            raise SystemExit('FAIL: fixed replay set regressed')
    record = load_record()
    assert record['state'] == 'active', 'published sample should be active'
    assert {'ui-copy', 'ordinary-business'} <= record['excluded'], 'exclusion scope drift'
    for excluded in record['excluded']:
        assert not recalled({**record, 'triggers': record['triggers'] | {excluded}}, excluded), 'exclusion must win over a broad trigger'
    assert recalled(record, 'gate-maintenance')
    assert recalled(record, 'false-green-audit')
    assert not recalled(record, 'ui-copy')
    assert not recalled(record, 'ordinary-business')
    assert not recalled(record, 'unknown-task')
    # Candidate and retirement cases are explicitly synthetic policy probes.
    assert not recalled({**record, 'state': 'candidate'}, 'gate-maintenance')
    assert recalled({**record, 'state': 'candidate'}, 'gate-maintenance', 'maintenance-evaluation')
    assert recalled({**record, 'state': 'evaluated'}, 'gate-maintenance', 'maintenance-evaluation')
    assert not recalled({**record, 'state': 'retired'}, 'gate-maintenance', 'maintenance-evaluation')
    # Illustrative state history only; no claim the active real record was retired.
    history = ['candidate', 'evaluated', promote('evaluated', True, True), 'retired']
    assert history == ['candidate', 'evaluated', 'active', 'retired']
    for state, passed, authorized in [('candidate', True, True), ('evaluated', False, True), ('evaluated', True, False)]:
        try:
            promote(state, passed, authorized)
        except ValueError:
            continue
        raise AssertionError('unqualified promotion allowed')
    print('PASS: fixed Gate replay and controls; actual index / entry retrieval and exclusions; illustrative promotion / retirement policy probes')
    print('NOT RUN: model with / without Skill A/B')


if __name__ == '__main__':
    main()
