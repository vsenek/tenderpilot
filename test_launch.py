import json,unittest
from pathlib import Path
from commercial import cost
from server import prepare

class RealNotices(unittest.TestCase):
    def test_notices(self):
        rows=json.loads(Path('qa/ungm.json').read_text())
        self.assertEqual(len(set(x['url'] for x in rows)),20)
        for row in rows:
            with self.subTest(url=row['url']):
                r=prepare({'text':row['text']})
                self.assertEqual(r['fields']['deadline']['value'],row['date'])
                self.assertEqual(set(r['directions']),set(row['pairs'].split()))
                self.assertEqual(int(r['fields']['words']['value'] or 0) or None,row['words'])
                self.assertIsNone(r['fields']['budget']['value'])
    def test_multiple_files(self):
        r=prepare({'attachments':[{'text':'English to Russian\nEligibility: ISO 17100\nBudget EUR 5,000'},{'text':'15000 words\nSupplier must provide references'}]})
        self.assertIn('EN-RU',r['directions'])
        self.assertEqual(r['fields']['budget']['documents'],[1])
        self.assertEqual(r['fields']['words']['documents'],[2])
        self.assertEqual([x['document'] for x in r['conditions']],[1,2])
        self.assertEqual(r['usage']['files'],2)
    def test_cost(self):
        self.assertEqual(cost({'ms':500},600,'.30',30,'.20','.01'),'5.5050')
        with self.assertRaises(ValueError):cost({'ms':500},-1,0,1,1,1)
