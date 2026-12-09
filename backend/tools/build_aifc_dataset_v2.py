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

"""Offline draft corpus. No runtime dependencies or automatic approval."""
import argparse, csv, hashlib, json
from collections import Counter
from pathlib import Path
if __package__:
    from .build_aifc_dataset import SYSTEM
else:
    from build_aifc_dataset import SYSTEM

VERSION='0.2.0'
SPLITS=('train','validation','test')

def scenarios():
    for split, prefix, count in [('train','A',24),('validation','B',6),('test','C',6)]:
        for i in range(count):
            h,a,p,q=f'CLB {prefix}{i} X',f'CLB {prefix}{i} Y',f'Cầu thủ {prefix}{i} M',f'Cầu thủ {prefix}{i} N'
            group=f'{prefix}{i}'
            n=3+i%5; minute=50+i%35
            def row(topic,facts,text): return split,group,topic,facts,text
            yield row('event',dict(event='GOAL',player=p,team=h,minute=minute,home_goals=2,away_goals=1),f'Vào rồi! {p} ghi bàn, đưa tỷ số lên 2-1 cho {h}!')
            yield row('event',dict(event='GOAL',player=q,team=a,minute=89,home_goals=1,away_goals=1),f'{q}! Bàn gỡ hòa ở phút 89, tỷ số bây giờ là 1-1!')
            yield row('event',dict(event='SHOT',player=p,outcome='UNKNOWN'),[f'{p} quyết định dứt điểm!',f'Cú sút của {p}!',f'{p} tung ra cú sút!'][i%3])
            yield row('event',dict(event='SHOT',player=p,outcome='POST'),f'Ôi, cột dọc! Cú sút của {p} đã đưa bóng trúng cột dọc!')
            yield row('event',dict(event='SHOT',player=p,outcome='OFF_TARGET'),f'{p} dứt điểm nhưng bóng đi ra ngoài.')
            yield row('event',dict(event='SUBSTITUTION',player_in=q,player_out=p,confirmed=True),f'{q} vào sân thay cho {p}.')
            yield row('event',dict(event='YELLOW_CARD',player=p),f'Thẻ vàng dành cho {p}.')
            yield row('event',dict(event='RED_CARD',player=q),f'{q} phải rời sân sau khi nhận thẻ đỏ!')
            yield row('event',dict(event='OFFSIDE',player=p),f'{p} đã rơi vào thế việt vị.')
            yield row('analysis',dict(home=h,away=a,minute=minute,home_passes=n*10,away_passes=n*4,home_shots=n,away_shots=1,possession=None),f'{h} đang vượt trội về cả số đường chuyền lẫn số lần dứt điểm. {a} cần tạo thêm cơ hội.')
            yield row('analysis',dict(home=h,away=a,home_passes=20,away_passes=60,home_shots=8,away_shots=2,possession=None),f'{a} chuyền bóng nhiều hơn, nhưng {h} lại dứt điểm nhiều hơn. Hai đội có những điểm mạnh khác nhau xét theo các con số này.')
            yield row('analysis',dict(home=h,away=a,home_passes=1,away_passes=0,home_shots=0,away_shots=0,possession=None), 'Còn quá ít dữ liệu để nhận xét thế trận lúc này.')
            yield row('player_performance',dict(player=p,shots=n,goals=0,last_shot='OFF_TARGET',style='humorous'),[f'{p} rất chịu khó dứt điểm, chỉ có bàn thắng là vẫn chưa chịu xuất hiện!',f'{p} đã thử vận may {n} lần, nhưng bàn thắng vẫn còn đang trốn!',f'{p} có vẻ chưa tìm được chìa khóa mở cửa khung thành hôm nay!'][i%3])
            yield row('player_performance',dict(player=q,saves=n),f'{n} pha cứu thua của {q}! Một màn trình diễn đáng khen.')
            yield row('player_performance',dict(player=p,goals=3),f'Một cú hat-trick cho {p}! Quá ấn tượng!')
            yield row('player_bio',dict(name=p,former_club=a,current_club=None),f'{p} từng khoác áo {a}.')
            yield row('coach',dict(name=q,current_club=h,former_club=a),f'{q} hiện dẫn dắt {h}, sau thời gian từng làm việc tại {a}.')
            yield row('halftime',dict(home=h,away=a,home_goals=0,away_goals=0),f'Hiệp một kết thúc với tỷ số 0-0 giữa {h} và {a}.')
            yield row('fulltime',dict(home=h,away=a,home_goals=1,away_goals=2),f'Hết giờ! {a} giành chiến thắng 2-1 trước {h}.')
            yield row('fulltime',dict(home=h,away=a,home_goals=2,away_goals=2),f'Trận đấu khép lại với tỷ số hòa 2-2 giữa {h} và {a}.')
            yield row('player_performance',dict(player=p,shots=n,goals=0,recent_commentary=[f'{p} đã có {n} cú sút nhưng chưa ghi bàn.']),f'Bàn thắng vẫn chưa đến với {p}, dù anh đã rất tích cực dứt điểm.')

def build(out):
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    rows={s:[] for s in SPLITS}; seen=set(); topics=Counter()
    for split,group,topic,facts,text in scenarios():
        prompt=json.dumps(dict(topic=topic,facts=facts),ensure_ascii=False,sort_keys=True)
        key=hashlib.sha256(prompt.encode()).hexdigest()
        if key in seen: raise ValueError('duplicate prompt')
        seen.add(key); topics[topic]+=1
        rows[split].append(dict(id=key,schema_version=1,group=group,source='synthetic_v2',review_status='unreviewed',topic=topic,messages=[dict(role='system',content=SYSTEM),dict(role='user',content=prompt),dict(role='assistant',content=text)]))
    manifest=dict(version=VERSION,status='draft_not_training_ready',counts={},sha256={},topics=dict(topics))
    for split,items in rows.items():
        data=''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in items).encode(); (out/f'{split}.jsonl').write_bytes(data)
        manifest['counts'][split]=len(items); manifest['sha256'][split]=hashlib.sha256(data).hexdigest()
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    return manifest

def review_export(root,output):
    with Path(output).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f); w.writerow(['id','split','topic','facts','commentary','decision','corrected_commentary'])
        for split in SPLITS:
            for line in (Path(root)/f'{split}.jsonl').read_text(encoding='utf-8').splitlines():
                r=json.loads(line); w.writerow([r['id'],split,r['topic'],r['messages'][1]['content'],r['messages'][2]['content'],'',''])

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,default=Path(__file__).resolve().parents[1]/'data/aifc_dataset'/VERSION); p.add_argument('--review-csv',type=Path); a=p.parse_args(); print(json.dumps(build(a.output),indent=2));
    if a.review_csv: review_export(a.output,a.review_csv)
