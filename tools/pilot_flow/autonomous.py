"""Bounded standalone repair. No model invocation, credentials or code execution on host by default."""
import argparse
import contextlib
import difflib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import uuid

import run
import handoff
import session as s
import planning

TASK = ('Inspect all TenderPilot journeys, cash, exact deadlines, import, profile and RU EN UI. '
        'Verify actual results before accepting. Only the four UI files may change. '
        'Escalate backend, security or missing test coverage rather than changing test expectations.')
MAX_ATTEMPTS = 3
MAX_CALLS = 39
MAX_SECONDS = 3600
IMAGE = re.compile(r'sha256:[a-f0-9]{64}\Z')
PLAYWRIGHT_SECCOMP_SHA = 'cc3e61cabda6bbc1e53e54d27ba4d55a9d3be829b6dd1a596f4a7b31b1cc7849'
INFRA = ('process or timeout', 'BROWSER_NOT_FOUND', 'SIGABRT', 'Cannot find module', 'launch:', 'sandbox')


def load(root, name):
    return json.loads(s.read(root, name))


def atomic(path, value):
    temp = path.with_suffix('.tmp')
    with temp.open('w') as f:
        json.dump(value, f, ensure_ascii=False, sort_keys=True, indent=2)
    temp.replace(path)


@contextlib.contextmanager
def lock(job):
    # fcntl lock is automatically released after exit or kill (macOS/Linux).
    import fcntl
    with (job / '.lock').open('a') as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def checks_result(files, out):
    obj = load(out, 'checks.json')
    s.require(obj['source'] == s.fingerprint(files), 'stale check output')
    s.require(set(obj['tests']) == set(s.CHECKS), 'incomplete check set')
    failed = [name for name, result in obj['tests'].items() if result != 'PASS']
    if failed:
        # Never pass raw process output to a model.
        infra = any(any(hint in str(obj['tests'][name]) for hint in INFRA) for name in failed)
        return ('BLOCK_ENVIRONMENT' if infra else 'BLOCK_CHECKS', failed)
    s.evidence(files, out, s.digest(s.read(out, 'checks.json')))
    return ('PASS', [])


def profile_path(path):
    if path is None:
        return None
    s.require(not path.is_symlink() and path.is_file() and path.suffix=='.json'
              and path.stat().st_size <= 65536,'unsafe seccomp path')
    path=path.resolve()
    s.require(s.digest(path.read_bytes())==PLAYWRIGHT_SECCOMP_SHA,
              'seccomp profile must match official Playwright v1.62.0')
    return path


def chromium_profile(source, target):
    # The upstream Docker profile gates chroot on CAP_SYS_CHROOT. Chromium
    # needs it inside its own user namespace, not in the parent container.
    raw = source.read_bytes()
    s.require(s.digest(raw) == PLAYWRIGHT_SECCOMP_SHA, 'unexpected seccomp profile')
    profile = json.loads(raw)
    profile['syscalls'].append(dict(names=['chroot'], action='SCMP_ACT_ALLOW'))
    with target.open('x') as stream:
        json.dump(profile, stream)
    return target


