import http.client
import shutil
import subprocess
import sys
import tempfile
import threading
import json
import unittest
from pathlib import Path
from dashboard.server import Handler, ThreadingHTTPServer


class HostTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.web=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        threading.Thread(target=cls.web.serve_forever,daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.web.shutdown()
        cls.web.server_close()

    def request(self,path,method='GET'):
        conn=http.client.HTTPConnection('127.0.0.1',self.web.server_port,timeout=3)
        try:
            conn.request(method,path)
            response=conn.getresponse()
            return response.status,response.headers,response.read()
        finally:
            conn.close()

    def test_host(self):
        status,headers,page=self.request('/')
        self.assertEqual(status,200)
        self.assertIn(b'Open review ZIP',page)
        self.assertNotIn(b'/*DATA*/',page)
        self.assertIn(b'id="manifest">null</script>',page)
        self.assertIn("connect-src 'none'",headers['Content-Security-Policy'])
        self.assertEqual(self.request('/','HEAD')[2],b'')

    def test_static_build_is_explicit_and_reproducible(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            shutil.copytree(root / 'dashboard', work / 'dashboard',
                            ignore=shutil.ignore_patterns('__pycache__'))
            page = work / 'public/index.html'
            subprocess.run([sys.executable, '-B', '-c',
                            'import dashboard.build_static'
                            ], cwd=work, check=True)
            self.assertFalse(page.exists())
            subprocess.run([sys.executable, '-B', '-m', 'dashboard.build_static'],
                           cwd=work, check=True)
            self.assertEqual(page.read_bytes(), (root / 'public/index.html').read_bytes())

    def test_health(self):
        import json
        cfg=json.loads(Path('vercel.json').read_text(encoding='utf8'))
        self.assertEqual(cfg['outputDirectory'],'public')
        self.assertEqual(Path('public/index.html').read_bytes(),self.request('/')[2])
        self.assertEqual(self.request('/health')[2],b'ok')

    def test_private_paths_unserved(self):
        for path in ['/outputs/','/data/raw/','/README.md','/.git/config','/dashboard.html']:
            self.assertEqual(self.request(path)[0],404)
        self.assertEqual(self.request('/','POST')[0],501)
