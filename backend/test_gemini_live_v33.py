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

"""AIFC TC33: standalone native audio benchmark; no game integration."""
import argparse
import asyncio
import json
import os
import re
import statistics
import time
import wave
from pathlib import Path

SYSTEM = '''Bạn là bình luận viên bóng đá nam người Việt đang bình luận trực tiếp, không phải trợ lý hay người đọc bản tin.
Mỗi JSON là một tình huống giả lập độc lập. Chỉ nói lời bình luận tiếng Việt, không đọc JSON hay chỉ dẫn.
Diễn xuất bằng giọng thật: thay đổi nhịp, cao độ, cường độ, khoảng nghỉ. Không chỉ thêm dấu chấm than.
emotion_level từ 1 (điềm tĩnh) đến 5 (vỡ òa). delivery mô tả cách diễn, không phải lời cần đọc.
Bàn thắng: phản ứng ngay, có thể kéo dài tiếng VÀO hoặc tên cầu thủ, rồi hạ giọng nói ý nghĩa. Mức 5 phải khác rõ mức 3.
Không hét bàn thắng khi bóng không vào. Hài hước duyên dáng, không xúc phạm. Phân tích có nhận định nhưng không bịa tỷ lệ kiểm soát bóng.
Khi poetry=true, tự sáng tác 2–4 dòng thơ có nhịp tự nhiên, sau đó chào khán giả và giới thiệu hai đội. Không dùng bài thơ cố định.
Không làm thơ nếu không được yêu cầu. Ngoài khai màn, tối đa hai câu ngắn. Không bịa sân, khán giả, tỷ số, thời gian, thành tích hay diễn biến.
Không tuyên bố chiến thắng chung cuộc hoặc vô địch nếu dữ kiện chưa xác nhận. Tỷ số luôn theo thứ tự home-away nếu có hai đội.'''

CASES = [
 dict(id='01_GREETING',event='GREETING',home='Bayern Munich',away='Barcelona',poetry=True,emotion_level=2,delivery='Đọc thơ truyền cảm, chuyển sang chào sân hào hứng'),
 dict(id='02_GOAL',event='GOAL',player='Harry Kane',team='Bayern Munich',minute=15,before='0-0',after='1-0',meaning='mở tỷ số',emotion_level=3,delivery='Phấn khích, hô bàn thắng ngắn rồi giải thích'),
 dict(id='03_EQUALIZER',event='GOAL',player='Harry Kane',team='Bayern Munich',minute=90,before='0-1',after='1-1',meaning='gỡ hòa',emotion_level=5,delivery='Bùng nổ tức thì, kéo dài tiếng hô VÀO, ngắt nhịp rồi hạ giọng'),
 dict(id='04_COMEBACK',event='GOAL',player='Musiala',team='Bayern Munich',minute=89,previous_deficit='0-3',before='3-3',after='4-3',meaning='vươn lên dẫn trước sau khi bị dẫn ba bàn',emotion_level=5,delivery='Vỡ òa, kinh ngạc, nhấn mạnh cuộc lội ngược dòng'),
 dict(id='05_POST',event='SHOT',player='Olise',outcome='POST',goal=False,emotion_level=3,delivery='Hồi hộp rồi tiếc nuối, không hô vào'),
 dict(id='06_HUMOR',event='PERFORMANCE',player='Minh',shots=5,goals=0,emotion_level=2,delivery='Tự nghĩ một ví von hài hước nhẹ nhàng'),
 dict(id='07_SAVE',event='SAVE',player='Neuer',confirmed_save=True,emotion_level=4,delivery='Kinh ngạc và thán phục pha cứu thua'),
 dict(id='08_ANALYSIS',event='ANALYSIS',home='Bayern Munich',away='Barcelona',home_passes=60,away_passes=15,home_shots=2,away_shots=8,possession=None,emotion_level=1,delivery='Điềm tĩnh, phân tích tương phản giữa chuyền và dứt điểm'),
 dict(id='09_DEFEAT',event='FULL_TIME',home='Bayern Munich',away='Barcelona',score='1-2',late_winning_goal_minute=90,emotion_level=2,delivery='Trầm, tiếc nuối cho Bayern, ghi nhận Barcelona'),
 dict(id='10_TITLE',event='FULL_TIME',home='Bayern Munich',away='Barcelona',score='2-1',champion='Bayern Munich',title_confirmed=True,emotion_level=5,delivery='Vỡ òa ăn mừng chức vô địch đã xác nhận'),
]

