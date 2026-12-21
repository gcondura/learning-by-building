# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# Timer 1 periodic reload (ARM DDI 0271D, §2.2.6 and Tables 2-1 and 3-2).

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
TIMER_MODE = 1 << 6
periodic16 = control.read() | TIMER_MODE
periodic32 = periodic16 | TIMER_SIZE

control.write(periodic32)
load.write(5)
control.write(periodic32 | TIMER_EN)
previous = 0
for tick, expected in [(5, 5), (6, 4), (7, 3), (12, 3)]:
    simics.SIM_continue(tick - previous)
    stest.expect_equal(val.read(), expected, f'Periodic Value at tick {tick}')
    previous = tick

# Resume from 2, then reload from 5. The four ticks give 1, 5, 4, 3.
load.write(5)
simics.SIM_continue(3)
control.write(periodic32)
simics.SIM_continue(10)
stest.expect_equal(val.read(), 2, 'Hold the partial countdown while disabled')
control.write(periodic32 | TIMER_EN)
simics.SIM_continue(4)
stest.expect_equal(val.read(), 3, 'Resume from the held count and reload from Load')

# Make the held high half differ from Load by borrowing in 32-bit mode.
load.write(0x12340005)
simics.SIM_continue(0x10003)
control.write(periodic32)
stest.expect_equal(val.read(), 0x12330002, '32-bit count before switching widths')
control.write(periodic16)
control.write(periodic16 | TIMER_EN)
simics.SIM_continue(2)
stest.expect_equal(val.read(), 0x12340005, 'Reload restores the high half from Load')
simics.SIM_continue(6)
stest.expect_equal(val.read(), 0x12340004, 'Only the low half sets the period')

# Model choice for a zero active period (§2.2.8).
load.write(0x12340000)
simics.SIM_continue(1)
stest.expect_equal(val.read(), 0x12340000, 'Zero low half preserves the loaded high half')
load.write(0)
simics.SIM_continue(5)
stest.expect_equal(val.read(), 0, 'Zero Load holds zero')

# Enter periodic mode with a zero held from free-running mode.
control.write(periodic16)
free32 = periodic32 & ~TIMER_MODE
control.write(free32)
load.write(3)
control.write(free32 | TIMER_EN)
simics.SIM_continue(3)
control.write(free32)
stest.expect_equal(val.read(), 0, 'Free-running count held at zero')
control.write(periodic32)
control.write(periodic32 | TIMER_EN)
stest.expect_equal(val.read(), 0, 'Enabling periodic mode consumes no tick')
simics.SIM_continue(1)
stest.expect_equal(val.read(), 3, 'Held zero reloads on the next tick')
simics.SIM_continue(1)
stest.expect_equal(val.read(), 2, 'Counting resumes after the reload')
