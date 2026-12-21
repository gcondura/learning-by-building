# © 2026 Cristian Condurache. MIT licence; see LICENSE at the repository root.
#
# Lesson 0: the sp804 module loads and the device can be created.

import simics
import stest

simics.SIM_add_configuration(
    [simics.pre_conf_object('timer', 'sp804')], None)

timer = simics.SIM_get_object('timer')
stest.expect_equal(timer.classname, 'sp804')