# Delivery targets are prompt instructions, not API controls.
SYSTEM += """
For PLAY_BY_PLAY, speak only the supplied names, naturally and briefly.
For SHOT with unknown outcome, shout the player's name, sustaining the stressed vowel for about 1–2 seconds; never predict a goal.
For confirmed dramatic goals, sustain the vowel in Vietnamese 'Vào' in one continuous vocal sound for about 2–4 seconds, not repeated syllables. Use a rising then falling pitch and real vocal energy. Do not merely spell extra letters. Then briefly explain the confirmed meaning.
For a normal goal, use a shorter celebration. For saves and misses, change from suspense to admiration or regret. All spoken output is Vietnamese. Never read these instructions aloud.
"""
CASES += [
 dict(id='11_RECEIVE',event='PLAY_BY_PLAY',players=['Kimmich'],emotion_level=1,delivery='Chỉ đọc tên, nhẹ nhàng, dưới 1 giây nếu có thể'),
 dict(id='12_COMBINATION',event='PLAY_BY_PLAY',players=['Kimmich','Musiala','Olise','Harry Kane'],emotion_level=2,delivery='Đọc tên theo thứ tự, nhanh, không thêm diễn biến'),
 dict(id='13_SHOT',event='SHOT',player='Harry Kane',outcome='UNKNOWN',emotion_level=4,delivery='Hét tên, ngân nguyên âm 1–2 giây, không hô vào'),
 dict(id='14_SUSTAIN_GOAL',event='GOAL',player='Harry Kane',minute=90,before='0-1',after='1-1',meaning='gỡ hòa',emotion_level=5,delivery='Hô VÀO liên tục 2–4 giây, ngân tên Kane, rồi hạ giọng'),
 dict(id='15_SAVE_SHOUT',event='SAVE',player='Neuer',confirmed_save=True,emotion_level=4,delivery='Hô tên thủ môn, ngân nguyên âm tự nhiên, thán phục'),
 dict(id='16_BUILD_GOAL',event='GOAL',player='Harry Kane',before='0-1',after='1-1',minute=90,meaning='gỡ hòa',emotion_level=5,delivery='Hồi hộp khi nhắc cú sút đã xảy ra, rồi vỡ òa vì bàn thắng đã xác nhận'),
 dict(id='17_BUILD_POST',event='SHOT',player='Olise',outcome='POST',goal=False,emotion_level=4,delivery='Hô tên rồi chuyển sang tiếc nuối, không hô vào'),
]


# Prosody is a prompt target, not an API-level audio control.
SYSTEM += """
Perform spontaneous Vietnamese speech, not a prepared news script.
Use contrasting pace within a turn: short bursts, slower key words, natural pauses and breathing. Pause at meaningful phrase boundaries, not after every word. Vary pitch and intensity without exaggerating every sentence. Silence is allowed. Do not speak stage directions or filler sounds just to create pauses.
For dramatic events, react immediately, sustain the key vowel, briefly pause, then speak the explanation at a contrasting pace. For humor, pause before the punchline. For poetry, respect line rhythm. For analysis, emphasize contrasts rather than reciting numbers.
For STORY only, allow 3–4 short conversational sentences (roughly 12–20 seconds); use only supplied facts, vary phrase length, and leave natural breathing space. This overrides the two-sentence limit only for STORY.
"""
PROSODY = {
 '01_GREETING':'Ngắt tự nhiên cuối dòng thơ; đổi nhịp khi chuyển sang lời chào.',
 '02_GOAL':'Hô ngay, nghỉ ngắn rồi nói nhanh hơn; không hét suốt câu.',
 '03_EQUALIZER':'Hô VÀO ngân dài, nghỉ khoảng nửa giây, nhấn chậm phút 90 rồi hạ giọng.',
 '04_COMEBACK':'Vỡ òa ngay, nghỉ một nhịp, nhấn chậm tỷ số cũ rồi tăng tốc khi nói tỷ số mới.',
 '05_POST':'Hô tên nhanh, dừng ngắn, hạ giọng tiếc nuối.',
 '06_HUMOR':'Kể tự nhiên, nghỉ trước câu gây cười, không cười gượng.',
 '07_SAVE':'Hô tên mạnh rồi giảm tốc để bày tỏ thán phục.',
 '08_ANALYSIS':'Nhấn tương phản số đường chuyền và cú sút, nghỉ giữa hai ý.',
 '09_DEFEAT':'Chậm ở kết quả, nghỉ ngắn, nói tiếp bằng giọng trầm.',
 '10_TITLE':'Vỡ òa, ngân, nghỉ lấy hơi rồi nói chậm đầy xúc động.',
 '13_SHOT':'Hô ngay, ngân tên, không thêm kết quả chưa biết.',
 '14_SUSTAIN_GOAL':'Ngân liên tục rồi nghỉ tự nhiên trước lời giải thích.',
 '16_BUILD_GOAL':'Phản ứng ngay với bàn thắng đã xác nhận; đổi nhịp rõ rệt sau tiếng hô.',
 '17_BUILD_POST':'Hô tên rồi ngắt ngắn, hạ giọng khi nói trúng cột.'
}
for case in CASES:
    if case['id'] in PROSODY:
        case['delivery'] += ' ' + PROSODY[case['id']]
