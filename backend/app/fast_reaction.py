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

"""Optional pre-generated PCM reactions; no network on cache hits."""
import asyncio, hashlib, json, os, wave
from pathlib import Path
from contextlib import aclosing
from .native_audio import AIConfig, GeminiAudio, AudioChunk

LINES = {'kickoff':'Trận đấu chính thức bắt đầu!', 'corner':'Phạt góc!', 'freekick':'Một quả đá phạt!', 'penalty':'Phạt đền!', 'post':'Trúng cột dọc!', 'bar':'Trúng xà ngang!', 'saved':'Thủ môn cứu thua!', 'wide':'Không trúng đích!', 'shot':'Dứt điểm!', 'goal':'Vàoooo!', 'halftime':'Hết hiệp một!', 'fulltime':'Trận đấu kết thúc!', 'secondhalf':'Hiệp hai bắt đầu!'}

LINES.update({f'added_{n}':f'Hiệp đấu có thêm {n} phút bù giờ!' for n in range(1,11)})

EN_LINES = dict(zip(LINES, [
    'And we are underway!', 'Corner kick!', 'Free kick!', 'Penalty!',
    'Off the post!', 'Off the crossbar!', 'What a save!', 'Off target!',
    'He shoots!', 'Gooooal!', 'Half-time!', 'Full-time!',
    'The second half begins!',
] + [f'{n} minute{"s" if n != 1 else ""} of added time!' for n in range(1, 11)]))

def reaction(task):
    topic=task['topic']; kind=task['payload'].get('event_type','')
    if topic=='added_time':
        key=f"added_{task['payload'].get('added_minutes')}"
        return key if key in LINES else None
    if topic in ('halftime','fulltime','secondhalf','kickoff'): return topic
    if topic=='event':
        if kind in ('CORNER_KICK','FREE_KICK','PENALTY_KICK'): return {'CORNER_KICK':'corner','FREE_KICK':'freekick','PENALTY_KICK':'penalty'}[kind]
        if kind in ('GOAL','SHOT_GOAL','SHOOTOUT_GOAL'): return 'goal'
        if kind in ('SHOT_HIT_POST','SHOT_HIT_CROSSBAR','SHOT_SAVED','SHOT_OFF_TARGET'): return {'SHOT_HIT_POST':'post','SHOT_HIT_CROSSBAR':'bar','SHOT_SAVED':'saved','SHOT_OFF_TARGET':'wide'}[kind]
        if kind.startswith('SHOT_'): return 'shot'
    return None

class ReactionCache:
    def __init__(self, config, root='config/reaction_cache'):
        fingerprint=hashlib.sha256((repr(config) + config.system_instruction + repr(LINES) + repr(EN_LINES)).encode()).hexdigest()[:16]
        self.root=Path(root)/config.language/fingerprint
    def get(self, key):
        if key not in LINES: return None
        try:
            with wave.open(str(self.root/(key+'.wav')), 'rb') as f:
                if f.getnchannels()!=1 or f.getsampwidth()!=2 or not 8000<=f.getframerate()<=48000 or not 0<f.getnframes()<=f.getframerate()*4: return None
                return AudioChunk(f.readframes(f.getnframes()),f.getframerate())
        except (OSError, EOFError, wave.Error): return None
    def save(self,key,pcm,rate):
        if not pcm or len(pcm)%2 or not 8000<=rate<=48000 or len(pcm)>rate*8: raise ValueError('Invalid reaction audio')
        self.root.mkdir(parents=True,exist_ok=True)
        path=self.root/(key+'.wav'); tmp=path.with_suffix('.tmp')
        with wave.open(str(tmp),'wb') as f:
            f.setnchannels(1); f.setsampwidth(2); f.setframerate(rate); f.writeframes(pcm)
        os.replace(tmp,path)

async def prepare(config):
    if config.language not in ("vi", "en"):
        raise ValueError("Reaction cache currently supports vi and en only; live commentary remains available.")
    lines = LINES if config.language == "vi" else EN_LINES
    cache=ReactionCache(config); audio=GeminiAudio(config)
    try:
        for key,line in lines.items():
            if cache.get(key): continue
            pcm=bytearray(); rate=0
            task={'topic':'reaction_sample','payload':{'exact_text':line,'delivery':'excited' if key in ('shot','goal') else 'clear'}}
            async with aclosing(audio.stream(task)) as chunks:
                async for chunk in chunks:
                    rate=chunk.rate; pcm.extend(chunk.pcm)
            cache.save(key,bytes(pcm),rate)
            print('REACTION_CACHED',key,audio.transcript,flush=True)
    finally: await audio.close()

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(); p.add_argument('--ai-config',default='config/ai_config.json'); p.add_argument('--confirm-free-tier',action='store_true'); a=p.parse_args()
    if not a.confirm_free_tier: p.error('Verify provider quota first')
    asyncio.run(prepare(AIConfig.load(a.ai_config)))
