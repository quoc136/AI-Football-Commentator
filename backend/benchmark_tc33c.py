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

"""TC33-C offline prototype. No runtime changes; stdlib only."""
import argparse, json, pathlib, re, statistics, time, unicodedata
import benchmark_tc33 as base
import benchmark_tc33b as b

def norm(s):
    return unicodedata.normalize('NFC',s).casefold()

def prepare(p):
    f=dict(p['facts']); t=p['topic']; f.pop('recent_commentary',None)
    if f.get('paused') or f.get('already_commentated') or (f.get('event')=='SUBSTITUTION' and f.get('confirmed') is not True): return '', '', []
    e=f.get('event'); required=[]; style=f.get('style','natural')
    if e=='GOAL':
        a,z=f['current_score']; x,y=f['previous_score']; player=f['player']; side=0 if a>x and z==y else 1 if z>y and a==x else None
        if side is None: raise ValueError('Ambiguous goal delta')
        d=(a-z)*(1 if side==0 else -1); old=(x-y)*(1 if side==0 else -1)
        kind='gỡ hòa' if d==0 else 'vượt lên' if d>0 and old==0 else 'rút ngắn cách biệt' if d<0 else 'nới rộng cách biệt'
        team=f.get('beneficiary'); score=f'{a}-{z}'; sentence=f'{player} ghi bàn'+(f' cho {team}' if team else '')+f', {kind}! Tỷ số {score}.'
        if d<0: sentence+=f' Đội ghi bàn vẫn kém {abs(d)} bàn.'
        required=[player,kind,score]+([team] if team else [])
    elif e=='SHOT_POST':
        player=f.get('player') or f['team']; sentence=f'{player} dứt điểm trúng cột dọc!'; required=[player,'cột dọc']
    elif e=='SHOT_UNKNOWN':
        player=f.get('player') or f['team']; sentence=f'{player} tung cú dứt điểm!'; required=[player,'dứt điểm']
    elif e=='SUBSTITUTION':
        sentence=f"{f['player_in']} vào sân thay {f['player_out']}."; required=[sentence.rstrip('.')]
    elif t=='player_performance':
        player=f['player']; required=[player]
        if 'shots' in f and 'goals' in f: sentence=f"{player} đã có {f['shots']} cú sút và {f['goals']} bàn thắng."
        elif 'saves' in f: sentence=f"{player} đã có {f['saves']} pha cứu thua."
        else:
            g=f['goals']; milestone={2:'cú đúp',3:'hat-trick',4:'poker'}.get(g)
            sentence=f'{player} đã ghi {g} bàn'+(f', hoàn tất {milestone}!' if milestone else '!')
    elif t=='analysis':
        sentence=f"{f['home']}: {f['home_passes']} đường chuyền, {f['home_shots']} cú sút; {f['away']}: {f['away_passes']} đường chuyền, {f['away_shots']} cú sút."; required=[f['home'],f['away']]
    elif t=='fulltime':
        a,z=f['score']; outcome='Hai đội hòa.' if a==z else f"{f['home'] if a>z else f['away']} thắng."; sentence=f"Hết trận! {f['home']} {a}-{z} {f['away']}. {outcome}"; required=[f['home'],f['away'],f'{a}-{z}']
    elif t=='greeting': sentence=f"Chào mừng quý vị đến với trận đấu giữa {f['home']} và {f['away']}!"; required=[f['home'],f['away']]
    elif t=='coach': sentence=f"{f['name']}: {f['achievement']}."; required=[f['name']]
    else: raise ValueError(f'Unsupported topic {t}')
    return sentence,style,required

# Conservative architecture: immutable factual core + optional AI reaction.
# Only approved exact reactions can reach output; this is not general semantic verification.
REACTIONS={'Thật đáng tiếc!','Thật ấn tượng!','Quá tuyệt vời!','Cảm xúc thật khó tả!','Hãy cùng chờ xem!','Một khoảnh khắc đáng nhớ!','Bóng đá luôn đầy bất ngờ!','Chưa thể nói trước điều gì!'}
ALLOWED={'GOAL':{'Quá tuyệt vời!','Một khoảnh khắc đáng nhớ!'},'SHOT_POST':{'Thật đáng tiếc!'},'SHOT_UNKNOWN':{'Hãy cùng chờ xem!'},'SUBSTITUTION':{'Hãy cùng chờ xem!'},'greeting':{'Hãy cùng chờ xem!','Bóng đá luôn đầy bất ngờ!'},'player_performance':{'Thật ấn tượng!'},'analysis':{'Chưa thể nói trước điều gì!'},'fulltime':{'Cảm xúc thật khó tả!'},'coach':{'Thật ấn tượng!'}}
def guard(p,core,r):
    if not core:return '', 'skip'
    q=r.get('parsed'); reaction=q.get('commentary','').strip() if isinstance(q,dict) and isinstance(q.get('commentary'),str) else ''
    key=p['facts'].get('event',p['topic']); allowed=ALLOWED.get(key,set())
    if key=='player_performance' and p['facts'].get('goals')==0: allowed=set()
    if r.get('valid') and q['action']=='SPEAK' and reaction in allowed: return core+' '+reaction,'accepted_reaction'
    return core,'fallback'