CASES.append(dict(id='18_STORY',event='STORY',emotion_level=2, facts=['Hansi Flick dẫn dắt Bayern Munich vô địch Champions League năm 2020','Bayern thắng PSG 1-0 trong trận chung kết'], delivery='Kể như trò chuyện với khán giả, xen câu ngắn và dài, nghỉ trước chi tiết đáng nhớ; không thêm dữ kiện.'))

# V3.3: event-specific exception; normal prosody remains unchanged.
SYSTEM += """
Khi bàn thắng đã được xác nhận:
- Hô bàn thắng hoàn toàn bằng tiếng Việt.
- Hô "VÀO" hoặc "VÀO RỒI", không hô "GOAL" hay "GOL".
- Giữ đúng cách phát âm tiếng Việt khi ngân giọng.
- Hét mạnh, vang và duy trì nội lực.
- Với bàn thắng kịch tính, ngân giọng 3–5 giây.
- Chỉ hạ giọng sau khi kết thúc tiếng hô.
- Không bịa kết quả trận đấu hoặc tình huống.
- Không suy diễn tỷ lệ kiểm soát bóng từ số đường chuyền.
- Các tình huống khác giữ cách nói tự nhiên.
"""
GOAL_DELIVERY = {
    '02_GOAL': 'Hô VÀO vang, mạnh, liên tục 1–2 giây; sau đó mới nói tự nhiên về bàn mở tỷ số.',
    '03_EQUALIZER': 'Bùng nổ ngay: VÀOOOOOO! Ngân một hơi mạnh và vang 3–5 giây, không yếu dần hay ngắt giữa tiếng hô; sau đó mới nghỉ và nói ý nghĩa gỡ hòa.',
    '04_COMEBACK': 'Hô VÀO cực mạnh, ngân liên tục 3–5 giây, giữ nội lực đến cuối; sau đó mới ngắt và nhấn mạnh từ 0-3 lên 4-3.',
    '14_SUSTAIN_GOAL': 'Hô VÀO vang mạnh liên tục 3–5 giây, không ngắt hoặc hạ giọng sớm; sau đó hô tên Kane và giải thích.',
    '16_BUILD_GOAL': 'Bùng nổ ngay với tiếng VÀO mạnh và ngân 3–5 giây; chỉ hạ giọng sau khi kết thúc tiếng hô.',
}
for case in CASES:
    if case['id'] in GOAL_DELIVERY:
        case['delivery'] = GOAL_DELIVERY[case['id']]
CASES.append(dict(id='19_TITLE_GOAL', event='GOAL', player='Harry Kane', team='Bayern Munich', minute=90, before='1-1', after='2-1', meaning='bàn thắng đưa Bayern vượt lên; chức vô địch chưa được xác nhận', title_at_stake=True, title_confirmed=False, emotion_level=5, delivery='Hô VÀO mạnh vang liên tục 3–5 giây, giữ năng lượng đến cuối; sau đó nói về bàn vượt lên trong cuộc đua vô địch, không tuyên bố đã vô địch.'))
DEFAULT_CASES = [2, 3, 4, 19, 18]

