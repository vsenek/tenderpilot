from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from tempfile import TemporaryDirectory
import monitor


class MonitorTest(TestCase):
    def test_feed(self):
        now = datetime.now(timezone.utc)
        data = dict(at=now.isoformat(), rows=[{'id':'test'}])
        self.assertEqual(monitor.validate_feed(data,now),1)
        for seconds in (-301,1801):
            with self.assertRaises(ValueError):
                monitor.validate_feed(data,now+timedelta(seconds=seconds))
        with self.assertRaises(ValueError):
            monitor.validate_feed(dict(data,rows=[{}]),now)

    @patch('monitor.get',return_value=b'{"at":"2026-01-01T00:00:00Z","rows":[]}')
    @patch('monitor.validate_feed',return_value=0)
    @patch('feed.get_feed',return_value={'rows':[{}]})
    def test_empty_radar(self,*args):
        with self.assertRaisesRegex(ValueError,'empty radar'):
            monitor.radar()

    @patch('monitor.shutil.disk_usage')
    def test_storage(self,usage):
        usage.return_value.total=100
        usage.return_value.used=80
        with self.assertRaises(ValueError):
            monitor.storage('.',None,0)
        usage.return_value.used=20
        with TemporaryDirectory() as d:
            marker=Path(d)/'success'
            with self.assertRaises(ValueError):
                monitor.storage(d,marker,0)
            marker.touch()
            t=marker.stat().st_mtime
            monitor.storage(d,marker,t)
            with self.assertRaises(ValueError):
                monitor.storage(d,marker,t+26*3600+1)

    @patch('monitor.get',return_value=b'<html>unavailable</html>')
    def test_wrong_page(self,get):
        with self.assertRaises(ValueError):
            monitor.page(monitor.PAGES)
