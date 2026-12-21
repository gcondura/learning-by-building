# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# Timer 1 interrupt registers (ARM DDI 0271D, §§3.2.4–3.2.6).

import dev_util
import simics
import stest

simics.SIM_add_configuration(
    [simics.pre_conf_object('timer', 'sp804')], None)

bank = simics.SIM_get_object('timer').bank.regs
control = dev_util.Register_LE(bank, 0x08, size=4)
clear = dev_util.Register_LE(bank, 0x0C, size=4)
ris = dev_util.Register_LE(bank, 0x10, size=4)
mis = dev_util.Register_LE(bank, 0x14, size=4)


def expect_status(raw, masked):
    stest.expect_equal(ris.read(), raw, 'Raw interrupt status')
    stest.expect_equal(mis.read(), masked, 'Masked interrupt status')


stest.expect_equal(control.read(), 0x20, 'Control after reset')
expect_status(0, 0)

# Inject a pending interrupt independently of the countdown.
bank.Timer1RIS = 1
expect_status(1, 1)
control.write(0)
expect_status(1, 0)
control.write(0x20)
expect_status(1, 1)

with stest.expect_log_mgr(obj=bank, log_type='spec-viol', regex='Timer1RIS'):
    ris.write(0)
with stest.expect_log_mgr(obj=bank, log_type='spec-viol', regex='Timer1MIS'):
    mis.write(0)
expect_status(1, 1)

clear.write(0)
expect_status(0, 0)
bank.Timer1RIS = 1
clear.write(0xFFFFFFFF)
expect_status(0, 0)

with stest.expect_log_mgr(obj=bank, log_type='spec-viol', regex='Timer1IntClr'):
    stest.expect_equal(clear.read(), 0, 'Read of write-only IntClr')
