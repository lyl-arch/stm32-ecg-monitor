/* 简易单通道心电图测试装置 —— 正式固件 v1.0
 *
 * 500 Hz 采样（TIM3 触发 + ADC + DMA 双缓冲）
 * 50 Hz 陷波 + 5–20 Hz 带通 → R 峰 → RR/心率 + 信号质量门控
 * 160×128 液晶：擦拭式波形 + 状态栏 + 心率（两种布局）
 * 10 字节帧经 USART1 115200 发往 PC
 * 按键：短按 暂停/恢复；长按 切换布局
 *
 * 引脚：SCK=PA5 MOSI=PA7 CS=PB12 DC=PB13 RST=PB14
 *       TX=PA9 RX=PA10 ADC=PA0 LO+=PA1 LO-=PA2 BTN=PB1
 */
#include "stm32f10x.h"
#include <stdint.h>
#include <math.h>

#define LCD_W        160
#define LCD_H        128
#define LCD_XOFF     1
#define LCD_YOFF     2
#define LCD_MADCTL   0xA0

#define WAVE_Y0      32
#define WAVE_H       96
#define COL_PER_SEC  71          /* 160 列 × 7 采样 = 1120 采样 ≈ 2.24 s/屏（要求 ≥2 s） */
#define WAVE_FS      1300.0f          /* 波形满量程 ±500 计数 */

#define REFRACT      125            /* 250 ms，上限 240 bpm */            /* 400 ms，上限 150 bpm */
#define MWI_N        30
#define PEAK_RATIO   0.45f
#define RMS_MIN      15.0f
#define HR_MIN_X10   300
#define HR_MAX_X10   2000
#define SPREAD_PCT   50
#define LONG_PRESS_MS 800

#define C_BLACK  0x0000
#define C_WHITE  0xFFFF
#define C_GREEN  0x07E0
#define C_RED    0xF800
#define C_YELLOW 0xFFE0

/* ---------------- 调试可见量 ---------------- */
volatile uint32_t g_frames;
volatile uint32_t g_peaks;
volatile int32_t  g_hr_x10;
volatile uint32_t g_valid;
volatile uint32_t g_state;      /* 0 运行 1 暂停 */
volatile uint32_t g_layout;     /* 0 波形 1 大数字 */
volatile uint32_t g_cols;
volatile uint32_t g_drops;
volatile uint32_t g_overrun;
volatile uint32_t g_cyc_max;
volatile uint32_t g_uptime_ms;
volatile uint32_t g_msr;        /* RMS×100 */
volatile int32_t  g_bp;         /* 最近带通值 */

/* ---------------- 5×7 字体 ---------------- */
static const uint8_t font5x7[][5] = {
    {0x3E,0x51,0x49,0x45,0x3E},{0x00,0x42,0x7F,0x40,0x00},{0x42,0x61,0x51,0x49,0x46},
    {0x21,0x41,0x45,0x4B,0x31},{0x18,0x14,0x12,0x7F,0x10},{0x27,0x45,0x45,0x45,0x39},
    {0x3C,0x4A,0x49,0x49,0x30},{0x01,0x71,0x09,0x05,0x03},{0x36,0x49,0x49,0x49,0x36},
    {0x06,0x49,0x49,0x29,0x1E},
    {0x7E,0x11,0x11,0x11,0x7E},{0x7F,0x49,0x49,0x49,0x36},{0x7F,0x41,0x41,0x22,0x1C},
    {0x7F,0x49,0x49,0x49,0x41},{0x7F,0x09,0x09,0x09,0x01},{0x7F,0x08,0x08,0x08,0x7F},
    {0x00,0x41,0x7F,0x41,0x00},{0x7F,0x08,0x14,0x22,0x41},{0x7F,0x40,0x40,0x40,0x40},{0x7F,0x02,0x0C,0x02,0x7F},
    {0x7F,0x04,0x08,0x10,0x7F},{0x3E,0x41,0x41,0x41,0x3E},{0x7F,0x09,0x09,0x09,0x06},
    {0x7F,0x09,0x19,0x29,0x46},{0x46,0x49,0x49,0x49,0x31},{0x01,0x01,0x7F,0x01,0x01},
    {0x3F,0x40,0x40,0x40,0x3F},{0x07,0x08,0x70,0x08,0x07},
    {0x00,0x00,0x00,0x00,0x00},                      /* 空格 */
    {0x00,0x36,0x36,0x00,0x00},                      /* : */
    {0x08,0x08,0x08,0x08,0x08},                      /* - */
    {0x00,0x60,0x60,0x00,0x00},                      /* . */
};
static const char font_chars[] = "0123456789ABDEFHIKLMNOPRSTUY : -.";

