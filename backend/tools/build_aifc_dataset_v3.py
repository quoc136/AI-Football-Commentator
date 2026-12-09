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

"""Offline, curated scenario seed; not an approved training release."""
import argparse, hashlib, json
from pathlib import Path
from collections import Counter
VERSION='0.3.0'
SYSTEM='Bạn là bình luận viên bóng đá tiếng Việt. Chỉ dùng dữ kiện được cung cấp. Trả JSON action SPEAK hoặc SKIP và commentary; SKIP có commentary rỗng. Không giải thích.'
SPLITS=('train','validation','test')
def scenarios():
    # Independent scenario families assigned to one split, not randomized name copies.
    def row(split,group,topic,facts,text):
        return split,group,topic,facts,text
    for split,group,h,a,p,before,after,minute,text in [
        ('train','opening','Bayern','Barcelona','Harry Kane',[0,0],[1,0],15,'Harry Kane! Bàn mở tỷ số cho Bayern!'),
        ('train','late_equalizer','Dortmund','Milan','Karim Adeyemi',[1,2],[2,2],89,'Adeyemi gỡ hòa cho Dortmund ở phút 89!'),
        ('train','consolation','Barcelona','Bayern','Pedri',[0,4],[1,4],78,'Pedri ghi bàn cho Barcelona, nhưng cách biệt vẫn còn ba bàn.'),
        ('validation','late_lead','Arsenal','Chelsea','Bukayo Saka',[2,2],[3,2],88,'Saka đưa Arsenal vượt lên dẫn trước ở phút 88!'),
        ('test','away_lead','Roma','Napoli','Matteo Riva',[1,1],[1,2],75,'Matteo Riva đưa Napoli vượt lên, tỷ số 1-2!')]:
        yield row(split,group,'event',dict(event='GOAL',home=h,away=a,player=p,beneficiary=h if after[0]>before[0] else a,previous_score=before,current_score=after,minute=minute),text)
    entries=[
    ('train','own_goal','event',{'event':'OWN_GOAL','player':'Marco Rossi','player_team':'Milan','beneficiary':'Roma','previous_score':[0,0],'current_score':[1,0],'home':'Roma','away':'Milan'},'Một bàn phản lưới của Marco Rossi! Roma được hưởng bàn thắng.'),
    ('train','unknown_shot','event',{'event':'SHOT_UNKNOWN','player':'Michael Olise'},'Olise tung ra cú dứt điểm!'),
    ('train','post','event',{'event':'SHOT_POST','player':'Lê Minh'},'Ôi, cột dọc! Cú sút của Lê Minh không thành bàn.'),
    ('train','miss','event',{'event':'SHOT_OFF_TARGET','player':'Luis Vega'},'Luis Vega dứt điểm ra ngoài mất rồi!'),
    ('validation','bar','event',{'event':'SHOT_BAR','player':'Kenji Sato'},'Bóng trúng xà ngang sau cú sút của Kenji Sato!'),
    ('test','unknown_shot_no_player','event',{'event':'SHOT_UNKNOWN','team':'Roma'},'Một pha dứt điểm của Roma!'),
    ('train','confirmed_sub','event',{'event':'SUBSTITUTION','confirmed':True,'player_in':'Gavi','player_out':'Pedri'},'Gavi vào sân thay cho Pedri.'),
    ('test','unconfirmed_sub','event',{'event':'SUBSTITUTION','confirmed':False,'player_in':'Leo Costa','player_out':'Rui Silva'},''),
    ('train','yellow','event',{'event':'YELLOW_CARD','player':'Joshua Kimmich'},'Thẻ vàng dành cho Kimmich.'),
    ('validation','red','event',{'event':'RED_CARD','player':'Rui Silva'},'Rui Silva nhận thẻ đỏ và phải rời sân.'),
    ('train','offside','event',{'event':'OFFSIDE','player':'Serge Gnabry'},'Gnabry đã rơi vào thế việt vị.'),
    ('train','dominance','analysis',{'home':'Bayern','away':'Barcelona','home_passes':60,'away_passes':20,'home_shots':9,'away_shots':2,'possession':None},'Bayern vượt trội về số đường chuyền lẫn số lần dứt điểm.'),
    ('validation','mixed','analysis',{'home':'Roma','away':'Milan','home_passes':20,'away_passes':60,'home_shots':8,'away_shots':2,'possession':None},'Milan chuyền bóng nhiều hơn, nhưng Roma lại có nhiều pha dứt điểm hơn.'),
    ('test','balanced','analysis',{'home':'Arsenal','away':'Chelsea','home_passes':32,'away_passes':34,'home_shots':4,'away_shots':4,'possession':None},'Số đường chuyền khá sát nhau, và mỗi đội đều có bốn cú sút.'),
    ('train','insufficient','analysis',{'home_passes':1,'away_passes':0,'home_shots':0,'away_shots':0,'possession':None},''),
    ('train','humor_misses','player_performance',{'player':'Adeyemi','shots':6,'goals':0,'style':'humorous'},'Adeyemi đã thử vận may sáu lần, nhưng bàn thắng vẫn chưa chịu xuất hiện!'),
    ('validation','humor_post','player_performance',{'player':'Luis Vega','shots':3,'woodwork_hits':2,'goals':0,'style':'humorous'},'Luis Vega hôm nay có vẻ có duyên với khung gỗ hơn là mành lưới!'),
    ('train','saves','player_performance',{'player':'Manuel Neuer','saves':7},'Bảy pha cứu thua! Neuer đang có một màn trình diễn rất đáng khen.'),
    ('train','brace','player_performance',{'player':'Harry Kane','goals':2},'Một cú đúp cho Harry Kane!'),
    ('validation','hat_trick','player_performance',{'player':'Kenji Sato','goals':3},'Hat-trick cho Kenji Sato! Một ngày thi đấu đáng nhớ.'),
    ('test','poker','player_performance',{'player':'Matteo Riva','goals':4},'Bốn bàn thắng cho Matteo Riva! Thật ấn tượng!'),
    ('train','repeat','player_performance',{'player':'Adeyemi','shots':3,'goals':0,'recent_commentary':['Adeyemi đã có ba cú sút nhưng chưa ghi bàn.']},''),
    ('test','new_milestone','player_performance',{'player':'Leo Costa','goals':3,'recent_commentary':['Leo Costa đã lập cú đúp.']},'Leo Costa đã hoàn tất cú hat-trick!'),
    ('train','former_club','player_bio',{'name':'Harry Kane','former_club':'Tottenham','current_club':None},'Harry Kane từng khoác áo Tottenham.'),
    ('train','coach_achievement','coach',{'name':'Hansi Flick','achievement':'Vô địch Champions League 2020 cùng Bayern'},'Hansi Flick từng đưa Bayern đến chức vô địch Champions League năm 2020.'),
    ('validation','knowledge_missing','player_bio',{'name':'Rui Silva','knowledge':None},''),
    ('train','stadium','stadium',{'name':'Allianz Arena','city':'Munich'},'Chúng ta đang đến với Allianz Arena tại Munich.'),
    ('train','greeting','greeting',{'home':'Roma','away':'Milan'},'Xin chào quý vị! Roma và Milan chuẩn bị bước vào cuộc so tài.'),
    ('train','half_draw','halftime',{'home':'Bayern','away':'Barcelona','score':[0,0]},'Hiệp một khép lại mà chưa có bàn thắng nào.'),
    ('validation','half_lead','halftime',{'home':'Arsenal','away':'Chelsea','score':[2,1]},'Arsenal bước vào giờ nghỉ với lợi thế dẫn trước 2-1.'),
    ('train','final_win','fulltime',{'home':'Roma','away':'Milan','score':[1,2]},'Hết giờ! Milan giành chiến thắng 2-1 trước Roma.'),
    ('test','final_draw','fulltime',{'home':'Napoli','away':'Lazio','score':[2,2]},'Trận đấu khép lại với tỷ số hòa 2-2.')]
    yield from entries

