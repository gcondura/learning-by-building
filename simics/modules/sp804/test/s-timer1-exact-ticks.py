# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# Check every TIMCLK boundary at 1 MHz (ARM DDI 0271D, §2.2.6).

import dev_util
import simics
import stest

clk = simics.pre_conf_object('clk', 'clock')
clk.freq_mhz = 1
dev = simics.pre_conf_object('timer', 'sp804')
dev.queue = clk
simics.SIM_add_configuration([clk, dev], None)

bank = simics.SIM_get_object('timer').bank.regs
load = dev_util.Register_LE(bank, 0x00, size=4)
val = dev_util.Register_LE(bank, 0x04, size=4)
control = dev_util.Register_LE(bank, 0x08, size=4)

TIMER_EN = 1 << 7
TIMER_SIZE = 1 << 1
disabled = control.read() | TIMER_SIZE
control.write(disabled)
load.write(100000)
control.write(disabled | TIMER_EN)

# Converting cycles to floating-point seconds lost the tick at cycle 249.
for n in range(1, 1001):
    simics.SIM_continue(1)
    stest.expect_equal(val.read(), 100000 - n, f'Value at cycle {n}')
