# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# The Linux clockevent device in periodic mode (Linux v7.3, timer-sp804.c:
# sp804_clockevents_init, sp804_set_periodic, sp804_shutdown and
# sp804_timer_interrupt). ARM DDI 0271D §§2.2.6, 2.2.7, 2.2.8 (Table 2-1),
# 3.2.1, 3.2.3–3.2.6; Figure 2-1 (TIMINTC).

import stest

from driver_fixture import Board, CONTROL, PERIODIC, VALUE, at, now

# 1 MHz TIMCLK and HZ = 100: reload = 10000 ticks = 10000 test cycles.
board = Board('timer')
board.probe()
board.clockevent_init(1, rate=1000000, hz=100)
board.clocksource_init(2)
stest.expect_equal(board.reload, 10000, 'reload = rate / HZ')


def expect_edge(kind, cycle, step):
    board.expect_calls(step, TIMINT1=[(kind, cycle)], TIMINTC=[(kind, cycle)])


# Control 0, Load 10000, Control 0xE2: enabled, periodic, unmasked,
# divide by 1, 32-bit, wrapping. The driver disables before changing the
# mode, as the §3.2.3 caution asks, so the model logs no spec-viol.
board.set_periodic()
start = now()
stest.expect_equal(board.reg(1, CONTROL), PERIODIC, 'Timer1Control')
stest.expect_equal(board.reg(1, VALUE), 10000, 'Value at enable (§3.2.2)')

# Table 2-1: one interval is Load ticks. The model raises on the tick
# that reaches zero and shows the reload on that same tick.
at(start + 9999)
stest.expect_equal(board.reg(1, VALUE), 1, 'Value one tick before zero')
board.expect_status(1, 0, 0, 'before first tick')
board.expect_calls('before first tick')

at(start + 10000)
stest.expect_equal(board.reg(1, VALUE), 10000, 'Value after reload (model choice)')
board.expect_status(1, 1, 1, 'first tick')
expect_edge('raise', start + 10000, 'first tick')

# The handler runs some cycles later and writes 1 to IntClr. The output
# falls during the write (§2.2.7, §3.2.4); the count kept going.
at(start + 10037)
board.acknowledge()
board.expect_status(1, 0, 0, 'acknowledged')
expect_edge('lower', start + 10037, 'acknowledged')
stest.expect_equal(board.reg(1, VALUE), 10000 - 37, 'Value after handler')

# Handler latency does not shift the next tick (§2.2.6: the reload repeats
# while enabled).
at(start + 20000)
expect_edge('raise', start + 20000, 'second tick')

# A missed acknowledge: the level stays high and a third zero changes
# nothing visible; RIS is already 1.
at(start + 30000)
board.expect_status(1, 1, 1, 'third tick, still pending')
board.expect_calls('third tick, still pending')
at(start + 30010)
board.acknowledge()
expect_edge('lower', start + 30010, 'late acknowledge')
at(start + 40000)
expect_edge('raise', start + 40000, 'fourth tick')

# Shutdown with the interrupt pending: Control 0 masks MIS and lowers the
# output (§3.2.6) but only IntClr clears RIS (§3.2.4). Value holds.
at(start + 40005)
board.shutdown()
board.expect_status(1, 1, 0, 'shutdown while pending')
expect_edge('lower', start + 40005, 'shutdown while pending')
at(start + 50000)
stest.expect_equal(board.reg(1, VALUE), 9995, 'Value held while disabled')
board.expect_calls('disabled')

# Back to periodic: the stale RIS is unmasked again, so the output rises
# during the Control write, before any new count reaches zero. This
# follows from §§3.2.4 and 3.2.6, not from a model choice; the kernel
# sees one early tick.
board.set_periodic()
expect_edge('raise', start + 50000, 'stale interrupt on re-enable')
at(start + 50001)
board.acknowledge()
expect_edge('lower', start + 50001, 'stale interrupt acknowledged')
at(start + 60000)
expect_edge('raise', start + 60000, 'first tick after re-enable')
board.expect_status(2, 0, 0, 'clocksource timer')
