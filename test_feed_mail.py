import unittest, tempfile
from pathlib import Path
from unittest.mock import patch
from datetime import datetime, timezone
from feed import DATE,TIME,cutoff,collect
from outreach_preview import preview

class FeedMail(unittest.TestCase):
    def test_deadlines(self):
        row={DATE:["2027-01-03+01:00"],TIME:["09:59:00+01:00"],"identifier-lot":["A"]}
        self.assertEqual(cutoff(row)["day"],"2027-01-03T08:59:00.000Z")
        for value in [{DATE:["2027-02-31"]},{TIME:["10:00"]},{TIME:["10:00Z"]},{"identifier-lot":["A","B"]},{TIME:[]}]:
            self.assertTrue(cutoff({**row,**value})["deadlineUnverified"])
    def test_pagination(self):
        def read(p,*_):
            return {"notices":[{"publication-number":str(i)+"-2026"} for i in (range(100) if p==1 else [99,100])]}
        self.assertEqual(len(collect(datetime.now(timezone.utc),read)['rows']),101)
    def test_bad_record(self):
        with self.assertRaises(OSError):
            collect(datetime.now(timezone.utc),lambda *_:{"notices":[{}]})
    @patch('socket.socket',side_effect=AssertionError('network forbidden'))
    def test_no_send(self,_):
        with tempfile.TemporaryDirectory() as d:
            output=Path(d)/'mail'
            self.assertEqual(preview(output),dict(preview=2,duplicate=1,suppressed=1,no_permission=1,invalid=1,sent=0))
            self.assertEqual(len(list(output.glob('*.eml'))),2)
            self.assertEqual(preview(Path(d)/'guard',[('someone@example.com','en',True)])['preview'],0)
