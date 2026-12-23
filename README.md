# 简易单通道心电图测试装置

基于 **STM32F103C8T6 + AD8232 + ST7735S 1.8" TFT** 的单通道心电采集、显示与心率计算装置。
课程项目，三人小组，总预算约 300 元。

- 真实心电采集（AD8232 前端），500 Hz 采样
- 50 Hz 陷波 + 5–20 Hz 带通，数字滤波
- 自相关法心率估计，与 PC 参考算法误差 < 2%
- 128×160 液晶实时波形 / 大数字双布局
- 10 字节二进制帧经串口发往 PC（115200）
- 按键短按暂停、长按切换布局
- 3D 打印外壳 + 定制底板，全部模块化装配

| 实拍/波形 | 外壳 |
|---|---|
| ![波形](docs/images/waveform_still.png) | ![装配](enclosure/K_免胶开盖/03_开合示意.png) | |

![装壳实拍](docs/images/enclosure_assembled.jpg)

> 图片路径以仓库实际文件为准，若未包含图片请参考 `docs/` 下的文档。

---

## 仓库结构

```
.
├─ docs/                      设计文档与验证记录
│  ├─ 总体设计文档.docx
│  ├─ 详细设计文档_RevC.docx
│  ├─ 调测记录.md             全过程测试数据与问题修复
│  ├─ 项目总结.md             完成情况、验证结果、遗留问题
│  ├─ 验收指标对照表.md        逐项核对验收指标
│  └─ 验证记录/               固件、协议、自测、液晶、心率验证
├─ firmware/                  Keil MDK 工程（STM32F103C8T6）
│  ├─ main_v1.c               正式固件单文件版（与 app/feasibility_main.c 一致）
│  ├─ app/ board/ bsp/ module/ libraries/
│  ├─ project/MDK(V5)/        Keil 工程文件
│  └─ tools/                  探测固件与演示数据生成脚本
├─ hardware/                  PCB 与原理图
│  ├─ carrier_RevC/           单面自制板心电底板（KiCad + Gerber + 焊接说明）
│  └─ ad8232/                 AD8232 参考板 BOM 与原理图
├─ enclosure/                 3D 打印外壳
│  ├─ K_免胶开盖/             最终版：免胶开盖外壳 + 套环 + 装配说明
│  └─ RevE_后出线/            早期版本：后出线卡扣外壳
├─ tools/                     串口波形分析脚本 + PC 端滚动显示工具
└─ captures/                  样例采集数据（.bin）
```

---

## 硬件

### 主要元件

| 元件 | 型号/规格 | 说明 |
|---|---|---|
| 主控 | 地阔星 STM32F103C8T6 开发板 | 72 MHz，64 KB Flash，20 KB RAM |
| 心电前端 | AD8232 心电模块 | 6 针：GND / 3.3V / OUTPUT / LO− / LO+ / SDN |
| 液晶 | 微雪 1.8" 128×160 ST7735S | SPI，8 针：VCC/GND/DIN/CLK/CS/DC/RST/BL |
| 稳压 | AMS1117-3.3 模块 | 供液晶，输入 5 V |
| 串口 | CP2102 USB-TTL | 仅接 GND/TXD/RXD |
| 按键 | 轻触按键 | PB1 对地 |
| 电极 | 一次性心电电极片 + 3.5 mm 导联线 | RA / LA / RL 三导 |

### 引脚分配（主控端）

| 功能 | 引脚 | 说明 |
|---|---|---|
| 心电模拟输入 | **PA0** | ADC1_IN0 |
| LO+ | PA1 | 导联脱落指示 |
| LO− | PA2 | 导联脱落指示 |
| LCD SCK | PA5 | SPI1 |
| LCD MOSI | PA7 | SPI1 |
| LCD CS | PB12 | |
| LCD DC | PB13 | |
| LCD RST | PB14 | |
| 串口 TX | PA9 | USART1 115200 |
| 串口 RX | PA10 | |
| 按键 | PB1 | 内部上拉，按下为低 |

### 供电

两路 3.3 V 独立：

- **主控 3V3** → AD8232 模块 3.3V 与 SDN
- **AMS1117 3.3V 输出** → 液晶 VCC/BL
- 两者**共地但正端不互连**

### 底板 RevC

`hardware/carrier_RevC/` 提供：

- `ECG_Carrier_C.kicad_pcb` — 88.90 × 62.20 mm 双层板
- `单面自制板底板_RevC_Gerber.zip` — 可直接下单
- `焊接与接线.md` — 连接器针序与模块对应表
- `正面预览.png`、`底板正面_1比1.svg`

连接器：H2/H5 主控 1×20 排母，J1 心电 1×6，J2 液晶 1×8，J3 串口 1×3，J4 稳压 1×3，J5 按键 1×2。

---

## 固件

### 主要流程

```
PA0 ADC (500 Hz, TIM3 + DMA 双缓冲 40 点)
  → 50 Hz 陷波 → 5 Hz 高通 → 20 Hz 低通（二阶 biquad）
  → 导联/RMS 质量门控 → 自相关心率（4 s 窗，0.5–1.2 s 滞后）
  → LCD：擦拭条式列刷新（2.24 s/屏）+ 状态栏 + 心率（波形/大数字两布局）
  → USART1：10 字节帧
```

