# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# Timer 1 prescaling (ARM DDI 0271D, §2.2.5 and Table 3-2).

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
DIV_16 = 1 << 2
DIV_256 = 2 << 2
UNDEFINED = 3 << 2
disabled = control.read() | TIMER_SIZE

# Start at zero so truncating 3906.25 Hz to 3906 Hz loses a tick.
control.write(disabled | DIV_256)
load.write(100)
control.write(disabled | DIV_256 | TIMER_EN)
simics.SIM_continue(2560)
stest.expect_equal(val.read(), 90, 'Ten ticks at divide by 256')

# Cycle 2560 is also a divide-by-16 boundary.
control.write(disabled | DIV_256)
control.write(disabled | DIV_16)
load.write(100)
control.write(disabled | DIV_16 | TIMER_EN)
simics.SIM_continue(15)
stest.expect_equal(val.read(), 100, 'Before the first divided tick')
simics.SIM_continue(1)
stest.expect_equal(val.read(), 99, 'At the first divided tick')
simics.SIM_continue(800 - 16)
stest.expect_equal(val.read(), 50, 'Fifty ticks at divide by 16')

# Model choice for the undefined encoding. Start on cycle 3584.
control.write(disabled | DIV_16)
simics.SIM_continue(3584 - 3360)
load.write(100)
with stest.expect_log_mgr(obj=bank, log_type='spec-viol', regex='TimerPre'):
    control.write(disabled | UNDEFINED)
with stest.expect_log_mgr(obj=bank, log_type='spec-viol', regex='TimerPre'):
    control.write(disabled | UNDEFINED | TIMER_EN)
simics.SIM_continue(256)
stest.expect_equal(val.read(), 99, 'Undefined TimerPre falls back to divide by 256')
