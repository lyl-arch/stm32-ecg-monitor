/* 三针驱动源探测：PA0 / PA1 / PA2
 * 每针分别配成 模拟输入 / 内部下拉 / 内部上拉，各采 256 次求均值。
 * 判定：
 *   低阻驱动（运放/芯片输出）：三种配置均值接近
 *   高阻悬空：下拉≈0、上拉≈4095
 */
#include "stm32f10x.h"
#include <stdint.h>

volatile uint32_t g_a0[3];   /* PA0: ain, ipd, ipu */
volatile uint32_t g_a1[3];   /* PA1 */
volatile uint32_t g_a2[3];   /* PA2 */
volatile uint32_t g_done;

static void delay_ms(uint32_t ms) {
    while (ms--) { volatile uint32_t n = 7200; while (n--) { } }
}

static void adc_init(void) {
    ADC_InitTypeDef a;
    RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOA | RCC_APB2Periph_ADC1, ENABLE);
    RCC_ADCCLKConfig(RCC_PCLK2_Div6);
    ADC_DeInit(ADC1);
    a.ADC_Mode = ADC_Mode_Independent;
    a.ADC_ScanConvMode = DISABLE;
    a.ADC_ContinuousConvMode = DISABLE;
    a.ADC_ExternalTrigConv = ADC_ExternalTrigConv_None;
    a.ADC_DataAlign = ADC_DataAlign_Right;
    a.ADC_NbrOfChannel = 1;
    ADC_Init(ADC1, &a);
    ADC_Cmd(ADC1, ENABLE);
    ADC_ResetCalibration(ADC1); while (ADC_GetResetCalibrationStatus(ADC1)) { }
    ADC_StartCalibration(ADC1); while (ADC_GetCalibrationStatus(ADC1)) { }
}

static uint16_t adc_once(void) {
    ADC_SoftwareStartConvCmd(ADC1, ENABLE);
    while (!ADC_GetFlagStatus(ADC1, ADC_FLAG_EOC)) { }
    return ADC_GetConversionValue(ADC1);
}

static void set_pin(uint16_t pin, GPIOMode_TypeDef mode) {
    GPIO_InitTypeDef g;
    g.GPIO_Pin = pin;
    g.GPIO_Mode = mode;
    g.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_Init(GPIOA, &g);
    delay_ms(30);
}

static uint32_t avg(uint16_t pin, GPIOMode_TypeDef mode, uint8_t ch) {
    set_pin(pin, mode);
    ADC_RegularChannelConfig(ADC1, (uint8_t)(ADC_Channel_0 + ch), 1, ADC_SampleTime_55Cycles5);
    uint32_t sum = 0;
    for (int i = 0; i < 256; i++) { sum += adc_once(); delay_ms(1); }
    return sum / 256;
}

static void probe_pin(uint16_t pin, uint8_t ch, volatile uint32_t *out) {
    out[0] = avg(pin, GPIO_Mode_AIN, ch);
    out[1] = avg(pin, GPIO_Mode_IPD, ch);
    out[2] = avg(pin, GPIO_Mode_IPU, ch);
}

int main(void) {
    adc_init();
    probe_pin(GPIO_Pin_0, 0, g_a0);
    probe_pin(GPIO_Pin_1, 1, g_a1);
    probe_pin(GPIO_Pin_2, 2, g_a2);
    g_done = 0x3A8232u;
    while (1) { __NOP(); }
}
