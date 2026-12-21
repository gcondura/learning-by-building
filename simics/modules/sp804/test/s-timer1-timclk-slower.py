# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# TIMCLK slower than the queue clock (ARM DDI 0271D, §2.2.6).

import dev_util
import simics
import stest

clk = simics.pre_conf_object('clk', 'clock')
clk.freq_mhz = 3
dev = simics.pre_conf_object('timer', 'sp804')
dev.queue = clk
dev.timclk_frequency = 1000000
simics.SIM_add_configuration([clk, dev], None)

bank = simics.SIM_get_object('timer').bank.regs
load = dev_util.Register_LE(bank, 0x00, size=4)
val = dev_util.Register_LE(bank, 0x04, size=4)
control = dev_util.Register_LE(bank, 0x08, size=4)

TIMER_EN = 1 << 7
TIMER_SIZE = 1 << 1
disabled = control.read() | TIMER_SIZE
control.write(disabled)
load.write(1000)
control.write(disabled | TIMER_EN)

for n in range(1, 31):
    simics.SIM_continue(1)
    edges = n // 3
    stest.expect_equal(val.read(), 1000 - edges, f'Value at queue cycle {n}')
