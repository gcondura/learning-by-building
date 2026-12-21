# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# Timer 1 one-shot operation (ARM DDI 0271D, §2.2.6 and Tables 2-1 and 3-2).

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
ONE_SHOT = 1 << 0
once16 = control.read() | ONE_SHOT
once32 = once16 | TIMER_SIZE

control.write(once32)
load.write(5)
control.write(once32 | TIMER_EN)
previous = 0
for tick, expected in [(4, 1), (5, 0), (6, 0), (100, 0)]:
    simics.SIM_continue(tick - previous)
    stest.expect_equal(val.read(), expected, f'One-shot Value at tick {tick}')
    previous = tick
stest.expect_equal(control.read(), 0xA3, 'Halt leaves TimerEn set in 32-bit mode')

# Toggling TimerEn holds zero. A Load write retriggers the same timer.
control.write(once32)
control.write(once32 | TIMER_EN)
simics.SIM_continue(3)
stest.expect_equal(val.read(), 0, 'Re-enabling alone does not retrigger')
load.write(7)
simics.SIM_continue(2)
stest.expect_equal(val.read(), 5, 'Load retriggers a halted one-shot')

control.write(once32)
control.write(once16)
load.write(0x12340003)
control.write(once16 | TIMER_EN)
simics.SIM_continue(10)
stest.expect_equal(val.read(), 0x12340000, 'Only the active 16 bits halt at zero')
stest.expect_equal(control.read(), 0xA1, 'Halt leaves TimerEn set in 16-bit mode')

control.write(once16)
control.write(once32 | TIMER_MODE)
load.write(5)
control.write(once32 | TIMER_MODE | TIMER_EN)
simics.SIM_continue(7)
stest.expect_equal(val.read(), 0, 'OneShot overrides TimerMode')
