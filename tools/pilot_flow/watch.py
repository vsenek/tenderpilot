"""One scheduling tick: daily new audit, hourly resume of pending same-source work."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys

import autonomous as a
import run
import session as s
import planning

TERMINAL = {'AUTONOMOUS_REVIEWED','BLOCK_ATTEMPT_BUDGET','BLOCK_CALL_BUDGET','BLOCK_SCOPE'}


def choose(source,today,last,result):
    requested=source[:16]+'-'+today
    if last.get('source')!=source:
        return requested,None
    if result.get('status')=='AUTONOMOUS_REVIEWED' and result.get('patch'):
        if result.get('branch'):
            return last['job'],'REPAIR_READY'
        return last['job'],None  # resume local commit handoff
    if result.get('status') not in TERMINAL:
        return last['job'],None
    if last['job']==requested:
        return requested,'ALREADY_CHECKED'
    return requested,None


def main():
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('state',type=Path)
    parser.add_argument('--qa-image',required=True)
    parser.add_argument('--seccomp-profile',type=Path)
    parser.add_argument('--live',action='store_true')
    parser.add_argument('--planning',choices=planning.MODES,default='auto')
    args=parser.parse_args()
    s.require(args.live and not run.nested(os.environ), 'explicit standalone live authorization required')
    s.require(not args.state.is_symlink(),'unsafe state')
    state=args.state.resolve()
    s.require(not state.is_relative_to(s.ROOT),'state must be outside checkout')
    state.mkdir(mode=0o700,parents=True,exist_ok=True)
    s.require(not (state.stat().st_mode & 0o077),'state directory must be private')
    with a.lock(state):
        source=s.fingerprint(s.baseline())
        today=datetime.now(timezone.utc).date().isoformat()
        last_path=state/'current.json'
        last=a.load(state,'current.json') if last_path.exists() else {}
        result={}
        if last.get('source')==source:
            old=state/last['job']
            s.require(old.parent==state and not old.is_symlink(),'invalid job reference')
            result=a.load(old,'report.json') if (old/'report.json').exists() else {}
        requested,hold=choose(source,today,last,result)
        if hold:
            print(json.dumps(dict(status=hold,result=result.get('status'),source=source,
                                  branch=result.get('branch'),commit=result.get('commit'))))
            return 0
        a.atomic(last_path,dict(source=source,job=requested))
        cmd=[sys.executable,'-B',str(Path(a.__file__).resolve()),
                    str(state/requested),'--qa-image',args.qa_image,'--live','--planning',args.planning]
        if args.seccomp_profile:
            cmd.extend(['--seccomp-profile',str(args.seccomp_profile.resolve())])
        result=subprocess.run(cmd,cwd=s.ROOT)
        return result.returncode


if __name__=='__main__':
    try: sys.exit(main())
    except (OSError,ValueError,TypeError,KeyError,subprocess.SubprocessError) as exc:
        print('BLOCK',type(exc).__name__,file=sys.stderr)
        sys.exit(1)
