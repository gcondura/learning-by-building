# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# Timer 2 reset and Load readback (ARM DDI 0271D, Table 3-1, §§3.2.1–3.2.2).

import dev_util
import simics
import stest

timer = simics.SIM_create_object('sp804', 'timer', [])
bank = timer.bank.regs
load = dev_util.Register_LE(bank, 0x20, size=4)
value = dev_util.Register_LE(bank, 0x24, size=4)
control = dev_util.Register_LE(bank, 0x28, size=4)
# Timer2IntClr at 0x2C is write-only and has no reset value.
ris = dev_util.Register_LE(bank, 0x30, size=4)
mis = dev_util.Register_LE(bank, 0x34, size=4)
bgload = dev_util.Register_LE(bank, 0x38, size=4)

stest.expect_equal(load.read(), 0, 'Timer2Load after reset')
stest.expect_equal(value.read(), 0xFFFFFFFF, 'Timer2Value after reset')
stest.expect_equal(control.read(), 0x20, 'Timer2Control after reset')
stest.expect_equal(ris.read(), 0, 'Timer2RIS after reset')
stest.expect_equal(mis.read(), 0, 'Timer2MIS after reset')
stest.expect_equal(bgload.read(), 0, 'Timer2BGLoad after reset')

load.write(100)
stest.expect_equal(load.read(), 100, 'Timer2Load readback')
stest.expect_equal(value.read(), 100, 'Timer2Value immediately after Load')
stest.expect_equal(bgload.read(), 100, 'Timer2BGLoad reads Timer2Load')

# Table 3-2: the undefined prescale encoding names the timer's register.
with stest.expect_log_mgr(obj=bank, log_type='spec-viol', regex='Timer2Control'):
    control.write(0x20 | (3 << 2))
