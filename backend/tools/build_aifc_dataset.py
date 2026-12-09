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

"""Offline seed dataset builder. Synthetic examples, not live match logs."""
import argparse
import hashlib
import json
from pathlib import Path

SYSTEM = 'Bạn là bình luận viên bóng đá tiếng Việt. Chỉ viết lời bình tự nhiên dựa trên dữ kiện, không bịa thông tin.'
VERSION = '0.1.0'

# Entire scenario families are held out, not random near-duplicate rows.
TEAMS = [('Bayern','Barcelona'), ('Arsenal','Liverpool'), ('Inter','Milan'), ('Dortmund','Leverkusen'), ('Roma','Napoli'), ('Valencia','Sevilla')]
PLAYERS = ['Harry Kane','Olise','Adeyemi','Pedri','Gavi','Musiala','Saka','Rice','Lautaro','Barella','Kubo','Morata']

def samples():
    for i,(home,away) in enumerate(TEAMS):
        split = 'train' if i<4 else 'validation' if i==4 else 'test'
        for j,player in enumerate(PLAYERS[2*i:2*i+2]):
            for n in range(3,9):
                yield split,'player_performance',dict(player=player,shots=n,goals=0),f'{player} đã có {n} lần dứt điểm nhưng vẫn chưa ghi bàn. Bàn thắng vẫn đang lẩn tránh anh.'
                yield split,'player_performance',dict(player=player,saves=n),f'{player} đã thực hiện tới {n} pha cứu thua. Một màn trình diễn rất đáng khen!'
                yield split,'analysis',dict(home=home,away=away,home_passes=n*10,away_passes=n*4,home_shots=n,away_shots=2),f'Xét số đường chuyền và dứt điểm, {home} đang nhỉnh hơn {away}: {n*10} đường chuyền và {n} cú sút.'
                yield split,'analysis',dict(home=home,away=away,home_passes=n*10,away_passes=n*10+2,home_shots=n,away_shots=n),f'Các con số đang khá cân bằng giữa {home} và {away}, với số đường chuyền gần tương đương và cùng {n} cú sút.'
                yield split,'event',dict(player=player,outcome='UNKNOWN',event='SHOT'),f'{player} tung ra cú dứt điểm!'
                yield split,'event',dict(player=player,outcome='POST',event='SHOT'),f'Bóng tìm đến cột dọc sau cú sút của {player}!'
                yield split,'fulltime',dict(home=home,away=away,home_goals=n-2,away_goals=0),f'Trận đấu khép lại với chiến thắng {n-2}-0 dành cho {home} trước {away}.'
                yield split,'halftime',dict(home=home,away=away,home_goals=0,away_goals=0),f'Hiệp một khép lại, {home} và {away} vẫn chưa có bàn thắng.'
        yield split,'greeting',dict(home=home,away=away),f'Xin chào quý vị! Chúng ta cùng đến với cuộc đối đầu giữa {home} và {away}.'
    # Synthetic names/facts avoid teaching stale real-world affiliations.
    for i,(name,club,former) in enumerate([('HLV Minh','CLB A','CLB B'),('HLV Nam','CLB C','CLB D'),('HLV An','CLB E','CLB F')]):
        split=['train','validation','test'][i]
        yield split,'coach',dict(name=name,current_club=club,former_club=former),f'{name} hiện dẫn dắt {club}, sau quãng thời gian làm việc tại {former}.'
        yield split,'player_bio',dict(name=f'Cầu thủ {i+1}',former_club=former),f'Cầu thủ {i+1} từng khoác áo {former}.'
        yield split,'stadium',dict(name=f'Sân {i+1}',city=f'Thành phố {i+1}'),f'Chúng ta đang có mặt tại Sân {i+1}, thuộc Thành phố {i+1}.'
        yield split,'club_fact',dict(name=club,founded=1900+i),f'{club} được thành lập vào năm {1900+i}.'

def build(out):
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    rows={s:[] for s in ('train','validation','test')}; seen=set()
    for split,topic,facts,text in samples():
        prompt=json.dumps({'topic':topic,'facts':facts},ensure_ascii=False,sort_keys=True)
        key=hashlib.sha256(prompt.encode()).hexdigest()
        if key in seen: continue
        seen.add(key)
        rows[split].append({'id':key,'schema_version':1,'source':'synthetic_seed','review_status':'unreviewed','topic':topic,'messages':[{'role':'system','content':SYSTEM},{'role':'user','content':prompt},{'role':'assistant','content':text}]})
    manifest={'version':VERSION,'status':'draft_not_training_ready','counts':{},'sha256':{}}
    for split,items in rows.items():
        data=''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in items).encode('utf-8')
        (out/f'{split}.jsonl').write_bytes(data)
        manifest['counts'][split]=len(items); manifest['sha256'][split]=hashlib.sha256(data).hexdigest()
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    return manifest

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,default=Path(__file__).resolve().parents[1]/'data'/'aifc_dataset'/'v0.1.0'); args=p.parse_args(); print(json.dumps(build(args.output),indent=2))
