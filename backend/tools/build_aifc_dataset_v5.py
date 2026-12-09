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

"""Offline curated expansion; preserve v4 evaluation bytes; no automatic approval."""
import argparse, csv, hashlib, json, re, unicodedata
from pathlib import Path
from collections import Counter
if __package__:
    from .build_aifc_dataset_v4 import SYSTEM
    from .build_aifc_dataset_v3 import dump, SPLITS
else:
    from build_aifc_dataset_v4 import SYSTEM
    from build_aifc_dataset_v3 import dump, SPLITS

def additions():
    # New training cases only; no generated name permutations.
    yield from [
('greeting','opening_verse_new',dict(home='Sevilla',away='Valencia',style='poetic'),'Sân xanh đã đợi từ lâu,\nHôm nay ai sẽ ghi dấu trong lòng? Xin chào quý vị đến với Sevilla và Valencia!'),
('greeting','opening_playful_new',dict(home='Celtic',away='Rangers',style='humorous'),'Xin quý vị giữ chặt chiếc điều khiển, đừng chuyển kênh vội! Celtic và Rangers sắp bước vào cuộc so tài.'),
('greeting','opening_direct_new',dict(home='Hà Nội',away='Nam Định',style='warm'),'Chào những người yêu bóng đá! Hôm nay chúng ta có cuộc hẹn với Hà Nội và Nam Định.'),
('greeting','opening_unknown_venue',dict(home='Nice',away='Lens',stadium=None,style='storytelling'),'Mỗi trận đấu là một câu chuyện chưa có hồi kết. Hãy cùng Nice và Lens viết những dòng đầu tiên!'),
('greeting','opening_short_budget',dict(home='Brest',away='Nantes',style='professional',word_budget=15),'Xin chào quý vị! Brest và Nantes chuẩn bị so tài.'),
('event','goal_away_opening',dict(event='GOAL',home='Lens',away='Nice',player='Amine Diallo',beneficiary='Nice',previous_score=[0,0],current_score=[0,1],minute=3),'Diallo! Vào rồi! Nice mở tỷ số ngay phút thứ ba!'),
('event','goal_retake_lead',dict(event='GOAL',home='Sevilla',away='Valencia',player='Pablo Gil',beneficiary='Sevilla',previous_score=[1,1],current_score=[2,1],score_history=[[0,0],[1,0],[1,1],[2,1]],minute=62),'Gil đưa Sevilla trở lại thế dẫn bàn! Họ đã từng bị gỡ hòa, nhưng giờ lại có lợi thế.'),
('event','goal_away_comeback',dict(event='GOAL',home='Brest',away='Nantes',player='Hugo Marin',beneficiary='Nantes',previous_score=[1,1],current_score=[1,2],score_history=[[0,0],[1,0],[1,1],[1,2]],minute=84),'Marin! Nantes đã đảo ngược tình thế, từ bị dẫn đến vượt lên ở phút 84!'),
('event','goal_no_scorer',dict(event='GOAL',home='Celtic',away='Rangers',player=None,beneficiary='Celtic',previous_score=[1,0],current_score=[2,0]),'Vào rồi! Celtic nhân đôi cách biệt!'),
('event','goal_unknown_before',dict(event='GOAL',home='Nice',away='Lens',player='Amine Diallo',beneficiary='Nice',previous_score=None,current_score=[2,1]),'Diallo ghi bàn! Tỷ số hiện tại là hai một cho Nice.'),
('event','shot_saved_named',dict(event='SHOT_SAVED',player='Pablo Gil',goalkeeper='Hugo Marin'),'Gil dứt điểm! Không được, Marin đã cứu thua!'),
('event','shot_blocked_named',dict(event='SHOT_BLOCKED',player='Amine Diallo',blocker='Pablo Gil'),'Gil đã chặn được cú dứt điểm của Diallo!'),
('event','shot_unknown_distance',dict(event='SHOT_UNKNOWN',player='Hugo Marin',distance=None),'Marin tung cú sút!'),
('event','sub_double_confirmed',dict(event='SUBSTITUTION',confirmed=True,changes=[dict(player_in='Lê An',player_out='Trần Bình'),dict(player_in='Vũ Sơn',player_out='Phạm Hải')]),'Hai sự thay đổi: Lê An thay Trần Bình, còn Vũ Sơn vào sân thay Phạm Hải.'),
('event','penalty_awarded_not_taken',dict(event='PENALTY_KICK',awarded=True,taken=False,team='Lens'),'Penalty cho Lens! Cơ hội đang ở trước mắt họ.'),
('analysis','passes_only',dict(home='Nice',away='Lens',home_passes=60,away_passes=15,home_shots=None,away_shots=None,possession=None),'Nice thực hiện số đường chuyền gấp bốn lần Lens. Còn khả năng dứt điểm thì chúng ta chưa có đủ số liệu để so sánh.'),
('analysis','shots_only',dict(home='Brest',away='Nantes',home_shots=1,away_shots=8,home_passes=None,away_passes=None),'Nantes đang vượt trội về số lần dứt điểm, tám so với một của Brest.'),
('analysis','zero_shots_many_passes',dict(home='Sevilla',away='Valencia',home_passes=75,away_passes=30,home_shots=0,away_shots=4,style='humorous'),'Sevilla chuyền bóng rất nhiều, nhưng khung thành đối phương vẫn được nghỉ ngơi: họ chưa có cú sút nào.'),
('analysis','insufficient_statistics',dict(home_passes=1,away_passes=0,home_shots=0,away_shots=0,enough_data=False),''),
('player_performance','keeper_defeat',dict(player='Hugo Marin',saves=9,team_score=[0,3]),'Dù đội nhà đang thua ba bàn, Marin vẫn có tới chín pha cứu thua. Một nỗ lực đáng ghi nhận.'),
('player_performance','defender_blocks',dict(player='Lê An',blocks=4),'Lê An đã bốn lần chặn cú sút của đối phương. Anh đang làm rất tốt phần việc của mình.'),
('player_performance','many_shots_no_goal',dict(player='Pablo Gil',shots=7,goals=0,style='humorous'),'Bảy lần thử sức rồi, Gil ơi! Bàn thắng vẫn còn đang làm khó anh.'),
('player_performance','substitute_scores_twice',dict(player='Vũ Sơn',goals=2,entered_as_substitute=True),'Vũ Sơn vào sân từ ghế dự bị và giờ đã có cú đúp. Một sự thay người đầy hiệu quả!'),
('player_performance','repeat_paraphrase',dict(player='Lê An',blocks=4,recent_commentary=['Lê An đã chặn bốn cú sút.'],new_information=False),''),
('coach','coach_verified_fact',dict(name='HLV Minh',knowledge={'summary':'Từng vô địch giải quốc nội cùng đội A.'},knowledge_verified=True),'HLV Minh từng cùng đội A lên ngôi ở giải quốc nội.'),
('coach','coach_missing_fact',dict(name='HLV Sơn',knowledge=None,knowledge_verified=False),''),
('player_bio','game_transfer_separate',dict(name='Pablo Gil',game_team='Lens',knowledge={'summary':'Từng thi đấu cho đội A.'},knowledge_verified=True),'Trong quá khứ, Pablo Gil từng khoác áo đội A.'),
('club_fact','club_unverified_rivalry',dict(home='Nice',away='Brest',knowledge=None,rivalry_verified=False),''),
('stadium','stadium_known_name_only',dict(stadium='Sân Hòa Bình',knowledge=None),'Hôm nay chúng ta có mặt tại sân Hòa Bình.'),
('halftime','halftime_away_lead',dict(home='Lens',away='Nice',score=[0,2]),'Hiệp một khép lại với lợi thế hai bàn cho Nice. Lens còn cả hiệp hai để tìm đường trở lại.'),
('halftime','halftime_scoring_draw',dict(home='Celtic',away='Rangers',score=[2,2]),'Bốn bàn thắng trong hiệp một, chia đều cho hai đội! Tỷ số hai đều, mọi chuyện vẫn còn bỏ ngỏ.'),
('fulltime','final_narrow_away_win',dict(home='Sevilla',away='Valencia',score=[0,1]),'Hết giờ! Valencia giành chiến thắng với cách biệt đúng một bàn trước Sevilla.'),
('fulltime','final_lost_lead_draw',dict(home='Brest',away='Nantes',score=[2,2],score_history=[[0,0],[1,0],[2,0],[2,1],[2,2]]),'Brest từng dẫn hai bàn, nhưng Nantes đã san bằng cách biệt. Trận đấu khép lại với tỷ số hai đều.'),
('fulltime','final_missing_stats',dict(home='Nice',away='Lens',score=[3,0],statistics=None),'Tiếng còi mãn cuộc! Nice thắng Lens ba không.'),
('event','pause_no_speech',dict(event='SHOT_UNKNOWN',player='Pablo Gil',paused=True),''),
('analysis','optional_repeat',dict(home_passes=50,away_passes=20,recent_commentary=['Đội chủ nhà chuyền nhiều hơn.'],new_information=False),''),
]

