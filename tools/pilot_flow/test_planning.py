"""Both planning branches, including the actual CLI gate and fail-closed resume."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import autonomous as a
import canary
import planning as p
import run
import session as s

DOCS = {
    'spec.md': '# Specification\nFR-001: Show the requested field.\nFR-002: Preserve prior behavior.\n',
    'plan.md': '# Plan\nReuse existing components and verify the accepted behavior.\n',
    'tasks.md': '# Tasks\n- [ ] T001 Implement FR-001\n- [ ] T002 Test FR-002\n',
    'analysis.md': '# Analysis\nStatus: READY\nUnresolved critical/high: 0\nFR-001 -> T001\nFR-002 -> T002\n',
}


def stage_docs(job, docs=None):
    folder = job/'spec-kit'
    folder.mkdir()
    for name, value in (DOCS if docs is None else docs).items():
        s.write(folder/name, value.encode())
    return folder


def cli(*args, stdin=None):
    with patch('sys.argv', ['session.py', *map(str,args)]), patch('sys.stdin', io.StringIO(stdin or '')), contextlib.redirect_stdout(io.StringIO()):
        return s.main()


class PlanningTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.job = Path(tmp.name).resolve()/'job'
        self.base = s.baseline()

    def owner(self, scope, mode='auto', review=True):
        self.assertEqual(cli('init', self.job, 'Synthetic task', *(['--review-only'] if review else []),
                             '--planning', mode), 0)
        packet = s.replay(self.job, self.base)[1]['owner']
        answer = dict(packet=packet['packet'], status='PASS', note='Synthetic criteria', scope=scope)
        return cli('submit', self.job, 'owner', stdin=json.dumps(answer))

    def test_route_matrix(self):
        for scope in p.SCOPES:
            expected = 'direct' if scope in ('review','localized_fix') else 'spec-kit'
            self.assertEqual(p.route(scope,'auto',True), expected)
            self.assertEqual(p.route(scope,'spec-kit',True),'spec-kit')
        with self.assertRaises(ValueError):
            p.route('review','auto',False)
        with self.assertRaises(ValueError):
            p.route('made-up')

    def test_official_skill_pin_rejects_modified_file(self):
        root=self.job.parent/'untrusted-install'
        for name in p.SKILLS:
            source=s.ROOT/'.agents'/'skills'/name/'SKILL.md'
            target=root/'.agents'/'skills'/name/'SKILL.md'
            target.parent.mkdir(parents=True)
            target.write_bytes(source.read_bytes())
        self.assertEqual(p.verify_install(root),p.SKILL_HASHES)
        (root/'.agents'/'skills'/p.SKILLS[0]/'SKILL.md').write_text('changed')
        with self.assertRaisesRegex(ValueError,'pinned Spec Kit skill changed'):
            p.verify_install(root)

    def test_direct_does_not_require_spec_or_change_role_order(self):
        self.assertEqual(self.owner('localized_fix'),0)
        _, pending, state = s.replay(self.job,self.base)
        self.assertEqual(state,'PENDING')
        self.assertEqual(tuple(pending),s.STAGES[1])
        self.assertEqual(pending['scout']['data']['planning_route'],'direct')
        self.assertNotIn('spec_kit',pending['scout']['data'])
        self.assertFalse((self.job/'spec-kit').exists())
        with self.assertRaisesRegex(ValueError,'not pending'):
            cli('spec',self.job)

    def test_large_feature_gate_blocks_and_resumes_with_pinned_artifacts(self):
        self.assertEqual(self.owner('new_feature'),2)
        self.assertEqual(s.replay(self.job,self.base)[2],'SPEC_KIT_HANDOFF')
        with self.assertRaisesRegex(ValueError,'role unavailable'):
            cli('next',self.job,'scout')
        with self.assertRaisesRegex(ValueError,'Spec Kit folder'):
            cli('spec',self.job)
        folder=stage_docs(self.job)
        self.assertEqual(cli('spec',self.job),0)
        _, pending, state = s.replay(self.job,self.base)
        self.assertEqual(state,'PENDING')
        self.assertEqual(tuple(pending),s.STAGES[1])
        for packet in pending.values():
            self.assertEqual(packet['data']['planning_route'],'spec-kit')
            self.assertEqual(packet['data']['spec_kit']['version'],p.VERSION)
            self.assertEqual(packet['data']['spec_kit']['documents'],DOCS)
        self.assertEqual(json.loads(s.read(self.job,'spec-gate.json'))['requirements'],['FR-001','FR-002'])
        (folder/'plan.md').write_text('# unrelated plan')
        with self.assertRaisesRegex(ValueError,'artifacts or task changed'):
            s.replay(self.job,self.base)

    def test_explicit_spec_kit_override_cannot_be_bypassed_by_owner(self):
        self.assertEqual(self.owner('review','spec-kit'),2)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(run.run(self.job,handoff=True),2)
        self.assertFalse((self.job/'scout.packet').exists())

    def test_unresolved_incomplete_or_private_documents_rejected(self):
        self.assertEqual(self.owner('uncertain'),2)
        folder=stage_docs(self.job)
        analysis=folder/'analysis.md'
        analysis.write_text(DOCS['analysis.md'].replace('0','1',1))
        with self.assertRaisesRegex(ValueError,'critical/high'):
            cli('spec',self.job)
        analysis.write_text(DOCS['analysis.md'].replace('FR-002 -> T002','FR-002 -> T999'))
        with self.assertRaisesRegex(ValueError,'unmapped'):
            cli('spec',self.job)
        analysis.write_text(DOCS['analysis.md'])
        (folder/'spec.md').write_text(DOCS['spec.md']+'\n[NEEDS CLARIFICATION: unknown]')
        with self.assertRaisesRegex(ValueError,'unresolved'):
            cli('spec',self.job)
        (folder/'spec.md').write_text(DOCS['spec.md']+'\nuser@example.invalid')
        with self.assertRaisesRegex(ValueError,'sensitive'):
            cli('spec',self.job)
        self.assertFalse((self.job/'spec-gate.json').exists())
        self.assertEqual(s.replay(self.job,self.base)[2],'SPEC_KIT_HANDOFF')

    def test_premature_role_injection_rejected(self):
        self.assertEqual(self.owner('cross_component'),2)
        s.write(self.job/'builder.json',b'{}')
        with self.assertRaisesRegex(ValueError,'before Spec Kit gate'):
            s.replay(self.job,self.base)

    def test_direct_planner_can_only_escalate_to_spec_kit(self):
        calls=[]
        def ask(job,role,packet):
            calls.append(role)
            answer=dict(packet=packet['packet'],status='PASS',note='Synthetic scope fixture')
            if role=='owner':
                answer['scope']='localized_fix'
            if role=='scout':
                answer.update(status='BLOCK',note='SPEC_KIT_REQUIRED because the scope crosses components')
            return s.encode(answer)
        result=a.coordinate(self.job,self.base,lambda f,o:(o,('PASS',[])),ask,'fixture')
        self.assertEqual(result['status'],'PAUSED_SPEC_KIT')
        self.assertEqual(result['attempt'],2)
        self.assertEqual(calls,['owner','scout','owner'])
        config=json.loads(s.read(self.job/'attempt-2','session.json'))
        self.assertEqual(config['planning'],'spec-kit')

    def test_canary_entrypoint_on_both_routes(self):
        def fake_checks(files,out):
            return ('BLOCK_CHECKS',['qa/cash.cjs']) if b'gap-Math.round(p.cash)' in files[s.UI[2]] else ('PASS',[])
        def save(attempt,files,path):
            s.write(attempt/'verify.json',s.encode(dict(receipt='test fixture')))
        with patch.object(s,'check'),patch.object(a,'checks_result',side_effect=fake_checks), \
                patch.object(a,'save_verification',save),patch.object(s,'evidence',return_value={}):
            for mode in p.MODES:
                target=self.job.parent/('canary-'+mode)
                with patch('sys.argv',['canary.py',str(target),'--planning',mode]), contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(canary.main(),0)
                report=json.loads(s.read(target,'report.json'))
                self.assertEqual(report['planning_route'],'direct' if mode=='auto' else 'spec-kit')
                self.assertEqual(report['calls'],13)

    def test_autonomous_pause_then_resume_same_owner_no_added_role(self):
        calls=[]
        def ask(job,role,packet):
            calls.append(role)
            answer=dict(packet=packet['packet'],status='PASS',note='Synthetic planning fixture')
            if role=='owner':
                answer['scope']='new_feature'
            else:
                self.assertEqual(packet['data']['planning_route'],'spec-kit')
                self.assertEqual(packet['data']['spec_kit']['documents']['spec.md'],DOCS['spec.md'])
            if role=='builder':
                answer['edits']=[]
            return s.encode(answer)
        def check(files,out): return out,('PASS',[])
        def save(attempt,files,path):
            s.write(attempt/'verify.json',s.encode(dict(receipt='test fixture')))
        with patch.object(a,'save_verification',save),patch.object(s,'evidence',return_value={}):
            first=a.coordinate(self.job,self.base,check,ask,'fixture')
            self.assertEqual(first['status'],'PAUSED_SPEC_KIT')
            self.assertEqual(calls,['owner'])
            self.assertEqual(a.coordinate(self.job,self.base,check,ask,'fixture')['status'],'PAUSED_SPEC_KIT')
            self.assertEqual(calls,['owner'])
            stage_docs(self.job/'attempt-1')
            self.assertEqual(cli('spec',self.job/'attempt-1'),0)
            final=a.coordinate(self.job,self.base,check,ask,'fixture')
            self.assertEqual(final['status'],'FIXTURE_REVIEWED')
            self.assertEqual(final['planning_route'],'spec-kit')
            self.assertEqual(calls,[role for stage in s.STAGES for role in stage if role!='verify'])
