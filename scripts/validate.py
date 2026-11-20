"""Validate source or published HTML, metadata, schemas, sitemap, assets and routes.
Usage: python3 scripts/validate.py [OUTPUT [BASE_PATH]]
"""
from pathlib import Path
from urllib.parse import urlsplit,unquote
from bs4 import BeautifulSoup
import json,re,sys,xml.etree.ElementTree as ET
from seo import ROOT,DOMAIN,EXTRA_STATIC,article_route
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT
base=(sys.argv[2] if len(sys.argv)>2 else '').rstrip('/')
ns={'s':'http://www.sitemaps.org/schemas/sitemap/0.9','x':'http://www.w3.org/1999/xhtml'}
static=[e.text.removeprefix(DOMAIN) for e in ET.parse(root/'sitemap.xml').findall('.//s:loc',ns)]
assert len(static)==21
routes=static+EXTRA_STATIC+[article_route(a) for a in json.loads((ROOT/'content/insights.json').read_text())]
if (root/'job-pages.json').exists():
 for versions in json.loads((root/'job-pages.json').read_text()).values():routes+=list(versions.values())
errors=[];soups={r:BeautifulSoup((root/r.strip('/')/'index.html').read_text(),'html.parser') for r in routes}
def check(value,message):
 if not value:errors.append(message)
def local_path(href):
 u=urlsplit(href)
 if u.netloc and u.netloc!=urlsplit(DOMAIN).netloc:return None
 if u.scheme and u.scheme not in ['https','http']:return None
 path=unquote(u.path)
 if base and not u.netloc and path.startswith(base+'/'):path=path[len(base):]
 return path,u.fragment
for route,s in soups.items():
 html=(root/route.strip('/')/'index.html').read_text();lang='en' if route.startswith('/en/') else 'nl' if route.startswith('/nl/') else 'fr'
 check(s.html.get('lang')==lang,f'{route}: HTML language')
 check(len(s.select('h1'))==1,f'{route}: one H1')
 check(s.title and s.title.get_text().strip(),f'{route}: title')
 check(s.select_one('meta[name=description]'),f'{route}: description')
 canonical=s.select('link[rel=canonical]');check(len(canonical)==1 and canonical[0].get('href')==DOMAIN+route,f'{route}: canonical')
 alts=s.select('link[hreflang]');codes={a['hreflang'] for a in alts}
 check({'fr','en','nl','x-default'}==codes if route in static else lang in codes and 'x-default' in codes,f'{route}: language equivalents')
 for alt in alts:
  check(alt['href'].startswith(DOMAIN+'/'),f'{route}: absolute hreflang')
  target=urlsplit(alt['href']).path
  check(target in soups,f'{route}: alternate missing {target}')
  if target in soups and alt['hreflang']!='x-default':
   check(soups[target].html['lang']==alt['hreflang'],f'{route}: alternate language')
   reciprocal=soups[target].find('link',attrs={'hreflang':lang})
   check(reciprocal and reciprocal.get('href')==DOMAIN+route,f'{route}: reciprocal alternate')
 for name in ['og:title','og:description','og:url','og:image']:
  check(len(s.find_all('meta',attrs={'property':name}))==1,f'{route}: {name}')
 for tag,attr in [('a','href'),('img','src'),('script','src'),('link','href')]:
  for node in s.find_all(tag):
   if tag=='img':check(node.has_attr('alt'),f'{route}: image alt')
   href=node.get(attr,'');target=local_path(href)
   if not target:continue
   path,fragment=target;path=path or route
   if not path.startswith('/'):continue
   f=root/path.lstrip('/')
   if path.endswith('/'):f=f/'index.html'
   check(f.is_file(),f'{route}: missing {href}')
   if fragment and path in soups:check(soups[path].find(id=fragment),f'{route}: anchor {href}')
 check(html.count('<!-- Google Tag Manager -->')==1 and html.count('<!-- Google Tag Manager (noscript) -->')==1,f'{route}: duplicate GTM')
 head=(ROOT/'scripts/seo/gtm-head.html').read_text();body=(ROOT/'scripts/seo/gtm-body.html').read_text()
 check(html.startswith(head,html.index('<head>')+6),f'{route}: GTM head position/exact snippet')
 check(re.search(r'<body\b[^>]*>'+re.escape(body),html),f'{route}: GTM body position/exact snippet')
 schemas=[json.loads(n.string) for n in s.select('script[type="application/ld+json"]')]
 check(sum(n['@type']=='EmploymentAgency' for n in schemas)==1,f'{route}: Organization')
 for n in schemas:
  if n['@type']=='FAQPage':
   faqs=s.select('.faq-list details');check(len(faqs)==len(n['mainEntity']),f'{route}: FAQ count')
   for d,q in zip(faqs,n['mainEntity']):
    check(d.summary.get_text(' ',strip=True)==q['name'],f'{route}: FAQ question')
    check(' '.join(p.get_text(' ',strip=True) for p in d.find_all('p'))==q['acceptedAnswer']['text'],f'{route}: FAQ answer')
  if n['@type']=='JobPosting':
   check(s.select_one('[data-job-detail]') and route not in static,f'{route}: JobPosting on a list')
   for key in ['title','description','datePosted','hiringOrganization','jobLocation']:check(n.get(key),f'{route}: JobPosting {key}')
   check(n['jobLocation']['address'].get('addressCountry'),f'{route}: job country')
   check(BeautifulSoup(n['description'],'html.parser').get_text()==s.select_one('.offer-body').get_text(),f'{route}: job description match')
# Check exact supplied sitemap plus every hreflang target exists.
for u in ET.parse(root/'sitemap.xml').findall('s:url',ns):
 for a in u.findall('x:link',ns):check(urlsplit(a.attrib['href']).path in soups,'Sitemap alternate missing')
if root!=ROOT:
 check((root/'sitemap.xml').read_bytes()==(ROOT/'sitemap.xml').read_bytes(),'Static sitemap changed')
 for u in ET.parse(root/'sitemap-content.xml').findall('s:url',ns):check(urlsplit(u.find('s:loc',ns).text).path in soups,'Supplemental sitemap missing URL')
 for private in ['docs','content','scripts','preview.html','key4nova-kit-pour-codex.zip','qa','supabase','README.md','PROMPT_A_COLLER_DANS_CODEX.md']:
  check(not (root/private).exists(),'Private/nonpublic file leaked: '+private)
 check('noindex' in (root/'404.html').read_text(),'404 must be noindex')
print('\n'.join(errors) if errors else f'PASS: {len(soups)} pages; routes, links, GTM exact placement, canonical, reciprocal hreflang, Open Graph, JSON-LD and sitemap.')
if errors:raise SystemExit(1)
