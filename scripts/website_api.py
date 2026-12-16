"""Explicit transport selection for a customer website; no application credentials."""
import json
import os
import re
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


def configuration(environ=None):
    env = os.environ if environ is None else environ
    mode = env.get('WEBSITE_API_MODE', 'supabase')
    if mode == 'supabase':
        return {'mode': mode, 'base': ''}
    if mode != 'crm':
        raise ValueError('WEBSITE_API_MODE must be explicitly supabase or crm')
    base = env.get('CRM_WEBSITE_API_BASE', '').rstrip('/')
    u = urlsplit(base)
    if not u.hostname or u.username or u.password or u.query or u.fragment or (u.scheme != 'https' and not (u.scheme == 'http' and u.hostname in {'localhost', '127.0.0.1', '::1'})) or not u.path.endswith('/api/public'):
        raise ValueError('CRM_WEBSITE_API_BASE must name an HTTPS /api/public endpoint (loopback HTTP for synthetic QA only)')
    return {'mode': mode, 'base': base}


def fetch_jobs(root, config, opener=urlopen):
    if config['mode'] == 'supabase':
        feed = (root/'job-feed.js').read_text(encoding='utf-8')
        url = re.search(r"var FEED_URL = '([^']+)'", feed)[1]
        key = re.search(r"var PUBLIC_KEY = '([^']+)'", feed)[1]
        request = Request(url+'?select=*&order=published_at.desc', headers={'apikey': key, 'Range': '0-9999', 'Prefer': 'count=exact'})
        with opener(request, timeout=25) as response:
            if response.status != 200:raise ValueError('Public feed unavailable')
            rows = json.load(response)
            total = response.headers.get('Content-Range', '').rsplit('/', 1)[-1]
            if not isinstance(rows, list) or not total.isdigit() or len(rows) != int(total):raise ValueError('Incomplete public feed')
            return rows
    rows, seen, expected = [], set(), None
    while True:
        with opener(Request(config['base']+'/job-offers?limit=200&offset='+str(len(rows)), headers={'User-Agent': 'VersamWebsitePublisher/1.0'}), timeout=25) as response:
            if response.status != 200:raise ValueError('CRM vacancies unavailable')
            total = response.headers.get('X-Total-Count', '')
            if not total.isdigit() or int(total) > 100000 or (expected is not None and int(total) != expected):raise ValueError('Missing or changed vacancy count')
            expected = int(total)
            page = json.load(response)
        if not isinstance(page, list) or len(page) > 200 or (not page and len(rows) < expected):raise ValueError('Incomplete CRM vacancy page')
        for job in page:
            if not isinstance(job, dict) or not re.fullmatch('[1-9][0-9]*', str(job.get('id', ''))) or str(job['id']) in seen or not isinstance(job.get('title'),str) or not job['title'].strip():raise ValueError('Duplicate or invalid vacancy')
            seen.add(str(job['id']));rows.append(job)
        if len(rows) > expected:raise ValueError('Unexpected CRM vacancy count')
        if len(rows) == expected:return rows