static int font_index(char c) {
    for (int i = 0; font_chars[i]; i++) if (font_chars[i] == c) return i;
    return 27;
}

/* ---------------- 液晶底层 ---------------- */
static void delay_ms(uint32_t ms) {
    while (ms--) { volatile uint32_t n = 7200; while (n--) { } }
}

static void spi_tx(uint8_t b) {
    while (!(SPI1->SR & SPI_SR_TXE)) { }
    *(__IO uint8_t *)&SPI1->DR = b;
    while (SPI1->SR & SPI_SR_BSY) { }
}

static void lcd_cmd(uint8_t c) {
    GPIOB->BRR = GPIO_Pin_12 | GPIO_Pin_13; spi_tx(c); GPIOB->BSRR = GPIO_Pin_12;
}
static void lcd_dat(uint8_t d) {
    GPIOB->BRR = GPIO_Pin_12; GPIOB->BSRR = GPIO_Pin_13; spi_tx(d); GPIOB->BSRR = GPIO_Pin_12;
}
static void lcd_datN(const uint8_t *p, uint32_t n) { while (n--) lcd_dat(*p++); }
static void lcd_word(uint16_t w) { lcd_dat((uint8_t)(w >> 8)); lcd_dat((uint8_t)w); }

static void lcd_window(uint16_t x0, uint16_t y0, uint16_t x1, uint16_t y1) {
    lcd_cmd(0x2A); lcd_word((uint16_t)(x0 + LCD_XOFF)); lcd_word((uint16_t)(x1 + LCD_XOFF));
    lcd_cmd(0x2B); lcd_word((uint16_t)(y0 + LCD_YOFF)); lcd_word((uint16_t)(y1 + LCD_YOFF));
    lcd_cmd(0x2C);
}

static void lcd_fill(uint16_t x0, uint16_t y0, uint16_t x1, uint16_t y1, uint16_t c) {
    if (x1 >= LCD_W) x1 = LCD_W - 1;
    if (y1 >= LCD_H) y1 = LCD_H - 1;
    lcd_window(x0, y0, x1, y1);
    uint32_t n = (uint32_t)(x1 - x0 + 1) * (uint32_t)(y1 - y0 + 1);
    while (n--) lcd_word(c);
}

static void panel_init(void) {
    GPIOB->BRR = GPIO_Pin_14; delay_ms(20);
    GPIOB->BSRR = GPIO_Pin_14; delay_ms(150);
    lcd_cmd(0x01); delay_ms(150);
    lcd_cmd(0x11); delay_ms(150);
    { const uint8_t p[] = {0x01,0x2C,0x2D}; lcd_cmd(0xB1); lcd_datN(p,3); }
    { const uint8_t p[] = {0x01,0x2C,0x2D}; lcd_cmd(0xB2); lcd_datN(p,3); }
    { const uint8_t p[] = {0x01,0x2C,0x2D,0x01,0x2C,0x2D}; lcd_cmd(0xB3); lcd_datN(p,6); }
    lcd_cmd(0xB4); lcd_dat(0x07);
    { const uint8_t p[] = {0xA2,0x02,0x84}; lcd_cmd(0xC0); lcd_datN(p,3); }
    lcd_cmd(0xC1); lcd_dat(0xC5);
    { const uint8_t p[] = {0x0A,0x00}; lcd_cmd(0xC2); lcd_datN(p,2); }
    { const uint8_t p[] = {0x8A,0x2A}; lcd_cmd(0xC3); lcd_datN(p,2); }
    { const uint8_t p[] = {0x8A,0xEE}; lcd_cmd(0xC4); lcd_datN(p,2); }
    lcd_cmd(0xC5); lcd_dat(0x0E);
    lcd_cmd(0x20);
    lcd_cmd(0x36); lcd_dat(LCD_MADCTL);
    lcd_cmd(0x3A); lcd_dat(0x05);
    {
        const uint8_t gp[] = {0x02,0x1C,0x07,0x12,0x37,0x32,0x29,0x2D,
                              0x29,0x25,0x2B,0x39,0x00,0x01,0x03,0x10};
        const uint8_t gn[] = {0x03,0x1D,0x07,0x06,0x2E,0x2C,0x29,0x2D,
                              0x2E,0x2E,0x37,0x3F,0x00,0x00,0x02,0x10};
        lcd_cmd(0xE0); lcd_datN(gp,16);
        lcd_cmd(0xE1); lcd_datN(gn,16);
    }
    lcd_cmd(0x13); delay_ms(10);
    lcd_cmd(0x29); delay_ms(150);
}