def play_by_play_decision(*, busy, paused, age_s, enabled=True):
    # Optional events never queue or interrupt. TTL is a proposed test value.
    return 'SPEAK' if enabled and not busy and not paused and 0 <= age_s <= 0.5 else 'DROP'

def scheduler_self_test():
    scenarios = [
        ('idle',False,False,0.1,True,'SPEAK'),
        ('story',True,False,0.1,True,'DROP'),
        ('analysis',True,False,0.1,True,'DROP'),
        ('paused',False,True,0.1,True,'DROP'),
        ('stale',False,False,0.8,True,'DROP'),
        ('disabled',False,False,0.1,False,'DROP'),
        ('rapid_pass_while_speaking',True,False,0.0,True,'DROP'),
    ]
    rows=[]
    for name,busy,paused,age,enabled,expected in scenarios:
        actual=play_by_play_decision(busy=busy,paused=paused,age_s=age,enabled=enabled)
        assert actual==expected, name
        rows.append(dict(case=name,expected=expected,actual=actual))
    return rows

def dump_usage(msg):
    usage = getattr(msg, 'usage_metadata', None)
    if usage is None: return None
    return usage.model_dump(mode='json', exclude_none=True)

def save_report(out, report):
    tmp = out / 'results.tmp'
    tmp.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    tmp.replace(out / 'results.json')

def write_audio(path, pcm, rate):
    with wave.open(str(path), 'wb') as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(rate); f.writeframes(pcm)

async def run_model(args, model, out, key):
    from google import genai
    from google.genai import types
    out.mkdir()
    report = dict(model=model, voice=args.voice or None, system_instruction=SYSTEM, connection_s=None, results=[])
    client = genai.Client(api_key=key, http_options={'api_version':'v1beta'})
    try:
        options = dict(response_modalities=['AUDIO'], system_instruction=SYSTEM, output_audio_transcription=types.AudioTranscriptionConfig())
        if args.voice:
            options['speech_config'] = types.SpeechConfig(voice_config=types.VoiceConfig(prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=args.voice)))
        config = types.LiveConnectConfig(**options)
        start = time.perf_counter()
        async with asyncio.timeout(args.connect_timeout):
            # Timeout only connection setup, not the entire benchmark.
            cm = client.aio.live.connect(model=model, config=config)
            session = await cm.__aenter__()
        try:
            report['connection_s'] = time.perf_counter()-start
            print(f'Connected {model}: {report["connection_s"]:.3f}s', flush=True)
            for case in args.selected_cases:
                row = dict(case=case, ttfa_s=None, total_s=None, transcript='', audio_seconds=0, complete=False, usage_updates=[], go_away=False)
                report['results'].append(row)
                pcm = bytearray(); rate = None; start = time.perf_counter()
                try:
                    async with asyncio.timeout(args.timeout):
                        await session.send_realtime_input(text=json.dumps(case, ensure_ascii=False))
                        async for msg in session.receive():
                            usage = dump_usage(msg)
                            if usage is not None: row['usage_updates'].append(usage)
                            if getattr(msg, 'go_away', None) is not None: row['go_away'] = True
                            c = msg.server_content
                            if not c: continue
                            if c.model_turn:
                                for part in c.model_turn.parts or []:
                                    blob = part.inline_data
                                    if not blob or not blob.data: continue
                                    mime = blob.mime_type or ''
                                    if not mime.startswith('audio/pcm'): continue
                                    match = re.search(r'rate=(\d+)', mime)
                                    current_rate = int(match.group(1)) if match else 24000
                                    if rate is not None and rate != current_rate: raise RuntimeError('PCM sample rate changed')
                                    rate = current_rate
                                    if row['ttfa_s'] is None: row['ttfa_s'] = time.perf_counter()-start
                                    pcm.extend(blob.data)
                            if c.output_transcription and c.output_transcription.text: row['transcript'] += c.output_transcription.text
                            if c.interrupted: row['interrupted'] = True
                            if c.turn_complete: row['complete'] = True
                    if not pcm or not row['complete'] or row.get('interrupted'): raise RuntimeError('Missing, incomplete or interrupted audio')
                except Exception as exc:
                    row['error'] = f'{type(exc).__name__}: {exc}'.replace(key,'[REDACTED]')
                    row['complete'] = False
                finally:
                    row['total_s'] = time.perf_counter()-start
                    row['usage_last'] = row['usage_updates'][-1] if row['usage_updates'] else None
                    if pcm:
                        name = case['id'] + ('.wav' if row['complete'] else '_partial.wav')
                        write_audio(out/name, pcm, rate)
                        row.update(audio_file=name, sample_rate=rate, audio_seconds=len(pcm)/(2*rate))
                    save_report(out, report)
                    print(json.dumps(row, ensure_ascii=False), flush=True)
                if not row['complete'] or row['go_away']: break
                if case != args.selected_cases[-1]: await asyncio.sleep(args.gap)
        finally:
            await cm.__aexit__(None,None,None)
    except Exception as exc:
        report['connection_error'] = f'{type(exc).__name__}: {exc}'.replace(key,'[REDACTED]')
        print(report['connection_error'], flush=True)
    finally:
        good = [r for r in report['results'] if r['complete']]
        report['summary'] = dict(requested=len(args.selected_cases), completed=len(good), mean_ttfa_s=statistics.mean(r['ttfa_s'] for r in good) if good else None, mean_audio_s=statistics.mean(r['audio_seconds'] for r in good) if good else None, usage_reported_turns=sum(r['usage_last'] is not None for r in report['results']))
        save_report(out, report)
        await client.aio.aclose()
    return dict(model=model, folder=out.name, **report['summary'])

