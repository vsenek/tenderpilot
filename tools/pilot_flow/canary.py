"""Known-defect canary: real tests and screenshots, fixture role replies, NO model calls."""
import argparse
from pathlib import Path
import sys

import autonomous as a
import session as s
import planning


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('job', type=Path)
    parser.add_argument('--planning', choices=planning.MODES, default='auto')
    args = parser.parse_args()
    job = args.job.resolve()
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
        if role == 'owner':
            answer['scope'] = 'localized_fix'
        if role!='owner':
            s.require(packet['data']['planning_route']==('spec-kit' if args.planning=='spec-kit' else 'direct'),
                      'wrong planning route in role packet')
            if args.planning=='spec-kit':
                s.require(packet['data']['spec_kit']['receipt']['requirements']==['FR-001'],
                          'missing traced requirements in spec route')
        if role == 'builder':
            answer['edits'] = [dict(file=path, before=bug, after=fixed)]
        return s.encode(answer)
    result = a.coordinate(job, mutated, check, ask, 'fixture', planning_mode=args.planning)
    selected = 'direct'
    if args.planning == 'spec-kit':
        selected = 'spec-kit'
        s.require(result['status']=='PAUSED_SPEC_KIT' and calls==['owner'],
                  'Spec Kit canary did not stop before planners')
        attempt=job/'attempt-1'
        folder=attempt/'spec-kit'
        folder.mkdir()
        # Synthetic artifacts specifically for the cash-unit fixture. They are
        # NOT output of a live Spec Kit/model invocation.
        docs={
            'spec.md':'# Cash canary\nFR-001: Compare monetary values in the same integer unit.\n',
            'plan.md':'# Cash canary plan\nRepair the known unit error and run the real regression.\n',
            'tasks.md':'# Cash canary tasks\n- [ ] T001 Correct the comparison.\n- [ ] T002 Run the existing tests.\n',
            'analysis.md':'# Synthetic analysis\nStatus: READY\nUnresolved critical/high: 0\nFR-001 -> T001, T002\n',
        }
        for name,value in docs.items():
            s.write(folder/name,value.encode())
        receipt,_=s.spec_bundle(attempt,a.load(attempt,'session.json'),a.load(attempt,'owner.json'))
        s.write(attempt/'spec-gate.json',s.encode(receipt))
        result=a.coordinate(job,mutated,check,ask,'fixture',planning_mode=args.planning)
    s.require(result['status'] == 'FIXTURE_REVIEWED' and result['planning_route']==selected, 'canary did not complete')
    s.require(calls == [role for stage in s.STAGES for role in stage if role != 'verify'], 'wrong role order')
    s.require('qa/cash.cjs' in (job/'attempt-1'/'session.json').read_text(), 'cash regression not detected')
    s.require((job/'candidate.patch').is_file(), 'missing candidate patch')
    s.require(s.read(s.ROOT,path) == source[path], 'working tree changed')
    print(f'Known cash-unit defect detected; {selected} route and fixture patch verified; 13 role exchanges simulated.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
