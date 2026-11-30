/*
 * STM32F103C8T6 (Blue Pill) - joystick over USB CDC
 *
 * These are the three pieces added to the CubeMX-generated main.c.
 * Put each one between its USER CODE BEGIN / USER CODE END comments,
 * otherwise CubeMX deletes them the next time it regenerates code.
 */

/* ---- USER CODE BEGIN Includes ---- */
#include "usbd_cdc_if.h"   // CDC_Transmit_FS
#include <stdio.h>         // snprintf
/* ---- USER CODE END Includes ---- */


/* ---- USER CODE BEGIN 0 (above main) ---- */
static uint16_t read_adc(uint32_t channel)
{
  ADC_ChannelConfTypeDef cfg = {0};
  cfg.Channel      = channel;
  cfg.Rank         = ADC_REGULAR_RANK_1;
  cfg.SamplingTime = ADC_SAMPLETIME_55CYCLES_5;
  HAL_ADC_ConfigChannel(&hadc1, &cfg);

  HAL_ADC_Start(&hadc1);
  HAL_ADC_PollForConversion(&hadc1, 10);
  uint16_t value = HAL_ADC_GetValue(&hadc1);
  HAL_ADC_Stop(&hadc1);
  return value;            // 0 - 4095
}
/* ---- USER CODE END 0 ---- */


/* ---- USER CODE BEGIN WHILE (inside while(1)) ---- */
  uint16_t x   = read_adc(ADC_CHANNEL_0);   // PA0 = VRx
  uint16_t y   = read_adc(ADC_CHANNEL_1);   // PA1 = VRy
  int      btn = (HAL_GPIO_ReadPin(GPIOA, GPIO_PIN_2) == GPIO_PIN_RESET) ? 1 : 0;  // pull-up: pressed = 0

  char line[32];
  int  len = snprintf(line, sizeof(line), "%u,%u,%d\n", x, y, btn);
  CDC_Transmit_FS((uint8_t *)line, len);
  HAL_Delay(20);                            // 50 Hz
/* ---- USER CODE END WHILE ---- */
