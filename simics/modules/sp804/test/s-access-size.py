# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# Word accesses only (ARM DDI 0271D, Preface "Register fields", p. xii,
# and Table A-1, p. A-2). For unsupported accesses the model logs
# a violation, returns zero on reads and ignores writes.

import simics
import stest

timer = simics.SIM_create_object('sp804', 'timer', [])
mem = simics.SIM_create_object('memory-space', 'mem', [])
base = 0x10000000
mem.map = [[base, timer.bank.regs, 0, 0, 0x1000]]
space = mem.iface.memory_space


def read_word(offset):
    data = space.read(None, base + offset, 4, False)
    return int.from_bytes(bytes(data), 'little')


stest.expect_equal(read_word(0xFE0), 0x04,
                   'TimerPeriphID0 with zero upper bits (model choice)')

# Partial and overlapping reads (model choice).
for offset, size in [(0xFE1, 1), (0xFE0, 2), (0xFE0, 8)]:
    with stest.expect_log_mgr(obj=timer.bank.regs, log_type='spec-viol'):
        data = space.read(None, base + offset, size, False)
    stest.expect_equal(bytes(data), bytes(size),
                       f'{size}-byte read at {offset:#x} (model choice)')

load = 0x12345678
space.write(None, base, tuple(load.to_bytes(4, 'little')), False)
stest.expect_equal(read_word(0), load, 'Timer1Load before partial writes')

# Neither Timer1Load nor its BGLoad alias should merge partial writes.
for offset, data, name in [(0x01, (0xAA,), 'Timer1Load'),
                           (0x18, (0xBB, 0xCC), 'Timer1BGLoad')]:
    with stest.expect_log_mgr(obj=timer.bank.regs, log_type='spec-viol'):
        space.write(None, base + offset, data, False)
    stest.expect_equal(read_word(0), load,
                       f'Timer1Load after partial {name} write (model choice)')

# First and last words of both reserved ranges (ARM DDI 0271D, Table 3-1).
for offset in (0x40, 0xEFC, 0xF08, 0xFDC):
    with stest.expect_log_mgr(obj=timer.bank.regs, log_type='spec-viol'):
        space.write(None, base + offset, (0xFF,) * 4, False)
    with stest.expect_log_mgr(obj=timer.bank.regs, log_type='spec-viol'):
        word = read_word(offset)
    stest.expect_equal(word, 0, f'Reserved word at {offset:#x} (model choice)')
    stest.expect_equal(read_word(0), load,
                       f'Timer1Load after write to {offset:#x} (model choice)')
