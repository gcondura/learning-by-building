# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# A driver sequence whose result depends on a model choice. After a
# shutdown (Control 0, so TimerSize = 0: 16-bit), the Linux driver writes
# Load before the Control write that selects 32 bits (Linux v7.3,
# timer-sp804.c, sp804_set_periodic and sp804_set_next_event). The lesson 4
# model raises RIS during a Load write whose active (here 16-bit) count is
# zero. ARM DDI 0271D §2.2.8 note and §3.2.1 only say that Load = 0
# interrupts at once; they do not say which width applies to a Load that
# is written while disabled and counted later in 32-bit mode.

import stest

from driver_fixture import Board, VALUE, at, now

# rate 6.5536 MHz and HZ = 100 give reload = 65536 = 0x10000: low half 0.
board = Board('timer', timclk=6553600)
board.probe()
board.clockevent_init(1, rate=6553600, hz=100)
stest.expect_equal(board.reload, 0x10000, 'reload')


def expect_edge(kind, cycle, step):
    board.expect_calls(step, TIMINT1=[(kind, cycle)], TIMINTC=[(kind, cycle)])


# Periodic. Model choice: RIS is set by the Load write in 16-bit mode, so
# the output rises during the Control write instead of 10 ms later.
start = now()
board.set_periodic()
board.expect_status(1, 1, 1, 'periodic armed (model choice)')
expect_edge('raise', start, 'periodic armed (model choice)')
stest.expect_equal(board.reg(1, VALUE), 0x10000, 'Value at enable')

# The count itself is the full 32-bit value: after the early interrupt is
# cleared, the next one comes one period (65536 ticks, 10000 cycles) after
# the enable, as Table 2-1 predicts.
at(start + 1)
board.acknowledge()
expect_edge('lower', start + 1, 'early interrupt acknowledged')
at(start + 10000)
expect_edge('raise', start + 10000, 'first full period')
board.acknowledge()
expect_edge('lower', start + 10000, 'acknowledged')

# One-shot. The first event after the shutdown has the same early
# interrupt when its low 16 bits are zero (model choice).
board.shutdown()
start = now()
board.set_next_event(0x20000)
expect_edge('raise', start, 'one-shot armed (model choice)')
board.acknowledge()
expect_edge('lower', start, 'early interrupt acknowledged')

# Later events are written while Control still selects 32 bits: no early
# interrupt, only the real deadline 0x30000 ticks (30000 cycles) later.
at(start + 100)
board.set_next_event(0x30000)
board.expect_status(1, 0, 0, 'rearmed in 32-bit mode')
board.expect_calls('rearmed in 32-bit mode')
at(start + 100 + 30000)
expect_edge('raise', start + 100 + 30000, 'real deadline')
