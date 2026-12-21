# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# Independent counters and interrupt outputs on one SP804
# (ARM DDI 0271D, §2.2.2, Tables 3-1 and A-2).

import dev_util
import simics
import stest

from interrupt_fixture import ENABLE, RUNNING, clock, signal_recorder

dev = simics.pre_conf_object('timer', 'sp804')
rx1 = simics.pre_conf_object('rx1', 'signal_recorder')
rx2 = simics.pre_conf_object('rx2', 'signal_recorder')
dev.queue = clock
dev.TIMINT1 = rx1
dev.TIMINT2 = rx2
simics.SIM_add_configuration([dev, rx1, rx2], None)

bank = simics.SIM_get_object('timer').bank.regs
calls1 = simics.SIM_get_object('rx1').object_data.calls
calls2 = simics.SIM_get_object('rx2').object_data.calls


def reg(offset):
    return dev_util.Register_LE(bank, offset, size=4)


def at(cycle):
    simics.SIM_continue(cycle - simics.SIM_cycle_count(clock))


load1, value1, control1, clear1, ris1 = (reg(0x00), reg(0x04), reg(0x08),
                                       reg(0x0C), reg(0x10))
load2, value2, control2, ris2 = reg(0x20), reg(0x24), reg(0x28), reg(0x30)

load1.write(5)
control1.write(RUNNING)
stest.expect_equal(load2.read(), 0)
stest.expect_equal(value2.read(), 0xFFFFFFFF)
stest.expect_equal(control2.read(), 0x20)
stest.expect_equal(ris2.read(), 0)

load2.write(8)
control2.write(RUNNING)
stest.expect_equal(load1.read(), 5)
stest.expect_equal(control1.read(), RUNNING)

# §3.2.1. Restart only timer 2 after both counters have made progress.
at(2)
load2.write(8)
stest.expect_equal(value1.read(), 3, 'Timer1Value after Timer2Load at cycle 2')

at(5)
stest.expect_equal(ris1.read(), 1)
stest.expect_equal(ris2.read(), 0)
stest.expect_equal(value2.read(), 5)
stest.expect_equal(calls1, [('raise', 5)])
stest.expect_equal(calls2, [])

clear1.write(0)
stest.expect_equal(ris2.read(), 0)
stest.expect_equal(value2.read(), 5)

# §2.2.6. Timer 1 reloaded at cycle 5 and counts one more tick.
at(6)
control1.write(RUNNING & ~ENABLE)

at(8)
stest.expect_equal(value1.read(), 4)
stest.expect_equal(value2.read(), 2)
stest.expect_equal(ris2.read(), 0)

at(10)
stest.expect_equal(ris2.read(), 1)
stest.expect_equal(calls1, [('raise', 5), ('lower', 5)])
stest.expect_equal(calls2, [('raise', 10)])
