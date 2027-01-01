"""Known-defect canary: real tests and screenshots, fixture role replies, NO model calls."""
import argparse
from pathlib import Path
import sys

import autonomous as a
import session as s


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('job', type=Path)
    job = parser.parse_args().job.resolve()
    s.require(not job.exists(), 'new canary directory required')
    source = s.baseline()
    fixed = 'gap-Math.round(p.cash*100)'
    bug = 'gap-Math.round(p.cash)'
    path = 'public/radar.js'
    s.require(source[path].count(fixed.encode()) == 1, 'canary no longer matches')
    mutated = dict(source)
    mutated[path] = source[path].replace(fixed.encode(), bug.encode())
    calls = []
    def check(files, out):
        # Only known test fixture/hardcoded mutation is executed here.
        s.check(files,out)
        return out, a.checks_result(files,out)
    def ask(attempt, role, packet):
        calls.append(role)
        answer = dict(packet=packet['packet'], status='PASS', note='Synthetic role reply for canary only')
        if role == 'builder':
            answer['edits'] = [dict(file=path, before=bug, after=fixed)]
        return s.encode(answer)
    result = a.coordinate(job, mutated, check, ask, 'fixture')
    s.require(result['status'] == 'FIXTURE_REVIEWED', 'canary did not complete')
    s.require(calls == [role for stage in s.STAGES for role in stage if role != 'verify'], 'wrong role order')
    s.require('qa/cash.cjs' in (job/'attempt-1'/'session.json').read_text(), 'cash regression not detected')
    s.require((job/'candidate.patch').is_file(), 'missing candidate patch')
    s.require(s.read(s.ROOT,path) == source[path], 'working tree changed')
    print('Known cash-unit defect detected; fixture patch verified; 13 role exchanges simulated.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
