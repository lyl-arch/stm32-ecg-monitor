# -*- coding: utf-8 -*-
"""心电图实时滚动显示（电脑端）

功能：
- 串口实时接收 10 字节帧，或离线回放 .bin 抓包
- 2 秒滚动窗口（500 Hz × 2 s = 1000 点），向左平滑滚动
- 空格 / 按钮 暂停与恢复
- QRS 简单检峰：在波形上用红线标出 R 波位置，并显示瞬时心率
- 显示导联状态、采样计数、帧统计

用法：
  python ecg_viewer.py --port COM9
  python ecg_viewer.py captures/serial_final_check.bin --replay

仅依赖 Python 标准库；实时串口需要 pyserial。
"""
import argparse
import statistics
import struct
import sys
import time
from collections import deque

FS = 500
WINDOW_NS = 2 * FS          # 2 秒窗口
REFRACT = int(0.25 * FS)    # 不应期 250 ms
WIN_RATIO = 0.45            # 检峰阈值比
DECAY = 0.999


def packet(seq, raw, filt=0, status=0):
    b = struct.pack('<2sHHhB', b'\xa5\x5a', seq & 65535, raw, filt, status)
    return b + bytes([sum(b) & 255])


class Parser:
    """A5 5A 帧解析，与固件协议一致"""

    def __init__(self):
        self.buf = bytearray()
        self.frames = 0
        self.bad = 0

    def feed(self, data):
        self.buf.extend(data)
        out = []
        while len(self.buf) >= 10:
            pos = self.buf.find(b'\xa5\x5a')
            if pos < 0:
                keep = int(self.buf[-1] == 0xA5)
                self.buf = self.buf[-keep:] if keep else bytearray()
                break
            if pos:
                del self.buf[:pos]
            if len(self.buf) < 10:
                break
            b = self.buf[:10]
            if (sum(b[:9]) & 255) != b[9]:
                self.bad += 1
                del self.buf[0]
                continue
            del self.buf[:10]
            seq, raw, filt, status = struct.unpack_from('<HHhB', b, 2)
            if raw > 4095:
                continue
            self.frames += 1
            out.append((seq, raw, filt, status))
        return out


class QRS:
    """与固件一致的绝对值检峰"""

    def __init__(self):
        self.run_max = 0.0
        self.last = None
        self.last_amp = 0.0
        self.rr = []

    def step(self, idx, filt):
        a = abs(filt)
        if a > self.run_max:
            self.run_max = a
        else:
            self.run_max *= DECAY
        hit = False
        if self.last is not None:
            gap = idx - self.last
            if a > WIN_RATIO * self.run_max and gap > REFRACT:
                if gap < 90 and a < 0.5 * self.last_amp:
                    pass                       # T 波抑制
                else:
                    self.last_amp = a
                    self.last = idx
                    self.rr.append(gap)
                    self.rr = self.rr[-8:]
                    hit = True
        else:
            self.last = idx
            self.last_amp = a
        return hit

    def hr(self):
        if len(self.rr) < 3:
            return None
        med = statistics.median(self.rr)
        return 60000.0 / (med * 2.0)


