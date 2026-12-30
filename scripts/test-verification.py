#!/usr/bin/env python3
"""Exercise the shipped CI steps, approved baselines and local verification in real temporary Git repos."""
import os
import runpy
import shutil
import subprocess
import sys
import tempfile
import textwrap
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / 'templates/enforcement'


def ci_step(name, workflow=TEMPLATE / 'ci.yml'):
    # Execute the actual literal run block without adding a YAML dependency.
    block = workflow.read_text().split(f'      - name: {name}\n', 1)[1].split('\n\n', 1)[0]
    return ['bash', '-e', '-c', textwrap.dedent(block.split('        run: |\n', 1)[1])]


def check_selection(entry):
    # Exhaust all subsets of these independent inputs. Excluding one file must not
    # suppress another file, and adding or repeating inputs cannot remove checks.
    module = runpy.run_path(str(entry))
    cases = {'src/orders/a.ts': {'orders'}, 'src/orders/docs/a.md': set(), 'src/orders-old/a.ts': set(),
             'shared/a.ts': {'orders', 'consumer'}, 'bad': {'bad'}, 'bad.txt': set()}
    for selected in product([False, True], repeat=len(cases)):
        paths = [path for path, enabled in zip(cases, selected, strict=True) if enabled]
        expected = {'redlines'}.union(*(cases[path] for path in paths))
        plan = module['select_checks'](module['CHECKS'], paths + paths[::-1])
        assert set(plan) == expected, (paths, plan, expected)
    print(f'PASS: {2**len(cases)} path selection combinations')


def check_architecture(root, run, commit):
    gate = [sys.executable, '-I', 'scripts/check-architecture.py']
    lines = gate + ['lines']
    for name, warn, limit in [('web app.js', 500, 1000), ('orders_test.go', 1200, 2000),
                              ('tests/cases.py', 1200, 2000), ('order.spec.ts', 1200, 2000)]:
        path = root / name
        for size in (warn, warn + 1, limit, limit + 1):
            path.write_bytes(b'x\r\n' * (size - 1) + b'x')
            output = run(lines, int(size > limit), 'checked=1')
            assert ('WARN [lines]' in output) == (warn < size <= limit)
            if size > limit:
                assert all(s in output for s in ('Violation:', name, f'lines={size}', 'baseline=0', 'Fix:', 'See:'))
        path.unlink()
    app = root / 'app.js'
    app.write_text('x\n' * 13000)
    run(lines + ['--exclude', 'app.*'], expect='checked=0')
    run(lines + ['--production', '10', '10'], 2, 'thresholds')
    run(lines + ['--base', 'HEAD'], 2, 'full commit SHA')
    run(lines + ['--base', 'f' * 40], 2, 'ERROR')
    base = commit('app.js')
    app.write_text('y\n' * 13000)
    run(lines, expect='delta=+0')
    app.write_text('y\n' * 12999)
    run(lines, expect='delta=-1')
    run(lines + ['--all'], 1, 'baseline=0')
    app.write_text('y\n' * 13001)
    run(['git', 'add', '--', 'app.js'])
    run(lines, 1, 'delta=+1')
    commit('app.js')
    ci = ci_step('Red lines')
    run(ci, expect='mandatory', BASE_SHA=base)
    for sha, status, diagnostic in [(base, 1, 'delta=+1'), ('0' * 40, 1, 'baseline=0'), ('', 2, 'ERROR')]:
        run(ci, status, diagnostic, BASE_SHA=sha, LINE_GATE=gate[-1])
    app.rename(root / 'moved.js')
    run(lines, 1, 'baseline=0')
    (root / 'moved.js').unlink()
    run(lines, expect='checked=0')
    commit('app.js')
    (root / 'vendor').mkdir()
    for name in ('vendor/lib.js', 'api.pb.go', 'app.generated.ts', 'data.json', 'custom.js', 'custom.test.ts'):
        (root / name).write_text('x\n' * 5)
    run(lines + ['--production', '1', '4', '--tests', '1', '4'], 1, 'checked=2 warnings=0 failures=2')
    (root / 'link.js').symlink_to('data.json')
    run(lines, 2, 'non-regular source')
    (root / 'link.js').unlink()

    data = 'internal/snapshot/testdata'
    (root / data / 'nested').mkdir(parents=True)
    (root / data / 'nested/a').write_text('x')
    (root / 'tests/sample data').mkdir()
    (root / 'tests/sample data/b').write_text('b')
    fixtures = gate + ['fixtures', '--root', data, '--root', 'tests/sample data', '--']
    test = fixtures + [sys.executable, '-c']
    assert run(test + ['print("ran once")'], expect='checked=2 changed=0').count('ran once') == 1
    run(test + ['raise SystemExit(1)'], 1, 'test_exit=1')
    run(test + ['raise SystemExit(7)'], 2, 'test_exit=7')
    run(fixtures + ['missing-test-command'], 2, 'ERROR')
    change = """from pathlib import Path
Path('internal/snapshot/testdata/nested/a').write_text('y')
Path('tests/sample data/b').unlink()
Path('tests/sample data/new').touch()
"""
    output = run(test + [change], 1, 'changed=3')
    assert all(s in output for s in ('modified', 'deleted', 'added', 'Fix:', 'See: HARNESS.md §7'))
    assert (root / data / 'nested/a').read_text() == 'y'
    remove = f'import shutil\nshutil.rmtree("{data}")\nraise SystemExit(1)'
    assert 'deleted' in run(test + [remove], 1, 'test_exit=1')
    assert 'ran once' not in run(test + ['print("ran once")'], 2, 'invalid fixture directory')
    (root / data).symlink_to(root / 'tests')
    run(test + ['pass'], 2, 'invalid fixture directory')


