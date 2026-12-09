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

import argparse, json, os, time, statistics, math
from pathlib import Path

SYSTEM = ('Bạn là bình luận viên bóng đá truyền hình Việt Nam giàu cảm xúc, dí dỏm và chuyên nghiệp. '
          'Hãy sáng tạo cách diễn đạt, không bịa dữ kiện, không suy diễn tình huống chưa xác nhận. Không tự thêm sân vận động, bù giờ, kết quả chung cuộc hoặc phản ứng khán giả. '
          'Chỉ trả lời bằng lời bình luận tiếng Việt, 1–2 câu ngắn, không markdown, không emoji.')
GROUPS = {
'goal': ['Duy ghi bàn phút 90 cho đội Lam, từ 0-1 thành 1-1. Bình luận bùng nổ.', 'Napoli vượt lên 2-1 trước Roma phút 75 nhờ Matteo Riva.', 'Ajax rút ngắn từ 0-5 xuống 1-5 phút 90 nhờ Noah de Vries.', 'Kane ghi bàn thứ ba của mình, Bayern dẫn 3-0.', 'Tiago Luz ghi bàn thứ tư của mình, hoàn thành poker.'],
'shot': ['Adeyemi sút trúng cột dọc, không thành bàn.', 'Olise dứt điểm, chưa có dữ kiện về kết quả cú sút.', 'Neuer vừa thực hiện pha cứu thua thứ sáu.', 'Pedri sút ra ngoài khung thành.', 'Gavi dứt điểm trúng xà ngang, không thành bàn.'],
'analysis': ['Bayern 60 đường chuyền, 2 cú sút; Barcelona 15 đường chuyền, 8 cú sút. Không biết tỷ lệ kiểm soát bóng.', 'Arsenal 32 đường chuyền, 4 cú sút; Chelsea 34 đường chuyền, 4 cú sút.', 'Roma 20 đường chuyền, 1 cú sút; Napoli 50 đường chuyền, 9 cú sút.', 'Ajax 40 đường chuyền, 0 cú sút; PSV 20 đường chuyền, 6 cú sút.', 'Porto 3 cú sút, Lyon 3 cú sút; tỷ số 1-1 phút 70.'],
'humor': ['Minh sút 5 lần chưa ghi bàn. Bình luận hài hước nhẹ nhàng.', 'Vũ sút 7 lần chưa ghi bàn.', 'Kane hai lần sút trúng cột dọc, chưa ghi bàn.', 'Đội Lam 50 đường chuyền nhưng chưa có cú sút nào.', 'Duy vừa bỏ lỡ cơ hội thứ ba, động viên dí dỏm.'],
'greeting': ['Chào sân Manchester United gặp Lyon, có thể dùng thơ.', 'Chào sân Ajax gặp PSV, dí dỏm.', 'Chào sân Bayern gặp Barcelona, hào hứng.', 'Chào sân Roma gặp Napoli, dùng hình ảnh ví von.', 'Chào sân đội Lam gặp đội Đỏ, hai câu thơ ngắn và lời chào.'],
'narrative': ['Đội Lam từng thua 0-2, hiện hòa 2-2 phút 85.', 'Đội Đỏ từng dẫn 2-0, hiện thua 2-3 phút 88.', 'Hết trận Napoli 2-2 Lazio, tổng kết cảm xúc.', 'Hansi Flick từng vô địch Champions League 2020 cùng Bayern Munich. Giới thiệu ngắn.', 'Hết hiệp một Porto 0-0 Lyon, mỗi đội có 4 cú sút.']}

