# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# Integration test output selection (ARM DDI 0271D, Figure 4-1,
# §§4.3.1–4.3.2, Tables 4-1 and 4-2).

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


def expect_calls(step, first, second, combined):
    # Check just the transitions since the previous observation.
    stest.expect_equal(calls1, first, f'{step} TIMINT1')
    stest.expect_equal(calls2, second, f'{step} TIMINT2')
    stest.expect_equal(callsc, combined, f'{step} TIMINTC')
    calls1.clear()
    calls2.clear()
    callsc.clear()


def expect_status(raw, masked):
    stest.expect_equal(ris.read(), raw, 'Timer1RIS')
    stest.expect_equal(mis.read(), masked, 'Timer1MIS')


load, control, clear = reg(0x00), reg(0x08), reg(0x0C)
ris, mis = reg(0x10), reg(0x14)
itcr, itop = reg(0xF00), reg(0xF04)

# 1. Preload the test pattern in normal mode. Only the timer drives outputs.
stest.expect_equal(itcr.read(), 0, 'TimerITCR reset')
itop.write(0b10)
with stest.expect_log_mgr(obj=bank, log_type='spec-viol', regex='TimerITOP'):
    stest.expect_equal(itop.read(), 0, 'Write-only TimerITOP (model choice)')
load.write(3)
control.write(RUNNING)
at(3)
expect_status(1, 1)
expect_calls('1 normal', [('raise', 3)], [], [('raise', 3)])

# 2. The source changes but the combined level stays high.
at(4)
itcr.write(1)
stest.expect_equal(itcr.read(), 1, 'ITEN with zero upper bits (model choice)')
expect_status(1, 1)
expect_calls('2 enter', [('lower', 4)], [('raise', 4)], [])

# 3. Clear one cycle before the next periodic expiration.
at(5)
clear.write(0)
expect_status(0, 0)
expect_calls('3 clear', [], [], [])

# 4. The cycle 3 reload expires at cycle 6. Masking affects only MIS here.
at(6)
expect_status(1, 1)
control.write(RUNNING & ~INT_ENABLE)
expect_status(1, 0)
control.write(RUNNING)
expect_status(1, 1)
expect_calls('4 expire and mask', [], [], [])

# 5. Change the test pattern while the internal interrupt is still pending.
at(7)
itop.write(0)
expect_calls('5 drive 00', [], [('lower', 7)], [('lower', 7)])
itop.write(0b10)
expect_calls('5 drive 10', [], [('raise', 7)], [('raise', 7)])

# 6. Restore the current timer outputs immediately, with no combined edge.
at(8)
itcr.write(0)
stest.expect_equal(itcr.read(), 0, 'ITEN cleared')
expect_calls('6 exit', [('raise', 8)], [('lower', 8)], [])

# 7. Clearing the pending timer now lowers both normal outputs.
clear.write(0)
expect_status(0, 0)
expect_calls('7 normal clear', [('lower', 8)], [], [('lower', 8)])

# Exercise bit 0 independently with neither timer pending.
itop.write(0b01)
expect_calls('preload 01', [], [], [])
itcr.write(1)
expect_calls('drive 01', [('raise', 8)], [], [('raise', 8)])
