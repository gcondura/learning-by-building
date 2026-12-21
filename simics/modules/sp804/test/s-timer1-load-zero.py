# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# Immediate expiration on a zero active Load (ARM DDI 0271D,
# §§2.2.7–2.2.8 and 3.2.1, including the model choices for width and enable).

import simics
import stest

from interrupt_fixture import ENABLE, PERIODIC, RUNNING, SIZE32, Timer

disabled = Timer('disabled')
periodic = Timer('periodic')
free = Timer('free')
width = Timer('width')
stopped = RUNNING & ~ENABLE
disabled.control.write(stopped)
width.control.write(stopped)
# Keep the first natural expiration beyond cycle 10.
periodic.load.write(20)
free.control.write(stopped)
free.load.write(20)
free.control.write(RUNNING & ~PERIODIC)

simics.SIM_continue(10)
disabled.load.write(0)
disabled.expect_state(1, 0)
stest.expect_equal(disabled.calls, [('raise', 10)])
disabled.load.write(0)
disabled.expect_state(1, 0)
stest.expect_equal(disabled.calls, [('raise', 10)])

# Reinterpreting a held count does not constitute a new arrival.
width.load.write(0x00010000)
width.control.write(stopped & ~SIZE32)
width.expect_state(0, 0)
stest.expect_equal(width.calls, [])
width.load.write(0x12340000)
width.expect_state(1, 0)
stest.expect_equal(width.calls, [('raise', 10)])

periodic.load.write(0)
periodic.expect_state(1, 0)
stest.expect_equal(periodic.calls, [('raise', 10)])
simics.SIM_continue(2)
periodic.clear.write(0)
periodic.expect_state(0, 1)
simics.SIM_continue(2)
periodic.expect_state(1, 0)
stest.expect_equal(periodic.calls, [('raise', 10), ('lower', 12), ('raise', 13)])

# At cycle 14 the free-running timer still has six ticks left. Replace
# that deadline with an immediate raise and then a full 32-bit wrap.
free.load.write(0)
free.expect_state(1, 0)
free.clear.write(0)
free.expect_state(0, 1)
stest.expect_equal(free.calls, [('raise', 14), ('lower', 14)])
free.calls.clear()
free.expect_raise(14 + (1 << 32))
