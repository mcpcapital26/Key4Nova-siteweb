"""Build public files only. Fetch current published CRM offers, fail on feed errors.
Usage: python3 scripts/build_pages.py OUTPUT [BASE_PATH] [--jobs-file PATH]
--jobs-file is for deterministic local QA only; CI always fetches the real public feed.
"""
from pathlib import Path
from urllib.request import Request, urlopen
import argparse, json, re, shutil, time
import xml.etree.ElementTree as ET
from seo import ROOT, DOMAIN, EXTRA_STATIC, generate_jobs, article_route, version_assets

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('output');parser.add_argument('base',nargs='?',default='')
parser.add_argument('--jobs-file',type=Path)
args=parser.parse_args();out=Path(args.output).resolve();base=args.base.rstrip('/')
# Never allow a destructive output path or a directory containing user files.
if out == ROOT or out in ROOT.parents or out.is_symlink():raise SystemExit('Unsafe output directory')
if out.exists() and any(out.iterdir()) and not (out/'.key4nova-build').is_file():raise SystemExit('Output is not an owned build directory')
# Fetch before replacing the old local output. No silent empty/stale jobs on network failure.
if args.jobs_file:
 jobs=json.loads(args.jobs_file.read_text())
else:
 feed=(ROOT/'job-feed.js').read_text()
 url=re.search(r"var FEED_URL = '([^']+)'",feed)[1]
 key=re.search(r"var PUBLIC_KEY = '([^']+)'",feed)[1]
 for attempt in range(3):
  try:
   request=Request(url+'?select=*&order=published_at.desc',headers={'apikey':key,'Range':'0-9999','Prefer':'count=exact'})
   with urlopen(request,timeout=25) as response:
    if response.status!=200:raise RuntimeError('Incomplete public job feed')
    jobs=json.load(response)
    total=response.headers.get('Content-Range','').rsplit('/',1)[-1]
    if total.isdigit() and len(jobs)<int(total):raise RuntimeError('Truncated public job feed')
   break
  except Exception:
   if attempt==2:raise
   time.sleep(2)
if out.exists():shutil.rmtree(out)
out.mkdir(parents=True);(out/'.key4nova-build').touch()
public=['assets','styles.css','refinements.css','site.js','navigation.js','job-feed.js','job-detail.js','apply-form.js','job-locations.json','sitemap.xml','robots.txt','llms.txt']
for name in public:
 (shutil.copytree if (ROOT/name).is_dir() else shutil.copy2)(ROOT/name,out/name)
# Explicit allowlist comes from Jeremy's static sitemap + approved public article content.
ns={'s':'http://www.sitemaps.org/schemas/sitemap/0.9'}
static=[e.text.removeprefix(DOMAIN) for e in ET.parse(ROOT/'sitemap.xml').findall('.//s:loc',ns)]
articles=json.loads((ROOT/'content/insights.json').read_text())
routes=static+EXTRA_STATIC+[article_route(a) for a in articles]
for route in routes:
 rel=Path(route.strip('/'))/'index.html';(out/rel).parent.mkdir(parents=True,exist_ok=True)
 shutil.copy2(ROOT/rel,out/rel)
shutil.copy2(ROOT/'404.html',out/'404.html')
job_routes=generate_jobs(out,jobs)
# Keep Jeremy's sitemap bytes unchanged; advertise supplemental URLs via robots.txt.
ET.register_namespace('',ns['s']);urlset=ET.Element('{'+ns['s']+'}urlset')
for route in routes[len(static):]+job_routes:
 url=ET.SubElement(urlset,'{'+ns['s']+'}url');ET.SubElement(url,'{'+ns['s']+'}loc').text=DOMAIN+route
ET.ElementTree(urlset).write(out/'sitemap-content.xml',encoding='utf-8',xml_declaration=True)
with (out/'robots.txt').open('a') as f:f.write('\nSitemap: '+DOMAIN+'/sitemap-content.xml\n')
# Generate static fallbacks for exact historic routes, never overwriting a real page.
# GitHub Pages may normalize the slash itself; these are not HTTP 301 responses.
config=(ROOT/'scripts/seo/redirects.nginx.conf').read_text().split('map $uri $key4nova_legacy_fragment')[0]
pairs=re.findall(r'"([^"]+)" "https://www.key4nova.com([^"]+)";',config)
fragment_config=(ROOT/'scripts/seo/redirects.nginx.conf').read_text().split('map $uri $key4nova_legacy_fragment',1)[1]
fragments=dict(re.findall(r'"([^"]+)" "(#[^"]+)";',fragment_config))
for source,target in pairs:
 source=source.rstrip('/')
 if not source or not (out/target.strip('/')/'index.html').is_file(): continue
 path=out/source.strip('/')/'index.html'
 if path.exists(): continue
 path.parent.mkdir(parents=True,exist_ok=True)
 destination=DOMAIN+target+fragments.get(source, "")
 from html import escape
 safe=escape(destination,quote=True)
 path.write_text('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0; url='+safe+'"><link rel="canonical" href="'+safe+'"><title>Redirect</title></head><body><p><a href="'+safe+'">Continue</a></p></body></html>')
# Asset and navigation paths move for a project preview; canonical/hreflang remain production URLs.
for path in [*out.rglob('index.html'),out/'404.html']:
 html=version_assets(path.read_text())
 html=re.sub(r'((?:href|src)=")/(?!/)',lambda m:m[1]+base+'/',html)
 if base:
  html=html.replace('</head>','<meta name="robots" content="noindex"/></head>',1)
 path.write_text(html)
if base:
 (out/'robots.txt').write_text('User-agent: *\nDisallow: /\n')
# GitHub Pages uses the configured custom domain; never add a guessed CNAME.
print(f'Built {len(routes)+len(job_routes)+1} HTML pages under "{base or "/"}" → {out}')
