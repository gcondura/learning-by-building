# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# Periodic timer and receiver for interrupt scheduling tests.

import dev_util
import pyobj
import simics
import stest


class signal_recorder(pyobj.ConfObject):
    """Record when the selected interrupt changed on the shared test clock."""

    def _initialize(self):
        super()._initialize()
        self.calls = []

    class signal(pyobj.Interface):
        def signal_raise(self):
            self._up.calls.append(('raise', simics.SIM_cycle_count(clock)))

        def signal_lower(self):
            self._up.calls.append(('lower', simics.SIM_cycle_count(clock)))


ENABLE = 1 << 7
PERIODIC = 1 << 6
INT_ENABLE = 1 << 5
SIZE32 = 1 << 1
RUNNING = ENABLE | PERIODIC | INT_ENABLE | SIZE32


class Timer:
    def __init__(self, name, timer=1):
        base = 0x20 * (timer - 1)  # ARM DDI 0271D, Table 3-1
        dev = simics.pre_conf_object(name, 'sp804')
        rx = simics.pre_conf_object(name + '_rx', 'signal_recorder')
        dev.queue = clock
        setattr(dev, 'TIMINT%d' % timer, rx)
        simics.SIM_add_configuration([dev, rx], None)
        self.dev = simics.SIM_get_object(name)
        self.calls = simics.SIM_get_object(name + '_rx').object_data.calls
        bank = self.dev.bank.regs
        self.load = dev_util.Register_LE(bank, base + 0x00, size=4)
        self.value = dev_util.Register_LE(bank, base + 0x04, size=4)
        self.control = dev_util.Register_LE(bank, base + 0x08, size=4)
        self.clear = dev_util.Register_LE(bank, base + 0x0C, size=4)
        self.ris = dev_util.Register_LE(bank, base + 0x10, size=4)
        self.mis = dev_util.Register_LE(bank, base + 0x14, size=4)
        self.bgload = dev_util.Register_LE(bank, base + 0x18, size=4)
        self.control.write(RUNNING & ~ENABLE)
        self.load.write(5)
        self.control.write(RUNNING)

    def expect_state(self, status, pending):
        stest.expect_equal(self.ris.read(), status)
        stest.expect_equal(self.mis.read(), status)
        events = sum(e[0] == self.dev for e in clock.time_queue)
        stest.expect_equal(events, pending)

    def expect_raise(self, cycle):
        simics.SIM_continue(cycle - 1 - simics.SIM_cycle_count(clock))
        self.expect_state(0, 1)
        simics.SIM_continue(1)
        self.expect_state(1, 0)
        stest.expect_equal(self.calls, [('raise', cycle)])


clk = simics.pre_conf_object('clk', 'clock')
clk.freq_mhz = 1
simics.SIM_add_configuration([clk], None)
clock = simics.SIM_get_object('clk')
