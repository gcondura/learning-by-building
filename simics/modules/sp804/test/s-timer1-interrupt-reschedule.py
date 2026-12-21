# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# ARM DDI 0271D §§2.2.5–2.2.7, 3.2.1 and 3.2.3. Live control changes
# follow the lesson 3 model choice to preserve the remaining count.

import simics
import stest

from interrupt_fixture import ENABLE, PERIODIC, RUNNING, Timer

DIV16 = 1 << 2
ONE_SHOT = 1

# Run four independent devices from cycle zero on the same 1 MHz clock.
reload_timer = Timer('reload_timer')
paused = Timer('paused')
divided = Timer('divided')
once = Timer('once')
simics.SIM_continue(3)
for timer in (reload_timer, paused, divided, once):
    timer.expect_state(0, 1)

reload_timer.load.write(10)
paused.control.write(RUNNING & ~ENABLE)
paused.expect_state(0, 0)
for timer, control in [(divided, RUNNING | DIV16),
                       (once, (RUNNING & ~PERIODIC) | ONE_SHOT)]:
    with stest.expect_log_mgr(obj=timer.dev.bank.regs, log_type='spec-viol',
                              regex='while enabled'):
        timer.control.write(control)
    timer.expect_state(0, 1)

once.expect_raise(5)
once.clear.write(0)
once.expect_state(0, 0)
reload_timer.expect_raise(13)
divided.expect_raise(32)  # Two ticks remain, at cycles 16 and 32.
simics.SIM_continue(103 - 32)
once.expect_state(0, 0)
paused.expect_state(0, 0)
paused.control.write(RUNNING)
paused.expect_raise(105)
