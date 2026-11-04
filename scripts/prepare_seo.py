"""Idempotently refresh shared SEO markup and approved article pages."""
import json
import xml.etree.ElementTree as ET
from seo import ROOT, DOMAIN, enrich, generate_articles
for element in ET.parse(ROOT/'sitemap.xml').findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc'):
    route=element.text.removeprefix(DOMAIN)
    path=ROOT/route.strip('/')/'index.html'
    path.write_text(enrich(path.read_text(),route))
path=ROOT/'404.html';path.write_text(enrich(path.read_text(),'/404.html'))
articles=generate_articles()
print(f'Prepared 21 static pages, 404 and {len(articles)} original-language articles')
