# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# The Linux clocksource and sched_clock on an SP804 (Linux v7.3,
# timer-sp804.c, sp804_clocksource_and_sched_clock_init and sp804_read;
# drivers/clocksource/mmio.c, clocksource_mmio_readl_down). Without
# "arm,sp804-has-irq = <2>", timer 1 is the clockevent and timer 2 the
# clocksource (sp804_of_init). ARM DDI 0271D §§2.2.6, 2.2.8 (Table 2-1),
# 3.2.1–3.2.3, 3.2.6.

import stest

from driver_fixture import (Board, CLOCKSOURCE, CONTROL, LOAD, VALUE, at,
                            now)

# 1 MHz test clock and 1 MHz TIMCLK: one count per cycle.
board = Board('timer')
board.probe()
board.clockevent_init(1, rate=1000000, hz=100)

# Setup: Control 0, Load 0xFFFFFFFF, a write to read-only Value (Table 3-1
# says Read; the manual does not say what a write does; the model ignores
# it with a spec-viol), then Control 0xC2: enabled, periodic, masked,
# divide by 1, 32-bit, wrapping.
board.clocksource_init(2)
start = now()
stest.expect_equal(board.reg(2, CONTROL), CLOCKSOURCE, 'Timer2Control')
stest.expect_equal(board.reg(2, LOAD), 0xFFFFFFFF, 'Timer2Load')

# §3.2.2: Value shows the Load write at once, so the inverted count is 0.
stest.expect_equal(board.clocksource_read(2), 0, 'clocksource at enable')

# One decrement per enabled TIMCLK edge (§2.2.6): the inverted count rises
# by one per tick, which is what the clocksource registered at `rate` needs.
samples = []
for step in (1, 1000, 999999, 123456789):
    at(start + step)
    samples.append(board.clocksource_read(2))
    stest.expect_equal(samples[-1], step, f'clocksource after {step} ticks')
board.expect_status(2, 0, 0, 'counting')

# Approaching the wrap. Table 2-1 gives the periodic interval as Load
# ticks, so with Load = 0xFFFFFFFF one period is 2**32 - 1 ticks. The model
# follows Table 2-1 and shows the reload on the tick that reaches zero
# (lesson 3 choice): Value never shows 0, and the inverted count jumps from
# 0xFFFFFFFE to 0. Free-running mode would also show 0xFFFFFFFF here.
at(start + 0xFFFFFFFE)
before = board.clocksource_read(2)
stest.expect_equal(before, 0xFFFFFFFE, 'clocksource before wrap')
board.expect_status(2, 0, 0, 'before wrap')

at(start + 0xFFFFFFFF)
after = board.clocksource_read(2)
stest.expect_equal(after, 0, 'clocksource after reload (model choice)')
# The core takes deltas modulo 2**32: one tick reads as two counts here.
stest.expect_equal((after - before) & 0xFFFFFFFF, 2,
                   'delta across the reload (model choice)')

# Reaching zero latches RIS (§2.2.7) even though IntEnable = 0; MIS and the
# outputs stay low (§3.2.6). Nothing ever clears it: the driver never
# writes Timer2IntClr. The combined output only sees timer 1.
board.expect_status(2, 1, 0, 'after wrap')
board.expect_calls('clocksource wrap')

at(start + 0xFFFFFFFF + 5)
stest.expect_equal(board.clocksource_read(2), 5, 'clocksource after wrap')
stest.expect_equal(board.reg(2, VALUE), 0xFFFFFFFA, 'Timer2Value after wrap')
