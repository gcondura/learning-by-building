# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# Model choice (ARM DDI 0271D §§2.2.6, 3.2.1): BGLoad zero leaves
# the current countdown and its interrupt deadline unchanged.

import simics
import stest

from interrupt_fixture import Timer

periodic = Timer('periodic')
simics.SIM_continue(3)
periodic.bgload.write(0)
periodic.expect_state(0, 1)
stest.expect_equal(periodic.calls, [])
periodic.expect_raise(5)

# Reloading zero counts as another arrival on the next tick (§2.2.8).
periodic.clear.write(0)
periodic.expect_state(0, 1)
simics.SIM_continue(1)
periodic.expect_state(1, 0)
stest.expect_equal(periodic.calls, [('raise', 5), ('lower', 5), ('raise', 6)])
