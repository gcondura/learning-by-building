# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# Timer 1 reset and software accesses (ARM DDI 0271D, Table 3-1,
# sections 3.2.1 and 3.2.2).

import dev_util
import simics
import stest

simics.SIM_add_configuration(
    [simics.pre_conf_object('timer', 'sp804')], None)

timer = simics.SIM_get_object('timer')
bank = timer.bank.regs
load = dev_util.Register_LE(bank, 0x00, size=4)
val = dev_util.Register_LE(bank, 0x04, size=4)

stest.expect_equal(load.read(), 0, 'Load after reset')
stest.expect_equal(val.read(), 0xFFFFFFFF, 'Value after reset')

load.write(100)
stest.expect_equal(load.read(), 100, 'Load readback')
stest.expect_equal(val.read(), 100, 'Value immediately after writing Load')

with stest.expect_log_mgr(obj=bank, log_type='spec-viol', regex='Timer1Value'):
    val.write(0x1234)
stest.expect_equal(val.read(), 100, 'Writing Value changed Value')
stest.expect_equal(load.read(), 100, 'Writing Value changed Load')
