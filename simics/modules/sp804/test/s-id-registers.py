# © 2026 gcondura. MIT licence; see LICENSE at the repository root.
#
# Identification registers (ARM DDI 0271D, Table 3-1, §3.2.8 Tables 3-6
# to 3-9 and §3.2.9 Tables 3-10 to 3-13).

import dev_util
import simics
import stest

simics.SIM_add_configuration(
    [simics.pre_conf_object('timer', 'sp804')], None)

timer = simics.SIM_get_object('timer')
bank = timer.bank.regs
registers = [
    (0xFE0, 'TimerPeriphID0', 0x04),
    (0xFE4, 'TimerPeriphID1', 0x18),
    (0xFE8, 'TimerPeriphID2', 0x14),
    (0xFEC, 'TimerPeriphID3', 0x00),
    (0xFF0, 'TimerPCellID0', 0x0D),
    (0xFF4, 'TimerPCellID1', 0xF0),
    (0xFF8, 'TimerPCellID2', 0x05),
    (0xFFC, 'TimerPCellID3', 0xB1),
]

id_bytes = []
for offset, name, expected in registers:
    # Read a full word. The manual leaves bits 31:8 undefined.
    value = dev_util.Register_LE(bank, offset, size=4).read() & 0xFF
    stest.expect_equal(value, expected, name)
    id_bytes.append(value)

stest.expect_equal(int.from_bytes(id_bytes[:4], 'little'), 0x00141804, 'Peripheral ID')
stest.expect_equal(int.from_bytes(id_bytes[4:], 'little'), 0xB105F00D, 'PrimeCell ID')
