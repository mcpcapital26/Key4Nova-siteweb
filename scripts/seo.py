"""Shared SEO generation; never reads private migration documents at build time."""
from pathlib import Path
from html import escape
from urllib.parse import quote, urlsplit
from datetime import datetime, timezone
import hashlib, json, re
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
DOMAIN = 'https://www.key4nova.com'
EXTRA_STATIC = ['/en/life-sciences-recruitment/']
CAREERS = {'fr': '/offres/', 'en': '/en/careers/', 'nl': '/nl/vacatures/'}
LOCATIONS = json.loads((ROOT/'job-locations.json').read_text())

def localize_location(value, lang):
    if not value: return value
    return LOCATIONS.get(value.strip().casefold(), {}).get(lang, value)

ORGANIZATION = {'@context': 'https://schema.org', '@type': 'EmploymentAgency',
    '@id': DOMAIN + '/#organization', 'name': 'Key4Nova', 'url': DOMAIN + '/',
    'logo': DOMAIN + '/assets/key4nova-logo-light.png', 'email': 'info@key4nova.com',
    # Existing shared footer, cross-checked against the company's public website.
    'telephone': '+32485259144', 'vatID': 'BE0790592461',
    'address': {'@type': 'PostalAddress', 'streetAddress': 'Waterloosesteenweg 198/12',
                'postalCode': '1640', 'addressLocality': 'Rhode-Saint-Genèse', 'addressCountry': 'BE'},
    'sameAs': ['https://www.linkedin.com/company/key-4-nova/']}


def ld(data, ident=''):
    return '<script type="application/ld+json"' + (f' id="{ident}"' if ident else '') + '>' + json.dumps(data, ensure_ascii=False).replace('<', '\\u003c') + '</script>'


def version_assets(html):
    for name in ['styles.css','refinements.css','site.js','navigation.js','job-feed.js','job-detail.js','apply-form.js']:
        version=hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()[:12]
        html=re.sub(r'((?:href|src)="/'+re.escape(name)+r')(?:\?[^" ]*)?"',lambda m:m[1]+'?v='+version+'"',html)
    return html


def enrich(html, route, equivalents=None, extra=None):
    # Replace only generated markers, preserving source layout and existing metadata.
    html = re.sub(r'<!-- SEO_START -->.*?<!-- SEO_END -->', '', html, flags=re.S)
    html = re.sub(r'<!-- Google Tag Manager -->.*?<!-- End Google Tag Manager -->', '', html, flags=re.S)
    html = re.sub(r'<!-- Google Tag Manager \(noscript\) -->.*?<!-- End Google Tag Manager \(noscript\) -->', '', html, flags=re.S)
    html = re.sub(r'<head>', '<head>' + (ROOT/'scripts/seo/gtm-head.html').read_text(), html, count=1)
    html = re.sub(r'(<body\b[^>]*>)', lambda m: m[0] + (ROOT/'scripts/seo/gtm-body.html').read_text(), html, count=1)
    if route == '/404.html':
        return version_assets(html)
    soup = BeautifulSoup(html, 'html.parser')
    title = soup.title.get_text()
    description = soup.find('meta', attrs={'name': 'description'})['content']
    lang = soup.html.get('lang', 'fr')
    if equivalents is not None:
        html = re.sub(r'<link\b(?=[^>]*hreflang=)[^>]*>', '', html)
        links = ''.join(f'<link rel="alternate" hreflang="{k}" href="{DOMAIN}{v}"/>' for k,v in equivalents.items())
    else:
        links = ''
        html = re.sub(r'(<link\b[^>]*href=")/(?!/)([^>]*hreflang=[^>]*>)', lambda m: m[1] + DOMAIN + '/' + m[2], html)
    # All current pages lacked these; reject accidental duplication during validation.
    meta = f'<link rel="canonical" href="{DOMAIN}{route}"/>' + links
    for prop, value in {'og:title': title, 'og:description': description, 'og:url': DOMAIN+route,
                        'og:type': 'article' if extra and extra.get('@type') == 'Article' else 'website',
                        'og:site_name': 'Key4Nova', 'og:locale': {'fr':'fr_BE','en':'en_GB','nl':'nl_BE'}[lang],
                        'og:image': DOMAIN+'/assets/key4nova-logo-light.png', 'og:image:alt':'Key4Nova'}.items():
        meta += f'<meta property="{prop}" content="{escape(value, quote=True)}"/>'
    meta += ld(ORGANIZATION)
    faq = soup.select('.faq-list details')
    if faq:
        meta += ld({'@context':'https://schema.org','@type':'FAQPage','mainEntity':[
            {'@type':'Question','name':d.summary.get_text(' ',strip=True),'acceptedAnswer':{
                '@type':'Answer','text':' '.join(p.get_text(' ',strip=True) for p in d.find_all('p'))}} for d in faq]})
    if extra:
        meta += ld(extra, 'job-posting' if extra.get('@type') == 'JobPosting' else 'article-schema')
    return version_assets(html.replace('</head>', '<!-- SEO_START -->'+meta+'<!-- SEO_END --></head>', 1))


