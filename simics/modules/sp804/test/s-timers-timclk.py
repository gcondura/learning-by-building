# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# ARM DDI 0271D §2.2.2. Both counters share TIMCLK. The model preserves
# elapsed ticks when the effective frequency changes.

import dev_util
import simics
import stest

from interrupt_fixture import RUNNING, clock, signal_recorder

dev = simics.pre_conf_object('timer', 'sp804')
rx1 = simics.pre_conf_object('rx1', 'signal_recorder')
rx2 = simics.pre_conf_object('rx2', 'signal_recorder')
dev.queue = clock
dev.TIMINT1 = rx1
dev.TIMINT2 = rx2
simics.SIM_add_configuration([dev, rx1, rx2], None)

timer = simics.SIM_get_object('timer')
calls1 = simics.SIM_get_object('rx1').object_data.calls
calls2 = simics.SIM_get_object('rx2').object_data.calls


def reg(offset):
    return dev_util.Register_LE(timer.bank.regs, offset, size=4)


def at(cycle):
    simics.SIM_continue(cycle - simics.SIM_cycle_count(clock))


load1, value1, control1 = reg(0x00), reg(0x04), reg(0x08)
load2, value2, control2 = reg(0x20), reg(0x24), reg(0x28)

load1.write(10)
control1.write(RUNNING)
load2.write(20)
control2.write(RUNNING)

at(4)
timer.timclk_frequency = 2000000

# Four ticks at 1 MHz followed by four ticks at 2 MHz.
at(6)
counts = (value1.read(), value2.read())

# Check both observations together so a bad count still shows the raise cycle.
at(20)
stest.expect_equal((counts, calls1, calls2),
                   ((2, 12), [('raise', 7)], [('raise', 12)]))
