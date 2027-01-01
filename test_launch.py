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
    def test_full_notice_scope(self):
        r=prepare({'text':'Estimated value excluding VAT: 1 450 000,00 EUR\nFramework agreement\nLot: LOT-0001\nEnglish into Bulgarian\n25,000 words\nPayment: 45 days\nLot: LOT-0002\nEnglish into Croatian\nLot: LOT-0003\nEnglish into Hungarian\nLot: LOT-0004\nEnglish into Romanian\nLot: LOT-0005\nEnglish into Slovenian'})
        self.assertEqual(set(r['directions']),{'EN-BG','EN-HR','EN-HU','EN-RO','EN-SL'})
        for key in ('budget','words','payment_days'):
            self.assertIsNone(r['fields'][key]['value'])
        self.assertIn('Multiple lots. Select the applicable lot and terms before pricing.',r['risks'])
        r=prepare({'text':'Framework agreement\nBudget EUR 100,000\n20,000 words per month'})
        self.assertIsNone(r['fields']['words']['value'])
        self.assertIsNone(r['fields']['budget']['value'])
    def test_exact_ted_receipt(self):
        lot1="5.1.  Lot: LOT-0001\nDeadline for requesting additional information: 01/01/2099 09:00:00 (UTC+00:00)\nDeadline for receipt of tenders: 13/01/2099 11:00:00 (UTC+00:00)"
        lot2="5.1.  Lot: LOT-0002\nDeadline for receipt of tenders: 13/01/2099 13:00:00 (UTC+02:00)"
        r=prepare({'text':lot1+'\n'+lot2})
        self.assertEqual(r['fields']['deadline']['value'],'2099-01-13T11:00:00Z')
        self.assertIn('receipt of tenders',r['fields']['deadline']['evidence'])
        for bad in (lot2.replace('13:00','14:00'),lot2.split('\n')[0],lot2.replace(' (UTC+02:00)',''),lot2.replace('13/01/2099','31/02/2099')):
            r=prepare({'text':lot1+'\n'+bad})
            self.assertIsNone(r['fields']['deadline']['value'])
        r=prepare({'text':lot1.replace('2099','2000')})
        self.assertEqual(r['decision'],'No bid')
    def test_cost(self):
        self.assertEqual(cost({'ms':500},600,'.30',30,'.20','.01'),'5.5050')
        with self.assertRaises(ValueError):cost({'ms':500},-1,0,1,1,1)
