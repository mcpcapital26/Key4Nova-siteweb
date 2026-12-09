"""Synthetic transport and safe build failure tests; no service credentials/network."""
from io import BytesIO
import json, os, runpy, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError
from website_api import configuration, fetch_jobs

ROOT=Path(__file__).resolve().parents[1]
class Response(BytesIO):
    status=200
    def __init__(self,body,total):super().__init__(json.dumps(body).encode());self.headers={'X-Total-Count':str(total)}

class TransportTests(unittest.TestCase):
    def test_explicit_config_no_credentials_or_non_tls_hosts(self):
        self.assertEqual(configuration({})['mode'],'supabase')
        self.assertEqual(configuration({'WEBSITE_API_MODE':'crm','CRM_WEBSITE_API_BASE':'http://127.0.0.1:9000/api/public'})['mode'],'crm')
        for value in ['', 'http://customer.example/api/public','https://user:password@customer.example/api/public','https://customer.example/api/public?key=secret']:
            with self.assertRaises(ValueError):configuration({'WEBSITE_API_MODE':'crm','CRM_WEBSITE_API_BASE':value})
        with self.assertRaises(ValueError):configuration({'WEBSITE_API_MODE':'guess'})
    def test_complete_pagination_and_no_browser_or_app_credentials(self):
        requests=[]
        def opener(request,**kw):
            requests.append(request)
            start=0 if len(requests)==1 else 200
            return Response([{'id':i,'title':'Synthetic vacancy'} for i in range(start+1,min(start+200,203)+1)],203)
        rows=fetch_jobs(ROOT,{'mode':'crm','base':'https://crm.example/api/public'},opener)
        self.assertEqual(len(rows),203);self.assertEqual(len(requests),2)
        self.assertIn('offset=200',requests[1].full_url)
        self.assertTrue(all(not r.has_header('Authorization') and not r.has_header('Apikey') for r in requests))
    def test_empty_and_failure_no_legacy_fallback(self):
        config={'mode':'crm','base':'https://crm.example/api/public'}
        self.assertEqual(fetch_jobs(ROOT,config,lambda *a,**k:Response([],0)),[])
        requests=[]
        def fail(request,**kwargs):requests.append(request.full_url);raise URLError('synthetic unavailable')
        with self.assertRaises(URLError):fetch_jobs(ROOT,config,fail)
        self.assertEqual(requests,['https://crm.example/api/public/job-offers?limit=200&offset=0'])
    def test_truncation_count_drift_duplicates_invalid_projection(self):
        config={'mode':'crm','base':'https://crm.example/api/public'}
        for pages in [[Response([],1)],[Response([{'id':1,'title':'Synthetic'}],2),Response([],2)],[Response([{'id':1,'title':'Synthetic'}],2),Response([{'id':1,'title':'Synthetic'}],2)],[Response([{'id':1,'title':'Synthetic'}],2),Response([{'id':2,'title':'Synthetic'}],3)],[Response([{'id':1}],1)]]:
            with self.assertRaises(ValueError):fetch_jobs(ROOT,config,lambda *a,**k:pages.pop(0))
    def test_builder_preserves_owned_output_on_feed_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'owned';out.mkdir();(out/'.key4nova-build').touch();(out/'existing.txt').write_text('existing synthetic build')
            with patch.dict(os.environ,{'WEBSITE_API_MODE':'crm','CRM_WEBSITE_API_BASE':'https://crm.example/api/public'}),patch.object(sys,'argv',['build_pages.py',str(out)]),patch('website_api.fetch_jobs',side_effect=ValueError('synthetic feed failure')),patch('time.sleep'):
                with self.assertRaises(ValueError):runpy.run_path(str(ROOT/'scripts/build_pages.py'),run_name='__main__')
            self.assertEqual((out/'existing.txt').read_text(),'existing synthetic build')
if __name__=='__main__':unittest.main()