def norm(s):
    return ' '.join(re.findall(r'\w+',unicodedata.normalize('NFC',s).casefold()))

def build(out, baseline):
    out,baseline=Path(out),Path(baseline)
    if out.resolve()==baseline.resolve(): raise ValueError('output must differ from baseline')
    m=json.loads((baseline/'manifest.json').read_text(encoding='utf-8'))
    if m['version']!='0.4.0': raise ValueError('expected v4')
    rows={}; raw={}; ids=set(); groups=set(); prompts=set()
    for s in SPLITS:
        raw[s]=(baseline/f'{s}.jsonl').read_bytes()
        if hashlib.sha256(raw[s]).hexdigest()!=m['sha256'][s]: raise ValueError('baseline hash mismatch')
        rows[s]=[json.loads(x) for x in raw[s].splitlines()]
        for r in rows[s]:
            ids.add(r['id']); groups.add(r['group']); prompts.add(norm(r['messages'][1]['content']))
    for topic,group,facts,line in additions():
        prompt=dump(dict(topic=topic,facts=facts)); key=hashlib.sha256(prompt.encode()).hexdigest()
        if key in ids or group in groups or norm(prompt) in prompts: raise ValueError('duplicate')
        ids.add(key); groups.add(group); prompts.add(norm(prompt))
        rows['train'].append(dict(id=key,group=group,topic=topic,schema_version=2,source='curated_synthetic_v5',review_status='unreviewed',messages=[dict(role='system',content=SYSTEM),dict(role='user',content=prompt),dict(role='assistant',content=dump(dict(action='SPEAK' if line else 'SKIP',commentary=line)))]))
    out.mkdir(parents=True,exist_ok=False)
    manifest=dict(version='0.5.0',status='draft_not_training_ready',counts={},sha256={},frozen_evaluation=m['sha256'].copy(),topics=dict(Counter(r['topic'] for rs in rows.values() for r in rs)))
    manifest['frozen_evaluation'].pop('train')
    for s in SPLITS:
        data=raw[s] if s!='train' else ''.join(dump(r)+'\n' for r in rows[s]).encode('utf-8')
        (out/f'{s}.jsonl').write_bytes(data); manifest['counts'][s]=len(rows[s]); manifest['sha256'][s]=hashlib.sha256(data).hexdigest()
    manifest['actions']=dict(Counter(json.loads(r['messages'][2]['content'])['action'] for rs in rows.values() for r in rs))
    with (out/'review.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f); w.writerow(['split','id','group','topic','input','target','decision','edited_target','notes'])
        for s,rs in rows.items():
            for r in rs: w.writerow([s,r['id'],r['group'],r['topic'],r['messages'][1]['content'],r['messages'][2]['content'],'','',''])
    (out/'manifest.json').write_text(dump(manifest),encoding='utf-8'); return manifest

if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]/'data/aifc_dataset'
    p=argparse.ArgumentParser(); p.add_argument('--baseline',type=Path,default=root/'0.4.0'); p.add_argument('--output',type=Path,default=root/'0.5.0'); a=p.parse_args(); print(json.dumps(build(a.output,a.baseline),indent=2))