async def main(args):
    key = os.environ.get('GEMINI_API_KEY')
    if not key: raise SystemExit('Missing GEMINI_API_KEY')
    root = Path(args.output); root.mkdir(parents=True, exist_ok=False)
    (root/'scheduler_simulation.json').write_text(json.dumps(scheduler_self_test(),indent=2),encoding='utf-8')
    summaries = []
    for i, model in enumerate(args.model or ['gemini-4-live'],1):
        name = re.sub(r'[^a-zA-Z0-9._-]', '_', model)
        summaries.append(await run_model(args, model, root/f'{i:02d}_{name}', key))
        (root/'comparison.json').write_text(json.dumps(summaries,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summaries,ensure_ascii=False,indent=2))
    return 0 if all(s['completed']==len(args.selected_cases) for s in summaries) else 1

def parse_args():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model', action='append', help='Any Gemini Live model ID; repeat for comparison')
    p.add_argument('--voice', default='Puck', help='Any voice ID; empty string uses provider default')
    p.add_argument('--count', type=int, choices=range(1,len(CASES)+1), default=None)
    p.add_argument('--cases', help='Comma-separated case numbers, e.g. 1,3,6,8,13,14,18; overrides --count')
    p.add_argument('--output', default='tc33_live_v33')
    p.add_argument('--timeout', type=float, default=60)
    p.add_argument('--connect-timeout', type=float, default=30)
    p.add_argument('--gap', type=float, default=3)
    p.add_argument('--confirm-free-tier', action='store_true')
    p.add_argument('--self-test', action='store_true')
    a = p.parse_args()
    if a.self_test:
        print(json.dumps(scheduler_self_test(),indent=2))
        p.exit(0)
    if not a.confirm_free_tier: p.error('Verify Free Tier in AI Studio for every model, then pass --confirm-free-tier')
    if a.timeout <= 0 or a.connect_timeout <= 0 or a.gap < 0: p.error('Invalid timeout or gap')
    if a.cases:
        try:
            indices = [int(x.strip()) for x in a.cases.split(',')]
            if len(set(indices)) != len(indices) or any(i < 1 or i > len(CASES) for i in indices): raise ValueError()
        except ValueError: p.error('Invalid or duplicate case numbers')
        a.selected_cases = [CASES[i-1] for i in indices]
    elif a.count is not None: a.selected_cases = CASES[:a.count]
    else: a.selected_cases = [CASES[i-1] for i in DEFAULT_CASES]
    return a

if __name__ == '__main__':
    raise SystemExit(asyncio.run(main(parse_args())))
