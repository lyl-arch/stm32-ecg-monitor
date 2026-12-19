# -*- coding: utf-8 -*-
"""串口波形深度分析：饱和比例、主导频率、峰间隔、LO 变化时刻"""
import importlib.util
import io
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

BIN = Path(sys.argv[1])
import os
TOOL = Path(os.environ.get('ECG_TOOL', str(Path(__file__).resolve().parent.parent / 'ecg_tool.py')))
spec = importlib.util.spec_from_file_location('ecg_tool', TOOL)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

data = BIN.read_bytes()
p = mod.Parser()
rows = p.feed(data)
if not rows:
    print('无完整帧')
    sys.exit(0)

raws = [r[3] for r in rows]
stats = [r[5] for r in rows]
n = len(raws)
dur = n / 500.0

print(f'帧数 {n}，时长 {dur:.2f} s')
print(f'raw  min={min(raws)}  max={max(raws)}  mean={sum(raws)/n:.1f}')
lo = sum(1 for v in raws if v <= 5)
hi = sum(1 for v in raws if v >= 4090)
print(f'饱和：贴 0 的样本 {lo}（{lo*100/n:.1f}%），贴 4095 的 {hi}（{hi*100/n:.1f}%）')

mean = sum(raws) / n
ac = [v - mean for v in raws]
pp = max(ac) - min(ac)
print(f'交流峰峰值 {pp:.0f} 计数（{pp*3.3/4095:.3f} V）')

# 过零次数估算频率
zc = 0
for a, b in zip(ac, ac[1:]):
    if (a < 0) != (b < 0) and abs(a) + abs(b) > 20:
        zc += 1
print(f'过零次数 {zc} → 估算主导频率 ≈ {zc/2/dur:.1f} Hz')

# 简单峰检测（阈值 = 0.5 峰峰）
thr = pp * 0.25
peaks = []
last = -999
for i, v in enumerate(ac):
    if v > thr and (i - last) > 100:
        peaks.append(i)
        last = i
print(f'检出峰 {len(peaks)} 个', end='')
if len(peaks) > 1:
    rr = [(b - a) / 500.0 for a, b in zip(peaks, peaks[1:])]
    rr_sorted = sorted(rr)
    med = rr_sorted[len(rr_sorted) // 2]
    print(f'，中位 RR {med*1000:.0f} ms → {60/med:.1f} bpm')
else:
    print()

# LO 位变化
lo_seq = [(i, s & 3) for i, s in enumerate(stats)]
first = lo_seq[0][1]
changes = [(i, v) for i, v in lo_seq if v != first]
print(f'开头 LO 位 = {first}，之后变化 {len(changes)} 次')
if changes[:5]:
    print('  前几次变化:', changes[:5])

# 打印一段原始样本，观察波形形态
print()
print('中间 1 秒的样本（每 10 个取 1 个，共 50 点）：')
start = n // 2
seg = raws[start:start + 500]
print(' '.join(str(seg[i]) for i in range(0, 500, 10)))

