"""Real local Git plumbing and scheduling selection; no external credentials or model calls."""
import pathlib
import tempfile
import unittest

import handoff as h
import watch as w


class HandoffTest(unittest.TestCase):
    def test_isolated_git_branch_and_idempotence(self):
        with tempfile.TemporaryDirectory() as d:
            repo=pathlib.Path(d)
            h.git(repo,'init','-b','main')
            (repo/'public').mkdir()
            (repo/'public/radar.js').write_bytes(b'old')
            (repo/'server.py').write_bytes(b'backend')
            h.git(repo,'add','.')
            h.git(repo,'commit','-m','fixture')
            parent=h.head(repo)
            base={'public/radar.js':b'old','server.py':b'backend'}
            candidate={**base,'public/radar.js':b'new'}
            branch=h.publish_local(repo,parent,base,candidate)
            self.assertEqual(branch,h.publish_local(repo,parent,base,candidate))
            self.assertEqual(h.head(repo),parent)
            self.assertEqual(h.text(repo,'branch','--show-current'),'main')
            self.assertEqual((repo/'public/radar.js').read_bytes(),b'old')
            self.assertEqual(h.git(repo,'show',branch['commit']+':public/radar.js').stdout,b'new')
            self.assertEqual(h.git(repo,'show',branch['commit']+':server.py').stdout,b'backend')
            with self.assertRaisesRegex(ValueError,'scope'):
                h.publish_local(repo,parent,base,{**base,'server.py':b'new'})
            (repo/'public/radar.js').write_bytes(b'dirty')
            with self.assertRaisesRegex(ValueError,'checkout changed'):
                h.publish_local(repo,parent,base,candidate)

    def test_watch_resume_daily_and_hold(self):
        source='a'*64; old='a'*16+'-2027-01-01'; today='2027-01-02'
        last=dict(source=source,job=old)
        self.assertEqual(w.choose(source,today,last,{'status':'PAUSED_AGENT_UNAVAILABLE'}),(old,None))
        self.assertEqual(w.choose(source,today,last,{'status':'AUTONOMOUS_REVIEWED','patch':True}),(old,None))
        self.assertEqual(w.choose(source,today,last,{'status':'AUTONOMOUS_REVIEWED','patch':True,'branch':'agent/x'}),(old,'REPAIR_READY'))
        self.assertEqual(w.choose(source,today,last,{'status':'AUTONOMOUS_REVIEWED','patch':False}),(source[:16]+'-'+today,None))
        self.assertEqual(w.choose('b'*64,today,last,{}),('b'*16+'-'+today,None))
