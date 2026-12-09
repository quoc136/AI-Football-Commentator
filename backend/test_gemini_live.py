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

import argparse
import asyncio
import json
import os
import time
import wave
from pathlib import Path

CASES = [
    {'event':'GREETING','home':'Bayern Munich','away':'Barcelona','style':'chào sân tự nhiên'},
    {'event':'GOAL','player':'Harry Kane','team':'Bayern Munich','minute':90,'before':'0-1','after':'1-1','meaning':'gỡ hòa','style':'bùng nổ'},
    {'event':'SHOT','player':'Olise','outcome':'POST','goal':False,'style':'tiếc nuối'},
    {'event':'ANALYSIS','home':'Bayern Munich','away':'Barcelona','home_passes':60,'away_passes':15,'home_shots':2,'away_shots':8,'possession':None,'style':'phân tích'},
    {'event':'PERFORMANCE','player':'Minh','shots':5,'goals':0,'style':'hài hước nhẹ nhàng'},
    {'event':'FULL_TIME','home':'Bayern Munich','away':'Barcelona','score':'1-1','style':'tổng kết'}
]
SYSTEM = ('Bạn là bình luận viên bóng đá tiếng Việt. Mỗi JSON là một tình huống độc lập giả lập, '
          'không suy diễn dữ kiện từ lượt trước. Bình luận trực tiếp bằng giọng nói, không đọc JSON, '
          'không giải thích nhiệm vụ. Chỉ dùng dữ kiện đã cho, không bịa sân, thời gian, tỷ số hay khán giả. '
          'Tối đa hai câu ngắn, thay đổi cảm xúc theo style. Không tự suy ra tỷ lệ kiểm soát bóng.')

async def main(args):
    from google import genai
    from google.genai import types
    key = os.environ.get('GEMINI_API_KEY')
    if not key:
        raise SystemExit('Missing GEMINI_API_KEY')
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=False)
    report = {'model':args.model,'voice':args.voice,'connection_s':None,'results':[]}
    def save():
        tmp = out / 'results.tmp'
        tmp.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        tmp.replace(out / 'results.json')
    client = genai.Client(api_key=key,http_options={'api_version':'v1beta'})
    config = types.LiveConnectConfig(response_modalities=['AUDIO'],system_instruction=SYSTEM,
        output_audio_transcription=types.AudioTranscriptionConfig(),
        speech_config=types.SpeechConfig(voice_config=types.VoiceConfig(prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=args.voice))))
    try:
        start = time.perf_counter()
        async with client.aio.live.connect(model=args.model,config=config) as session:
            report['connection_s'] = time.perf_counter()-start
            print('Connected:', report['connection_s'], flush=True)
            for i, case in enumerate(CASES[:args.count],1):
                row = {'case':case,'ttfa_s':None,'total_s':None,'transcript':'','audio_seconds':0,'complete':False}
                report['results'].append(row)
                pcm = bytearray()
                start = time.perf_counter()
                try:
                    async with asyncio.timeout(30):
                        await session.send_realtime_input(text=json.dumps(case,ensure_ascii=False))
                        async for msg in session.receive():
                            c = msg.server_content
                            if not c: continue
                            if c.model_turn:
                                for part in c.model_turn.parts or []:
                                    blob = part.inline_data
                                    if blob and blob.data and (blob.mime_type or '').startswith('audio/pcm'):
                                        if row['ttfa_s'] is None: row['ttfa_s'] = time.perf_counter()-start
                                        pcm.extend(blob.data)
                            if c.output_transcription and c.output_transcription.text:
                                row['transcript'] += c.output_transcription.text
                            if c.turn_complete: row['complete'] = True
                            if c.interrupted: row['interrupted'] = True
                    if not pcm or not row['complete']: raise RuntimeError('No audio or incomplete turn')
                except Exception as exc:
                    row['error'] = f'{type(exc).__name__}: {exc}' .replace(key,'[REDACTED]')
                finally:
                    row['total_s'] = time.perf_counter()-start
                    if pcm:
                        name = f'{i:02d}_{case["event"]}.wav'
                        with wave.open(str(out/name),'wb') as f:
                            f.setnchannels(1); f.setsampwidth(2); f.setframerate(24000); f.writeframes(pcm)
                        row['audio_file'] = name
                        row['audio_seconds'] = len(pcm)/48000
                    save()
                    print(json.dumps(row,ensure_ascii=False),flush=True)
                if 'error' in row: break
                if i < args.count: await asyncio.sleep(3)
    except Exception as exc:
        report['connection_error'] = f'{type(exc).__name__}: {exc}'.replace(key,'[REDACTED]')
        print(report['connection_error'])
    finally:
        save()
        await client.aio.aclose()

if __name__ == '__main__':
    p = argparse.ArgumentParser()

    p.add_argument('--model', type=str, default='gemini-3.8-live')
    p.add_argument('--voice', type=str, default='Puck')
    p.add_argument('--count', type=int, choices=range(1, 7), default=6)
    p.add_argument('--output', default='tc33_cloud_live')
    p.add_argument('--confirm-free-tier', action='store_true')

    a = p.parse_args()

    if not a.confirm_free_tier:
        p.error(
            'Verify Free Tier in AI Studio, then pass --confirm-free-tier'
        )

    asyncio.run(main(a))
