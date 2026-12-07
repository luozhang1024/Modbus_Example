#include "stm32f10x_it.h"
#include "modbus_slave.h"
#include "FreeRTOS.h"
#include "task.h"

/* GetTick() 的单位固定为 ms，不支持跳过 SysTick 中断的无节拍模式。 */
#if (configUSE_TICKLESS_IDLE != 0)
#error "The BSP millisecond counter requires configUSE_TICKLESS_IDLE == 0"
#endif
#if (INCLUDE_xTaskGetSchedulerState != 1)
#error "SysTick_Handler requires INCLUDE_xTaskGetSchedulerState == 1"
#endif

/* RVDS Cortex-M3 移植层实现此函数，但 task.h 不声明它。 */
extern void xPortSysTickHandler(void);

/* 独立于调度器的毫秒计数，启动调度器前也必须递增。 */
extern __IO uint32_t g_system_tick_ms;

void NMI_Handler(void)
{
    /* 当前工程未使用 NMI，保留空处理函数。 */
}

void HardFault_Handler(void)
{
    /* 严重异常进入死循环，便于调试器停在故障现场。 */
    while (1) {
    }
}

void MemManage_Handler(void)
{
    /* 内存管理异常保持现场。 */
    while (1) {
    }
}

void BusFault_Handler(void)
{
    /* 总线异常保持现场。 */
    while (1) {
    }
}

void UsageFault_Handler(void)
{
    /* 非法指令/除零等用法异常保持现场。 */
    while (1) {
    }
}

/* SVC_Handler 由 FreeRTOS 移植层提供，不能在这里重复定义。 */

void DebugMon_Handler(void)
{
    /* 调试监视异常未启用。 */
}

/* PendSV_Handler 同样由 FreeRTOS 移植层提供。 */

void SysTick_Handler(void)
{
    /* 必须放在调度器状态判断之外，保证裸机主循环和初始化延时可用。 */
    g_system_tick_ms++;

    /* 包括调度器挂起状态：让内核自行累计挂起期间的节拍。 */
    if (xTaskGetSchedulerState() != taskSCHEDULER_NOT_STARTED) {
        xPortSysTickHandler();
    }
}

void USART1_IRQHandler(void)
{
	if(USART_GetITStatus(USART1,USART_IT_RXNE)!=RESET)
	{
		Modbus_ReceiveByte(USART_ReceiveData(USART1));
	}
	if(USART_GetITStatus(USART1,USART_IT_IDLE)!=RESET)
	{
		volatile uint16_t clear_flag;
		clear_flag=USART1->SR;
		clear_flag=USART1->DR;
		(void)clear_flag;
		g_modbus_frame_ready=1U;
	}
}