/* ---------------- 文字 ---------------- */
static void lcd_text(uint16_t x, uint16_t y, const char *s, uint8_t scale,
                     uint16_t fg, uint16_t bg, uint16_t maxw) {
    uint16_t len = 0; while (s[len]) len++;
    uint16_t w = (uint16_t)(len * 6 * scale);
    if (w > maxw) w = maxw;
    if (w == 0) return;
    lcd_window(x, y, (uint16_t)(x + w - 1), (uint16_t)(y + 7 * scale - 1));
    for (uint16_t py = 0; py < 7 * scale; py++) {
        uint16_t oy = py / scale;
        for (uint16_t px = 0; px < w; px++) {
            uint16_t ci = px / (6 * scale);
            uint16_t col = (px % (6 * scale)) / scale;
            uint16_t color = bg;
            if (col < 5 && ci < len) {
                const uint8_t *g = font5x7[font_index(s[ci])];
                if (g[col] & (1 << oy)) color = fg;
            }
            lcd_word(color);
        }
    }
}

/* ---------------- 信号链 ---------------- */
typedef struct { float b0,b1,b2,a1,a2,x1,x2,y1,y2; } bq_t;

static float bq_run(bq_t *f, float x) {
    float y = f->b0*x + f->b1*f->x1 + f->b2*f->x2 - f->a1*f->y1 - f->a2*f->y2;
    f->x2 = f->x1; f->x1 = x; f->y2 = f->y1; f->y1 = y;
    return y;
}

static bq_t f_notch = {9.315556648e-01f,-1.507288728e+00f,9.315556648e-01f,-1.507288728e+00f,8.631113296e-01f,0,0,0,0};
static bq_t f_hp    = {9.565428356e-01f,-1.913085671e+00f,9.565428356e-01f,-1.911196288e+00f,9.149750541e-01f,0,0,0,0};
static bq_t f_lp    = {1.335918087e-02f, 2.671836174e-02f,1.335918087e-02f,-1.647457618e+00f,7.008943417e-01f,0,0,0,0};

static float mwi_buf[MWI_N];
static int   mwi_pos;
static float mwi_sum, bp_prev, run_max, rms_acc, last_bp;
static float last_peak_amp;
static float disp_peak = 200.0f;
#define HR_N 2048
static int16_t hr_buf[HR_N];
static int hr_pos;
static float hr_smooth;   /* 波形自动量程 */
static uint32_t last_peak, samp_n;
static int      have_prev;
static int32_t  rr_buf[16];
static int      rr_cnt;
static int      rr_pos;

static int ecg_sample(uint16_t raw) {
    float x = (float)raw;
    float y = bq_run(&f_notch, x);
    y = bq_run(&f_hp, y);
    y = bq_run(&f_lp, y);
    last_bp = y;
    hr_buf[hr_pos] = (int16_t)(y > 30000 ? 30000 : (y < -30000 ? -30000 : y));
    hr_pos = (hr_pos + 1) & (HR_N - 1);

    rms_acc = rms_acc * 0.999f + y * y * 0.001f;

    /* 用带通输出的绝对值做检测（比微分平方更抗 50Hz 残留） */
    bp_prev = y;





    float mwi = y < 0 ? -y : y;

    if (mwi > run_max) run_max = mwi;
    else run_max *= 0.999f;   /* 衰减加快，约 4.6 s 降一个数量级 */

    if (samp_n > 500 && mwi > PEAK_RATIO * run_max && (samp_n - last_peak) > REFRACT) {
        /* T 波抑制：距前峰 <180ms 且幅度不足前峰 50% 的峰丢弃 */
        if (have_prev && (samp_n - last_peak) < 90 && mwi < 0.50f * last_peak_amp) return 0;
        last_peak_amp = mwi;
        if (have_prev) { rr_buf[rr_pos] = (int32_t)(samp_n - last_peak); rr_pos = (rr_pos + 1) & 15; if (rr_cnt < 16) rr_cnt++; }
        else have_prev = 1;
        last_peak = samp_n;
        return 1;
    }
    return 0;
}

static void sort_rr(void) {
    for (int i = 1; i < rr_cnt; i++) {
        int32_t k = rr_buf[i]; int j = i - 1;
        while (j >= 0 && rr_buf[j] > k) { rr_buf[j+1] = rr_buf[j]; j--; }
        rr_buf[j+1] = k;
    }
}

