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

import json
import time
import urllib.request
from pathlib import Path

SYSTEM = 'Bạn là bình luận viên bóng đá. Chỉ viết 1-2 câu tiếng Việt tự nhiên, đúng dữ kiện, không giải thích.'
PROMPT = 'Hansi Flick đang dẫn dắt Barcelona. Ông từng giúp Bayern Munich vô địch Champions League năm 2020. Hãy giới thiệu HLV này.'
URL = 'http://localhost:11434/api/generate'

def request(payload):
    req = urllib.request.Request(URL, data=json.dumps(payload, ensure_ascii=False).encode('utf-8'), headers={'Content-Type': 'application/json; charset=utf-8'})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.load(r)

def main():
    cases = [('T01','qwen3:4b','normal'),('T02','qwen3:4b','no_think'),('T03','qwen3:4b','raw'),('T04','qwen3:8b','normal')]
    results = []
    output = Path('check_thinking_results.json')
    for cid, model, mode in cases:
        payload = {'model':model,'system':SYSTEM,'prompt':PROMPT,'stream':False,'think':False,'keep_alive':'5m','options':{'num_thread':2,'num_gpu':0,'num_ctx':2048,'num_predict':96,'temperature':0.3,'seed':42}}
        if mode == 'no_think':
            payload['prompt'] += '\n/no_think'
        elif mode == 'raw':
            payload.pop('system')
            payload.pop('think')
            payload['raw'] = True
            payload['prompt'] = f'<|im_start|>system\n{SYSTEM}<|im_end|>\n<|im_start|>user\n{PROMPT}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n'
        start = time.perf_counter()
        try:
            result = request(payload)
            row = {'id':cid,'model':model,'mode':mode,'wall_seconds':time.perf_counter()-start,'request':payload,'result':{k:v for k,v in result.items() if k!='context'}}
        except Exception as e:
            row = {'id':cid,'model':model,'mode':mode,'error':str(e)}
        results.append(row)
        print(json.dumps(row, ensure_ascii=False, indent=2), flush=True)
        output.write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
        if cid in ('T03','T04'):
            try:
                request({'model':model,'keep_alive':0})
            except Exception as e:
                print('Unload error:',e)
                if cid == 'T03':
                    break
    print('Saved:',output.resolve())

if __name__ == '__main__':
    main()
