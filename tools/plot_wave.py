# -*- coding: utf-8 -*-
"""把串口抓包画成波形图（raw 平滑 + filt）"""
import importlib.util
import io
import sys
from pathlib import Path
from PIL import Image, ImageDraw

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

BIN = Path(sys.argv[1])
OUT = Path(sys.argv[2])
import os
TOOL = Path(os.environ.get('ECG_TOOL', str(Path(__file__).resolve().parent.parent / 'ecg_tool.py')))
spec = importlib.util.spec_from_file_location('t', TOOL)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

data = BIN.read_bytes()
p = mod.Parser()
rows = p.feed(data)
raw = [r[3] for r in rows]
f = [r[4] for r in rows]

# 100 ms 滑动平均
W = 50
s = sum(raw[:W]) / W
sm = []
for i in range(W, len(raw)):
    s += (raw[i] - raw[i - W]) / W
    sm.append(s)

N = min(5000, len(sm))   # 10 秒
W_PX, H_PX = 1400, 620
img = Image.new('RGB', (W_PX, H_PX), (250, 250, 248))
d = ImageDraw.Draw(img)


def plot(series, top, height, color, title):
    lo, hi = min(series[:N]), max(series[:N])
    if hi - lo < 1:
        hi = lo + 1
    d.rectangle([60, top, W_PX - 20, top + height], outline=(200, 200, 200))
    d.text((64, top - 18), f'{title}  [{lo:.0f} .. {hi:.0f}]', fill=(30, 30, 30))
    pts = []
    for i in range(N):
        x = 60 + i * (W_PX - 80) / N
        y = top + height - (series[i] - lo) / (hi - lo) * height
        pts.append((x, y))
    d.line(pts, fill=color, width=2)
    # 1 秒网格
    for sec in range(0, N // 500 + 1):
        x = 60 + sec * 500 * (W_PX - 80) / N
        d.line([(x, top), (x, top + height)], fill=(232, 232, 232), width=1)
        d.text((x + 2, top + height + 4), f'{sec}s', fill=(120, 120, 120))


plot(raw[:N], 60, 220, (150, 150, 220), 'raw（原始 ADC，含 50 Hz）')
plot(sm, 320, 220, (20, 130, 60), 'raw 100ms 平滑（看心跳包络）')

img.save(OUT)
print('已保存', OUT)
print('平滑 min %.0f max %.0f' % (min(sm[:N]), max(sm[:N])))
print('filt min %d max %d' % (min(f[:N]), max(f[:N])))

