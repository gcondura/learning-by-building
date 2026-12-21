# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# Timer 1 background reload and interrupt timing (ARM DDI 0271D,
# §§2.2.6–2.2.8, 3.2.1 and 3.2.7).

import simics

from interrupt_fixture import ENABLE, RUNNING, Timer

running = Timer('running')
held = Timer('held')
simics.SIM_continue(3)

# Two ticks remain in the current countdown. Later periods last ten ticks.
running.bgload.write(10)
running.expect_state(0, 1)

# Load zero raises immediately even while disabled. Clear that interrupt
# before enabling so the timer schedules its next arrival from held zero.
held.control.write(RUNNING & ~ENABLE)
held.load.write(0)
held.expect_state(1, 0)
held.clear.write(0)
held.expect_state(0, 0)
held.calls.clear()
held.control.write(RUNNING)
held.expect_state(0, 1)
held.bgload.write(7)
held.expect_state(0, 1)

# Both devices share the clock. Check raises in chronological order.
running.expect_raise(5)
running.clear.write(0)
running.expect_state(0, 1)
running.calls.clear()
held.expect_raise(11)  # Reload at cycle 4, then count down seven ticks.
running.expect_raise(15)