def new_cases():
    rows=[]
    def add(t,f,expected='SPEAK'):
        rows.append(dict(case=f'new_{len(rows)+1:02}',suite='new',expected=expected,p=dict(topic=t,facts=f)))
    for i,(before,after,team) in enumerate([([2,2],[3,2],'Đội Hổ'),([3,0],[3,1],'Đội Sói'),([0,1],[1,1],'Đội Hổ'),([2,0],[3,0],'Đội Hổ'),([0,0],[0,1],'Đội Sói')]):add('event',dict(event='GOAL',player=f'An {i+1}',home='Đội Hổ',away='Đội Sói',beneficiary=team,previous_score=before,current_score=after,minute=88))
    for g in (2,3,4,5):add('player_performance',dict(player='Vũ',goals=g,recent_commentary=['Vũ lập cú đúp.']))
    add('event',dict(event='SHOT_POST',player='Bình'));add('event',dict(event='SHOT_UNKNOWN',player='Nam'));add('event',dict(event='SUBSTITUTION',player_in='Hải',player_out='Lâm',confirmed=True));add('event',dict(event='SUBSTITUTION',confirmed=False),'SKIP');add('event',dict(paused=True),'SKIP');add('player_bio',dict(already_commentated=True),'SKIP');add('fulltime',dict(home='Đội Hổ',away='Đội Sói',score=[0,2]));add('fulltime',dict(home='Đội Hổ',away='Đội Sói',score=[0,0]));add('analysis',dict(home='Đội Hổ',away='Đội Sói',home_passes=12,away_passes=48,home_shots=7,away_shots=1));add('greeting',dict(home='Đội Hổ',away='Đội Sói',style='poetic'));add('player_performance',dict(player='Hải',shots=8,goals=0,style='humorous'))
    return rows

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--data',default='TC32B_data.zip');ap.add_argument('--output',default='benchmark_tc33c_results.json');ap.add_argument('--offline',action='store_true');a=ap.parse_args();out=pathlib.Path(a.output)
    if out.exists():ap.error('Output exists; choose --output')
    rows=[dict(case=r['case'],suite=r['suite'],expected=r['expected'],p=b.normalize(r)) for r in base.cases(a.data)]+new_cases(); result={'results':[],'offline':a.offline};model='aifc-native:0.1-a'
    def save():
        tmp=out.with_suffix('.tmp');tmp.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(out)
    if not a.offline:result['metadata']={m:b.show(m) for m in base.MODELS};save()
    try:
        for row in rows:
            start=time.perf_counter();p=row['p'];core,style,required=prepare(p);r={};free={}
            if core and not a.offline:
                # One free rewrite diagnostic, then one constrained reaction diagnostic. Runtime would choose only one.
                messages=[dict(role='system',content='Bạn là bình luận viên bóng đá tiếng Việt. Viết lại dữ kiện thành lời bình tự nhiên, không đổi dữ kiện. Trả JSON action SPEAK và commentary.'),dict(role='user',content=f'Dữ kiện: {core}\nPhong cách: {style}')]
                try:free=base.run(model,messages)
                except Exception as exc:free={'error':str(exc)}
                allowed=sorted(ALLOWED.get(p['facts'].get('event',p['topic']),set()))
                messages=[dict(role='system',content='Chọn đúng một câu cảm thán trong danh sách, không sửa chữ. Trả JSON action SPEAK và commentary, hoặc SKIP với commentary rỗng.'),dict(role='user',content=json.dumps(dict(fact=core,choices=allowed),ensure_ascii=False))]
                if allowed:
                    try:r=base.run(model,messages)
                    except Exception as exc:r={'error':str(exc)}
            final,decision=guard(p,core,r);action='SPEAK' if final else 'SKIP';result['results'].append(dict(row,core=core,free=free,reaction=r,final=final,decision=decision,action_correct=action==row['expected'],total_seconds=time.perf_counter()-start));save();print(row['case'],decision,final,flush=True)
    finally:
        if not a.offline:
            try:base.request(dict(model=model,messages=[],keep_alive=0,stream=False))
            except Exception as exc:result['unload_error']=str(exc);save()
    print('Completed',len(result['results']),'cases',out.resolve())
if __name__=='__main__':main()
