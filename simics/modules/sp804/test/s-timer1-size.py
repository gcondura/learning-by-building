# © 2026 gcondura. MIT licence; see LICENSE at the repository root.
#
# Timer 1 16-bit free-running wrap (ARM DDI 0271D, §§2.2.6, 3.2.2 and Table 3-2).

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
reset_control = control.read()
stest.expect_equal(reset_control, 0x20, 'Control selects 16-bit mode at reset')

load.write(10)
control.write(reset_control | TIMER_EN)
simics.SIM_continue(11)
stest.expect_equal(val.read(), 0x0000FFFF, '16-bit wrap one tick after zero')

control.write(reset_control)
load.write(0x12340005)
control.write(reset_control | TIMER_EN)
simics.SIM_continue(6)
stest.expect_equal(val.read(), 0x1234FFFF, '16-bit wrap preserves the loaded high half')
