"""Negative controls use synthetic fixtures in temporary directories."""
import tempfile
from pathlib import Path
import unittest
import session as s


class SessionTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.job = Path(temp.name).resolve()
        self.base = s.baseline()
        s.write(self.job / 'session.json', s.encode(dict(task='Inspect layout', review_only=True,
                                                        baseline=s.fingerprint(self.base))))

    def test_owner_block_and_drift(self):
        _, pending, _ = s.replay(self.job, self.base)
        self.assertEqual(list(pending), ['owner'])
        self.assertNotIn('ui', pending['owner']['data'])
        s.write(self.job / 'owner.json', s.encode(dict(packet=pending['owner']['packet'],
                                                       status='BLOCK', note='Missing criteria',scope='uncertain')))
        self.assertEqual(s.replay(self.job, self.base)[2], 'BLOCK owner')
        with self.assertRaises(ValueError):
            s.replay(self.job, {**self.base, s.UI[1]: b'changed'})

    def test_review_only_stops_before_visual(self):
        for stage in s.STAGES[:4]:
            _, pending, _ = s.replay(self.job, self.base)
            self.assertEqual(tuple(pending), stage)
            for role, p in pending.items():
                answer = dict(packet=p['packet'], status='PASS', note='Synthetic unit fixture')
                if role == 'owner':
                    answer['scope'] = 'review'
                if role == 'builder':
                    answer['edits'] = []
                    s.copy_files(self.base, self.job / 'candidate')
                s.write(self.job / (role + '.json'), s.encode(answer))
        self.assertEqual(list(s.replay(self.job, self.base)[1]), ['verify'])
        raw = s.encode(dict(source=s.fingerprint(self.base), tests=dict.fromkeys(s.CHECKS, 'PASS'), screens={}))
        s.write(self.job / 'checks.json', raw)
        with self.assertRaisesRegex(ValueError, '20 screenshots'):
            s.evidence(self.base, self.job, s.digest(raw))
        with self.assertRaisesRegex(ValueError, 'receipt'):
            s.evidence(self.base, self.job, 'wrong')
        (self.job / 'candidate' / s.UI[0]).write_text('drift')
        with self.assertRaisesRegex(ValueError, 'modified'):
            s.replay(self.job, self.base)

    def test_filter(self):
        for value in ('password=example', 'https://example.invalid', 'x@example.invalid'):
            with self.assertRaises(ValueError):
                s.safe(value)
        with self.assertRaises(ValueError):
            s.build(self.base, [], False)
        with self.assertRaises(ValueError):
            s.build(self.base, [{}], True)
        with self.assertRaises(ValueError):
            s.apply(self.base, [dict(file='../test', before='a', after='b')])
