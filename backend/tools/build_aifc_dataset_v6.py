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

"""Curated language expansion, offline only. Never overwrite a review directory."""
import argparse, csv, hashlib, json
from pathlib import Path
from collections import Counter
if __package__:
    from .build_aifc_dataset_v5 import norm, SYSTEM, dump, SPLITS
else:
    from build_aifc_dataset_v5 import norm, SYSTEM, dump, SPLITS

def additions():
    return [
('greeting','l6_verse',dict(home='Hà Nội',away='Nam Định',style='poetic'),'Sân xanh đón bước chân người,\nBóng lăn gửi những tiếng cười gần xa. Xin chào quý vị đến với Hà Nội và Nam Định!'),
('greeting','l6_rhyme',dict(home='Inter',away='Torino',style='poetic'),'Có hẹn thì phải đến nơi, có bóng đá thì phải có lời chào nhau! Xin chào quý vị, Inter và Torino sắp so tài!'),
('greeting','l6_plain',dict(home='Lille',away='Rennes',style='professional'),'Xin kính chào quý vị! Lille và Rennes là hai đội góp mặt trong trận đấu hôm nay.'),
('greeting','l6_joke',dict(home='Fulham',away='Everton',style='humorous'),'Xin mời quý vị chọn chỗ ngồi thật thoải mái, còn chuyện đứng ngồi không yên cứ để Fulham và Everton lo!'),
('greeting','l6_story',dict(home='Bologna',away='Parma',style='storytelling'),'Chưa ai biết câu chuyện hôm nay sẽ kết thúc ra sao. Chào mừng quý vị đến với Bologna và Parma!'),
('greeting','l6_no_stadium',dict(home='Osasuna',away='Getafe',stadium=None),'Xin chào quý vị! Hôm nay chúng ta cùng theo dõi Osasuna đối đầu Getafe.'),
('event','l6_post',dict(event='SHOT_POST',player='Minh An',minute=83),'Minh An! Ôi, bóng tìm đến cột dọc! Tiếc quá!'),
('event','l6_unknown',dict(event='SHOT_UNKNOWN',player='Tomas Rey'),'Tomas Rey tung cú dứt điểm!'),
('event','l6_late_goal',dict(event='GOAL',home='Lille',away='Rennes',player='Noé Martin',beneficiary='Lille',previous_score=[1,1],current_score=[2,1],minute=90),'Vào rồi! Noé Martin! Lille vượt lên ở phút 90, hai một rồi!'),
('event','l6_early_goal',dict(event='GOAL',home='Parma',away='Bologna',player='Luca Neri',beneficiary='Parma',previous_score=[0,0],current_score=[1,0],minute=4),'Luca Neri mở tỷ số! Parma có bàn thắng ngay phút thứ tư!'),
('event','l6_saved',dict(event='SHOT_SAVED',goalkeeper='Minh Sơn'),'Minh Sơn cứu thua! Khung thành vẫn đứng vững!'),
('event','l6_offside',dict(event='OFFSIDE',player='Tomas Rey'),'Tomas Rey đã rơi vào thế việt vị.'),
('event','l6_sub',dict(event='SUBSTITUTION',confirmed=True,player_in='Luca Neri',player_out='Marco Belli'),'Luca Neri vào sân thay Marco Belli. Chờ xem anh sẽ mang đến điều gì.'),
('event','l6_pause',dict(event='GOAL',paused=True),''),
('analysis','l6_pass_only',dict(home='Parma',away='Bologna',home_passes=60,away_passes=15,home_shots=None,away_shots=None),'Parma đã thực hiện số đường chuyền gấp bốn lần Bologna.'),
('analysis','l6_shots_only',dict(home='Lille',away='Rennes',home_shots=1,away_shots=8),'Rennes đã dứt điểm tám lần, trong khi Lille mới có một lần thử sức.'),
('analysis','l6_no_data',dict(enough_data=False),''),
('player_performance','l6_woodwork',dict(player='Tomas Rey',woodwork=3,goals=0,style='humorous'),'Ba lần chạm khung gỗ! Rey ơi, hôm nay anh và khung thành có duyên quá mà bàn thắng thì chưa thấy đâu.'),
('player_performance','l6_keeper',dict(player='Minh Sơn',saves=6),'Sáu pha cứu thua của Minh Sơn! Một ngày làm việc thật bận rộn và đáng khen.'),
('player_performance','l6_repeat',dict(player='Minh Sơn',saves=6,new_information=False,recent_commentary=['Minh Sơn đã cứu thua sáu lần.']),''),
('halftime','l6_halftime',dict(home='Parma',away='Bologna',score=[0,0]),'Hiệp một khép lại mà chưa có bàn thắng. Hẹn quý vị ở hiệp hai!'),
('fulltime','l6_comeback',dict(home='Lille',away='Rennes',score=[3,2],score_history=[[0,0],[0,1],[0,2],[1,2],[2,2],[3,2]]),'Hết giờ! Từ chỗ bị dẫn hai bàn, Lille đã thắng Rennes ba hai. Một màn trở lại đáng nhớ!'),
('coach','l6_transition',dict(name='HLV An',knowledge={'summary':'Từng dẫn dắt đội B.'},knowledge_verified=True,recent_commentary=['Đội hình đã được công bố.']),'Đó là những cái tên ra sân. Còn trên băng ghế chỉ đạo, HLV An từng có thời gian dẫn dắt đội B.'),
('club_fact','l6_unverified',dict(home='Parma',away='Bologna',knowledge_verified=False),''),
    ]

