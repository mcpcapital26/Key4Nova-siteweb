"""Behavioral checks for job expiry, safe HTML and language-specific SEO generation."""
import copy, json, tempfile, unittest, subprocess, sys
from pathlib import Path
from datetime import datetime, timezone
from bs4 import BeautifulSoup
from seo import ROOT, enrich, generate_jobs, job_schema, job_route, is_active, markdown_html, localize_location

class JobSEOTests(unittest.TestCase):
    def setUp(self):
        self.job={'id':97,'title':'Supply Chain Manager','location':'Limbourg','sector':'Pharma',
                  'published_at':'2026-10-28T14:51:32+00:00','text_nl':'Regio: Limburg, België\nEen echte vacature.','text_fr':None,'text_en':None,'contract_type':None}
        self.temp=tempfile.TemporaryDirectory();self.out=Path(self.temp.name)
        for folder in ['offres','en/careers','nl/vacatures']:
            (self.out/folder).mkdir(parents=True);(self.out/folder/'index.html').write_text((ROOT/folder/'index.html').read_text())
    def tearDown(self):self.temp.cleanup()
    def test_only_actual_languages(self):
        routes=generate_jobs(self.out,[self.job]);self.assertEqual(routes,['/nl/vacatures/97/'])
        html=(self.out/'nl/vacatures/97/index.html').read_text();s=BeautifulSoup(html,'html.parser')
        self.assertEqual(s.h1.get_text(),self.job['title'])
        self.assertIn('Een echte vacature.',s.main.get_text())
        self.assertEqual({a['hreflang'] for a in s.select('link[hreflang]')},{'nl','x-default'})
        self.assertEqual(s.select_one('[data-apply-job]')['data-apply-job'],'97')
        self.assertIn('mailto:',s.select_one('[data-apply]')['href'])
    def test_expired_jobs_excluded_everywhere(self):
        self.job['expires_at']='2000-01-01T00:00:00Z'
        self.assertEqual(generate_jobs(self.out,[self.job]),[])
        self.assertEqual(json.loads((self.out/'job-pages.json').read_text()),{})
        self.assertFalse((self.out/'nl/vacatures/97/index.html').exists())
        self.assertNotIn('data-job-card', (self.out/'nl/vacatures/index.html').read_text())
    def test_exact_expiry_boundary(self):
        self.job['valid_through']='2026-11-04T12:00:00Z'
        self.assertFalse(is_active(self.job,datetime(2026,11,4,12,tzinfo=timezone.utc)))
        self.assertTrue(is_active(self.job,datetime(2026,11,4,11,tzinfo=timezone.utc)))
    def test_missing_country_omits_invalid_markup(self):
        self.job['text_nl']='Vacature in Limburg.'
        generate_jobs(self.out,[self.job]);s=BeautifulSoup((self.out/'nl/vacatures/97/index.html').read_text(),'html.parser')
        self.assertIsNone(s.select_one('#job-posting'));self.assertIsNotNone(s.select_one('[data-apply]'))
    def test_no_fabricated_optional_fields(self):
        schema=job_schema(self.job,'nl','<p>Regio: Limburg, België</p>')
        for key in ['validThrough','employmentType','baseSalary','directApply']:self.assertNotIn(key,schema)
        self.assertEqual(schema['hiringOrganization']['name'],'confidential')
        self.assertEqual(schema['jobLocation']['address']['addressCountry'],'BE')
    def test_html_and_json_injection(self):
        self.job['title']='Manager <script>alert(1)</script>'
        self.job['text_nl']='België\n</script><script>alert(2)</script>'
        generate_jobs(self.out,[self.job]);html=(self.out/'nl/vacatures/97/index.html').read_text()
        self.assertNotIn('<script>alert(',html)
        s=BeautifulSoup(html,'html.parser');data=json.loads(s.select_one('#job-posting').string)
        self.assertEqual(data['title'],self.job['title'])
    def test_reject_unsafe_identifiers(self):
        for value in ['../private','../../','a/b','<script>']:
            self.job['id']=value
            with self.assertRaises(ValueError):job_route(self.job,'nl')
    def test_invalid_feed_fails(self):
        for invalid in [None,{},[{'id':1}]]:
            with self.assertRaises(ValueError):generate_jobs(self.out,invalid)
    def test_real_translations_have_reciprocal_links(self):
        self.job['text_fr']='Poste en Belgique.'
        self.assertEqual(len(generate_jobs(self.out,[self.job])),2)
        s=BeautifulSoup((self.out/'offres/97/index.html').read_text(),'html.parser')
        self.assertEqual({a['hreflang'] for a in s.select('link[hreflang]')},{'fr','nl','x-default'})
    def test_language_selector_uses_job_versions(self):
        self.job['text_fr']='Poste en Belgique.'
        generate_jobs(self.out,[self.job])
        soup=BeautifulSoup((self.out/'offres/97/index.html').read_text(),'html.parser')
        links={a['hreflang']:a['href'] for a in soup.select('.language-options a[hreflang]')}
        self.assertEqual(links,{'fr':'/offres/97/','en':'/en/careers/','nl':'/nl/vacatures/97/'})
    def test_localization_and_employment_type(self):
        self.job['location']='Bruxelles';self.job['contract_type']='Full-time'
        self.assertEqual(localize_location('Wallonië','en'),'Wallonia')
        self.assertEqual(localize_location('Limbourg','nl'),'Limburg')
        self.assertEqual(localize_location('Unknown','fr'),'Unknown')
        schema=job_schema(self.job,'nl','<p>Text</p>')
        self.assertEqual(schema['jobLocation']['address']['addressRegion'],'Brussel')
        self.assertEqual(schema['employmentType'],'FULL_TIME')
        self.job['contract_type']='CDI'
        self.assertNotIn('employmentType',job_schema(self.job,'nl','<p>Text</p>'))

    def test_gtm_generation_idempotent(self):
        html=(ROOT/'index.html').read_text();once=enrich(html,'/');twice=enrich(once,'/')
        self.assertEqual(once,twice)
        self.assertEqual(once.count('<!-- Google Tag Manager -->'),1)
        self.assertEqual(once.count('rel="canonical"'),1)
    def test_source_text_escaped(self):
        self.assertEqual(BeautifulSoup(markdown_html('Hello <script>test</script>'),'html.parser').get_text(),'Hello <script>test</script>')

