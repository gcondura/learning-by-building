# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# ARM DDI 0271D, Table 3-1 and §3.2.8 (p. 3-8, 4 KB footprint).
# Simics Reference Manual, memory-space class, map attribute.

import simics
import stest

timer = simics.SIM_create_object('sp804', 'timer', [])
mem = simics.SIM_create_object('memory-space', 'mem', [])
base = 0x10000000
mem.map = [[base, timer.bank.regs, 0, 0, 0x1000]]
space = mem.iface.memory_space


def read_word(addr):
    data = space.read(None, addr, 4, False)
    return int.from_bytes(bytes(data), 'little')


# Each ID occupies a full word. Zero upper bits are a model choice.
id_words = [0x04, 0x18, 0x14, 0x00, 0x0D, 0xF0, 0x05, 0xB1]
for index, expected in enumerate(id_words):
    addr = base + 0xFE0 + 4 * index
    word = read_word(addr)
    stest.expect_equal(word & 0xFF, expected, f'ID at {addr:#x}')
    stest.expect_equal(word >> 8, 0, f'ID at {addr:#x} bits 31:8 (model choice)')

load = 0x12345678
space.write(None, base, tuple(load.to_bytes(4, 'little')), False)
stest.expect_equal(read_word(base), load, 'Mapped Timer1Load readback')

# The first byte beyond the mapping must never reach the bank.
with stest.expect_exception_mgr(simics.SimExc_Memory):
    read_word(base + 0x1000)
