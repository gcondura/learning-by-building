# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# TIMINT1 follows masked status (ARM DDI 0271D, §3.2.6 and Table A-2).

import dev_util
import pyobj
import simics
import stest


class signal_recorder(pyobj.ConfObject):
    """Record TIMINT1 transitions in order."""

    def _initialize(self):
        super()._initialize()
        self.calls = []

    class signal(pyobj.Interface):
        def signal_raise(self):
            self._up.calls.append('raise')

        def signal_lower(self):
            self._up.calls.append('lower')


dev = simics.pre_conf_object('timer', 'sp804')
rx = simics.pre_conf_object('rx', 'signal_recorder')
dev.TIMINT1 = rx
simics.SIM_add_configuration([dev, rx], None)

bank = simics.SIM_get_object('timer').bank.regs
calls = simics.SIM_get_object('rx').object_data.calls
control = dev_util.Register_LE(bank, 0x08, size=4)
clear = dev_util.Register_LE(bank, 0x0C, size=4)
mis = dev_util.Register_LE(bank, 0x14, size=4)

stest.expect_equal(calls, [])
# Direct attribute injection bypasses the timer's output update.
bank.Timer1RIS = 1
stest.expect_equal(mis.read(), 1)
stest.expect_equal(calls, [])

control.write(0)
stest.expect_equal(calls, [])
control.write(0x20)
stest.expect_equal(calls, ['raise'])
clear.write(0)
stest.expect_equal(calls, ['raise', 'lower'])
clear.write(0)
stest.expect_equal(calls, ['raise', 'lower'])

# Masking a pending interrupt lowers the output without clearing RIS.
bank.Timer1RIS = 1
control.write(0x20)
control.write(0x20)
stest.expect_equal(calls, ['raise', 'lower', 'raise'])
control.write(0)
stest.expect_equal(calls, ['raise', 'lower', 'raise', 'lower'])
control.write(0x20)
stest.expect_equal(calls, ['raise', 'lower', 'raise', 'lower', 'raise'])
