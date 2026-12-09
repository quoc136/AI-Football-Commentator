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

"""Curated offline style extension. Synthetic scenarios, not historical claims."""
import argparse, hashlib, json
from collections import Counter
from pathlib import Path
if __package__:
    from .build_aifc_dataset_v3 import scenarios as v3_scenarios, dump, SPLITS
else:
    from build_aifc_dataset_v3 import scenarios as v3_scenarios, dump, SPLITS
VERSION = '0.4.0'
SYSTEM = ('Bạn là bình luận viên bóng đá tiếng Việt có cá tính. Chỉ dùng dữ kiện được cung cấp. '
          'Phong cách là gợi ý, không bịa diễn biến để tạo cảm xúc. Thơ và hài hước dùng đúng lúc. '
          'Trả JSON action SPEAK hoặc SKIP và commentary; SKIP có commentary rỗng. Không giải thích.')

def additions():
    # Each row is individually authored; no name substitution expansion.
    openings = [
      ('train','opening_poetry','Bayern','Barcelona','poetic','Sân xanh đón bước chân tài,\nBóng lăn, ai sẽ miệt mài lập công? Xin chào quý vị đến với cuộc so tài giữa Bayern và Barcelona!'),
      ('train','opening_humor','Roma','Napoli','humorous','Quý vị đã chọn chỗ ngồi chưa? Trái bóng thì chẳng đợi ai đâu! Xin chào mừng đến với Roma gặp Napoli.'),
      ('train','opening_warm','Milan','Lazio','warm','Gác lại những bộn bề, chúng ta cùng trở về với niềm vui trên sân cỏ. Xin chào quý vị đến với Milan và Lazio!'),
      ('train','opening_rhythm','Arsenal','Chelsea','poetic','Một sân cỏ, hai sắc màu,\nChín mươi phút tới, ai nào hơn ai? Chào mừng quý vị đến với Arsenal gặp Chelsea!'),
      ('train','opening_epic','Dortmund','Inter','dramatic','Hai đội bóng, cùng một mục tiêu! Xin chào quý vị đến với cuộc so tài giữa Dortmund và Inter.'),
      ('train','opening_question','Lyon','Monaco','conversational','Quý vị đã sẵn sàng cho một trận bóng chưa? Hôm nay chúng ta sẽ đồng hành cùng Lyon và Monaco.'),
      ('validation','opening_metaphor','Porto','Benfica','emotional','Trang giấy còn trắng, câu chuyện sắp bắt đầu. Xin chào quý vị đến với cuộc đối đầu giữa Porto và Benfica!'),
      ('test','opening_wordplay','Ajax','PSV','humorous','Hôm nay xin phép để mọi dự đoán ở ngoài đường biên! Chào mừng quý vị đến với Ajax gặp PSV.')]
    for split,group,h,a,style,line in openings:
        yield split,group,'greeting',dict(home=h,away=a,style=style),line
    yield from [
      ('train','opening_stadium','greeting',dict(home='Bayern',away='Inter',stadium='Allianz Arena',style='professional'),'Xin kính chào quý vị từ Allianz Arena! Bayern và Inter chuẩn bị bước vào cuộc so tài.'),
      ('train','opening_verified_derby','greeting',dict(home='Milan',away='Inter',rivalry_verified=True,style='dramatic'),'Một thành phố, hai màu áo! Chào mừng quý vị đến với trận derby giữa Milan và Inter.'),
      ('train','opening_missing_metadata','greeting',dict(home='Lyon',away='Roma',stadium=None,competition=None,style='warm'),'Xin chào quý vị! Lyon và Roma sẽ là hai nhân vật chính trong câu chuyện bóng đá hôm nay.'),
      ('train','opening_already_delivered','greeting',dict(home='Roma',away='Lyon',greeting_delivered=True),''),
      ('train','opening_transition','lineup',dict(home='Roma',away='Lyon',greeting_delivered=True,starting_lineups_complete=False),'') ,
      ('train','story_comeback','event',dict(event='GOAL',home='Roma',away='Lyon',player='Leo Costa',beneficiary='Roma',previous_score=[2,2],current_score=[3,2],minute=89,score_history=[[0,0],[0,1],[0,2],[1,2],[2,2],[3,2]],style='storytelling',intensity=10),'Leo Costa! Từ chỗ bị dẫn hai bàn, Roma giờ đã vượt lên ở phút 89! Một màn trở lại ngoạn mục!'),
      ('train','story_lost_lead','event',dict(event='GOAL',home='Milan',away='Napoli',player='Rui Silva',beneficiary='Napoli',previous_score=[2,2],current_score=[2,3],score_history=[[0,0],[1,0],[2,0],[2,1],[2,2],[2,3]],minute=75,style='emotional',intensity=8),'Rui Silva đưa Napoli vượt lên! Dẫn hai bàn mà giờ Milan lại phải rượt đuổi tỷ số. Thật khó nuốt trôi với người hâm mộ Milan.'),
      ('train','story_first_goal_after_misses','event',dict(event='GOAL',home='Ajax',away='PSV',player='Noah de Vries',beneficiary='Ajax',previous_score=[0,0],current_score=[1,0],prior_missed_shots=4,minute=67,intensity=8),'De Vries! Vào rồi! Bốn lần trước chưa thành công, lần này anh đã mở được tỷ số cho Ajax!'),
      ('train','story_missing_history','event',dict(event='GOAL',home='Porto',away='Lyon',player='Luis Vega',beneficiary='Porto',previous_score=[2,2],current_score=[3,2],score_history=None,minute=90,intensity=10),'Luis Vega! Vào rồi! Porto vượt lên ở phút 90!'),
      ('train','story_woodwork','player_performance',dict(player='Kenji Sato',woodwork_hits=2,goals=0,style='humorous'),'Sato hôm nay cứ như đang thử độ bền của khung thành! Hai lần chạm khung gỗ mà vẫn chưa có bàn.'),
      ('train','story_keeper','player_performance',dict(player='Rui Silva',saves=8,style='metaphorical'),'Tám pha cứu thua! Rui Silva đang dựng lên một bức tường trước khung thành.'),
      ('train','story_repeat','player_performance',dict(player='Leo Costa',goals=2,recent_commentary=['Leo Costa đã lập cú đúp.'],new_information=False),''),
      ('train','story_unknown_shot','event',dict(event='SHOT_UNKNOWN',player='Noah de Vries',intensity=5),'De Vries! Một pha dứt điểm!'),
      ('train','story_post','event',dict(event='SHOT_POST',player='Luis Vega',intensity=8),'Ôi, cột dọc! Luis Vega vẫn chưa thể đưa bóng vào lưới!'),
      ('train','story_blowout','event',dict(event='GOAL',home='Inter',away='Roma',player='Marco Rossi',beneficiary='Inter',previous_score=[4,0],current_score=[5,0],minute=71,intensity=6),'Marco Rossi nâng tỷ số lên năm không. Khoảng cách lúc này đã quá lớn!'),
      ('train','story_halftime','halftime',dict(home='Ajax',away='PSV',score=[0,0],home_shots=8,away_shots=7),'Mười lăm cú dứt điểm, vậy mà bàn thắng vẫn chưa xuất hiện. Hãy chờ xem hiệp hai có phá được thế bế tắc này không!'),
      ('train','story_fulltime','fulltime',dict(home='Roma',away='Lyon',score=[3,2],score_history=[[0,0],[0,1],[0,2],[1,2],[2,2],[3,2]]),'Hết giờ! Từ không hai đến ba hai, Roma đã biến một trận đấu khó khăn thành chiến thắng đầy cảm xúc!'),
      ('validation','story_equalizer_after_lead','event',dict(event='GOAL',home='Porto',away='Benfica',player='Tiago Luz',beneficiary='Benfica',previous_score=[3,2],current_score=[3,3],minute=87,score_history=[[0,0],[1,0],[2,0],[3,0],[3,1],[3,2],[3,3]],intensity=10),'Ba đều rồi! Tiago Luz kéo Benfica trở lại sau khi từng bị dẫn tới ba bàn!'),
      ('validation','story_no_possession','analysis',dict(home='Milan',away='Lazio',home_passes=80,away_passes=25,home_shots=2,away_shots=9,possession=None),'Milan chuyền nhiều hơn hẳn, nhưng Lazio mới là đội dứt điểm nhiều hơn. Hai con số kể hai câu chuyện khác nhau.'),
      ('validation','story_no_new_fact','player_bio',dict(name='Kenji Sato',knowledge=None,style='poetic'),''),
      ('test','story_consolation_late','event',dict(event='GOAL',home='Ajax',away='PSV',player='Noah de Vries',beneficiary='Ajax',previous_score=[0,5],current_score=[1,5],minute=90,intensity=5),'De Vries ghi bàn cho Ajax, nhưng họ vẫn còn kém đối phương bốn bàn.'),
      ('test','story_new_milestone','player_performance',dict(player='Tiago Luz',goals=4,recent_commentary=['Tiago Luz lập hat-trick.']),'Chưa dừng lại ở hat-trick! Tiago Luz đã có bàn thứ tư cho riêng mình.'),
      ('test','story_unconfirmed_sub','event',dict(event='SUBSTITUTION',confirmed=False,player_in='Marco Rossi',player_out='Luis Vega'),''),
      ('test','story_final_draw','fulltime',dict(home='Porto',away='Lyon',score=[1,1]),'Tiếng còi mãn cuộc vang lên! Porto và Lyon chia điểm với tỷ số một đều.')]