/* ---------------- 串口 ---------------- */
#define TXSZ 1024
static volatile uint8_t  tx_ring[TXSZ];
static volatile uint16_t tx_w, tx_r;

void USART1_IRQHandler(void) {
    if (USART1->SR & USART_SR_TXE) {
        if (tx_r != tx_w) {
            USART1->DR = tx_ring[tx_r];
            tx_r = (uint16_t)((tx_r + 1) & (TXSZ - 1));
        } else {
            USART1->CR1 &= ~USART_CR1_TXEIE;
        }
    }
}

static void frame_send(uint16_t seq, uint16_t raw, int16_t filt, uint8_t status) {
    uint8_t p[10];
    p[0]=0xA5; p[1]=0x5A;
    p[2]=(uint8_t)seq; p[3]=(uint8_t)(seq>>8);
    p[4]=(uint8_t)raw; p[5]=(uint8_t)(raw>>8);
    p[6]=(uint8_t)((uint16_t)filt&0xFF); p[7]=(uint8_t)((uint16_t)filt>>8);
    p[8]=status; p[9]=0;
    uint16_t w = tx_w;
    uint16_t used = (uint16_t)((w - tx_r) & (TXSZ - 1));
    if (used > TXSZ - 11) { g_drops++; return; }
    for (int i = 0; i < 9; i++) p[9] = (uint8_t)(p[9] + p[i]);
    for (int i = 0; i < 10; i++) { tx_ring[w] = p[i]; w = (uint16_t)((w + 1) & (TXSZ - 1)); }
    __DMB();
    tx_w = w;
    USART1->CR1 |= USART_CR1_TXEIE;
    g_frames++;
}

/* ---------------- 采集 ---------------- */
#define ADC_BLOCK 20
static volatile uint16_t adc_dma[ADC_BLOCK * 2];
static volatile uint8_t  ready;

void DMA1_Channel1_IRQHandler(void) {
    uint32_t s = DMA1->ISR;
    if (s & DMA_ISR_HTIF1) { if (ready & 1) g_overrun++; ready |= 1; DMA1->IFCR = DMA_IFCR_CHTIF1; }
    if (s & DMA_ISR_TCIF1) { if (ready & 2) g_overrun++; ready |= 2; DMA1->IFCR = DMA_IFCR_CTCIF1; }
    if (s & DMA_ISR_TEIF1) { g_overrun++; DMA1->IFCR = DMA_IFCR_CTEIF1; }
}

/* ---------------- 显示 ---------------- */
static uint8_t  col_x;
static int16_t  col_min, col_max;
static uint32_t col_samples;
static uint8_t  col_peak;      /* 本列内检到 R 峰 */
static uint32_t last_col_ms;

static uint16_t ymap(int16_t v) {
    int32_t y = WAVE_Y0 + WAVE_H / 2 - (int32_t)((float)v * (float)(WAVE_H / 2 - 3) / (disp_peak + 1.0f));
    if (y < WAVE_Y0) y = WAVE_Y0;
    if (y > WAVE_Y0 + WAVE_H - 1) y = WAVE_Y0 + WAVE_H - 1;
    return (uint16_t)y;
}

static void draw_column(void) {
    uint16_t y0 = WAVE_Y0, y1 = WAVE_Y0 + WAVE_H - 1;
    uint16_t a = ymap(col_max), b = ymap(col_min);
    if (a > b) { uint16_t t = a; a = b; b = t; }
    lcd_window(col_x, y0, col_x, y1);
    for (uint16_t y = y0; y <= y1; y++) {
        uint16_t c = (y >= a && y <= b) ? C_GREEN : C_BLACK;
        if (col_peak && y < y0 + 4) c = C_RED;   /* 列顶红色刻度：标记 R 峰 */
        lcd_word(c);
    }
    col_x++;
    g_cols++;
    if (col_x >= LCD_W) col_x = 0;
}

/* ---------------- 状态文字 ---------------- */
static char line1[16], line2[16];
static char prev1[16], prev2[16];
static uint8_t status_bits;
static uint8_t lo_raw_prev, lo_disp;
static uint16_t lo_hold;

