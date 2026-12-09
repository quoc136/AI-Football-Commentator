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

from app.knowledge_provider import KnowledgeProvider, name_matches
from app.football_knowledge import FootballKnowledge, subjects


def fake(endpoint,p):
    if p.get('list')=='search': return {'query':{'search':[{'title':'José Test'}]}}
    if p['action']=='wbgetentities': return {'entities':{'Q1':{'descriptions':{'en':{'value':'footballer'}},'sitelinks':{'enwiki':{'title':'José Test'}},'claims':{}}}}
    return {'query':{'pages':[{'title':'José Test','pageprops':{'wikibase_item':'Q1'},'extract':'Example biography'}]}}


def test_candidate_and_binding():
    assert KnowledgeProvider(fake)('player','Jose Test','7')['identity']=='matched_name'
    assert KnowledgeProvider(fake,{('player','7'):'Q1'})('player','J. Test','7')['identity']=='verified_binding'


def test_ambiguous():
    def fetch(endpoint,p):
        if p.get('list')=='search': return {'query':{'search':[{'title':'John Test'},{'title':'James Test'}]}}
        return {'query':{'pages':[{'title':'John Test','pageprops':{'wikibase_item':'Q1'}},{'title':'James Test','pageprops':{'wikibase_item':'Q2'}}]}}
    assert KnowledgeProvider(fetch)('player','J. Test',position='CF') is None


def test_scoped():
    assert len(subjects({}, {'active':{0:[{'name':'Test','player_id':1},{'name':'Test','player_id':2}]}},True))==2


def test_published(tmp_path):
    s=FootballKnowledge(tmp_path/'db',KnowledgeProvider(fake))
    try:
        m={'active':{0:[{'name':'Jose Test','player_id':7,'registered_position':'CF','team_name':'Barcelona'}]}}
        s.update('a','READY',{},m,phase='FIRST_HALF',events=[{'event_type':'SHOT_UNKNOWN','phase':1,'player_id':7}])
        next(iter(s.pending.values())).result(timeout=2)
        s.update('a','READY',{},m,phase='FIRST_HALF',events=[{'event_type':'SHOT_UNKNOWN','phase':1,'player_id':7}])
        assert s.snapshot()[0]['identity']=='matched_name'
    finally: s.close()


def test_initials():
    assert name_matches('J. Test','José Test')
    assert not name_matches('H. Test','José Test')
    assert not name_matches('Test','José Test')


def test_position_fallback():
    queries=[]
    def fetch(endpoint,p):
        if p.get('list')=='search':
            queries.append(p['srsearch'])
            if len(queries)==1: return {'query':{'search':[]}}
        return fake(endpoint,p)
    assert KnowledgeProvider(fetch)('player','J. Test','7','CF')
    assert queries==['J. Test footballer','J. Test footballer striker']


def test_wrong_kind():
    def fetch(endpoint,p):
        data=fake(endpoint,p)
        if p['action']=='wbgetentities': data['entities']['Q1']['descriptions']['en']['value']='actor'
        return data
    assert KnowledgeProvider(fetch)('player','J. Test') is None

def test_rate_limit():
    from app.knowledge_provider import RateLimitedFetch
    from urllib.error import HTTPError
    import pytest
    now=[0]; calls=[]
    def fetch(*args):
        calls.append(now[0])
        if len(calls)==2: raise HTTPError('https://example.com',429,'limit',{'Retry-After':'90'},None)
        return {}
    def sleep(n): now[0]+=n
    f=RateLimitedFetch(fetch,clock=lambda:now[0],sleep=sleep)
    f('a',{})
    with pytest.raises(HTTPError): f('a',{})
    assert calls==[0,2]
    with pytest.raises(RuntimeError): f('a',{})
    now[0]=92; f('a',{}); assert calls==[0,2,92]
