# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# TIMINTC combines the masked outputs (ARM DDI 0271D, Figure 2-1,
# §3.2.6 and Table A-2).

import dev_util
import simics
import stest

from interrupt_fixture import INT_ENABLE, RUNNING, clock, signal_recorder

dev = simics.pre_conf_object('timer', 'sp804')
rx1 = simics.pre_conf_object('rx1', 'signal_recorder')
rx2 = simics.pre_conf_object('rx2', 'signal_recorder')
rxc = simics.pre_conf_object('rxc', 'signal_recorder')
dev.queue = clock
dev.TIMINT1 = rx1
dev.TIMINT2 = rx2
dev.TIMINTC = rxc
simics.SIM_add_configuration([dev, rx1, rx2, rxc], None)

bank = simics.SIM_get_object('timer').bank.regs
calls1 = simics.SIM_get_object('rx1').object_data.calls
calls2 = simics.SIM_get_object('rx2').object_data.calls
callsc = simics.SIM_get_object('rxc').object_data.calls


def reg(offset):
    return dev_util.Register_LE(bank, offset, size=4)


def at(cycle):
    simics.SIM_continue(cycle - simics.SIM_cycle_count(clock))


def expect_calls(first, second, combined):
    stest.expect_equal(calls1, first, 'TIMINT1')
    stest.expect_equal(calls2, second, 'TIMINT2')
    stest.expect_equal(callsc, combined, 'TIMINTC')


load1, control1, clear1 = reg(0x00), reg(0x08), reg(0x0C)
ris1, mis1 = reg(0x10), reg(0x14)
load2, control2, clear2 = reg(0x20), reg(0x28), reg(0x2C)

load1.write(3)
control1.write(RUNNING & ~INT_ENABLE)
load2.write(5)
control2.write(RUNNING)

# A masked expiration alone must leave TIMINTC low.
at(3)
stest.expect_equal(ris1.read(), 1)
stest.expect_equal(mis1.read(), 0)
expect_calls([], [], [])

at(5)
expect_calls([], [('raise', 5)], [('raise', 5)])

# Unmask the pending interrupt. TIMINTC is already high.
at(6)
control1.write(RUNNING)
expect_calls([('raise', 6)], [('raise', 5)], [('raise', 5)])

at(7)
clear1.write(0)
first_clear = [('raise', 6), ('lower', 7)]
expect_calls(first_clear, [('raise', 5)], [('raise', 5)])

at(8)
clear2.write(0)
second_clear = [('raise', 5), ('lower', 8)]
expect_calls(first_clear, second_clear, second_clear)

# Timer 1 reaches zero again three ticks after its cycle 6 reload.
at(9)
expect_calls(first_clear + [('raise', 9)], second_clear,
             second_clear + [('raise', 9)])
