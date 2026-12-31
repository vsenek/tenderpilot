"""No model calls, no acceptance results generated."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import run
import session as s


class RunnerTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.job=Path(tmp.name).resolve()/'check'

    def test_nested_resume_without_cli(self):
        with patch.dict(os.environ, {'CODEX_THREAD_ID':'test'},clear=True), patch.object(run,'ask') as ask:
            self.assertEqual(run.run(self.job),2)
            packet=json.loads(s.read(self.job,'owner.packet'))
            self.assertEqual(packet['role'],'owner')
            self.assertFalse((self.job/'owner.json').exists())
            self.assertEqual(run.run(self.job),2)
            ask.assert_not_called()
            (self.job/'owner.packet').write_text('{}')
            with self.assertRaisesRegex(ValueError,'stale packet'):
                run.run(self.job)

    def test_direct_nested_invocation_denied(self):
        with patch.dict(os.environ,{'CODEX_CI':'1'},clear=True), patch.object(run.sp,'run') as proc:
            with self.assertRaisesRegex(ValueError,'session agents'):
                run.ask(self.job,'owner',{})
            proc.assert_not_called()

    def test_cli_failure_is_resumable(self):
        with patch.dict(os.environ,{},clear=True), patch.object(run,'ask',side_effect=ValueError('quota')):
            with self.assertRaisesRegex(ValueError,'quota'):
                run.run(self.job)
            self.assertFalse((self.job/'owner.json').exists())
            self.assertEqual(run.run(self.job,handoff=True),2)

    def test_unpaired_receipt_refused(self):
        with self.assertRaisesRegex(ValueError,'receipt'):
            run.run(self.job,ci=Path('unknown'))

    def test_cli_configuration(self):
        with patch.dict(os.environ,{'PRIVATE_ENV':'unused'},clear=True), patch.object(run.shutil,'which',return_value='codex'), patch.object(run.sp,'run') as cli:
            cli.return_value.returncode=1
            cli.return_value.stderr=b'Operation not permitted'
            with self.assertRaisesRegex(ValueError,'operation not permitted'):
                run.ask(self.job,'owner',{})
            args, kwargs=cli.call_args
            self.assertIn('read-only',args[0])
            self.assertIn('shell_tool',args[0])
            self.assertNotIn('PRIVATE_ENV',kwargs['env'])

    def test_denied_cli_switches_to_session_once(self):
        with patch.dict(os.environ,{},clear=True), patch.object(run,'ask',side_effect=ValueError('operation not permitted')) as ask:
            self.assertEqual(run.run(self.job),2)
            ask.assert_called_once()
            self.assertTrue((self.job/'owner.packet').exists())
            self.assertFalse((self.job/'owner.json').exists())