质量门控：导联脱落（LO+ 或 LO− 为高，200 ms 消抖）或带通 RMS < 15 时，
心率输出无效（显示 `HR ---`），不会把悬空噪声误报成心跳。

### 串口帧格式（10 字节）

| 偏移 | 内容 |
|---|---|
| 0 | `0xA5` |
| 1 | `0x5A` |
| 2–3 | 序号 seq（u16，小端） |
| 4–5 | raw（u16，ADC 原始值） |
| 6–7 | filt（i16，滤波后） |
| 8 | status：bit0 LO+，bit1 LO−，bit2 无效，bit3 掉帧，bit4 模拟数据 |
| 9 | 校验和（前 9 字节累加） |

### 编译与烧录

环境：Keil MDK 5.39 + ARM Compiler 6（`armclang`），工程 `firmware/project/MDK(V5)/02_ADC_Stream.uvprojx`。

- 固件源文件为 `firmware/main_v1.c`，Keil 工程引用的是 `app/feasibility_main.c`（两者内容一致）。
- 用 ST-LINK 经 SWD 烧录 `Objects_2/02_ADC_Stream.hex`。

本机命令行示例（路径按实际环境调整）：

```powershell
# 编译
& 'D:\UV4\UV4.exe' -b 'firmware/project/MDK(V5)/02_ADC_Stream.uvprojx' -j0 -o build.log
# 烧录
& 'D:\bin\STM32_Programmer_CLI.exe' -c port=SWD -w '.../Objects_2/02_ADC_Stream.hex' -v -rst
```

### 按键操作

| 操作 | 功能 |
|---|---|
| 短按 | 暂停 / 恢复采集显示 |
| 长按 800 ms | 波形布局 ↔ 大数字布局 |

---

## 3D 打印外壳

最终版 `enclosure/K_免胶开盖/`：

| 文件 | 说明 |
|---|---|
| `01_免胶K_先打底壳_P2S.3mf` | 底壳，约 1 h 49 min，91 g |
| `01B_免胶K_试屏幕孔和按键_P2S.3mf` | 试装件，约 24 min |
| `02_免胶K_面盖按键及套环_P2S.3mf` | 面盖、键帽、开关托、两只套环，约 3 h 10 min |
| `单件_STL/` | 分件 STL |
| `设计源文件/` | 参数化建模脚本（Python）与几何数据 |
| `04_装配与检修.md` | 装配、合盖、开盖步骤 |

参数：P2S / 0.4 mm 喷嘴 / PLA / 0.24 mm 层高 / 3 圈墙 / 15% 填充 / 无支撑。
外壳外形约 **188 × 103.3 × 67.2 mm**（含两只套环）。

早期版本 `enclosure/RevE_后出线/` 仍在仓库中，供对照。

---

## 验证结果

| 项目 | 结果 |
|---|---|
| 采样率 | 实测 500 Hz（499.3–500.4） |
| 串口帧 | 30 万帧 0 校验错误 |
| 心率 | 固件 61.5 bpm vs PC 参考 62.8 bpm（误差 < 2%） |
| 自测 | 60.0 / 90.0 / 120.0 bpm 精确 |
| 稳定性 | 60 s 连续 30000 帧，0 丢帧 0 复位 |
| 10 min 连续 | 300000 帧，0 校验错 0 丢帧 0 复位，5 次序号回绕 |
| 长期运行 | CPU 约 3% |

> 详细记录见 `docs/验证记录/`。

---

## 调试经验（前端故障排查）

1. **CJMCU-8232 克隆板增益异常**：卖家确认板上电阻用错（10 kΩ），实际增益仅约 6 倍，标称约 1000 倍 → 更换模块。
2. **导联线映射与丝印不符**：需按"夹子通到模块哪个针"重新确认 RA/LA/RL，不能照夹子字母。
3. **RLD 环路**：RL 接错时输出贴轨，接对后回到中点。
4. **心率不准的三个固件缺陷**：RR 缓冲只填不转、自相关栈溢出、自相关计算量过大导致 DMA 溢出，已全部修复（详见验证记录）。

---

## 工具

`tools/` 下的 Python 脚本：

| 文件 | 用途 |
|---|---|
| `ecg_viewer.py` | **PC 端实时滚动显示**：2 s 窗口向左滚动、暂停/恢复、R 峰标记、瞬时心率 |
| `analyze_wave.py` | 抓包统计：饱和比例、主导频率、峰间隔、LO 变化 |
| `plot_wave.py` | 把抓包画成波形图 |
| `parse_serial.py` | 按协议拆帧并给出内容判断 |

```powershell
# 实时串口（需 pyserial）
python tools/ecg_viewer.py --port COM9
# 离线回放
python tools/ecg_viewer.py captures/serial_final_check.bin --replay
# 无界面自检
python tools/ecg_viewer.py captures/serial_final_check.bin
# 分析
python tools/analyze_wave.py captures/serial_final_check.bin
```

依赖：Python 3 + numpy（`plot_wave.py` 需要 Pillow）。分析脚本需要 `ecg_tool.py`（PC 端参考算法），默认从仓库根目录读取；也可用环境变量 `ECG_TOOL` 指定路径。

---

## 许可

课程项目代码，仅供学习参考。`firmware/libraries/` 下为 ST 官方 CMSIS / StdPeriph 库，遵循其各自许可。



