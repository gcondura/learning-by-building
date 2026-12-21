# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# Timer 1 zero arrivals (ARM DDI 0271D, §§2.2.5–2.2.7, Figure 2-8).

import dev_util
import pyobj
import simics
import stest


class signal_recorder(pyobj.ConfObject):
    """Timestamp TIMINT1 transitions at the receiver."""

    def _initialize(self):
        super()._initialize()
        self.calls = []

    class signal(pyobj.Interface):
        def signal_raise(self):
            self._up.calls.append(('raise', simics.SIM_cycle_count(clock)))

        def signal_lower(self):
            self._up.calls.append(('lower', simics.SIM_cycle_count(clock)))


clk = simics.pre_conf_object('clk', 'clock')
clk.freq_mhz = 1
dev = simics.pre_conf_object('timer', 'sp804')
dev.queue = clk
rx = simics.pre_conf_object('rx', 'signal_recorder')
dev.TIMINT1 = rx
simics.SIM_add_configuration([clk, dev, rx], None)

clock = simics.SIM_get_object('clk')
timer = simics.SIM_get_object('timer')
calls = simics.SIM_get_object('rx').object_data.calls
bank = timer.bank.regs
load = dev_util.Register_LE(bank, 0x00, size=4)
control = dev_util.Register_LE(bank, 0x08, size=4)
clear = dev_util.Register_LE(bank, 0x0C, size=4)
ris = dev_util.Register_LE(bank, 0x10, size=4)

ENABLE = 1 << 7
PERIODIC = 1 << 6
INT_ENABLE = 1 << 5
DIV16 = 1 << 2
SIZE32 = 1 << 1
ONE_SHOT = 1
periodic32 = PERIODIC | INT_ENABLE | SIZE32


def expect_pending(count):
    # Simics Reference Manual, clock.time_queue. A second callback while
    # RIS is set would be invisible to the receiver alone.
    stest.expect_equal(sum(e[0] == timer for e in clock.time_queue), count)


def expect_raise(cycle):
    simics.SIM_continue(cycle - 1 - simics.SIM_cycle_count(clock))
    stest.expect_equal(ris.read(), 0, f'RIS before cycle {cycle}')
    expect_pending(1)
    simics.SIM_continue(1)
    stest.expect_equal(calls, [('raise', cycle)])
    stest.expect_equal(ris.read(), 1, f'RIS at cycle {cycle}')
    expect_pending(0)
    calls.clear()


def acknowledge():
    clear.write(0)
    stest.expect_equal(calls, [('lower', simics.SIM_cycle_count(clock))])
    calls.clear()


control.write(periodic32)
load.write(5)
control.write(periodic32 | ENABLE)
expect_raise(5)
simics.SIM_continue(7)
expect_pending(0)
acknowledge()
expect_raise(15)

# Enable at cycle 15. Divided ticks stay aligned to cycle zero.
control.write(periodic32 | DIV16)
acknowledge()
load.write(5)
control.write(periodic32 | DIV16 | ENABLE)
expect_raise(80)

# The fifth edge at 3 MHz falls between queue cycles 81 and 82.
control.write(periodic32)
acknowledge()
timer.timclk_frequency = 3000000
load.write(5)
control.write(periodic32 | ENABLE)
expect_raise(82)

# Freeze a running countdown, then restart at 1 MHz.
acknowledge()
timer.timclk_frequency = 0
expect_pending(0)
simics.SIM_continue(10)
timer.timclk_frequency = 1000000
expect_raise(96)  # Six edges elapsed by cycle 82, leaving four ticks.

# A one-shot stays halted after a clear. Entering periodic mode from
# that held zero takes one reload tick plus five countdown ticks.
control.write(INT_ENABLE | ONE_SHOT)
acknowledge()
load.write(5)
control.write(INT_ENABLE | ONE_SHOT | ENABLE)
expect_raise(101)
acknowledge()
expect_pending(0)
simics.SIM_continue(2)
control.write(periodic32)
control.write(periodic32 | ENABLE)
expect_raise(109)

# Free-running 16-bit mode wraps through the full range after a clear.
control.write(INT_ENABLE)
acknowledge()
load.write(0x12340005)
control.write(INT_ENABLE | ENABLE)
expect_raise(114)
acknowledge()
expect_raise(114 + 65536)

# Expiration while masked still latches RIS, with no receiver call.
control.write(0)
acknowledge()
load.write(5)
control.write(ENABLE)
simics.SIM_continue(5)
stest.expect_equal(calls, [])
stest.expect_equal(ris.read(), 1)
expect_pending(0)
control.write(INT_ENABLE | ENABLE)
stest.expect_equal(calls, [('raise', 114 + 65536 + 5)])
