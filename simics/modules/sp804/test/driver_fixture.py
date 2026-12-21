# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# Replays, through a memory space, the register accesses that the Linux
# timer-sp804 driver makes (Linux v7.3, commit c03c1a14,
# drivers/clocksource/timer-sp804.c and timer-sp.h, read only, GPL-2.0).
# Each method describes one driver function's accesses in our own words;
# no driver code is copied. Control values are decoded with ARM DDI 0271D
# Table 3-2.

import simics
import stest

from interrupt_fixture import clock, signal_recorder  # noqa: F401

BASE = 0x10000000
SIZE = 0x1000          # the 4 KB region of a typical device tree node
TIMER_BASE = {1: 0x00, 2: 0x20}   # Table 3-1
LOAD, VALUE, CONTROL, INTCLR, RIS, MIS = 0x00, 0x04, 0x08, 0x0C, 0x10, 0x14

# Table 3-2, bit by bit:
#   7 TimerEn  6 TimerMode  5 IntEnable  4 reserved
#   3:2 TimerPre  1 TimerSize  0 OneShot
OFF = 0x00            # disabled, free-running, masked, /1, 16-bit, wrapping
CLOCKSOURCE = 0xC2    # enabled, periodic, masked, /1, 32-bit, wrapping
PERIODIC = 0xE2       # enabled, periodic, unmasked, /1, 32-bit, wrapping
ONESHOT = 0xA3        # enabled, (mode ignored), unmasked, /1, 32-bit, one-shot


def at(cycle):
    """Run the shared 1 MHz test clock to an absolute cycle."""
    simics.SIM_continue(cycle - simics.SIM_cycle_count(clock))


def now():
    return simics.SIM_cycle_count(clock)


class Board:
    """One SP804 mapped at BASE, with a recorder on each interrupt output."""

    def __init__(self, name, timclk=1000000):
        dev = simics.pre_conf_object(name, 'sp804')
        dev.queue = clock
        dev.timclk_frequency = timclk
        rx = {}
        for out in ('TIMINT1', 'TIMINT2', 'TIMINTC'):
            rx[out] = simics.pre_conf_object(f'{name}_{out.lower()}',
                                             'signal_recorder')
            setattr(dev, out, rx[out])
        mem = simics.pre_conf_object(name + '_mem', 'memory-space')
        simics.SIM_add_configuration([dev, mem] + list(rx.values()), None)
        self.dev = simics.SIM_get_object(name)
        self.bank = self.dev.bank.regs
        mem = simics.SIM_get_object(name + '_mem')
        mem.map = [[BASE, self.bank, 0, 0, SIZE]]
        self.space = mem.iface.memory_space
        self.calls = {out: simics.SIM_get_object(rx[out].name).object_data.calls
                      for out in rx}
        self.reload = None
        self.event_timer = None

    # Word accesses, as readl() and writel() make them.
    def readl(self, offset):
        data = self.space.read(None, BASE + offset, 4, False)
        return int.from_bytes(bytes(data), 'little')

    def writel(self, value, offset):
        self.space.write(None, BASE + offset,
                         tuple(value.to_bytes(4, 'little')), False)

    def reg(self, timer, offset):
        return self.readl(TIMER_BASE[timer] + offset)

    # drivers/amba/bus.c, amba_read_periphid(): the bus code, not the
    # timer driver, reads the low byte of the last eight words.
    def amba_ids(self):
        pid = cid = 0
        for i in range(4):
            pid |= (self.readl(SIZE - 0x20 + 4 * i) & 0xFF) << (8 * i)
            cid |= (self.readl(SIZE - 0x10 + 4 * i) & 0xFF) << (8 * i)
        return pid, cid

    # sp804_of_init(): disable both timers before anything else.
    def probe(self):
        self.writel(OFF, TIMER_BASE[1] + CONTROL)
        self.writel(OFF, TIMER_BASE[2] + CONTROL)

    # sp804_clocksource_and_sched_clock_init(): disable, load the maximum,
    # write the read-only Value register too, then start a 32-bit periodic
    # count with the interrupt masked.
    def clocksource_init(self, timer):
        base = TIMER_BASE[timer]
        self.writel(OFF, base + CONTROL)
        self.writel(0xFFFFFFFF, base + LOAD)
        with stest.expect_log_mgr(obj=self.bank, log_type='spec-viol',
                                  regex=f'Timer{timer}Value'):
            self.writel(0xFFFFFFFF, base + VALUE)
        self.writel(CLOCKSOURCE, base + CONTROL)

    # clocksource_mmio_readl_down() and sp804_read(): invert Value so the
    # count goes up, and keep 32 bits.
    def clocksource_read(self, timer):
        return ~self.reg(timer, VALUE) & 0xFFFFFFFF

    # sp804_clockevents_init(): reload = rate / HZ rounded to nearest,
    # then disable the timer.
    def clockevent_init(self, timer, rate, hz):
        self.event_timer = timer
        self.reload = (rate + hz // 2) // hz
        self.shutdown()

    # sp804_shutdown(), also used for the one-shot state and tick_resume.
    def shutdown(self):
        self.writel(OFF, TIMER_BASE[self.event_timer] + CONTROL)

    # sp804_set_periodic(): disable, load the reload value, then enable.
    def set_periodic(self):
        base = TIMER_BASE[self.event_timer]
        self.shutdown()
        self.writel(self.reload, base + LOAD)
        self.writel(PERIODIC, base + CONTROL)

    # sp804_set_next_event(): Load then Control, with no disable first.
    def set_next_event(self, ticks):
        base = TIMER_BASE[self.event_timer]
        self.writel(ticks, base + LOAD)
        self.writel(ONESHOT, base + CONTROL)

    # sp804_timer_interrupt(): clear first, then the kernel's event handler
    # runs. The driver never reads RIS or MIS.
    def acknowledge(self):
        self.writel(1, TIMER_BASE[self.event_timer] + INTCLR)

    def expect_status(self, timer, raw, masked, step):
        stest.expect_equal(self.reg(timer, RIS), raw, f'{step}: Timer{timer}RIS')
        stest.expect_equal(self.reg(timer, MIS), masked, f'{step}: Timer{timer}MIS')

    def expect_calls(self, step, **expected):
        """Check transitions since the last call; omitted outputs stay quiet."""
        for out in ('TIMINT1', 'TIMINT2', 'TIMINTC'):
            stest.expect_equal(self.calls[out], expected.get(out, []),
                               f'{step}: {out}')
            self.calls[out].clear()
