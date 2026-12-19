/* PA0 驱动源判定固件
 * 分别把 PA0 配成 模拟输入 / 内部下拉 / 内部上拉，各采 512 次求均值。
 * 判定：
 *   被运放驱动（低阻）：三种配置均值基本一致
 *   悬空（高阻）      ：下拉后≈0，上拉后≈4095
 */
#include "stm32f10x.h"
#include <stdint.h>

volatile uint32_t g_mean_ain;
volatile uint32_t g_mean_ipd;
volatile uint32_t g_mean_ipu;
volatile uint32_t g_min_ain;
volatile uint32_t g_max_ain;
volatile uint32_t g_min_ipd;
volatile uint32_t g_max_ipd;
volatile uint32_t g_min_ipu;
volatile uint32_t g_max_ipu;
volatile uint32_t g_done;

static void delay_ms(uint32_t ms) {
    while (ms--) { volatile uint32_t n = 7200; while (n--) { } }
}

static void adc_init(void) {
    GPIO_InitTypeDef g;
    ADC_InitTypeDef a;

    RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOA | RCC_APB2Periph_ADC1, ENABLE);
    RCC_ADCCLKConfig(RCC_PCLK2_Div6);

    g.GPIO_Pin = GPIO_Pin_0;
    g.GPIO_Mode = GPIO_Mode_AIN;
    GPIO_Init(GPIOA, &g);

    ADC_DeInit(ADC1);
    a.ADC_Mode = ADC_Mode_Independent;
    a.ADC_ScanConvMode = DISABLE;
    a.ADC_ContinuousConvMode = DISABLE;
    a.ADC_ExternalTrigConv = ADC_ExternalTrigConv_None;
    a.ADC_DataAlign = ADC_DataAlign_Right;
    a.ADC_NbrOfChannel = 1;
    ADC_Init(ADC1, &a);
    ADC_RegularChannelConfig(ADC1, ADC_Channel_0, 1, ADC_SampleTime_55Cycles5);
    ADC_Cmd(ADC1, ENABLE);
    ADC_ResetCalibration(ADC1); while (ADC_GetResetCalibrationStatus(ADC1)) { }
    ADC_StartCalibration(ADC1); while (ADC_GetCalibrationStatus(ADC1)) { }
}

static uint16_t adc_once(void) {
    ADC_SoftwareStartConvCmd(ADC1, ENABLE);
    while (!ADC_GetFlagStatus(ADC1, ADC_FLAG_EOC)) { }
    return ADC_GetConversionValue(ADC1);
}

static void gpio_mode(GPIOMode_TypeDef mode) {
    GPIO_InitTypeDef g;
    g.GPIO_Pin = GPIO_Pin_0;
    g.GPIO_Mode = mode;
    g.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_Init(GPIOA, &g);
    delay_ms(50);              /* 等引脚电压稳定 */
}

static void measure(volatile uint32_t *mean, volatile uint32_t *mn, volatile uint32_t *mx) {
    uint32_t sum = 0, lo = 4095, hi = 0;
    for (int i = 0; i < 512; i++) {
        uint16_t v = adc_once();
        sum += v;
        if (v < lo) lo = v;
        if (v > hi) hi = v;
        delay_ms(1);
    }
    *mean = sum / 512;
    *mn = lo;
    *mx = hi;
}

int main(void) {
    adc_init();

    gpio_mode(GPIO_Mode_AIN);
    measure(&g_mean_ain, &g_min_ain, &g_max_ain);

    gpio_mode(GPIO_Mode_IPD);
    measure(&g_mean_ipd, &g_min_ipd, &g_max_ipd);

    gpio_mode(GPIO_Mode_IPU);
    measure(&g_mean_ipu, &g_min_ipu, &g_max_ipu);

    g_done = 0x1A8232u;
    while (1) { __NOP(); }
}

