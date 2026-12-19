# 固件

## 结构

| 路径 | 说明 |
|---|---|
| `../main_v1.c` | 正式固件单文件版（与 `app/feasibility_main.c` 一致） |
| `app/feasibility_main.c` | Keil 工程实际编译的主文件 |
| `app/main.c` | Keil 工程入口 |
| `board/`、`bsp/`、`module/` | 板级支持、串口、中断（Keil 工程自带） |
| `libraries/` | ST CMSIS + StdPeriph（未改动） |
| `project/MDK(V5)/02_ADC_Stream.uvprojx` | 正式工程 |

## 编译

- Keil MDK 5，ARM Compiler 6
- 打开 `project/MDK(V5)/02_ADC_Stream.uvprojx` 直接 Build
- 产物：`Objects_2/02_ADC_Stream.hex`

## 烧录

ST-LINK 经 SWD 接 H1（GND / SWCLK / SWDIO / 3V3）：

```powershell
STM32_Programmer_CLI.exe -c port=SWD -w Objects_2\02_ADC_Stream.hex -v -rst
```

## 关键参数（`main_v1.c` 顶部）

| 宏 | 值 | 说明 |
|---|---|---|
| `WAVE_FS` | 1300 | 波形固定量程（现由自动量程 `disp_peak` 接管） |
| `PEAK_RATIO` | 0.45 | 峰值检测阈值比 |
| `REFRACT` | 125 | 不应期，250 ms（上限 240 bpm） |
| `RMS_MIN` | 15.0 | 带通 RMS 下限 |
| `SPREAD_PCT` | 50 | RR 离散度上限（%） |
| `HR_MIN_X10` / `HR_MAX_X10` | 300 / 2000 | 心率范围 30–200 bpm |

## 心率算法

当前使用**自相关法**（`hr_autocorr()`）：

- 缓存最近 4 s 的带通输出（`HR_N = 2048`，500 Hz）
- 在 250–600 样点（0.5–1.2 s，50–120 bpm）范围内求自相关最大滞后
- 间隔 4 样点搜索、间隔 16 样点抽点，单遍扫描，避免拖慢主循环
- 每秒更新一次，输出做 0.9/0.1 平滑
- 有效性：能量 `e0 ≥ 400`、相关峰 `cmax ≥ 0.12·e0`

> 早期版本用峰检测 + RR 中位数，存在 RR 缓冲不循环导致心率冻结的问题，已弃用；
> 峰检测仍保留用于 `g_peaks` 诊断计数。

## 工具

| 文件 | 用途 |
|---|---|
| `tools/gen_demo.py` | 由 `main_v1.c` 生成演示固件（板内合成 60 bpm PQRST） |
| `tools/pa0_probe.c` | PA0 驱动源探测（判断是否被运放驱动） |
| `tools/pin_probe.c` | PA0/PA1/PA2 三引脚探测 |
