"""Write a verified candidate into a new local git branch, never checkout/merge/push."""
import os
from pathlib import Path
import re
import subprocess
import tempfile

import session as s

SHA = re.compile(r'[a-f0-9]{40}\Z')


def git(repo, *args, data=None, extra_env=None, check=True):
    env = {k: os.environ[k] for k in ('PATH','HOME','LANG','TMPDIR') if k in os.environ}
    env.update(GIT_CONFIG_NOSYSTEM='1', GIT_TERMINAL_PROMPT='0',
               GIT_AUTHOR_NAME='TenderPilot QA', GIT_AUTHOR_EMAIL='tenderpilot-qa@localhost',
               GIT_COMMITTER_NAME='TenderPilot QA', GIT_COMMITTER_EMAIL='tenderpilot-qa@localhost')
    env.update(extra_env or {})
    return subprocess.run(['git','-c','core.hooksPath=/dev/null','-c','commit.gpgsign=false','-c','core.fsmonitor=false',*args],
                          cwd=repo, input=data, capture_output=True, check=check, timeout=20, env=env)


def text(repo, *args, **kw):
    return git(repo,*args,**kw).stdout.decode().strip()


def head(repo):
    rev=text(repo,'rev-parse','HEAD')
    s.require(bool(SHA.fullmatch(rev)),'unsupported commit hash')
    return rev


def clean(repo):
    return not git(repo,'status','--porcelain','--untracked-files=no').stdout.strip()


def publish_local(repo, parent, base, candidate):
    """Trusted caller has validated role receipts and candidate test evidence beforehand."""
    s.require(head(repo)==parent and clean(repo),'checkout changed; handoff blocked')
    s.require(base.keys()==candidate.keys(),'file set changed')
    changed={f for f in base if base[f]!=candidate[f]}
    s.require(changed and changed.issubset(s.UI),'invalid repair scope')
    for f in changed:
        s.require(git(repo,'show',parent+':'+f).stdout==base[f],'parent source differs')
        s.require(git(repo,'ls-tree',parent,f).stdout.startswith(b'100644 blob '),'unexpected file mode')
    branch='agent/repair-'+parent[:12]+'-'+s.fingerprint(candidate)[:16]
    ref='refs/heads/'+branch
    with tempfile.TemporaryDirectory() as tmp:
        index={'GIT_INDEX_FILE':str(Path(tmp)/'index')}
        git(repo,'read-tree',parent,extra_env=index)
        for f in sorted(changed):
            blob=text(repo,'hash-object','-w','--stdin',data=candidate[f])
            git(repo,'update-index','--cacheinfo','100644,'+blob+','+f,extra_env=index)
        tree=text(repo,'write-tree',extra_env=index)
    actual=set(text(repo,'diff','--name-only',parent,tree,'--').splitlines())
    s.require(actual==changed,'unexpected files in handoff')
    for f in changed:
        s.require(git(repo,'show',tree+':'+f).stdout==candidate[f],'candidate bytes differ')
    # A previous interrupted run may have created exactly this branch. Reuse only the same tree and parent.
    existing=git(repo,'rev-parse','--verify','--quiet',ref,check=False)
    if existing.returncode==0:
        commit=existing.stdout.decode().strip()
        s.require(text(repo,'rev-parse',commit+'^{tree}')==tree
                  and text(repo,'rev-list','--parents','-n','1',commit)==commit+' '+parent,
                  'repair ref already exists with different contents')
    else:
        s.require(existing.returncode==1,'cannot inspect repair ref')
        commit=text(repo,'commit-tree',tree,'-p',parent,'-m','TenderPilot: verified isolated UI repair')
        # Compare-and-create. Never force or rewrite an existing branch.
        git(repo,'update-ref',ref,commit,'0'*40)
    s.require(head(repo)==parent and clean(repo),'checkout changed during handoff')
    return dict(branch=branch,commit=commit,parent=parent,changed=sorted(changed))