class MigrationTests(unittest.TestCase):
    def test_redirects_have_existing_destinations_and_no_loops(self):
        import re
        config=(ROOT/'scripts/seo/redirects.nginx.conf').read_text()
        maps=config.split('map $uri $key4nova_legacy_fragment')[0]
        pairs=re.findall(r'"([^\"]+)" "https://www.key4nova.com([^\"]+)";',maps)
        self.assertGreater(len(pairs),100)
        mapping=dict(pairs);self.assertEqual(len(mapping),len(pairs))
        for source,target in pairs:
            self.assertNotEqual(source,target)
            self.assertTrue((ROOT/target.strip('/')/'index.html').is_file(),target)
            self.assertNotIn(target,mapping,'Redirect chain: '+source)
        for source in ['/terms','/fr/terms','/nl/terms','/jobs/kej00055']:
            self.assertNotIn(source,mapping)
        self.assertEqual(mapping['/blue-collars'],'/en/companies/')
    def test_built_redirects_and_sitemap_closure(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp); feed=tmp/'jobs.json';out=tmp/'out'
            job={'id':701,'title':'Example','location':'Brussels','country_code':'BE',
                 'published_at':'2026-01-01T00:00:00Z','text_fr':'Belgique',
                 'text_en':'Belgium','text_nl':'België'}
            feed.write_text(json.dumps([job]))
            command=[sys.executable,str(ROOT/'scripts/build_pages.py'),str(out),'--jobs-file',str(feed)]
            subprocess.run(command,check=True,capture_output=True)
            xml=(out/'sitemap-content.xml').read_text()
            self.assertIn('/offres/701/',xml)
            for source,target in [('services','/en/companies/'),('jobs','/en/careers/'),('about','/en/about/'),('nl/services','/nl/bedrijven/'),('fr','/'),('fr/jobs','/offres/'),('nl/jobs','/nl/vacatures/')]:
                soup=BeautifulSoup((out/source/'index.html').read_text(),'html.parser')
                self.assertIn('0; url=',soup.find('meta',attrs={'http-equiv':'refresh'})['content'])
                self.assertTrue(soup.find('link',rel='canonical')['href'].endswith(target))
                self.assertIsNotNone(soup.find('a',href=True))
                self.assertNotIn('key4nova.com/'+source+'/',xml)
            self.assertFalse((out/'terms/index.html').exists())
            job['expires_at']='2000-01-01T00:00:00Z';feed.write_text(json.dumps([job]))
            subprocess.run(command,check=True,capture_output=True)
            self.assertNotIn('/offres/701/',(out/'sitemap-content.xml').read_text())
            self.assertFalse((out/'offres/701/index.html').exists())
            self.assertIn('sitemap-content.xml',(out/'robots.txt').read_text())

    def test_all_article_text_is_preserved(self):
        import re
        from seo import article_route
        articles=json.loads((ROOT/'content/insights.json').read_text())
        self.assertEqual(len(articles),14)
        self.assertEqual(sum(a['lang']=='fr' for a in articles),1)
        for article in articles:
            rendered=BeautifulSoup((ROOT/article_route(article).strip('/')/'index.html').read_text(),'html.parser')
            source=re.sub(r'(?m)^#{3,4} |^- ','',article['body'])
            visible=rendered.select_one('.insight-body').get_text(' ',strip=True)
            self.assertEqual(re.sub(r'\s+',' ',source).strip(),re.sub(r'\s+',' ',visible).strip())

if __name__=='__main__':unittest.main(verbosity=2)