def docker_check(image, files, out, seccomp=None):
    """Run candidate code only inside a no-network disposable container."""
    s.require(bool(IMAGE.fullmatch(image)), 'use immutable local QA image ID')
    s.require(os.getuid() != 0, 'run coordinator as non-root')
    s.require(shutil.which('docker'), 'Docker unavailable')
    seccomp=profile_path(seccomp)
    root = out.parent
    stage = root / (out.name + '-candidate')
    s.copy_files(files, stage)
    out.mkdir()
    name = 'tp-qa-' + uuid.uuid4().hex
    cmd = ['docker', 'run', '--rm', '--init', '--name', name, '--pull=never', '--network=none',
           '--read-only', '--cap-drop=ALL', '--security-opt=no-new-privileges',
           '--pids-limit=512', '--memory=3g', '--cpus=2', '--shm-size=512m',
           '--user', f'{os.getuid()}:{os.getgid()}',
           '--tmpfs', '/tmp:rw,nosuid,nodev,size=2g,mode=1777',
           '--mount', f'type=bind,src={stage},dst=/candidate,readonly',
           '--mount', f'type=bind,src={out},dst=/results',
           '--workdir', '/candidate',
           '-e', 'HOME=/tmp', '-e', 'PILOT_AI=0', '-e', 'PILOT_TED=0', '-e', 'PILOT_QA_HEADLESS=1',
           ]
    if seccomp:
        cmd.extend(['--security-opt', 'seccomp='+str(chromium_profile(seccomp, out.parent / (out.name + '-chromium.json')))])
    cmd.extend([image, 'python', '-B', 'tools/pilot_flow/session.py', 'check', '/results/evidence'])
    # Environment only affects Docker client; no application credentials are mounted or passed.
    env = {k: os.environ[k] for k in ('PATH', 'HOME') if k in os.environ}
    try:
        ret = subprocess.run(cmd, env=env, capture_output=True, timeout=1200)
    except (OSError, subprocess.TimeoutExpired) as exc:
        # Killing the Docker client need not kill the container.
        with contextlib.suppress(OSError, subprocess.SubprocessError):
            subprocess.run(['docker', 'rm', '-f', name], env=env, capture_output=True, timeout=15)
        raise ValueError('isolated verification unavailable or timed out') from exc
    if not (out / 'evidence' / 'checks.json').is_file():
        raise ValueError('isolated verification returned no evidence')
    result = out / 'evidence'
    outcome = checks_result(files, result)
    s.require(ret.returncode == 0 or outcome[0] != 'PASS', 'inconsistent container outcome')
    return result, outcome


def task_text(reason):
    # Only allowed roles' notes or named deterministic failures; no external data.
    task = TASK + ' Prior result: ' + reason
    s.safe(task)
    return task


def submit(attempt, base, role, answer, expected):
    s.validate(role, answer, expected)
    if role == 'builder' and answer['status'] == 'PASS':
        session = load(attempt, 'session.json')
        candidate = s.build(base, answer['edits'], session['review_only'])
        s.require(session['review_only'] or candidate != base, 'unchanged repair candidate')
        target = attempt / 'candidate'
        if target.exists():
            s.require(all(s.read(target, f) == candidate[f] for f in s.FILES), 'candidate changed')
        else:
            s.copy_files(candidate, target)
    s.write(attempt / (role + '.json'), s.encode(answer))


def save_verification(attempt, files, path):
    raw = s.read(path, 'checks.json')
    ref = s.digest(raw)
    s.evidence(files, path, ref)
    target = attempt / 'evidence'
    if not target.exists():
        s.copy_files({k: s.read(path, k) for k in (*s.SHOTS, 'checks.json')}, target)
    s.evidence(files, target, ref)
    s.write(attempt / 'verify.json', s.encode(dict(receipt=ref, mode='isolated')))


def failed_reason(attempt, state):
    if state.startswith('BLOCK '):
        role = state.split()[1]
        answer = load(attempt, role + '.json')
        # s.safe has already rejected raw URLs, contacts, newlines and secrets.
        return role + ' reported ' + answer['note'][:420]
    return state


def report(job, status, base, **kw):
    obj = dict(status=status, source=s.fingerprint(base), **kw)
    atomic(job / 'report.json', obj)
    print(json.dumps(obj, ensure_ascii=False), flush=True)
    return obj


