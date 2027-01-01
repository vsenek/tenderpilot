"""Orchestration tests only. Model responses and expensive evidence are mocked."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import autonomous as a
import session as s


class AutonomousTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.job = Path(tmp.name).resolve() / 'job'
        self.base = s.baseline()
        self.fixed = 'gap-Math.round(p.cash*100)'
        self.bug = 'gap-Math.round(p.cash)'
        self.mutant = {**self.base, s.UI[2]: self.base[s.UI[2]].replace(self.fixed.encode(), self.bug.encode(), 1)}
        self.calls = []
        self.fail_review_once = True

    def test_chromium_profile(self):
        src = self.job.parent / 'base.json'
        dst = self.job.parent / 'chromium.json'
        src.write_text('{"defaultAction":"SCMP_ACT_ERRNO","syscalls":[]}')
        with patch.object(a, 'PLAYWRIGHT_SECCOMP_SHA', s.digest(src.read_bytes())):
            a.chromium_profile(src, dst)
            expected = json.loads(src.read_text())
            expected['syscalls'].append(dict(names=['chroot'], action='SCMP_ACT_ALLOW'))
            self.assertEqual(json.loads(dst.read_text()), expected)
            src.write_text('{}')
            with self.assertRaises(ValueError):
                a.chromium_profile(src, dst)

    def fake_ask(self, job, role, packet):
        self.calls.append(role)
        answer = dict(packet=packet['packet'], status='PASS', note='Fixture only')
        if role == 'owner':
            answer['scope'] = 'review' if packet['data']['review_only'] else 'localized_fix'
        if role == 'builder':
            answer['edits'] = [] if packet['data']['review_only'] else [
                dict(file=s.UI[2], before=self.bug, after=self.fixed)]
        if role == 'reviewer' and self.fail_review_once:
            answer.update(status='BLOCK', note='Fixture reviewer requests retry')
            self.fail_review_once = False
        return s.encode(answer)

    def fake_check(self, files, out):
        return out, ('BLOCK_CHECKS', ['qa/cash.cjs']) if self.bug.encode() in files[s.UI[2]] else ('PASS', [])

    def fake_save(self, attempt, files, path):
        s.write(attempt/'verify.json', s.encode(dict(receipt='test fixture')))

    def test_fixture_retry_and_role_completion(self):
        with patch.object(a, 'save_verification', self.fake_save), patch.object(s, 'evidence', return_value={'fixture': True}):
            outcome = a.coordinate(self.job, self.mutant, self.fake_check, self.fake_ask, 'fixture')
        self.assertEqual(outcome['status'], 'FIXTURE_REVIEWED')
        self.assertEqual(outcome['attempts'], 2)
        self.assertEqual(self.calls.count('builder'), 2)
        self.assertEqual(self.calls[-3:], ['visual','prosecutor','judge'])
        self.assertIn(self.fixed, (self.job/'candidate.patch').read_text())
        self.assertIn(self.bug.encode(), self.mutant[s.UI[2]])
        self.assertFalse((self.job/'attempt-1'/'judge.json').exists())

    def test_quota_pause_then_resume_no_duplicate_owner(self):
        self.fail_review_once = False
        old_ask = self.fake_ask
        def ask(job, role, packet):
            if role == 'scout':
                raise ValueError('quota')
            return old_ask(job,role,packet)
        with patch.object(a,'save_verification',self.fake_save), patch.object(s,'evidence',return_value={}):
            self.assertEqual(a.coordinate(self.job,self.mutant,self.fake_check,ask,'fixture')['status'],'PAUSED_AGENT_UNAVAILABLE')
            self.assertEqual(a.coordinate(self.job,self.mutant,self.fake_check,old_ask,'fixture')['status'],'FIXTURE_REVIEWED')
        self.assertEqual(self.calls.count('owner'),1)
        with self.assertRaisesRegex(ValueError,'source or backend'):
            a.coordinate(self.job,self.base,self.fake_check,old_ask,'fixture')

    def test_no_fake_pass_on_infrastructure(self):
        result = a.coordinate(self.job,self.base,lambda f,o:(o,('BLOCK_ENVIRONMENT',['browser'])), self.fake_ask,'fixture')
        self.assertEqual(result['status'],'BLOCK_ENVIRONMENT')
        self.assertEqual(self.calls,[])
        self.assertFalse((self.job/'candidate.patch').exists())

    def test_unsafe_patch_never_reaches_verification(self):
        checks=[]
        def check(f,o):
            checks.append(o)
            return self.fake_check(f,o)
        def ask(job,role,packet):
            answer=json.loads(self.fake_ask(job,role,packet))
            if role=='builder':
                answer['edits']=[dict(file='server.py',before='a',after='b')]
            return s.encode(answer)
        result=a.coordinate(self.job,self.mutant,check,ask,'fixture',max_attempts=2)
        self.assertEqual(result['status'],'BLOCK_ATTEMPT_BUDGET')
        self.assertEqual(len(checks),1)
        self.assertFalse((self.job/'candidate.patch').exists())

    def test_budget_stops_even_when_cli_fails(self):
        with patch.object(a,'MAX_CALLS',2):
            def ask(*args): raise ValueError('quota')
            for _ in range(2):
                self.assertEqual(a.coordinate(self.job,self.mutant,self.fake_check,ask,'fixture')['status'],'PAUSED_AGENT_UNAVAILABLE')
            self.assertEqual(a.coordinate(self.job,self.mutant,self.fake_check,ask,'fixture')['status'],'BLOCK_CALL_BUDGET')

    def test_profile_requires_exact_verified_digest(self):
        profile=self.job.parent/'profile.json'
        profile.write_bytes(b'{}')
        with self.assertRaisesRegex(ValueError,'official Playwright'):
            a.profile_path(profile)
        with patch.object(a,'PLAYWRIGHT_SECCOMP_SHA',s.digest(b'{}')):
            self.assertEqual(a.profile_path(profile),profile.resolve())

    def test_no_live_cli_in_fixture(self):
        with patch.object(a.run,'ask') as actual:
            result = a.coordinate(self.job,self.base,lambda f,o:(o,('BLOCK_ENVIRONMENT',['browser'])),self.fake_ask,'fixture')
            actual.assert_not_called()
            self.assertNotEqual(result['status'],'AUTONOMOUS_REVIEWED')
