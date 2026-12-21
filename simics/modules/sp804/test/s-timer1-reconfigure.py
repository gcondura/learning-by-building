# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# Changing active timer settings (ARM DDI 0271D, §3.2.3 caution).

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

DIV_16 = 1 << 2
running = disabled | TIMER_EN | DIV_16
simics.SIM_continue(1000)
stest.expect_equal(val.read(), 99000, 'Count before changing prescale')
with stest.expect_log_mgr(obj=bank, log_type='spec-viol', regex='while enabled'):
    control.write(running)
stest.expect_equal(val.read(), 99000, 'Changing prescale preserves the count')
simics.SIM_continue(8)
stest.expect_equal(val.read(), 98999, 'Next divided edge is at cycle 1008')
simics.SIM_continue(152)
stest.expect_equal(val.read(), 98990, 'Only the last 160 cycles use divide by 16')

# At cycle 1160 the new rate gives one divided tick every four cycles.
timer = simics.SIM_get_object('timer')
timer.timclk_frequency = 4000000
stest.expect_equal(val.read(), 98990, 'Changing TIMCLK preserves the count')
simics.SIM_continue(4)
stest.expect_equal(val.read(), 98989, 'New TIMCLK applies to future ticks')

INT_ENABLE = 1 << 5
control.write(running & ~INT_ENABLE)
simics.SIM_continue(4)
stest.expect_equal(val.read(), 98988, 'IntEnable does not change counting')