def build(out, baseline):
    out,baseline=Path(out),Path(baseline)
    if out.exists(): raise FileExistsError('Choose a new output directory to preserve reviews')
    m=json.loads((baseline/'manifest.json').read_text(encoding='utf-8'))
    if m['version']!='0.5.0': raise ValueError('expected 0.5.0')
    raw={s:(baseline/f'{s}.jsonl').read_bytes() for s in SPLITS}
    for s,b in raw.items():
        if hashlib.sha256(b).hexdigest()!=m['sha256'][s]: raise ValueError('baseline hash mismatch')
        if s!='train' and m['frozen_evaluation'][s]!=m['sha256'][s]: raise ValueError('evaluation changed')
    rows={s:[json.loads(x) for x in b.splitlines()] for s,b in raw.items()}
    groups={r['group'] for rs in rows.values() for r in rs}; prompts={norm(r['messages'][1]['content']) for rs in rows.values() for r in rs}
    for topic,group,facts,line in additions():
        prompt=dump(dict(topic=topic,facts=facts)); key=norm(prompt)
        if group in groups or key in prompts: raise ValueError('duplicate')
        groups.add(group); prompts.add(key)
        rows['train'].append(dict(id=hashlib.sha256(prompt.encode()).hexdigest(),group=group,topic=topic,schema_version=2,source='curated_synthetic_v6',review_status='unreviewed',messages=[dict(role='system',content=SYSTEM),dict(role='user',content=prompt),dict(role='assistant',content=dump(dict(action='SPEAK' if line else 'SKIP',commentary=line)))]))
    out.mkdir(parents=True,exist_ok=False)
    manifest=dict(version='0.6.0',status='draft_not_training_ready',counts={},sha256={},frozen_evaluation=m['frozen_evaluation'],actions=dict(Counter(json.loads(r['messages'][2]['content'])['action'] for rs in rows.values() for r in rs)))
    for s,rs in rows.items():
        b=raw[s] if s!='train' else ''.join(dump(r)+'\n' for r in rs).encode('utf-8'); (out/f'{s}.jsonl').write_bytes(b); manifest['counts'][s]=len(rs); manifest['sha256'][s]=hashlib.sha256(b).hexdigest()
    with (out/'review.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f); w.writerow(['split','id','group','topic','input','target','decision','edited_target','notes'])
        for s,rs in rows.items():
            for r in rs: w.writerow([s,r['id'],r['group'],r['topic'],r['messages'][1]['content'],r['messages'][2]['content'],'','',''])
    (out/'manifest.json').write_text(dump(manifest),encoding='utf-8'); return manifest

if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]/'data/aifc_dataset'; p=argparse.ArgumentParser(); p.add_argument('--baseline',type=Path,default=root/'0.5.0'); p.add_argument('--output',type=Path,default=root/'0.6.0'); a=p.parse_args(); print(json.dumps(build(a.output,a.baseline),indent=2))
