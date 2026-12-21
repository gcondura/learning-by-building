# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# The Linux clockevent device in one-shot mode (Linux v7.3, timer-sp804.c:
# sp804_set_next_event, sp804_shutdown as set_state_oneshot, and
# sp804_timer_interrupt; min delta 0xF and max delta 0xFFFFFFFF from
# sp804_clockevents_init). ARM DDI 0271D §§2.2.6, 2.2.7, 3.2.1–3.2.6.

import stest

from driver_fixture import Board, CONTROL, ONESHOT, VALUE, at, now

board = Board('timer')
board.probe()
board.clockevent_init(1, rate=1000000, hz=100)
board.clocksource_init(2)


def expect_edge(kind, cycle, step):
    board.expect_calls(step, TIMINT1=[(kind, cycle)], TIMINTC=[(kind, cycle)])


# set_state_oneshot only disables (Control 0). Each event is then Load,
# followed by Control 0xA3: enabled, unmasked, divide by 1, 32-bit,
# one-shot (TimerMode is ignored, §2.2.6). There is no disable in between.
board.shutdown()
start = now()
board.set_next_event(5000)
stest.expect_equal(board.reg(1, CONTROL), ONESHOT, 'Timer1Control')
stest.expect_equal(board.reg(1, VALUE), 5000, 'Value at arm (§3.2.2)')

# Table 2-1: the interval is Load ticks.
at(start + 4999)
stest.expect_equal(board.reg(1, VALUE), 1, 'Value one tick before zero')
board.expect_calls('counting')
at(start + 5000)
board.expect_status(1, 1, 1, 'expired')
expect_edge('raise', start + 5000, 'expired')

# §2.2.6: the counter halts at zero. The manual does not say whether
# TimerEn clears; the model keeps it set (lesson 3 choice), so the next
# Load write below lands on an enabled timer.
at(start + 5020)
stest.expect_equal(board.reg(1, VALUE), 0, 'Value halted at zero')
stest.expect_equal(board.reg(1, CONTROL), ONESHOT, 'TimerEn still set (model choice)')

# Handler: clear, then the kernel programs the next event, here the
# minimum delta of 15 ticks. Writing Load retriggers (§2.2.6). Writing
# the same Control value while enabled changes no setting, so the model
# neither restarts the count nor logs the §3.2.3 spec-viol.
board.acknowledge()
expect_edge('lower', start + 5020, 'acknowledged')
board.set_next_event(15)
at(start + 5035)
expect_edge('raise', start + 5035, 'minimum delta')

# Reprogramming before expiry: a Load write restarts the count at once
# (§2.1 says a running counter restarts from the new value), so only the
# second, earlier deadline fires.
at(start + 5040)
board.acknowledge()
expect_edge('lower', start + 5040, 'acknowledged')
board.set_next_event(1000)
at(start + 5440)
stest.expect_equal(board.reg(1, VALUE), 600, 'Value before reprogramming')
board.set_next_event(200)
at(start + 5640)
expect_edge('raise', start + 5640, 'reprogrammed deadline')
at(start + 5650)
board.acknowledge()
expect_edge('lower', start + 5650, 'acknowledged')
at(start + 6040)
board.expect_calls('old deadline is gone')
board.expect_status(1, 0, 0, 'old deadline is gone')

# An interrupt left pending across a shutdown: masked and lowered, not
# cleared (§§3.2.4, 3.2.6). The next set_next_event unmasks it, so the
# output rises during the Control write, long before the new deadline.
board.set_next_event(100)
at(start + 6140)
expect_edge('raise', start + 6140, 'expired, not acknowledged')
at(start + 6200)
board.shutdown()
board.expect_status(1, 1, 0, 'shutdown while pending')
expect_edge('lower', start + 6200, 'shutdown while pending')
at(start + 6300)
board.set_next_event(1000)
expect_edge('raise', start + 6300, 'stale interrupt on arm')
at(start + 6303)
board.acknowledge()
expect_edge('lower', start + 6303, 'stale interrupt acknowledged')
at(start + 7300)
expect_edge('raise', start + 7300, 'real deadline')

# The maximum delta, 0xFFFFFFFF ticks: a full 32-bit one-shot count.
board.acknowledge()
expect_edge('lower', start + 7300, 'acknowledged')
board.set_next_event(0xFFFFFFFF)
at(start + 7300 + 0xFFFFFFFE)
board.expect_calls('maximum delta, one tick early')
at(start + 7300 + 0xFFFFFFFF)
expect_edge('raise', start + 7300 + 0xFFFFFFFF, 'maximum delta')
