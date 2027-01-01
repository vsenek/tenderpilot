"""Actual offline container check, no CLI or model calls."""
import argparse
import os
from pathlib import Path
import sys
import autonomous as a
import session as s

if __name__=='__main__':
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('--qa-image',required=True)
    parser.add_argument('--seccomp-profile',type=Path,required=True)
    args=parser.parse_args()
    base=s.baseline()
    path,(status,failed)=a.docker_check(args.qa_image,base,args.out.resolve(),args.seccomp_profile)
    print('Isolated QA container:',status,failed,flush=True)
    s.require(status=='PASS','isolated QA container blocked')
    s.evidence(base,path,s.digest(s.read(path,'checks.json')))
    sys.exit(0)
