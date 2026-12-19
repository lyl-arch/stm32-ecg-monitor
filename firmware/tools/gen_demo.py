# -*- coding: utf-8 -*-
"""由 main_v1.c 生成演示固件：ADC 输入替换为芯片内合成 PQRST（60 bpm）"""
import math
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent   # firmware/ 目录
src = (BASE / 'main_v1.c').read_text(encoding='utf-8')

# ---- 生成 PQRST 模板 ----
N = 250
tpl = [0.0] * N


def bump(center, width, amp):
    for i in range(N):
        d = (i / N) - center
        if d > 0.5:
            d -= 1.0
        if d < -0.5:
            d += 1.0
        if abs(d) < width:
            tpl[i] += amp * (0.5 * (1.0 + math.cos(math.pi * d / width)))


bump(0.15, 0.045, 0.12)
bump(0.240, 0.014, -0.16)
bump(0.262, 0.018, 1.00)
bump(0.285, 0.018, -0.30)
bump(0.430, 0.070, 0.32)
pk = max(abs(v) for v in tpl)
tpl = [int(round(v / pk * 1000)) for v in tpl]
TEMPLATE = ', '.join(str(v) for v in tpl)

demo_fn = f'''
/* ================= 演示信号源（合成 PQRST，60 bpm）================= */
static const int16_t demo_tpl[250] = {{ {TEMPLATE} }};
static float demo_phase;
static uint16_t demo_next(void) {{
    float pos = demo_phase * 250.0f;
    int i0 = (int)pos;
    float fr = pos - (float)i0;
    int i1 = (i0 + 1) % 250;
    float v = (float)demo_tpl[i0] + ((float)demo_tpl[i1] - (float)demo_tpl[i0]) * fr;
    demo_phase += (60.0f / 60.0f) / 500.0f;
    if (demo_phase >= 1.0f) demo_phase -= 1.0f;
    int32_t r = 2048 + (int32_t)(v * 1.2f);
    if (r < 0) r = 0;
    if (r > 4095) r = 4095;
    return (uint16_t)r;
}}

'''

# 插入到 handle_block 之前
anchor = '/* ---------------- 采集块 ---------------- */'
assert anchor in src, '未找到采集块锚点'
out = src.replace(anchor, demo_fn + anchor)

# 数据源替换
assert 'uint16_t raw = buf[i];' in out, '未找到采样读取'
out = out.replace('uint16_t raw = buf[i];',
                  'uint16_t raw = demo_next();  (void)buf;')

# 状态位加 bit4（模拟数据标志）
out = out.replace('status_bits = lo;', 'status_bits = (uint8_t)(lo | 16);')

# 文件头标注
out = out.replace('/* 简易单通道心电图测试装置 —— 正式固件 v1.0',
                  '/* 演示固件：ADC 输入替换为合成 PQRST（60 bpm），其余与正式固件一致\n * 简易单通道心电图测试装置 —— 正式固件 v1.0')

(BASE / 'main_demo.c').write_text(out, encoding='utf-8')
print('已生成 main_demo.c，大小', len(out), '字节')