def dump(obj): return json.dumps(obj,ensure_ascii=False,sort_keys=True)
def build(out):
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    rows={s:[] for s in SPLITS}; groups={}; seen=set()
    for split,group,topic,facts,text in scenarios():
        if group in groups and groups[group]!=split: raise ValueError('group leakage')
        groups[group]=split
        prompt=dump({'topic':topic,'facts':facts}); key=hashlib.sha256(prompt.encode()).hexdigest()
        if key in seen: raise ValueError('duplicate prompt')
        seen.add(key)
        target={'action':'SPEAK' if text else 'SKIP','commentary':text}
        rows[split].append(dict(id=key,group=group,topic=topic,schema_version=2,source='curated_synthetic_v3',review_status='unreviewed',messages=[dict(role='system',content=SYSTEM),dict(role='user',content=prompt),dict(role='assistant',content=dump(target))]))
    manifest=dict(version=VERSION,status='draft_not_training_ready',counts={},sha256={},actions=dict(Counter(json.loads(r['messages'][2]['content'])['action'] for rs in rows.values() for r in rs)))
    for split,rs in rows.items():
        data=(''.join(dump(r)+'\n' for r in rs)).encode(); (out/f'{split}.jsonl').write_bytes(data); manifest['counts'][split]=len(rs); manifest['sha256'][split]=hashlib.sha256(data).hexdigest()
    (out/'manifest.json').write_text(dump(manifest),encoding='utf-8'); return manifest
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,default=Path(__file__).resolve().parents[1]/'data/aifc_dataset'/VERSION); print(json.dumps(build(p.parse_args().output),indent=2))