def coordinate(job, base, check, ask, backend, max_attempts=MAX_ATTEMPTS, planning_mode="auto"):
    """Production driver and fixture test share orchestration; fixture verdicts never imply live acceptance."""
    s.require(backend in ('codex_cli', 'fixture'), 'unknown backend')
    s.require(1 <= max_attempts <= MAX_ATTEMPTS, 'invalid attempt budget')
    s.require(planning_mode in planning.MODES, 'invalid planning mode')
    job.mkdir(mode=0o700, parents=True, exist_ok=True)
    started = time.monotonic()
    with lock(job):
        if (job / 'cycle.json').exists():
            state = load(job, 'cycle.json')
            s.require(state['baseline'] == s.fingerprint(base) and state['backend'] == backend and
                      state.get('planning', 'auto') == planning_mode,
                      'source or backend changed; create a fresh job')
        else:
            state = dict(baseline=s.fingerprint(base), backend=backend, calls=0, attempt=0,
                         reason=None, complete=False, planning=planning_mode)
            atomic(job / 'cycle.json', state)
        if state['complete']:
            return load(job, 'report.json')
        if state['reason'] is None:
            out = job / ('scan-' + str(time.time_ns()))
            _, (status, failed) = check(base, out)
            if status == 'BLOCK_ENVIRONMENT':
                return report(job, status, base, failed=failed, backend=backend)
            if set(failed) & {'unit', 'extraction', 'syntax'}:
                return report(job, 'BLOCK_SCOPE', base, failed=failed, backend=backend,
                              reason='server, extraction or test-suite failure needs developer review')
            state['reason'] = 'baseline checks failed: ' + ', '.join(failed) if failed else 'baseline checks passed'
            atomic(job / 'cycle.json', state)
        while state['attempt'] < max_attempts:
            idx = state['attempt']
            attempt = job / f'attempt-{idx+1}'
            review_only = state['reason'] == 'baseline checks passed'
            attempt_mode = 'spec-kit' if state.get('requires_spec_kit') else planning_mode
            if not attempt.exists():
                attempt.mkdir()
                s.write(attempt / 'session.json', s.encode(s.session_config(task_text(state['reason']), review_only, base, attempt_mode)))
            elif not (attempt / 'session.json').exists():
                s.write(attempt / 'session.json', s.encode(s.session_config(task_text(state['reason']), review_only, base, attempt_mode)))
            while True:
                files, pending, result = s.replay(attempt, base)
                if result == 'SPEC_KIT_HANDOFF':
                    # Once chosen, do not downgrade this repair on a later retry.
                    if not state.get('requires_spec_kit'):
                        state['requires_spec_kit'] = True
                        atomic(job / 'cycle.json', state)
                    return report(job, 'PAUSED_SPEC_KIT', base, backend=backend, calls=state['calls'],
                                  attempt=idx+1, planning_route='spec-kit', skills=list(planning.SKILLS))
                if result.startswith('BLOCK'):
                    reason = failed_reason(attempt, result)
                    # A review may demand stricter planning, never relax it.
                    if result != 'BLOCK owner' and 'SPEC_KIT_REQUIRED' in reason:
                        state['requires_spec_kit'] = True

                    if result == 'BLOCK privacy' or 'outside scope' in reason.lower():
                        return report(job, 'BLOCK_SCOPE', base, backend=backend, reason=reason,
                                      calls=state['calls'])
                    break
                if result == 'SESSION_REVIEWED':
                    # Separate a fixture run from every live role invocation.
                    status = ('FIXTURE_REVIEWED' if backend == 'fixture' else 'AUTONOMOUS_REVIEWED')
                    diff = ''.join(''.join(difflib.unified_diff(base[f].decode().splitlines(True),
                                    files[f].decode().splitlines(True), fromfile='a/'+f, tofile='b/'+f))
                                    for f in s.UI)
                    patch = job / 'candidate.patch'
                    if patch.exists():
                        s.require(s.read(job, 'candidate.patch') == diff.encode(), 'patch changed')
                    else:
                        s.write(patch, diff.encode())
                    obj = report(job, status, base, candidate=s.fingerprint(files), patch=bool(diff),
                                 backend=backend, attempts=idx+1, calls=state['calls'],
                                 planning_route=planning.route(load(attempt, 'owner.json')['scope'],
                                                               load(attempt,'session.json').get('planning','auto'), review_only))
                    state['complete'] = True
                    atomic(job / 'cycle.json', state)
                    return obj
                if time.monotonic() - started > MAX_SECONDS:
                    return report(job, 'PAUSED_TIME_BUDGET', base, backend=backend, calls=state['calls'])
                if 'verify' in pending:
                    location = attempt / ('run-' + str(time.time_ns()))
                    path, (status, failed) = check(files, location)
                    if status == 'BLOCK_ENVIRONMENT':
                        return report(job, status, base, failed=failed, backend=backend)
                    if status != 'PASS':
                        reason = 'candidate tests failed: ' + ', '.join(failed)
                        break
                    save_verification(attempt, files, path)
                    continue
                role = next(iter(pending))
                if state['calls'] >= MAX_CALLS:
                    return report(job, 'BLOCK_CALL_BUDGET', base, backend=backend, calls=state['calls'])
                # Charge against the fixed budget BEFORE invocation, including timeouts and quota failures.
                state['calls'] += 1
                atomic(job / 'cycle.json', state)
                try:
                    answer = json.loads(ask(attempt, role, pending[role]))
                except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError):
                    return report(job, 'PAUSED_AGENT_UNAVAILABLE', base, backend=backend,
                                  pending=role, calls=state['calls'])
                try:
                    submit(attempt, base, role, answer, pending[role])
                except (ValueError, KeyError, TypeError, OSError):
                    reason = role + ' returned invalid evidence or disallowed change'
                    break
            atomic(attempt / 'failure.json', dict(reason=reason))
            state['attempt'] += 1
            state['reason'] = reason[:450]
            atomic(job / 'cycle.json', state)
        return report(job, 'BLOCK_ATTEMPT_BUDGET', base, backend=backend, attempts=state['attempt'],
                      calls=state['calls'], reason=state['reason'])


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('job', type=Path)
    parser.add_argument('--qa-image', required=True)
    parser.add_argument('--seccomp-profile',type=Path)
    parser.add_argument('--planning', choices=planning.MODES, default='auto')
    parser.add_argument('--live', action='store_true', help='Explicitly authorize use of signed-in standalone Codex CLI')
    args = parser.parse_args()
    s.require(args.live, 'live agent invocation must be explicitly enabled')
    s.require(bool(IMAGE.fullmatch(args.qa_image)), 'use immutable local QA image ID')
    seccomp=profile_path(args.seccomp_profile)
    s.require(not run.nested(os.environ), 'standalone only; inside Codex use run.py --handoff')
    s.require(not args.job.is_symlink(), 'unsafe job path')
    job = args.job.resolve()
    s.require(not job.is_relative_to(s.ROOT), 'keep job outside checkout')
    s.require(job.parent.is_dir(), 'create a private parent directory first')
    # Never inspect other projects, credentials, personal context or untracked data.
    parent=handoff.head(s.ROOT)
    s.require(handoff.clean(s.ROOT), 'use a clean committed checkout')
    base = s.baseline()
    for name in s.UI:
        s.safe(base[name].decode(), True)
    job.mkdir(mode=0o700,parents=True,exist_ok=True)
    s.require(not (job.stat().st_mode & 0o077),'job directory must be private')
    environment=dict(image=args.qa_image,profile=PLAYWRIGHT_SECCOMP_SHA if seccomp else 'docker-default')
    with lock(job):
        path=job/'environment.json'
        if path.exists():
            s.require(load(job,'environment.json')==environment,'QA environment changed; use a new job')
        else:
            s.write(path,s.encode(environment))
    obj = coordinate(job, base, lambda files, out: docker_check(args.qa_image, files, out, seccomp),
                     run.ask, 'codex_cli', planning_mode=args.planning)
    if obj['status']=='AUTONOMOUS_REVIEWED' and obj.get('patch'):
        attempt=job / f"attempt-{obj['attempts']}"
        candidate, _, result=s.replay(attempt, base)
        s.require(result=='SESSION_REVIEWED' and s.fingerprint(candidate)==obj['candidate'],
                  'candidate evidence no longer valid')
        try:
            local=handoff.publish_local(s.ROOT,parent,base,candidate)
        except (OSError,ValueError,subprocess.SubprocessError):
            # Candidate remains available; retry after restoring clean checkout, never force a ref.
            print('BLOCK_LOCAL_HANDOFF', file=sys.stderr)
            return 1
        if obj.get('branch'):
            s.require(all(obj.get(k)==v for k,v in local.items()),'handoff changed')
        obj=report(job,'AUTONOMOUS_REVIEWED',base,**{k:v for k,v in obj.items() if k not in ('status','source',*local)},**local)
    return 0 if obj['status'] == 'AUTONOMOUS_REVIEWED' else 2 if obj['status'].startswith('PAUSED') else 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        # Do not publish raw process logs or external data.
        print('BLOCK', type(exc).__name__, file=sys.stderr)
        sys.exit(1)