static void build_text(void) {
    if (g_hr_x10 > 0) {
        int32_t hr = g_hr_x10 / 10;
        line1[0]='H'; line1[1]='R'; line1[2]=' ';
        line1[3]=(char)('0'+(hr/100)%10);
        line1[4]=(char)('0'+(hr/10)%10);
        line1[5]=(char)('0'+hr%10);
        line1[6]=' '; line1[7]='B'; line1[8]='P'; line1[9]='M'; line1[10]=0;
    } else {
        const char *s="HR ---"; int i=0; while(s[i]){line1[i]=s[i];i++;} line1[i]=0;
    }
    const char *t;
    if (g_state) t = "PAUSE";
    else if (status_bits & 3) t = "LEAD OFF";
    else if (!g_valid) t = "NO BEAT";
    else t = "OK";
    int i = 0; while (t[i]) { line2[i] = t[i]; i++; } line2[i] = 0;
}

static int text_changed(void) {
    for (int i = 0; i < 16; i++) if (line1[i] != prev1[i]) return 1;
    for (int i = 0; i < 16; i++) if (line2[i] != prev2[i]) return 1;
    return 0;
}

static void commit_text(void) {
    for (int i = 0; i < 16; i++) { prev1[i] = line1[i]; prev2[i] = line2[i]; }
}

static void render_text_band(void) {
    uint16_t col = (status_bits & 3) ? C_RED : (g_valid ? C_GREEN : C_YELLOW);
    lcd_fill(0, 0, LCD_W - 1, 31, C_BLACK);
    lcd_text(2, 2, line1, 2, C_WHITE, C_BLACK, 156);
    lcd_text(2, 18, line2, 2, col, C_BLACK, 156);
}

/* 大数字布局：只在数值变化时重绘，避免每 500 ms 整屏刷造成的闪烁与阻塞 */
static int32_t big_last = -1;
static uint8_t big_need_full = 1;
static uint8_t layout_dirty = 0;

/* 丢帧指示只保留最近 2 秒，避免瞬时错误永久污染状态位 */
static uint32_t err_drops, err_overrun, err_ms;
static uint8_t  err_seen;

static void render_big(void) {
    if (big_need_full) {
        big_need_full = 0;
        big_last = -1;
        lcd_fill(0, 0, LCD_W - 1, LCD_H - 1, C_BLACK);
        lcd_text(14, 84, "BPM", 3, C_WHITE, C_BLACK, 132);
    }
    if (g_hr_x10 == big_last) return;
    big_last = g_hr_x10;

    lcd_fill(6, 16, 154, 78, C_BLACK);          /* 只清数字区 */

    if (g_hr_x10 > 0) {
        int32_t hr = g_hr_x10 / 10;
        char b[4];
        int n;
        if (hr >= 100) {
            b[0]=(char)('0'+(hr/100)%10); b[1]=(char)('0'+(hr/10)%10);
            b[2]=(char)('0'+hr%10); b[3]=0; n=3;
        } else {
            b[0]=(char)('0'+(hr/10)%10); b[1]=(char)('0'+hr%10); b[2]=0; n=2;
        }
        uint16_t w = (uint16_t)(n * 6 * 6);
        lcd_text((uint16_t)((LCD_W - w) / 2), 26, b, 6, C_GREEN, C_BLACK, w);
    } else {
        lcd_text(30, 40, "NO BEAT", 3, C_YELLOW, C_BLACK, 110);
    }
}