def main():
    p=argparse.ArgumentParser(); p.add_argument('--model'); p.add_argument('--list-models',action='store_true'); p.add_argument('--confirm-free-tier',action='store_true'); p.add_argument('--interval',type=float,default=15); p.add_argument('--output',default='benchmark_tc33_cloud_a_results.json'); p.add_argument('--thinking-budget-zero',action='store_true'); p.add_argument('--thinking-minimal',action='store_true'); a=p.parse_args()
    from google import genai
    from google.genai import types
    key=os.environ.get('GEMINI_API_KEY')
    if not key: p.error('Set GEMINI_API_KEY first')
    client=genai.Client(api_key=key,http_options=types.HttpOptions(timeout=15000,retry_options=types.HttpRetryOptions(attempts=1)))
    try:
        if a.list_models:
            for m in client.models.list():
                if 'generateContent' in (m.supported_actions or []): print(m.name)
            return
        if not a.model or not a.confirm_free_tier: p.error('Specify --model and --confirm-free-tier after checking AI Studio pricing and quota')
        if a.interval<0: p.error('interval must be nonnegative')
        out=Path(a.output)
        if out.exists(): p.error('Output already exists; choose --output')
        cfg=dict(system_instruction=SYSTEM,temperature=.7,max_output_tokens=256)
        if a.thinking_minimal and a.thinking_budget_zero: p.error('Choose one thinking option')
        if a.thinking_minimal: cfg['thinking_config']=types.ThinkingConfig(thinking_level='minimal')
        if a.thinking_budget_zero: cfg['thinking_config']=types.ThinkingConfig(thinking_budget=0)
        config=types.GenerateContentConfig(**cfg)
        result={'model':a.model,'config':{'temperature':.7,'max_output_tokens':256,'thinking_budget_zero':a.thinking_budget_zero,'thinking_minimal':a.thinking_minimal,'interval':a.interval},'system':SYSTEM,'results':[]}
        def save():
            tmp=out.with_suffix(out.suffix+'.tmp'); tmp.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(out)
        def run(case,facts):
            start=time.perf_counter(); first=None; parts=[]; finish=None; usage=None; error=None; status=None
            try:
                for chunk in client.models.generate_content_stream(model=a.model,contents=facts,config=config):
                    for candidate in (chunk.candidates or [])[:1]:
                        if candidate.finish_reason: finish=str(candidate.finish_reason)
                        for part in (candidate.content.parts if candidate.content else []) or []:
                            if part.text and not part.thought:
                                if first is None: first=time.perf_counter()-start
                                parts.append(part.text)
                    if chunk.usage_metadata: usage=chunk.usage_metadata.model_dump(mode='json')
            except Exception as e:
                status=getattr(e,'code',None); error=type(e).__name__
            return dict(case=case,facts=facts,text=''.join(parts),ttft_seconds=first,total_seconds=time.perf_counter()-start,finish_reason=finish,usage=usage,error=error,status=status,valid=bool(''.join(parts).strip()) and error is None and finish in ('STOP','FinishReason.STOP'))
        result['warmup']=run('warmup','Chào sân đội Lam gặp đội Đỏ.'); save()
        print('Warmup:',result['warmup']['total_seconds'],result['warmup']['error'],result['warmup']['status'],flush=True)
        if str(result['warmup']['status']) in ('400','401','403','404','429'): return
        for group, cases in GROUPS.items():
            for i,facts in enumerate(cases,1):
                time.sleep(a.interval); r=run(f'{group}_{i}',facts); result['results'].append(r); save(); print(f"{len(result['results'])}/30 {r['case']} TTFT={r['ttft_seconds']} total={r['total_seconds']:.2f}s error={r['error']} status={r['status']}",flush=True)
                if str(r['status']) in ('400','401','403','404','429'): print('Stopped: check model, key or quota.'); break
            else: continue
            break
        good=[r for r in result['results'] if r['valid']]
        def stats(k):
            v=sorted(r[k] for r in good if r[k] is not None)
            return dict(mean=statistics.mean(v),p50=statistics.median(v),p95=v[math.ceil(.95*len(v))-1],maximum=max(v),stddev=statistics.pstdev(v)) if v else None
        result['summary']={'attempted':len(result['results']),'valid':len(good),'ttft':stats('ttft_seconds'),'total':stats('total_seconds')}; save(); print(json.dumps(result['summary'],indent=2))
    finally: client.close()
if __name__=='__main__': main()
