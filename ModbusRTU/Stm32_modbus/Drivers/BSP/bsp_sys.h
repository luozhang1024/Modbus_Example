#ifndef BSP_SYS_H
#define BSP_SYS_H

#include "stm32f10x.h"

/* 裸机和 FreeRTOS 共用 1 kHz SysTick，确保 GetTick() 始终以 ms 为单位。 */
#define BSP_SYSTEM_TICK_HZ 1000U

/* 必须在调用 GetTick()/Delay_ms() 前初始化；调度器启动后不要重新配置。 */
void SysTick_Init(void);
/* uint32_t 毫秒计数会回绕，请用无符号差值比较时间间隔。 */
uint32_t GetTick(void);
/* 忙等待：不能在中断或关中断区调用；RTOS 任务延时应使用 vTaskDelay()。 */
void Delay_ms(uint32_t delay_ms);

#endif