/* ---------------- 心率与质量 ---------------- */
/* 自相关法心率估计：对最近 4 秒信号做自相关，单遍扫描，抽点 8 倍降低运算量 */
static void hr_autocorr(void) {
    float cmax = -1e30f, e0 = 0.0f;
    int lag, i, best = 0;
    /* 质量门控：导联脱落或信号过弱时不出心率，避免悬空/噪声被误报成心跳 */
    if ((lo_disp & 3) != 0 || sqrtf(rms_acc) < RMS_MIN) {
        g_valid = 0; g_hr_x10 = -1; hr_smooth = 0.0f; return;
    }
    for (i = 0; i < HR_N; i += 16) e0 += (float)hr_buf[i] * (float)hr_buf[i];
    e0 *= (16.0f / (float)HR_N);
    if (e0 < 400.0f) { g_valid = 0; g_hr_x10 = -1; hr_smooth = 0.0f; return; }
    for (lag = 250; lag <= 600; lag += 4) {
        float acc = 0.0f;
        int n = 0;
        for (i = 0; i + lag < HR_N; i += 16) {
            acc += (float)hr_buf[i] * (float)hr_buf[i + lag];
            n++;
        }
        acc = (n > 0) ? acc / (float)n : 0.0f;
        if (acc > cmax) { cmax = acc; best = lag; }
    }
    if (!best || cmax < 0.12f * e0) { g_valid = 0; g_hr_x10 = -1; hr_smooth = 0.0f; return; }
    float bpm = 60000.0f / ((float)best * 2.0f);
    if (bpm < 50.0f || bpm > 120.0f) { g_valid = 0; g_hr_x10 = -1; hr_smooth = 0.0f; return; }
    if (hr_smooth <= 0.0f) hr_smooth = bpm;
    else hr_smooth = hr_smooth * 0.9f + bpm * 0.1f;   /* 强平滑，抑制跳动 */
    g_hr_x10 = (int32_t)(hr_smooth * 10.0f);
    g_valid = 1;
}
static void update_hr(void) {
    if (rr_cnt < 3) return;
    sort_rr();
    int32_t med = rr_buf[rr_cnt / 2];
    int32_t spread = rr_buf[rr_cnt - 1] - rr_buf[0];
    float rms = sqrtf(rms_acc);
    g_msr = (uint32_t)(rms * 100.0f);

    uint32_t ok = 1;
    if (med <= 0) ok = 0;
    if (spread * 100 > med * SPREAD_PCT) ok = 0;
    if (rms < RMS_MIN) ok = 0;
    int32_t hr = (med > 0) ? (int32_t)(60000 * 10 / (med * 2)) : -1;
    if (hr < HR_MIN_X10 || hr > HR_MAX_X10) ok = 0;
    (void)ok;
    (void)hr;

    if (rr_cnt > 8) {
        for (int i = 0; i < 8; i++) rr_buf[i] = rr_buf[rr_cnt - 8 + i];
        rr_cnt = 8;
    }
}