def markdown_html(body):
    """Render the limited source syntax without changing words or accepting raw HTML."""
    blocks = []
    for block in re.split(r'\n\s*\n', body.strip()):
        if re.match(r'^#{3,4} ', block):
            first, _, rest = block.partition('\n')
            level = 2 if first.startswith('### ') else 3
            blocks.append(f'<h{level}>'+escape(re.sub(r'^#+ ', '', first))+f'</h{level}>')
            if rest: blocks.append('<p>'+escape(rest)+'</p>')
        elif block.startswith('- '):
            blocks.append('<ul>'+''.join('<li>'+escape(line[2:])+'</li>' for line in block.splitlines() if line.startswith('- '))+'</ul>')
        else:
            blocks.append('<p>'+escape(block).replace('\n', '\n')+'</p>')
    return '\n'.join(blocks)


def article_route(article):
    return ('/insights/' if article['lang']=='fr' else '/en/insights/') + article['slug'] + '/'


def shell(template, title, description, main):
    html = template
    html = re.sub(r'<title>.*?</title>', lambda m:'<title>'+escape(title)+' | Key4Nova</title>',html,flags=re.S)
    html = re.sub(r'<meta\b(?=[^>]*name="description")[^>]*>', lambda m:'<meta name="description" content="'+escape(description, quote=True)+'"/>',html)
    html = re.sub(r'<main\b.*?</main>',lambda m:main,html,flags=re.S)
    return html


def generate_articles():
    articles = json.loads((ROOT/'content/insights.json').read_text())
    for a in articles:
        lang=a['lang'];route=article_route(a); listing='/insights/' if lang=='fr' else '/en/insights/'
        back='Tous les articles' if lang=='fr' else 'All articles'
        main=f'<main id="contenu"><section class="page-hero insights-hero"><div class="container"><a class="text-link" href="{listing}">{back}</a><h1>{escape(a["title"])}</h1><p class="insight-date"><time datetime="{a["date"]}">{a["date"]}</time>'
        if a['category']!='-':main+=' · '+escape(a['category'])
        main+='</p></div></section><section class="section legal-section"><article class="container legal-text insight-body">'+markdown_html(a['body'])+'</article></section></main>'
        template=(ROOT/(listing.strip('/')+'/index.html')).read_text()
        html=shell(template,a['title'],a['title'],main)
        # Only real language versions; site language selector leads to the translated index.
        schema={'@context':'https://schema.org','@type':'Article','headline':a['title'],'datePublished':a['date'],
                'inLanguage':lang,'mainEntityOfPage':DOMAIN+route,'publisher':{'@id':DOMAIN+'/#organization'}}
        path=ROOT/route.strip('/')/'index.html';path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(enrich(html,route,{lang:route,'x-default':route},schema))
    return articles


def is_active(job, now=None):
    now=now or datetime.now(timezone.utc)
    value=job.get('valid_through') or job.get('expires_at')
    if value:
        expires=datetime.fromisoformat(value.replace('Z','+00:00'))
        if expires.tzinfo is None: expires=expires.replace(tzinfo=timezone.utc)
        if expires <= now:return False
    return True # public_job_offers is the CRM's open/published-only view


def job_route(job, lang):
    ident=str(job['id'])
    if not re.fullmatch(r'[A-Za-z0-9_-]+',ident):raise ValueError('Unsafe public job ID')
    return CAREERS[lang]+ident+'/'


def job_schema(job,lang,body):
    """No invented salary, employer, deadline or contract. Country must be explicit."""
    text=job['text_'+lang]
    country=job.get('country_code')
    if not country and re.search(r'\b(België|Belgique|Belgium)\b',text,re.I):country='BE'
    # An addressCountry is mandatory for Google: keep page but omit invalid markup.
    if not country or not job.get('published_at') or not (job.get('location') or job.get('region')):
        return None
    datetime.fromisoformat(job['published_at'].replace('Z','+00:00'))
    data={'@context':'https://schema.org','@type':'JobPosting','title':job['title'],
          'description':body,'datePosted':job['published_at'],'inLanguage':lang,
          'identifier':{'@type':'PropertyValue','name':'Key4Nova','value':str(job['id'])},
          'hiringOrganization':{'@type':'Organization','name':'confidential'},
          'jobLocation':{'@type':'Place','address':{'@type':'PostalAddress',
             'addressRegion':localize_location(job.get('location') or job['region'],lang),'addressCountry':country}},
          'url':DOMAIN+job_route(job,lang)}
    expiry=job.get('valid_through') or job.get('expires_at')
    if expiry:data['validThrough']=expiry
    contracts={'Full-time':'FULL_TIME','Part-time':'PART_TIME','Contractor':'CONTRACTOR','Temporary':'TEMPORARY','Internship':'INTERN'}
    if job.get('contract_type') in contracts:data['employmentType']=contracts[job['contract_type']]
    return data