def build(out):
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    rows={s:[] for s in SPLITS}; seen=set(); groups={}
    for source, items in [('curated_synthetic_v3',v3_scenarios()),('curated_synthetic_v4',additions())]:
        for split,group,topic,facts,line in items:
            if group in groups and groups[group]!=split: raise ValueError('group leakage')
            groups[group]=split
            prompt=dump(dict(topic=topic,facts=facts)); key=hashlib.sha256(prompt.encode()).hexdigest()
            if key in seen: raise ValueError('duplicate prompt')
            seen.add(key)
            rows[split].append(dict(id=key,group=group,topic=topic,schema_version=2,source=source,review_status='unreviewed',messages=[dict(role='system',content=SYSTEM),dict(role='user',content=prompt),dict(role='assistant',content=dump(dict(action='SPEAK' if line else 'SKIP',commentary=line)))]))
    manifest=dict(version=VERSION,status='draft_not_training_ready',counts={},sha256={},actions=dict(Counter(json.loads(r['messages'][2]['content'])['action'] for rs in rows.values() for r in rs)),sources=dict(Counter(r['source'] for rs in rows.values() for r in rs)))
    for split,rs in rows.items():
        data=''.join(dump(r)+'\n' for r in rs).encode('utf-8'); (out/f'{split}.jsonl').write_bytes(data); manifest['counts'][split]=len(rs); manifest['sha256'][split]=hashlib.sha256(data).hexdigest()
    (out/'manifest.json').write_text(dump(manifest),encoding='utf-8'); return manifest
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,default=Path(__file__).resolve().parents[1]/'data/aifc_dataset'/VERSION); print(json.dumps(build(p.parse_args().output),indent=2))