def main():
    with tempfile.TemporaryDirectory(prefix='harness-verify-') as directory:
        root = Path(directory).resolve()
        env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
        env.update(HOME=str(root), GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull, LC_ALL='C',
                   VERIFY_ENTRY='', LINE_GATE='', GATE_STATUS='0')
        count = 0

        def run(cmd, status=0, expect='', **values):
            nonlocal count
            p = subprocess.run(cmd, cwd=root, env={**env, **values}, capture_output=True, text=True, check=False)
            output = p.stdout + p.stderr
            assert p.returncode == status and expect in output, (cmd, p.returncode, output)
            count += cmd[0] != 'git'
            return output

        def commit(*paths):
            run(['git', 'add', '--', *paths])
            run(['git', '-c', 'user.email=probe@example.invalid', '-c', 'user.name=Probe', 'commit', '-qm', 'fixture'])
            return run(['git', 'rev-parse', 'HEAD']).strip()

        run(['git', 'init', '-q'])
        for folder in ('scripts', 'docs/baselines', 'tests/fixtures/approved', 'src/orders/docs', 'shared'):
            (root / folder).mkdir(parents=True, exist_ok=True)
        gate = root / 'scripts/check-redlines.sh'
        gate.write_text('echo mandatory\nexit "${GATE_STATUS:-0}"\n')
        redlines = ci_step('Red lines')
        run(redlines, expect='mandatory')
        run(redlines, 1, 'mandatory', GATE_STATUS='1')
        run(redlines, 2, 'verify.py', VERIFY_ENTRY='scripts/verify.py', BASE_SHA='HEAD')
        verify = root / 'scripts/verify.py'
        source = (TEMPLATE / 'scripts/verify.py').read_text()
        routes = """    ('orders', ('echo', 'orders-ran'), ('src/orders/', 'shared/'), ('src/orders/docs/',)),
    ('consumer', ('echo', 'consumer-ran'), ('shared/',), ()),
    ('bad', ('missing-harness-command',), ('bad',), ()),
"""
        configured = source.replace('\n]\n', '\n' + routes + ']\n', 1)
        verify.write_text(configured)
        check_selection(verify)
        shutil.copy2(ROOT / 'scripts/check-baseline.py', root / 'scripts')
        shutil.copy2(TEMPLATE / 'scripts/check-architecture.py', root / 'scripts')
        commit('scripts')
        check_architecture(root, run, commit)
        approved = root / 'tests/fixtures/approved/order.txt'
        approved.write_text('valid\n')
        target = root / 'src/orders/order.txt'
        target.write_text('legacy\n')
        baseline = Path('docs/baselines/R1.txt')
        debt = 'src/orders/order.txt:legacy\n'
        (root / baseline).write_text(debt)
        base = commit('scripts', 'docs', 'src', 'tests')
        guard = ci_step('Protect approved checks')
        local = [sys.executable, '-I', 'scripts/verify.py']
        checker = [sys.executable, '-I', 'scripts/check-baseline.py']
        check = ['check', str(baseline), '--', 'grep', '-nH', 'legacy', 'src/orders/order.txt']
        trusted = checker + ['--base', base]

        # The proposal can pass the 2.5 local comparison, but must never raise its own ceiling.
        run(trusted + check, expect='blob=')
        target.write_text('legacy\nlegacy\n')
        run(trusted + check, 1, '+1')
        (root / baseline).write_text(debt * 2)
        run(checker + check, expect='PASS')
        run(trusted + check, 1, 'exceeds approved')
        target.write_text('safe\n')
        run(trusted + check, 1, 'exceeds approved')
        (root / baseline).write_text('')
        run(trusted + check, expect='PASS')
        target.write_text('legacy\n')
        run(trusted + check, 1, '+1')
        run(trusted + ['tighten', *check[1:]], 2, 'only supports check')
        run(checker + ['--base', 'HEAD', *check], 2, 'full trusted commit')
        run(checker + ['--base', 'f'*40, *check], 2, 'ERROR')
        run(trusted + ['check', 'src/missing.txt', *check[2:]], 2, 'missing or non-regular')
        (root / baseline).unlink()
        (root / baseline).symlink_to(approved)
        run(trusted + check, 2, 'without symlinks')
        (root / baseline).unlink()
        (root / baseline).write_text(debt)

        # Exclusions apply to one path only. An unrelated file must never disable mandatory gates.
        (root / 'src/orders/docs/note.md').write_text('docs')
        assert 'orders' not in run(local, expect='mandatory')
        (root / 'shared/two words.txt').write_text('schema')
        plan = run(local + ['--plan'], expect='PLAN [consumer]')
        assert 'orders' in plan and 'PASS' not in plan and 'mandatory' not in plan
        run(['git', 'add', '--', 'shared/two words.txt'])
        target.write_text('updated\n')
        result = run(local, expect='orders-ran')
        assert 'consumer-ran' in result and result.count('orders-ran') == 1
        (root / 'shared/two words.txt').rename(root / 'shared/renamed.txt')
        run(local, expect='consumer-ran')
        target.rename(root / 'moved.txt')
        head = commit('src', 'shared', 'moved.txt')
        env.update(BASE_SHA=base, HEAD_SHA=head, GITHUB_SHA=head, VERIFY_ENTRY='scripts/verify.py')
        run(guard, expect=f'rules={base} head={head} tested={head}')
        run(guard, 1, GITHUB_SHA=base)
        run(guard, 1, BASE_SHA='f'*40)
        run(redlines, expect='consumer-ran')
        assert 'orders-ran' not in run(local, expect='mandatory')
        run(local + ['--base', 'missing-commit'], 2, 'ERROR')
        diagnostic = run(local, 1, 'FAIL [redlines]', GATE_STATUS='1')
        assert all(s in diagnostic for s in ('Violation:', 'Fix:', 'See: HARNESS.md §6'))
        run(local, 2, 'ERROR [redlines]', GATE_STATUS='2')
        run(local + ['--all'], 2, 'missing-harness-command')
        run(redlines, 2, 'missing-harness-command', BASE_SHA='0' * 40)
        run(redlines, 2, 'empty comparison commit', BASE_SHA='')
        verify.write_text(configured.replace("('consumer',", "('orders',"))
        run(local, 2, 'duplicate ID')
        verify.write_text(configured.replace("'shared/'", "'shared/**'"))
        run(local, 2, 'literal repository-relative path')
        verify.write_text(configured.replace("('redlines',", "# ('redlines',"))
        run(local, 2, 'required check')
        verify.write_text(configured)
        (root / 'bad').touch()
        run(local, 2, 'missing-harness-command')
        (root / 'bad').unlink()
        (root / 'shared/renamed.txt').rename(root / 'removed.txt')
        assert 'consumer-ran' in run(local)  # deletion alone triggers the old path
        (root / 'removed.txt').rename(root / 'shared/renamed.txt')

        # Exercise the CI guard independently of the candidate files it protects.
        for path in (gate, verify, root / baseline, approved, root / 'scripts/check-baseline.py',
                     root / 'scripts/check-architecture.py',
                     root / 'commitlint.config.cjs', root / 'eslint.config.js',
                     root / '.github/workflows/ci.yml'):
            path.parent.mkdir(parents=True, exist_ok=True)
            if path == approved:
                path.unlink()
            else:
                path.write_text('changed\n')
            relative = str(path.relative_to(root))
            candidate = commit(relative)
            output = run(guard, 1, relative, BASE_SHA=head, HEAD_SHA=candidate, GITHUB_SHA=candidate)
            assert 'Owner review' in output
            head = candidate
        # The trusted workflow must grade the proposed scanner with the base replay, even
        # when the proposal also replaces its own evaluator with an unconditional pass.
        replay = ci_step('Replay approved cases', ROOT / '.github/workflows/check-framework.yml')
        shutil.copytree(ROOT / 'examples/experience-loop', root / 'examples/experience-loop')
        scripts = ('examples/node-orders-api/scripts/check-redlines.sh', 'templates/enforcement/scripts/check-redlines.sh')
        for filename in scripts:
            (root / filename).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / filename, root / filename)
        good = commit('examples', 'templates')
        assert not run(replay, BASE_SHA=good, GITHUB_SHA=good)
        grader = root / 'examples/experience-loop/replay.py'
        grader.write_text('print("unconditional pass")\n')
        bypass = commit('examples/experience-loop/replay.py')
        run(replay, 0, 'incident_detected=1/1', BASE_SHA=good, GITHUB_SHA=bypass)
        scanner = root / scripts[1]
        original = scanner.read_text()
        for defect, replacement, metric in [
            ('error=1', ':', 'incident_detected=0/1'),
            ('grep exited', 'unrelated error', 'incident_detected=0/1'),
            ('fail=1', 'fail=0', 'violation_detected=0/1'),
            ('fail=0', 'fail=1', 'clean_rejected=not-run invalid=2'),
            ('"$pattern"', '".*"', 'clean_rejected=2/2'),
        ]:
            scanner.write_text(original.replace(defect, replacement))
            broken = commit(scripts[1])
            run(replay, 1, metric, BASE_SHA=good, GITHUB_SHA=broken)
        print(f'PASS: {count} protected CI / architecture / baseline / diff routing / replay mutation probes')


if __name__ == '__main__':
    main()