def generate_jobs(out,jobs):
    if not isinstance(jobs,list):raise ValueError('Expected public_job_offers array')
    manifest={};cards={lang:[] for lang in CAREERS};routes=[];skipped=[]
    for job in jobs:
        if not isinstance(job,dict) or not isinstance(job.get('title'),str) or not job['title'].strip():raise ValueError('Invalid public offer')
        if not is_active(job):continue
        available={lang:job_route(job,lang) for lang in CAREERS if isinstance(job.get('text_'+lang),str) and job['text_'+lang].strip()}
        if not available:continue
        manifest[str(job['id'])]=available
        for lang,route in available.items():
            text=job['text_'+lang].strip()
            body='<p class="offer-body">'+escape(text).replace('\n','<br/>')+'</p>'
            apply={'fr':'Postuler','en':'Apply','nl':'Solliciteren'}[lang]
            back={'fr':'Toutes les offres','en':'All vacancies','nl':'Alle vacatures'}[lang]
            employer={'fr':'Employeur confidentiel · Via Key4Nova','en':'Confidential employer · Via Key4Nova','nl':'Vertrouwelijke werkgever · Via Key4Nova'}[lang]
            facts=' · '.join(escape(str(localize_location(job[k],lang) if k == 'location' else job[k])) for k in ['location','sector','contract_type','work_mode'] if job.get(k))
            button=f'<a class="btn btn-blue" data-apply="" data-apply-job="{escape(str(job["id"]),quote=True)}" data-apply-title="{escape(job["title"],quote=True)}" href="mailto:info@key4nova.com?subject={quote(job["title"]+" (ref. "+str(job["id"])+")")}">{apply} ↗</a>'
            main=f'<main id="contenu" data-job-detail="{escape(str(job["id"]),quote=True)}"><section class="page-hero careers-hero"><div class="container"><a class="text-link" href="{CAREERS[lang]}">{back}</a><h1>{escape(job["title"])}</h1><p>{employer}</p><p>{facts}</p><p><time datetime="{escape(job.get("published_at") or "",quote=True)}">{escape((job.get("published_at") or "")[:10])}</time></p></div></section><section class="section"><article class="container legal-text">{body}<div id="candidature">{button}</div><p data-job-unavailable hidden></p></article></section></main>'
            schema=job_schema(job,lang,body)
            if schema is None:skipped.append(route)
            html=shell((ROOT/CAREERS[lang].strip('/')/'index.html').read_text(),job['title'],' '.join(text.split())[:160],main)
            html=html.replace('</body>','<script src="/job-detail.js" defer></script></body>')
            soup=BeautifulSoup(html, 'html.parser')
            for link in soup.select('.language-options a[hreflang]'):
                code=link.get('hreflang')
                if code in CAREERS: link['href']=available.get(code, CAREERS[code])
            html=enrich(str(soup),route,dict(available,**{'x-default':available.get('fr') or next(iter(available.values()))}),schema)
            p=out/route.strip('/')/'index.html';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(html)
            routes.append(route)
        # Each list can expose the actual available language, without pretending to translate it.
        for lang in CAREERS:
            actual=lang if lang in available else next(iter(available))
            route=available[actual];bodytext=job['text_'+actual].strip()
            title=escape(job['title']);ref=escape(str(job['id']),quote=True)
            cards[lang].append(f'<article class="offer-card" data-job-card="" data-sector="{escape(job.get("sector") or "",quote=True)}" data-contract="{escape(job.get("contract_type") or "",quote=True)}" data-search="{escape((job["title"]+" "+(job.get("location") or "")+" "+bodytext).lower(),quote=True)}"><h3><a href="{route}" lang="{actual}">{title}</a></h3><p>Via Key4Nova</p><p lang="{actual}">{escape(bodytext[:220])}…</p><a class="text-link" href="{route}" lang="{actual}">{title} ({actual.upper()}) ↗</a></article>')
    for lang,entries in cards.items():
        if entries:
            path=out/CAREERS[lang].strip('/')/'index.html'
            html=path.read_text()
            html=re.sub(r'<!-- JOB_LIST_START -->.*?<!-- JOB_LIST_END -->',lambda m:'<!-- JOB_LIST_START --><div class="offers-grid" id="job-list">'+''.join(entries)+'</div><!-- JOB_LIST_END -->',html,flags=re.S)
            path.write_text(html)
    (out/'job-pages.json').write_text(json.dumps(manifest))
    print(f'Jobs: {len(manifest)} active offers, {len(routes)} language pages; {len(skipped)} without JobPosting (missing required source data)')
    return routes
