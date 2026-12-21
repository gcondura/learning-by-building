# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# Timer 1 background reload (ARM DDI 0271D, §§2.2.6, 3.2.1 and 3.2.7).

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
bgload = dev_util.Register_LE(bank, 0x18, size=4)

TIMER_EN = 1 << 7
TIMER_SIZE = 1 << 1
TIMER_MODE = 1 << 6
periodic32 = control.read() | TIMER_MODE | TIMER_SIZE

control.write(periodic32)
load.write(10)
control.write(periodic32 | TIMER_EN)
simics.SIM_continue(25)
stest.expect_equal(val.read(), 5, 'Value before BGLoad at tick 25')

bgload.write(100)
stest.expect_equal(val.read(), 5, 'BGLoad preserves Value at tick 25')
stest.expect_equal(load.read(), 100, 'Load reflects the BGLoad write')
stest.expect_equal(bgload.read(), 100, 'BGLoad reads back the new period')

previous = 25
for tick, expected in [(26, 4), (29, 1), (30, 100), (31, 99), (129, 1), (130, 100)]:
    simics.SIM_continue(tick - previous)
    stest.expect_equal(val.read(), expected, f'Periodic Value at tick {tick}')
    previous = tick

# §3.2.1: write both registers before the next enabled timer clock edge.
# Load sets the current count and BGLoad supplies every subsequent reload.
load.write(10)
bgload.write(20)
stest.expect_equal(val.read(), 10, 'Load sets the count before the next tick')
stest.expect_equal(load.read(), 20, 'Load reads back the new period')
stest.expect_equal(bgload.read(), 20, 'BGLoad reads back the new period')

previous = 0
for offset, expected in [(1, 9), (9, 1), (10, 20), (11, 19), (29, 1), (30, 20)]:
    simics.SIM_continue(offset - previous)
    stest.expect_equal(val.read(), expected, f'Value {offset} ticks after both writes')
    previous = offset

# Model choice (§§3.2.1, 3.2.7): the last write sets the shared reload
# value even when BGLoad precedes Load in the same cycle.
bgload.write(20)
load.write(10)
stest.expect_equal(val.read(), 10, 'Load restarts the count after BGLoad')
stest.expect_equal(load.read(), 10, 'Load keeps the last write')
stest.expect_equal(bgload.read(), 10, 'BGLoad reflects the later Load write')
simics.SIM_continue(10)
stest.expect_equal(val.read(), 10, 'First reload uses the later Load write')
