# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# Timer 2 periodic reload and TIMINT2 (ARM DDI 0271D, §§2.2.6, 3.2.4
# and Table A-2).

import simics
import stest

from interrupt_fixture import Timer

t = Timer('timer', timer=2)
simics.SIM_continue(2)
stest.expect_equal(t.value.read(), 3, 'Timer2Value at cycle 2')

# The tick that raises TIMINT2 also reloads the counter.
t.expect_raise(5)
stest.expect_equal(t.value.read(), 5, 'Timer2Value at cycle 5')
simics.SIM_continue(2)
stest.expect_equal(t.value.read(), 3, 'Timer2Value at cycle 7')

# Clearing the interrupt leaves three ticks in the current period.
t.clear.write(0)
stest.expect_equal(t.calls, [('raise', 5), ('lower', 7)])
t.expect_state(0, 1)

simics.SIM_continue(3)
t.expect_state(1, 0)
stest.expect_equal(t.calls[-1], ('raise', 10))