def run_gui(port=None, replay=None):
    import tkinter as tk
    from tkinter import ttk

    app = tk.Tk()
    app.title('ECG Monitor — 2 s 滚动窗口')
    app.geometry('1120x600')

    top = ttk.Frame(app)
    top.pack(fill='x', padx=8, pady=6)
    info = tk.StringVar(value='等待数据…')
    canvas = tk.Canvas(app, bg='#101b25', height=420)
    canvas.pack(fill='both', expand=True, padx=8, pady=6)
    ttk.Label(app, textvariable=info, anchor='w').pack(fill='x', padx=8, pady=4)

    state = {
        'paused': False, 'buf': deque(maxlen=WINDOW_NS), 'idx': 0,
        'peaks': deque(maxlen=WINDOW_NS), 'parser': Parser(), 'qrs': QRS(),
        'status': 0, 'hr': None,
    }

    def draw():
        w = max(2, canvas.winfo_width())
        h = max(2, canvas.winfo_height())
        canvas.delete('all')
        for y in range(0, h, 60):
            canvas.create_line(0, y, w, y, fill='#243543')
        buf = state['buf']
        if len(buf) > 1:
            lo, hi = -1500.0, 1500.0
            pts = []
            n = len(buf)
            xscale = w / (WINDOW_NS - 1)
            x0 = w - (n - 1) * xscale           # 左滚：最新点在最右
            for i, v in enumerate(buf):
                v = max(lo, min(hi, v))
                y = h * (1 - (v - lo) / (hi - lo))
                pts.extend((x0 + i * xscale, y))
            canvas.create_line(*pts, fill='#62f2a0', width=1)
            # 红线：把峰序号换算到当前窗口内的位置（随波形一起左滚）
            base = state['idx'] - (n - 1)
            for p in list(state['peaks']):
                if p < base:
                    continue                       # 已滚出窗口
                x = x0 + (p - base) * xscale
                canvas.create_line(x, 0, x, h, fill='#ff5555', width=1)
        hr = state['hr']
        txt = (f"帧 {state['parser'].frames}  "
               f"HR {('%.1f' % hr) if hr else '---'}  "
               f"LO {'OFF' if (state['status'] & 3) else 'OK'}  "
               f"{'暂停' if state['paused'] else '运行'}")
        info.set(txt)

    def feed_ticks():
        if not state['paused']:
            if replay is not None:
                chunk = data[state['idx']:state['idx'] + 10]
                state['idx'] += 10
                frames = state['parser'].feed(chunk) if chunk else []
            else:
                if state['ser'] is not None:
                    n = state['ser'].in_waiting
                    raw = state['ser'].read(n) if n else b''
                    frames = state['parser'].feed(raw) if raw else []
                else:
                    frames = []
            for seq, raw, filt, status in frames:
                state['status'] = status
                state['buf'].append(filt)
                state['idx'] += 1
                if state['qrs'].step(state['idx'], filt):
                    state['peaks'].append(state['idx'])
                hr = state['qrs'].hr()
                if hr:
                    state['hr'] = hr
        draw()
        app.after(40, feed_ticks)

    def toggle_pause(_=None):
        state['paused'] = not state['paused']
        btn.config(text='恢复' if state['paused'] else '暂停')

    btn = ttk.Button(top, text='暂停', command=toggle_pause)
    btn.pack(side='left')
    app.bind('<space>', toggle_pause)

    state['ser'] = None
    if replay is None and port:
        import serial
        state['ser'] = serial.Serial(port, 115200, timeout=0)
        state['ser'].reset_input_buffer()

    app.after(40, feed_ticks)
    app.mainloop()


def selftest(path):
    """无界面自检：回放抓包，输出检峰与心率"""
    data = open(path, 'rb').read()
    p = Parser()
    frames = p.feed(data)
    q = QRS()
    idx = 0
    hits = 0
    for seq, raw, filt, status in frames:
        idx += 1
        if q.step(idx, filt):
            hits += 1
    print(f'帧数 {p.frames}  校验错 {p.bad}  采样 {idx}  峰 {hits}')
    print(f'心率 {q.hr():.1f} bpm' if q.hr() else '心率 ---')
    return 0 if p.bad == 0 else 1


def autodetect_port():
    """自动找 CP210x 串口"""
    try:
        from serial.tools import list_ports
    except Exception:
        return None
    for p in list_ports.comports():
        desc = (p.description or '') + ' ' + (p.manufacturer or '')
        if 'CP210' in desc or 'Silicon' in desc:
            return p.device
    return None


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('file', nargs='?', help='离线回放的 .bin 抓包')
    ap.add_argument('--port', help='串口，例如 COM9')
    ap.add_argument('--auto', action='store_true', help='自动找 CP210x 串口；找不到则回放样例')
    ap.add_argument('--replay', action='store_true', help='回放模式')
    ap.add_argument('--selftest', action='store_true', help='无界面自检')
    args = ap.parse_args()
    if args.selftest or (args.file and not args.replay):
        sys.exit(selftest(args.file))
    if args.auto:
        port = autodetect_port()
        if port:
            print('自动检测到 CP210x 串口:', port)
            run_gui(port=port, replay=None)
        else:
            print('未检测到 CP210x 串口，改为离线回放样例数据')
            sample = Path(__file__).resolve().parent.parent / 'captures' / 'serial_final_check.bin'
            if sample.exists():
                run_gui(port=None, replay=sample.read_bytes())
            else:
                print('样例数据不存在:', sample)
        sys.exit(0)
    data = open(args.file, 'rb').read() if args.file else None
    run_gui(port=args.port, replay=data)
