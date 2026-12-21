# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# What Linux does before using the timers (Linux v7.3): the AMBA bus code
# reads the identification words (drivers/amba/bus.c, amba_read_periphid),
# and the timer driver disables both timers (timer-sp804.c, sp804_of_init).
# ARM DDI 0271D §§3.2.3, 3.2.6, 3.2.8, 3.2.9; Tables 3-1, 3-2.

import stest

from driver_fixture import Board, CONTROL, OFF, VALUE, at, now

board = Board('timer')

# Reset state (Table 3-1): Control 0x20, so IntEnable = 1 but RIS = 0.
for timer in (1, 2):
    stest.expect_equal(board.reg(timer, CONTROL), 0x20, f'Timer{timer}Control reset')
    board.expect_status(timer, 0, 0, 'reset')

# The bus code keeps the low byte of each word (§§3.2.8–3.2.9): part
# 0x804, designer 0x41, revision 1, and the PrimeCell ID 0xB105F00D.
# Only bits 7:0 are read, so the model's zero bits 31:8 do not matter.
pid, cid = board.amba_ids()
stest.expect_equal(pid, 0x00141804, 'AMBA peripheral ID')
stest.expect_equal(cid, 0xB105F00D, 'AMBA PrimeCell ID')

# Probe: Control = 0x00 on both timers. TimerEn = 0 holds the count
# (§2.2.6) and IntEnable = 0 masks the outputs (§3.2.6).
board.probe()
for timer in (1, 2):
    stest.expect_equal(board.reg(timer, CONTROL), OFF, f'Timer{timer}Control after probe')
    board.expect_status(timer, 0, 0, 'probe')

# A disabled timer holds its reset value: nothing counts until enabled.
start = now()
at(start + 1000)
for timer in (1, 2):
    stest.expect_equal(board.reg(timer, VALUE), 0xFFFFFFFF, f'Timer{timer}Value held')
board.expect_calls('probe')