/* ---------------- 初始化 ---------------- */
static void hw_init(void) {
    GPIO_InitTypeDef g;
    SPI_InitTypeDef s;
    USART_InitTypeDef u;
    ADC_InitTypeDef a;
    DMA_InitTypeDef d;
    TIM_TimeBaseInitTypeDef t;

    RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOA|RCC_APB2Periph_GPIOB|RCC_APB2Periph_AFIO|
                           RCC_APB2Periph_ADC1|RCC_APB2Periph_SPI1|RCC_APB2Periph_USART1, ENABLE);
    RCC_APB1PeriphClockCmd(RCC_APB1Periph_TIM3, ENABLE);
    RCC_AHBPeriphClockCmd(RCC_AHBPeriph_DMA1, ENABLE);

    g.GPIO_Pin = GPIO_Pin_5|GPIO_Pin_7;
    g.GPIO_Mode = GPIO_Mode_AF_PP; g.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_Init(GPIOA,&g);

    g.GPIO_Pin = GPIO_Pin_9; g.GPIO_Mode = GPIO_Mode_AF_PP;
    GPIO_Init(GPIOA,&g);
    g.GPIO_Pin = GPIO_Pin_10; g.GPIO_Mode = GPIO_Mode_IN_FLOATING;
    GPIO_Init(GPIOA,&g);

    g.GPIO_Pin = GPIO_Pin_0; g.GPIO_Mode = GPIO_Mode_AIN;
    GPIO_Init(GPIOA,&g);
    g.GPIO_Pin = GPIO_Pin_1|GPIO_Pin_2; g.GPIO_Mode = GPIO_Mode_IPU;
    GPIO_Init(GPIOA,&g);

    g.GPIO_Pin = GPIO_Pin_12|GPIO_Pin_13|GPIO_Pin_14;
    g.GPIO_Mode = GPIO_Mode_Out_PP; g.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_Init(GPIOB,&g);
    g.GPIO_Pin = GPIO_Pin_1; g.GPIO_Mode = GPIO_Mode_IPU;
    GPIO_Init(GPIOB,&g);
    GPIOB->BSRR = GPIO_Pin_12|GPIO_Pin_13|GPIO_Pin_14;

    SPI_StructInit(&s);
    s.SPI_Direction = SPI_Direction_1Line_Tx;
    s.SPI_Mode = SPI_Mode_Master;
    s.SPI_NSS = SPI_NSS_Soft;
    s.SPI_BaudRatePrescaler = SPI_BaudRatePrescaler_8;
    s.SPI_DataSize = SPI_DataSize_8b;
    s.SPI_CPOL = SPI_CPOL_Low;
    s.SPI_CPHA = SPI_CPHA_1Edge;
    SPI_Init(SPI1,&s);
    SPI_Cmd(SPI1, ENABLE);

    USART_StructInit(&u);
    u.USART_BaudRate = 115200;
    u.USART_WordLength = USART_WordLength_8b;
    u.USART_StopBits = USART_StopBits_1;
    u.USART_Parity = USART_Parity_No;
    u.USART_Mode = USART_Mode_Tx|USART_Mode_Rx;
    USART_Init(USART1,&u);
    USART_Cmd(USART1, ENABLE);

    RCC_ADCCLKConfig(RCC_PCLK2_Div6);
    ADC_DeInit(ADC1);
    a.ADC_Mode = ADC_Mode_Independent;
    a.ADC_ScanConvMode = DISABLE;
    a.ADC_ContinuousConvMode = DISABLE;
    a.ADC_ExternalTrigConv = ADC_ExternalTrigConv_T3_TRGO;
    a.ADC_DataAlign = ADC_DataAlign_Right;
    a.ADC_NbrOfChannel = 1;
    ADC_Init(ADC1,&a);
    ADC_RegularChannelConfig(ADC1, ADC_Channel_0, 1, ADC_SampleTime_71Cycles5);

    DMA_DeInit(DMA1_Channel1);
    d.DMA_PeripheralBaseAddr = (uint32_t)&ADC1->DR;
    d.DMA_MemoryBaseAddr = (uint32_t)adc_dma;
    d.DMA_DIR = DMA_DIR_PeripheralSRC;
    d.DMA_BufferSize = ADC_BLOCK*2;
    d.DMA_PeripheralInc = DMA_PeripheralInc_Disable;
    d.DMA_MemoryInc = DMA_MemoryInc_Enable;
    d.DMA_PeripheralDataSize = DMA_PeripheralDataSize_HalfWord;
    d.DMA_MemoryDataSize = DMA_MemoryDataSize_HalfWord;
    d.DMA_Mode = DMA_Mode_Circular;
    d.DMA_Priority = DMA_Priority_High;
    d.DMA_M2M = DMA_M2M_Disable;
    DMA_Init(DMA1_Channel1,&d);
    DMA_ITConfig(DMA1_Channel1, DMA_IT_HT|DMA_IT_TC|DMA_IT_TE, ENABLE);
    DMA_Cmd(DMA1_Channel1, ENABLE);
    NVIC_EnableIRQ(DMA1_Channel1_IRQn);

    ADC_DMACmd(ADC1, ENABLE);
    ADC_ExternalTrigConvCmd(ADC1, ENABLE);
    ADC_Cmd(ADC1, ENABLE);
    ADC_ResetCalibration(ADC1); while (ADC_GetResetCalibrationStatus(ADC1)) { }
    ADC_StartCalibration(ADC1); while (ADC_GetCalibrationStatus(ADC1)) { }
    ADC_SoftwareStartConvCmd(ADC1, ENABLE);

    t.TIM_Prescaler = 71;
    t.TIM_Period = 1999;
    t.TIM_ClockDivision = 0;
    t.TIM_CounterMode = TIM_CounterMode_Up;
    TIM_TimeBaseInit(TIM3,&t);
    TIM_SelectOutputTrigger(TIM3, TIM_TRGOSource_Update);

    NVIC_EnableIRQ(USART1_IRQn);

    SysTick->LOAD = 72000u - 1u;
    SysTick->VAL = 0;
    SysTick->CTRL = 0x00000007u;
}

static void start_acq(void) {
    g_overrun = 0; g_drops = 0; g_frames = 0; g_cols = 0;
    TIM_Cmd(TIM3, ENABLE);
}

static volatile uint32_t systick_ms;
void SysTick_Handler(void) { systick_ms++; g_uptime_ms = systick_ms; }

/* ---------------- 采集块 ---------------- */
static void handle_block(const volatile uint16_t *buf, uint16_t n) {
    for (uint16_t i = 0; i < n; i++) {
        uint16_t raw = buf[i];
        uint32_t t0 = DWT->CYCCNT;
        int hit = ecg_sample(raw);
        uint32_t used = DWT->CYCCNT - t0;
        if (used > g_cyc_max) g_cyc_max = used;
        if (hit) { g_peaks++; col_peak = 1; }

        g_bp = (int32_t)last_bp;
        { float ab = last_bp < 0 ? -last_bp : last_bp;
          if (ab > disp_peak) disp_peak = ab;
          else disp_peak *= 0.9997f;
          if (disp_peak < 60.0f) disp_peak = 60.0f; }
        int16_t fv = (int16_t)last_bp;
        frame_send((uint16_t)samp_n, raw, fv, status_bits);

        int16_t v = fv;
        if (v < col_min) col_min = v;
        if (v > col_max) col_max = v;
        samp_n++;
        if (++col_samples >= 7) {   /* 每列 7 采样 → 整屏 2.24 s */
            /* 暂停或大数字布局时不画波形，否则会把数字一列列盖掉 */
            if (!g_state && g_layout == 0) draw_column();
            col_min = 4095; col_max = 0; col_samples = 0; col_peak = 0;
        }
    }
}

