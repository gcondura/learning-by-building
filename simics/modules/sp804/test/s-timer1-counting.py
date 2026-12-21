# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# Timer 1 enable and hold (ARM DDI 0271D, §2.2.6 and Tables 3-1 and 3-2).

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
reset_control = control.read()
stest.expect_equal(reset_control, 0x20, 'Control after reset')

load.write(100)
simics.SIM_continue(30)  # 30 cycles at 1 MHz = 30 µs
stest.expect_equal(val.read(), 100, 'Value held while disabled')

control.write(reset_control | TIMER_EN)
simics.SIM_continue(30)
stest.expect_equal(val.read(), 70, 'Value after 30 enabled cycles')

control.write(reset_control)
simics.SIM_continue(50)
stest.expect_equal(val.read(), 70, 'Value held after clearing TimerEn')

control.write(reset_control | TIMER_EN)
simics.SIM_continue(10)
stest.expect_equal(val.read(), 60, 'Value resumed from the held count')

# A Load write while enabled starts a fresh counting interval.
load.write(100)
simics.SIM_continue(10)
stest.expect_equal(val.read(), 90, 'Value after reloading while enabled')

control.write(reset_control | TIMER_SIZE)
load.write(10)
control.write(reset_control | TIMER_SIZE | TIMER_EN)
simics.SIM_continue(11)
stest.expect_equal(val.read(), 0xFFFFFFFF, '32-bit wrap one tick after zero')
