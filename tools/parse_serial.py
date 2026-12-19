# -*- coding: utf-8 -*-
"""解析串口抓包：按协议拆帧，统计并给出内容判断"""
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
print(f'抓包字节数: {len(data)}')
print('前 40 字节:', data[:40].hex(' ').upper())

if not data:
    print('\n❌ 没有收到任何数据')
    sys.exit(0)

p = mod.Parser()
rows = p.feed(data)

print()
print('=== 协议统计 ===')
for k, v in p.stats.items():
    print(f'  {k:<22}{v}')

if not rows:
    print('\n❌ 收到的字节里没有完整帧')
    sys.exit(0)

raws = [r[3] for r in rows]
filts = [r[4] for r in rows]
stats = [r[5] for r in rows]

print()
print('=== 数据内容 ===')
print(f'  帧数            {len(rows)}')
print(f'  raw 范围         {min(raws)} .. {max(raws)}   (峰峰 {max(raws)-min(raws)})')
print(f'  filt 范围        {min(filts)} .. {max(filts)}')
print(f'  状态位分布       ' + ', '.join(f'0x{s:02X}:{stats.count(s)}' for s in sorted(set(stats))))

# 采样率估计：seq 差 / 时间
if len(rows) > 1:
    seq_span = rows[-1][1] - rows[0][1]
    print(f'  seq 跨度         {seq_span}')

print()
print('=== 前 8 帧 ===')
for r in rows[:8]:
    print(f'  seq={r[1]:<6} raw={r[3]:<5} filt={r[4]:<7} status=0x{r[5]:02X}')

print()
print('=== 判断 ===')
pk = max(raws) - min(raws)
if p.stats['checksum_bad'] == 0 and p.stats['frames'] > 10:
    print('  ✅ 帧头、校验、序号全部正确')
else:
    print('  ⚠️ 有校验错误或帧数太少')

if pk < 30:
    print(f'  ⚠️ raw 峰峰值只有 {pk}：输入端基本是死信号（PA0 悬空或模块没输出）')
elif pk < 200:
    print(f'  ✅ raw 峰峰值 {pk}：有噪声/小信号，链路通')
else:
    print(f'  ✅✅ raw 峰峰值 {pk}：明显信号（可能已接电极或手指触碰）')

if any(s & 3 for s in stats):
    print('  ⚠️ 状态位显示 LO+/LO− 触发')
if any(s & 8 for s in stats):
    print('  ⚠️ 状态位显示丢帧/溢出')

