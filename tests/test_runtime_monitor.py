import json, os, time
from desktop.runtime_monitor import RuntimeMonitor

def test_monitor(tmp_path):
    m=RuntimeMonitor(tmp_path); assert m.poll()['state']=='Disconnected'
    meta=tmp_path/'match.json'; journal=tmp_path/'lifecycle.jsonl'
    meta.write_text(json.dumps(dict(match_id='demo',status='READY',home_team=1,away_team=2)))
    def event(seq,period,pk=0):
        return json.dumps(dict(match_id='demo',sequence=seq,kind='STATS',stats=dict(period=period,minute=120,second=0,home_score=2,away_score=2,pk_home_score=pk,pk_away_score=0)))+'\n'
    journal.write_text(event(1,4)); assert m.poll()['state']=='Extra time — second half'
    with journal.open('a') as f: f.write(event(2,5,1))
    assert m.poll()['shootout']; assert m.poll()['stats']['pk_home_score']==1
    with journal.open('a') as f: f.write(event(3,4,1))
    assert m.poll()['shootout']
    assert 'stale' in m.poll(time.time()+10)['state']
    meta.write_text(json.dumps(dict(match_id='new',status='RESETTING')))
    assert m.poll()['stats']=={}
