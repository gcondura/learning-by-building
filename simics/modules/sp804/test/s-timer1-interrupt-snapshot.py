# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# Restore the pending expiration (Simics Reference Manual, take-snapshot
# and restore-snapshot, ARM DDI 0271D §2.2.7).

import cli
import simics
import stest

from interrupt_fixture import Timer, clock

timer = Timer('timer')
simics.SIM_continue(3)
timer.expect_state(0, 1)
cli.run_command('take-snapshot s3')
timer.expect_raise(5)

cli.run_command('restore-snapshot s3')
stest.expect_equal(simics.SIM_cycle_count(clock), 3)
timer.expect_state(0, 1)
# Python history survives restore. Record only calls from the replay.
timer.calls.clear()
timer.expect_raise(5)
