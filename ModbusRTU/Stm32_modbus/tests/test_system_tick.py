"""Compile the real BSP/IRQ sources against host stubs, then run assertions.

Run from a Visual Studio Developer Command Prompt: python tests/test_system_tick.py
On other hosts, set CC to a C compiler (or install cc/gcc/clang).
Only temporary-directory files are generated. No board or RTOS is simulated.
"""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
HEADERS = {
    "stm32f10x.h": r"""
#ifndef STM32F10X_H
#define STM32F10X_H
#include <stdint.h>
#define __IO volatile
#define RESET 0
#define USART_IT_RXNE 1
#define USART_IT_IDLE 2
typedef struct { volatile uint32_t SR, DR; } USART_TypeDef;
extern USART_TypeDef fake_usart;
#define USART1 (&fake_usart)
extern uint32_t SystemCoreClock;
uint32_t SysTick_Config(uint32_t ticks);
int USART_GetITStatus(USART_TypeDef *usart, int flag);
uint16_t USART_ReceiveData(USART_TypeDef *usart);
#endif
""",
    "modbus_slave.h": r"""
#include <stdint.h>
extern volatile uint8_t g_modbus_frame_ready;
void Modbus_ReceiveByte(uint8_t value);
""",
    "FreeRTOS.h": r"""
#ifndef INCLUDE_xTaskGetSchedulerState
#define INCLUDE_xTaskGetSchedulerState 1
#endif
#ifndef configUSE_TICKLESS_IDLE
#define configUSE_TICKLESS_IDLE 0
#endif
""",
    "task.h": r"""
#define taskSCHEDULER_NOT_STARTED 0
#define taskSCHEDULER_RUNNING 1
#define taskSCHEDULER_SUSPENDED 2
int xTaskGetSchedulerState(void);
""",
}
HARNESS = r"""
#include <assert.h>
#include <stdio.h>
#include "stm32f10x_it.h"
#include "bsp_sys.h"
#include "task.h"

extern volatile uint32_t g_system_tick_ms;
uint32_t SystemCoreClock = 72000000U;
USART_TypeDef fake_usart;
volatile uint8_t g_modbus_frame_ready;
static uint32_t reload_ticks, kernel_ticks, last_kernel_ms;
static int scheduler_state = taskSCHEDULER_NOT_STARTED;
uint32_t SysTick_Config(uint32_t ticks) { reload_ticks = ticks; return 0; }
int USART_GetITStatus(USART_TypeDef *usart, int flag) { return RESET; }
uint16_t USART_ReceiveData(USART_TypeDef *usart) { return 0; }
void Modbus_ReceiveByte(uint8_t value) { }
int xTaskGetSchedulerState(void) { return scheduler_state; }
void xPortSysTickHandler(void) {
    assert(scheduler_state != taskSCHEDULER_NOT_STARTED);
    ++kernel_ticks;
    last_kernel_ms = GetTick();
}

int main(void) {
    uint32_t i, start;
    assert(BSP_SYSTEM_TICK_HZ == 1000U);
    SysTick_Init();
    assert(reload_ticks == 72000U);
    assert(GetTick() == 0U);
    for (i = 0; i < 1000U; ++i) { SysTick_Handler(); }
    assert(GetTick() == 1000U && kernel_ticks == 0U);
    puts("PASS: 1 ms BSP tick advances before scheduler startup");

    scheduler_state = taskSCHEDULER_RUNNING;
    SysTick_Handler();
    assert(GetTick() == 1001U && kernel_ticks == 1U);
    assert(last_kernel_ms == GetTick());
    puts("PASS: running scheduler receives one kernel tick after BSP update");

    scheduler_state = taskSCHEDULER_SUSPENDED;
    SysTick_Handler();
    assert(GetTick() == 1002U && kernel_ticks == 2U);
    puts("PASS: suspended scheduler still receives kernel ticks");

    g_system_tick_ms = UINT32_MAX - 1U;
    start = GetTick();
    SysTick_Handler();
    assert(GetTick() == UINT32_MAX);
    SysTick_Handler();
    assert(GetTick() == 0U && (uint32_t)(GetTick() - start) == 2U);
    for (i = 0; i < 998U; ++i) { SysTick_Handler(); }
    assert((uint32_t)(GetTick() - start) == 1000U);
    Delay_ms(0U);
    puts("PASS: unsigned interval calculation survives uint32_t rollover");
    return 0;
}
"""


def main():
    compiler = os.environ.get("CC") or next(
        (shutil.which(name) for name in ("cl", "cc", "gcc", "clang")
         if shutil.which(name)), None)
    if not compiler:
        raise SystemExit("No C compiler found; use a VS Developer Command Prompt or set CC")
    is_msvc = Path(compiler).stem.lower() == "cl"
    with tempfile.TemporaryDirectory(prefix="stm32_tick_") as directory:
        tmp = Path(directory)
        for name, content in HEADERS.items():
            (tmp / name).write_text(content, encoding="utf-8")
        (tmp / "harness.c").write_text(HARNESS, encoding="utf-8")
        sources = [ROOT / "App/stm32f10x_it.c", ROOT / "Drivers/BSP/bsp_sys.c", tmp / "harness.c"]
        includes = [tmp, ROOT / "App", ROOT / "Drivers/BSP"]
        exe = tmp / ("test_tick.exe" if os.name == "nt" else "test_tick")
        if is_msvc:
            command = [compiler, "/nologo", "/utf-8", "/W3"]
            command += ["/I" + str(path) for path in includes]
            command += [str(path) for path in sources] + ["/Fe:" + str(exe)]
        else:
            command = [compiler, "-std=c99", "-Wall", "-Wextra", "-Wno-unused-parameter"]
            command += ["-I" + str(path) for path in includes]
            command += [str(path) for path in sources] + ["-o", str(exe)]
        subprocess.run(command, cwd=tmp, check=True)
        subprocess.run([str(exe)], cwd=tmp, check=True)
        for define in ("configUSE_TICKLESS_IDLE=1", "INCLUDE_xTaskGetSchedulerState=0"):
            flag = ("/D" if is_msvc else "-D") + define
            result = subprocess.run(command + [flag], cwd=tmp, capture_output=True, text=True)
            if result.returncode == 0 or "#error" not in result.stdout + result.stderr:
                raise AssertionError("Expected compile-time rejection for " + define)
            print("PASS: incompatible configuration rejected: " + define)


if __name__ == "__main__":
    main()