/* ---------------- 主循环 ---------------- */
int main(void) {
    hw_init();
    panel_init();
    lcd_fill(0, 0, LCD_W-1, LCD_H-1, C_BLACK);
    start_acq();

    CoreDebug->DEMCR |= CoreDebug_DEMCR_TRCENA_Msk;
    DWT->CYCCNT = 0;
    DWT->CTRL |= DWT_CTRL_CYCCNTENA_Msk;

    for (int i = 0; i < MWI_N; i++) mwi_buf[i] = 0.0f;
    run_max = 0.0f; rms_acc = 0.0f; bp_prev = 0.0f; last_bp = 0.0f;
    last_peak = 0; have_prev = 0; rr_cnt = 0; samp_n = 0;
    col_x = 0; col_min = 4095; col_max = 0; col_samples = 0; col_peak = 0;
    status_bits = 0; g_state = 0; g_layout = 0;

    build_text();
    render_text_band();
    commit_text();

    uint32_t last_hr_ms = 0, last_btn_ms = 0, last_layout_ms = 0, last_ac_ms = 0;
    uint8_t  btn_last = 1, btn_pressed = 0, btn_long = 0;

    while (1) {
        uint32_t now = systick_ms;

        if (ready) {
            __disable_irq();
            uint8_t r = ready; ready = 0;
            __enable_irq();
            if (r == 3) {
                handle_block(&adc_dma[0], ADC_BLOCK);
                handle_block(&adc_dma[ADC_BLOCK], ADC_BLOCK);
            } else {
                handle_block(&adc_dma[(r & 2) ? ADC_BLOCK : 0], ADC_BLOCK);
            }
        }

        uint8_t lo = (uint8_t)((GPIOA->IDR >> 1) & 3);
        /* LO 消抖：连续 200 ms 稳定才更新 */
        if (lo == lo_raw_prev) { if (lo_hold < 300) lo_hold++; }
        else { lo_raw_prev = lo; lo_hold = 0; }
        if (lo_hold >= 100) lo_disp = lo;
        status_bits = lo_disp;
        if (!g_valid && samp_n > 2500) status_bits |= 4;
        if (g_drops != err_drops || g_overrun != err_overrun) {
            err_drops = g_drops;
            err_overrun = g_overrun;
            err_seen = 1;
            err_ms = now;
        }
        if (err_seen && (now - err_ms) < 2000u) status_bits |= 8;

        if (now - last_hr_ms >= 500) {
            last_hr_ms = now;
            update_hr();
            if (now - last_ac_ms >= 1000u) { last_ac_ms = now; hr_autocorr(); }
            build_text();
            if (g_layout == 0) {
                if (text_changed()) { render_text_band(); commit_text(); }
            } else {
                render_big();
            }
        }

        /* 按键：20 ms 消抖；短按切暂停，长按切布局 */
        uint8_t b = (GPIOB->IDR & GPIO_Pin_1) ? 1 : 0;
        if (b != btn_last) { btn_last = b; last_btn_ms = now; }
        if (now - last_btn_ms > 20) {
            if (b == 0 && !btn_pressed) { btn_pressed = 1; btn_long = 0; }
            if (b == 0 && btn_pressed && !btn_long && (now - last_btn_ms > LONG_PRESS_MS)) {
                btn_long = 1;
                g_layout ^= 1;
                big_need_full = 1;
                layout_dirty = 1;
                last_layout_ms = now;
            }
            if (b == 1) {
                if (btn_pressed && !btn_long) g_state = !g_state;
                btn_pressed = 0; btn_long = 0;
            }
        }
        (void)last_layout_ms;

        /* 布局切换立即生效 */
        if (layout_dirty) {
            layout_dirty = 0;
            if (g_layout == 1) {
                big_need_full = 1;
                render_big();
            } else {
                lcd_fill(0, 0, LCD_W - 1, LCD_H - 1, C_BLACK);
                col_x = 0;
                col_min = 4095; col_max = 0; col_samples = 0; col_peak = 0;
                render_text_band();
                commit_text();
            }
        }

    }
}























