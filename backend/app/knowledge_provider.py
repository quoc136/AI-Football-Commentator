# ============================================================
# AI Football Commentator (AIFC)
# Copyright (c) 2026 Quốc Nguyễn
#
# Project Creator: Quốc Nguyễn
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Licensed under the GNU General Public License,
# version 3 or any later version.
# See LICENSE for details.
# ============================================================

"""Conservative public knowledge lookup; game IDs are not Wikidata IDs."""
import json
import re
import time
from urllib.error import HTTPError
from email.utils import parsedate_to_datetime
import unicodedata
from urllib.parse import urlencode, quote
from urllib.request import Request, urlopen


def normalize(value):
    return ' '.join(''.join(c for c in unicodedata.normalize('NFKD', value.casefold()) if not unicodedata.combining(c)).split())


POSITIONS = {'GK':'goalkeeper','DEF':'defender','MID':'midfielder','FWD':'forward','CF':'striker','CB':'defender','CMF':'midfielder','DMF':'midfielder','RWF':'winger','LWF':'winger','SS':'forward','AMF':'midfielder','LB':'defender','RB':'defender','LMF':'midfielder','RMF':'midfielder'}

def valid_qid(value):
    return isinstance(value,str) and re.fullmatch(r'Q[0-9]+',value) is not None

def name_matches(name,title):
    # Validate initials against returned names; never expand the search query.
    a=normalize(name).replace('.', '').split()
    b=normalize(title.split(' (',1)[0]).replace('.', '').split()
    if a==b: return bool(a)
    return len(a)>=2 and len(a)==len(b) and all(x==y or (len(x)==1 and y.startswith(x)) for x,y in zip(a,b))


def request(endpoint, params):
    req = Request(endpoint + '?' + urlencode(params), headers={'User-Agent': 'AIFC-FootballKnowledge/2.0 (local football commentary)'})
    with urlopen(req, timeout=5) as response:
        return json.loads(response.read(1024000))


class RateLimitedFetch:
    """One worker; pace every HTTP request, stop on 429 without retry storms."""
    def __init__(self, fetch=request, interval=2, clock=time.monotonic, sleep=time.sleep):
        self.fetch, self.interval, self.clock, self.sleep = fetch, interval, clock, sleep
        self.next_at = self.blocked_until = 0

    def __call__(self, endpoint, params):
        now = self.clock()
        if now < self.blocked_until:
            raise RuntimeError('Knowledge API cooldown')
        self.sleep(max(0, self.next_at-now))
        try:
            return self.fetch(endpoint, params)
        except HTTPError as exc:
            if exc.code == 429:
                raw = (exc.headers or {}).get('Retry-After', '')
                try: delay = float(raw)
                except (ValueError, TypeError):
                    try: delay = parsedate_to_datetime(raw).timestamp()-time.time()
                    except (ValueError, TypeError, OverflowError): delay = 60
                self.blocked_until = self.clock()+max(60, delay)
            raise
        finally:
            self.next_at = self.clock()+self.interval


class KnowledgeProvider:
    def __init__(self, fetch=None, bindings=None):
        self.fetch = RateLimitedFetch() if fetch is None else fetch
        self.bindings = dict(bindings or {})

    def __call__(self, kind, name, identity=None, position=""):
        # Explicit, reviewed game-ID -> QID bindings are the only verified identities.
        qid = self.bindings.get((kind, identity)) if identity else None
        if qid and (not isinstance(qid, str) or not qid.startswith('Q') or not qid[1:].isdigit()):
            return None
        endpoint = 'https://www.wikidata.org/w/api.php'
        if not qid:
            # Search the original name, not a guessed expansion or current club.
            terms = {'player':'footballer','coach':'football manager','team':'football','stadium':'stadium'}
            def search(extra):
                result = self.fetch('https://en.wikipedia.org/w/api.php', dict(action='query', list='search', srsearch=f'{name} {terms[kind]} {extra}'.strip(), srlimit=8, format='json'))
                titles = [r['title'] for r in result.get('query',{}).get('search',[]) if name_matches(name,r['title'])]
                if not titles: return []
                pages = self.fetch('https://en.wikipedia.org/w/api.php', dict(action='query', titles='|'.join(titles), prop='pageprops', redirects=1, formatversion=2, format='json')).get('query',{}).get('pages',[])
                return list(dict.fromkeys(p.get('pageprops',{}).get('wikibase_item') for p in pages if 'disambiguation' not in p.get('pageprops',{}) and name_matches(name,p.get('title','')) and valid_qid(p.get('pageprops',{}).get('wikibase_item'))))
            candidates = search('')
            if len(candidates)!=1 and kind=='player' and position in POSITIONS:
                candidates = search(POSITIONS[position])
            if len(candidates)!=1: return None
            qid = candidates[0]
        data = self.fetch(endpoint, dict(action='wbgetentities', ids=qid, props='labels|descriptions|sitelinks|claims', languages='en', sitefilter='enwiki', format='json'))
        entity = data.get('entities', {}).get(qid, {})
        title = entity.get('sitelinks', {}).get('enwiki', {}).get('title')
        if not title: return None
        desc = entity.get('descriptions', {}).get('en', {}).get('value','')
        terms = {'player': ('footballer','soccer player','football player'), 'coach': ('football manager','football coach','soccer coach'), 'team': ('football club','football team','soccer club','soccer team'), 'stadium': ('stadium','football venue')}
        if not any(t in desc.casefold() for t in terms[kind]): return None
        pages = self.fetch('https://en.wikipedia.org/w/api.php', dict(action='query', format='json', formatversion=2, titles=title, prop='extracts|pageprops', exintro=1, explaintext=1, exsentences=3)).get('query',{}).get('pages',[])
        if len(pages)!=1: return None
        page=pages[0]
        if page.get('pageprops',{}).get('wikibase_item') != qid or 'disambiguation' in page.get('pageprops',{}): return None
        summary=page.get('extract','').strip()
        if not summary: return None
        facts={}
        for prop, field in [('P569','birth_date'),('P1083','capacity'),('P571','inception')]:
            values=[]
            for claim in entity.get('claims',{}).get(prop,[]):
                if claim.get('rank')=='deprecated': continue
                v=claim.get('mainsnak',{}).get('datavalue',{}).get('value',{})
                if isinstance(v,dict):
                    if prop=='P1083' and v.get('unit')=='1': values.append(v.get('amount'))
                    elif prop!='P1083' and v.get('precision',0)>=9: values.append(v.get('time'))
            values=list(dict.fromkeys(v for v in values if isinstance(v,str)))
            if len(values)==1: facts[field]=values[0]
        return dict(kind=kind,name=name,summary=summary[:900],source='Wikipedia / Wikidata',url='https://en.wikipedia.org/wiki/'+quote(title.replace(' ','_')),wikidata_url='https://www.wikidata.org/wiki/'+qid,fetched_at=int(time.time()),identity='verified_binding' if self.bindings.get((kind,identity))==qid else 'matched_name',facts=facts)
