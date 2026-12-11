#include "stm32f10x.h"
#include "FreeRTOS.h"
#include "task.h"
#include "bsp_sys.h"
#include "bsp_led.h"
#include "bsp_pwm.h"
#include "bsp_rs485.h"
#include "modbus_slave.h"
#include "register_map.h"

/* Stack depth is in words; frame processing can hold both RX and TX buffers. */
#define MODBUS_TASK_STACK_WORDS 384U

static void BSP_Init(void);
static void Modbus_Task(void *argument);

int main(void)
{
    BSP_Init();
    if (xTaskCreate(Modbus_Task, "Modbus", MODBUS_TASK_STACK_WORDS, NULL,
                    tskIDLE_PRIORITY + 1U, NULL) == pdPASS) {
        vTaskStartScheduler();
    }

    /* Task allocation failed, or the scheduler could not start. */
    LED_RED;
    for (;;) {
    }
}

static void Modbus_Task(void *argument)
{
    uint32_t last_tick = GetTick();
    (void)argument;

    for (;;) {
        Modbus_Poll();
        if ((GetTick() - last_tick) >= 1000U) {
            last_tick += 1000U;
            RegisterMap_Tick1s();
        }
        vTaskDelay(1U);
    }
}

static void BSP_Init(void)
{
    SysTick_Init();
    LED_GPIO_Config();
    TIM3_PWM_Init(1000U, 71U);
    Modbus_Init(1U);
    RS485_Config();
}
