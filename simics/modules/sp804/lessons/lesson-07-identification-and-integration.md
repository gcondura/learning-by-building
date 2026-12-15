# Lesson 7: Identification and integration

Hardware references are to the [ARM Dual-Timer Module (SP804) Technical
Reference Manual](https://documentation-service.arm.com/static/5e8e2102fd977155116a4aef),
ARM DDI 0271D. DML references are to the Device Modeling Language 1.4
reference manual shipped with Simics Base 7. Simics references are to the
Simics Reference Manual shipped with the same release. Experiments used
Simics 7 build 7214. We used no open-source device code.

## 1. Objective

Start with [lesson 6](lesson-06-two-timers.md) and finish the register map.
Software can now ask the device what it is, through the peripheral and
PrimeCell identification registers. A test harness can drive the three
interrupt outputs directly through the integration test registers and hand
them back to the timers. The bank is reached through a Simics memory space
as software would reach it. Accesses the manual forbids, of the wrong size
or at reserved addresses, now have one documented behavior.

## 2. The hardware

### Identification

Section 2.2.9 (p. 2-14) explains why the device carries read-only
identification registers: software can find out which peripheral and
revision it is talking to and configure itself. Table 3-1 (pp. 3-2 to 3-3)
places them in the last 32 bytes of the 4 KB window.

| Offset | Register | Value | Source |
|---|---|---|---|
| `0xFE0` | `TimerPeriphID0` | `0x04` | Table 3-6 |
| `0xFE4` | `TimerPeriphID1` | `0x18` | Table 3-7 |
| `0xFE8` | `TimerPeriphID2` | `0x14` | Table 3-8 |
| `0xFEC` | `TimerPeriphID3` | `0x00` | Table 3-9 |
| `0xFF0` | `TimerPCellID0` | `0x0D` | Table 3-10 |
| `0xFF4` | `TimerPCellID1` | `0xF0` | Table 3-11 |
| `0xFF8` | `TimerPCellID2` | `0x05` | Table 3-12 |
| `0xFFC` | `TimerPCellID3` | `0xB1` | Table 3-13 |

Each register holds 8 meaningful bits but occupies a whole word. Software
rebuilds a conceptual 32-bit value from the low byte of each word, ID0 in
the lowest byte (Figures 3-1 and 3-2, §§3.2.8 and 3.2.9).

The peripheral ID has four fields (Table 3-5, p. 3-7): part number `0x804`
in bits 11:0, designer `0x41` (ASCII "A", ARM) in bits 19:12, revision 1 in
bits 23:20 and configuration 0 in bits 31:24. Together they give
`0x00141804`. Because the part number takes 12 bits, the designer ID
crosses a byte boundary: its low nibble shares `TimerPeriphID1` with the
top of the part number (`0x18`), and its high nibble shares
`TimerPeriphID2` with the revision (`0x14`).

The PrimeCell ID is `0xB105F00D` (§3.2.9, p. 3-10). Every PrimeCell
returns the same value, so it only says "this is a PrimeCell"; the
peripheral ID says which one.

Access notes, all from the manual:

- Table 3-1 lists the ID registers as read-only, width 8.
- Tables 3-6 to 3-13 say bits 31:8 are "read undefined".
- The note under Figure 3-1 (p. 3-8) gives the 4 KB footprint and says
  accesses to the peripheral ID registers must be 32-bit.

### Access sizes and reserved addresses

The Preface, "Register fields" (p. xii), applies to every register:
reserved or unused addresses must not be accessed, because the result is
unpredictable, and registers can only be accessed with word reads and word
writes unless the text says otherwise.

Table A-1 (p. A-2) shows why. The bus interface receives only
`PADDR[11:2]`, so address bits 1:0 never reach the device, and there are
no byte-select signals. A byte write to offset `0x01` looks to the SP804
like a word write to offset `0x00`. Table A-1 also lists no signal through
which the device could report an error: the only output to the bus is the
read data `PRDATA[31:0]`.

### Integration test mode

Section 4.1 (p. 4-2) describes a harness for checking, in a finished chip,
that the three interrupt outputs are wired to the right places. Software
switches the outputs to a test source and drives them through ordinary bus
writes, without having to make the timers expire.

- `TimerITCR` at `0xF00` (§4.3.1, Table 4-1): bit 0, `ITEN`, selects
  integration test mode. Bits 31:1 are reserved.
- `TimerITOP` at `0xF04` (§4.3.2, Table 4-2): write-only. Bit 0 is the
  value of `TIMINT1` in test mode, bit 1 the value of `TIMINT2`. Bits 31:2
  are reserved.

Figure 4-1 (p. 4-2) places a multiplexer after the timer core: `ITEN`
selects either the internal masked interrupts or the `TimerITOP` bits for
`TIMINT1` and `TIMINT2`. §4.3.2 says `TIMINTC` becomes the OR of the bits
set in `TimerITOP`. The internal status registers are inside the core, so
`RIS` and `MIS` keep reporting the timers' own state.

| `ITEN` | `TimerITOP` | Timer 1 masked | Timer 2 masked | `TIMINT1` | `TIMINT2` | `TIMINTC` |
|---|---|---|---|---|---|---|
| 0 | `0b10` | 1 | 0 | 1 | 0 | 1 |
| 1 | `0b10` | 1 | 0 | 0 | 1 | 1 |
| 1 | `0b00` | 1 | 0 | 0 | 0 | 0 |

Two errors in the manual: the `TimerITOP` row of Table 3-1 points to the
description of `TimerITCR`, and §4.1 refers to "Figure 3-1" for the
harness, which is Figure 4-1.

## 3. New terms

- **Peripheral ID:** a constant that names the part, its designer, revision
  and configuration, read by software to identify the device.
- **PrimeCell:** Arm's family of reusable on-chip peripherals. All share the
  identification scheme and the PrimeCell ID `0xB105F00D`.
- **Nibble:** four bits, one hexadecimal digit.
- **APB:** the Advanced Peripheral Bus, the simple bus the SP804 sits on
  (Appendix A).
- **Integration test:** checking, after the device is built into a chip,
  that its signals are connected correctly.
- **Multiplexer:** a circuit that selects which of several inputs reaches
  an output.
- **Memory space:** a Simics object that decodes addresses and forwards
  each access to the object mapped there, with an offset relative to the
  mapping's base.
- **Inquiry access:** a Simics access that reads or writes without side
  effects, as debugger commands do. Banks serve it through `get()` and
  `set()` instead of `read()` and `write()`.
- **Spec-viol:** the Simics log type for software doing something the
  specification forbids. `./bin/test-runner` turns any unexpected spec-viol
  into a test failure.

## 4. Mental model

Keep two pictures.

The address path has two decoders. The memory space decides which device
receives an access; the bank decides which register receives it. An access
outside the 4 KB mapping never reaches the bank. An access inside it that
hits no register is the bank's problem, and the model now answers it the
same way whether the address is reserved or the size is wrong.

The interrupt path has a switch after the timer core. The timers always
compute their raw and masked status. `ITEN` only chooses what the three
output pins show: the timers' masked status or the `TimerITOP` bits. One
method computes all three pins from that choice.

## 5. Modeling decisions

### Hard-coded ID values

The ID registers use the `constant` template rather than `read_only`.
§3.2.8 calls them hard-coded: neither software nor the timer logic changes
them. `read_only` describes a value hardware may update; `constant`
describes a value nobody changes. The register still has storage, so a
Simics user can change the attribute by hand, and `no_reset` keeps such a
change across a reset. That is a debugging feature, not hardware behavior.

Each register is `size 4`. Table 3-1's width of 8 is the meaningful data;
`size` is the number of address bytes the register occupies. A `size 1`
register would leave three bytes of every word read unmapped.

Bits 31:8 read as zero. The manual leaves them undefined, so any value
would be allowed; zero is deterministic. The tests keep this model choice
separate from the specification checks so a failure says which was broken.

### Word accesses only

DML banks accept partial and multi-register accesses by default. Before
this lesson a 1-byte write of `0xAA` to offset `0x01` turned `Timer1Load`
`0x12345678` into `0x1234AA78`, silently. That was the open question from
lesson 5: the narrow `BGLoad` merge was DML's default behavior, not SP804
behavior. The SP804 cannot even see the difference between the byte write
and a word write.

Three options were considered:

1. Keep the defaults and document them. Rejected: the model would do
   something the hardware interface cannot express, without a warning.
2. Emulate the hardware by ignoring address bits 1:0. Rejected: what a
   narrow access becomes depends on the bus bridge in front of the device,
   which the manual does not describe.
3. Send every non-word access to the bank's unmapped path. Chosen. It
   needs two parameters and treats wrong sizes exactly like reserved
   addresses.

### Complete unsupported accesses with a warning

DML's default for the unmapped path is a spec-viol log and a failed
access, which Simics reports to the initiator as `SimExc_Memory`. On an Arm
system a bus error usually becomes an abort in the processor. Table A-1
gives the SP804 no way to signal an error, so the real device cannot cause
one. The model therefore completes the access: it logs a spec-viol, reads
return 0 and writes are ignored. The log still shows the mistake to
whoever runs the simulation.

| Access | Software sees | Simulation log |
|---|---|---|
| Reserved address, read | 0 | spec-viol |
| Reserved address, write | Ignored | spec-viol |
| Non-word read | 0 | spec-viol |
| Non-word write | Ignored | spec-viol |
| Outside the 4 KB mapping | `SimExc_Memory` from the memory space | none from the bank |

The last row is not the device's decision. It belongs to the memory space,
and the model leaves it alone.

### One update site for the outputs

Lesson 6 set each timer's output in `update_irq()` and then recomputed
`TIMINTC` from the two masked statuses. Test mode breaks both halves: the
individual outputs may come from `TimerITOP`, and `TIMINTC` must be the OR
of what the pins show, not of the internal status. The learner's design
replaced both with one device-level method, `update_outputs()`, called from
every place that changes an input: `Load` writes of zero, `Control` writes,
`IntClr` writes, expirations, `TimerITCR` writes and `TimerITOP` writes.

| Event in test mode | Internal state | Outputs |
|---|---|---|
| Expiration | `RIS` becomes 1 | Unchanged |
| `IntClr` write | `RIS` becomes 0 | Unchanged |
| `IntEnable` change | `MIS` recomputed | Unchanged |
| `TimerITOP` write | Unchanged | Follow the new bits |
| `ITEN` cleared | Unchanged | Return to the current masked status |

Leaving test mode uses the *current* masked status, because timers may
have expired or been cleared while the harness owned the pins.
Recomputing all three outputs every time is safe: `set_level()` in
`signal_connect` calls `signal_raise` or `signal_lower` only when the level
changes (`utility.dml`, `signal_connect`), so no spurious edges appear.

The per-timer `param irq` and the methods `update_irq()` and
`update_combined()` were removed. They were internal names: no attribute,
connect, saved variable or event changed, so the lesson 6 rule about
checkpoint-visible names still holds.

### Reserved bits of the test registers

The trial build showed that a register with fields still stores the bits
no field covers, exactly as written: `TimerITCR` with only `field ITEN @
[0]` read back `0xFFFFFFFF` after writing `0xFFFFFFFF`. The learner's
implementation stores only bit 0 of `TimerITCR` and bits 1:0 of
`TimerITOP`, so reserved bits read as zero. Reserved bits written as one
are dropped without a log. The same mechanism explains the lesson 3 entry
that `Control` stores its reserved bits; that entry is still open.

`TimerITOP` uses the `write_only` template: a read returns 0 and logs a
spec-viol, at level 1 the first time and level 2 afterwards.

## 6. The DML

**Constant registers** (`utility.dml`, `constant`; DML §3.6.7.1 for `@`):

```dml
register TimerPeriphID0 size 4 @ 0xFE0 is constant { param init_val = 0x04; }
```

**Bank access rules** (DML §4.13, parameters `partial` and `overlapping`).
With both false, an access that covers part of a register, or more than
one register, hits no register and goes to the unmapped methods:

```dml
bank regs {
    param partial = false;
    param overlapping = false;
    ...
}
```

**Overriding the unmapped methods** (DML §4.13). The bank template declares
them `shared ... default`; a plain `method` in the bank replaces them. The
signature keeps `throws` because the overridden method declares it.
Returning 0 makes the whole read 0, since with `partial = false` a non-word
access is unmapped in full. The default `unmapped_read` in
`dml-builtins.dml` logs the spec-viol itself and then throws, so an
override must log on its own:

```dml
method unmapped_read(uint64 offset, uint64 bits, void *aux)
    -> (uint64) throws {
    log spec_viol, 1, Register_Read:
        "read at %#x: reserved address or non-word access; reads 0", offset;
    return 0;
}
```

**Write-only registers with side effects** follow the `timer_intclr`
precedent from lesson 4:

```dml
register TimerITOP size 4 @ 0xF04 is (write_only, write) {
    param init_val = 0;
    method write(uint64 value) {
        default(value & 3);
        update_outputs();
    }
}
```

**The output selector** (DML §5.5.2 for `signal_connect`):

```dml
method update_outputs() {
    local bool testing = regs.TimerITCR.val == 1;
    local uint1 first = testing ? (regs.TimerITOP.val & 1) : timer1.masked();
    local uint1 second = testing ? ((regs.TimerITOP.val >> 1) & 1) : timer2.masked();
    TIMINT1.set_level(first);
    TIMINT2.set_level(second);
    TIMINTC.set_level(first | second);
}
```

## 7. Running it

From `simics/`, with `.venv` active:

```bash
make sp804
```

```bash
./bin/test-runner modules/sp804/test -n s-id-registers
```

```bash
./bin/test-runner modules/sp804/test
```

`-n` runs one test by the name `./bin/test-runner -t modules/sp804/test`
lists. The full suite ends with:

```text
Ran 29 tests in 1 suites in 11.886627 seconds.
All tests completed successfully.
```

To map the bank in a script or test, create a memory space and set its
`map` attribute. Each entry is `[base, object, function, offset, length]`
(Simics Reference Manual, `memory-space`, attribute `map`):

```python
mem = simics.SIM_create_object('memory-space', 'mem', [])
mem.map = [[0x10000000, timer.bank.regs, 0, 0, 0x1000]]
data = mem.iface.memory_space.read(None, 0x10000FE0, 4, False)
```

The last argument of `read` and `write` selects an inquiry access when
true. `read` returns a tuple of bytes; DML banks are little-endian by
default (DML §4.13, `byte_order`).

## 8. Tests

| Test | Checks | Source |
|---|---|---|
| [`s-id-registers.py`](../test/s-id-registers.py) | The eight ID registers in address order, the rebuilt IDs `0x00141804` and `0xB105F00D`, and zero bits 31:8 as a model choice | Table 3-1; Tables 3-5 to 3-13; Figures 3-1, 3-2 |
| [`s-memory-map.py`](../test/s-memory-map.py) | All eight ID words and a `Timer1Load` write and readback through a memory space; an access at base + `0x1000` raises `SimExc_Memory` | §3.2.8 note (4 KB); Simics `memory-space` |
| [`s-access-size.py`](../test/s-access-size.py) | 1-, 2- and 8-byte reads log and return zero; byte writes to `Timer1Load` and halfword writes to `Timer1BGLoad` log and change nothing; word reads and writes at `0x40`, `0xEFC`, `0xF08` and `0xFDC` log, read zero and change nothing | Preface "Register fields"; Table 3-1; Table A-1 |
| [`s-integration-test.py`](../test/s-integration-test.py) | Seven steps through normal expiration, entering test mode, clearing, masking and expiring in test mode, changing `TimerITOP`, leaving test mode and clearing; `TimerITOP` reads; `TimerITCR` reserved bits; driving `TIMINT1` alone | Figure 4-1; §§4.3.1–4.3.2; Tables 4-1, 4-2 |

The tests that provoke a spec-viol on purpose wrap the access in
`stest.expect_log_mgr(obj=timer.bank.regs, log_type='spec-viol')`. That
allows the log for the duration and fails if it does not appear.

## 9. Predictions and results

### Step 1. Reading the ID bytes

The learner derived `0x04 0x18 0x14 0x00` from Table 3-5 and Figure 3-1
alone, including the designer ID split across two registers, and matched
the README.

### Step 1. Reading an unmapped ID word

Predicted: a spec-viol log and `dev_util.MemoryError`, failing before the
first comparison, because an address with no register goes to
`unmapped_read`. Under `./simics --batch-mode` the tutor's scratch run
printed both. Under `./bin/test-runner` the test failed one step earlier,
with `stest.TestFailure: Trap on spec-viol log`, because the runner traps
spec-viol. The DML manual mentions the log only for `unmapped_write`; the
run and later `dml-builtins.dml` show the default read logs too.

### Step 2. Adding the registers

The learner predicted that `size 1` would leave three bytes unmapped and
reject the word read. With `size 4`, the build, the new test and the full
suite (26) passed as predicted.

### Step 3. Through a memory space

Predicted: base `0x10000000` and length `0x1000` cover up to `0x10000FFF`;
`0x10000FE0` arrives as offset `0xFE0`; `0x10001000` is rejected by the
memory space and never reaches the bank. The scratch run confirmed all
three. One detail could not be predicted: a reserved address inside the
mapping and an address outside it give the initiator the same
`SimExc_Memory: nothing mapped`; only the bank's log tells them apart. The
test passed without DML changes, and the suite ran 27 tests, as predicted.

### Step 4. Narrow accesses with the DML defaults

| Access | Predicted | Observed |
|---|---|---|
| 1 byte at `0xFE1` | `0x00` | `0x00` |
| 2 bytes at `0xFE0` | `0x0004` | `0x0004` |
| 8 bytes at `0xFE0` | `0x0000001800000004` | `0x0000001800000004` |
| Byte `0xAA` at `0x01`, then `Timer1Load` | `0x1234AA78` | `0x1234AA78` |

None logged anything. With `partial` and `overlapping` false, the learner
predicted the word read still succeeds and every other access logs and
raises `SimExc_Memory` without merging. All matched, and the suite ran 28.

### Step 5. Completing unsupported accesses

Predicted: after the override, only `s-access-size.py` fails, because it
still expects an exception. Observed: `Expected SimExc_Memory exception,
got no exception`, 27 passed and 1 failed. After updating the test, 28
passed.

### Step 6. Integration test mode

Each row lists the calls recorded during that step (↑ raise, ↓ lower, —
none). All matched the learner's predictions.

| Step | `TIMINT1` | `TIMINT2` | `TIMINTC` |
|---|---|---|---|
| 1. Normal expiration at cycle 3 | ↑3 | — | ↑3 |
| 2. `ITCR` = 1 with `ITOP` = `0b10` | ↓4 | ↑4 | — |
| 3. `IntClr` at cycle 5 | — | — | — |
| 4. Expire at 6, mask, unmask | — | — | — |
| 5. `ITOP` = 0, then `0b10` | — | ↓7 ↑7 | ↓7 ↑7 |
| 6. `ITCR` = 0 | ↑8 | ↓8 | — |
| 7. `IntClr` | ↓8 | — | ↓8 |

`RIS` and `MIS` read 0 after the clear in step 3 and 1 after the
expiration in step 4. Masking in step 4 dropped `MIS` to 0 and unmasking
restored it, with no output change. The next expiration came at cycle 6:
the periodic reload at cycle 3 leaves `Value` at 2 at cycle 4 and 1 at
cycle 5, one tick before zero. The suite ran 29 tests, as predicted.

**Mutation check.** The learner temporarily computed `TIMINTC` from the two
masked statuses and predicted the failure at step 3, where clearing timer 1
would lower `TIMINTC` while test mode still drives `TIMINT2` high. Observed:
`stest.TestFailure: 3 clear TIMINTC`.

## 10. Mistakes and how they were found

- **The runner traps spec-viol.** The step 1 prediction expected
  `MemoryError`; the runner stopped the test at the log first. The same
  trap is why the later tests that expect a spec-viol must say so with
  `expect_log_mgr`.
- **The DML manual understates `unmapped_read`.** Its text says only that
  the default throws. The source in `dml-builtins.dml` logs the spec-viol
  and then throws. Without that check, an override would have silently
  dropped the warning.
- **Fields do not clear unfielded bits.** The plan for `TimerITCR` assumed
  bits 31:1 would read as zero. A trial build read back `0xFFFFFFFF`, so
  the implementation masks the written value.
- **An inquiry comment that was too broad.** While saving the snapshot the
  tutor first wrote that inquiry accesses throw. A check showed that a
  reserved inquiry read throws but a narrow inquiry read at `0xFE1` still
  returns bytes; the comment now says both.
- **Errors in the manual.** Table 3-1 points `TimerITOP` at the
  `TimerITCR` description, and §4.1 cites Figure 3-1 for Figure 4-1.

## 11. Simplifications

Each item matches a comment in `sp804.dml`.

1. **ID upper bits.** Bits 31:8 of the ID registers read as zero; the
   manual leaves them undefined (Tables 3-6 to 3-13).
2. **Word accesses only.** Non-word accesses do not reach registers. The
   real device cannot distinguish them (Table A-1); what they become
   depends on the bus in front of it.
3. **Unsupported accesses complete.** Reserved and non-word reads return 0
   and writes are ignored, with a spec-viol log. The manual says the
   result is unpredictable (Preface); Table A-1 gives no error signal.
4. **Inquiry accesses keep the DML defaults.** A reserved inquiry read
   throws through `unmapped_get`; a narrow inquiry read still returns
   register bytes. Only real accesses follow items 2 and 3.
5. **Test register reserved bits.** `TimerITCR` bits 31:1 and `TimerITOP`
   bits 31:2 are dropped on write and read as zero, without a log.
6. **`TimerITOP` reads** return 0 with a spec-viol log (`write_only`).
   The manual lists the register as write-only (Table 4-2).

One interpretation, not a simplification: test mode changes only the
outputs. `RIS` and `MIS` keep reporting the timers, because Figure 4-1
places the selector after the timer core and §4.3.1 speaks of the
interrupt *outputs*.

Earlier choices are listed in the [module README](../README.md#known-simplifications).

## 12. Remaining questions

- `Timer1Control` and `Timer2Control` still store reserved bits as
  written (lesson 3). The fix is the same mask used for `TimerITCR`.
- Should writing a one to a reserved bit of `TimerITCR` or `TimerITOP` log
  a spec-viol? The manual says such bits "must be written as zeros".
- Should inquiry accesses follow the same rules as real accesses?
- What if a width change exposes zero while the timer is enabled?
- What does `BGLoad` do in free-running, one-shot and 16-bit modes?
- How should restore recompute the outputs from a pre-lesson-6 checkpoint
  with `TIMINT1` high? `update_outputs()` is now the place to do it.
- When do separate `TIMCLKEN1` and `TIMCLKEN2` inputs become necessary?
- Does the Linux driver, or the bus code that probes it, read the ID
  registers? Lesson 8 can check.

Resolved in this lesson: partial accesses, including the narrow `BGLoad`
merge (section 5), and how test mode takes over and returns the three
outputs.

## 13. Self-check

1. Why does `TimerPeriphID1` read `0x18`, and which field crosses a byte
   boundary?
2. Why is an ID register `size 4` when Table 3-1 gives its width as 8?
3. Which object rejects an access at base + `0x1000`, and which one at
   base + `0x40`? How can you tell them apart?
4. What does a byte write at offset `0x01` do with the DML defaults, and
   why can't the SP804 itself see that it was a byte write?
5. Why does the model complete reserved accesses instead of failing them?
6. In test mode, what do `Timer1RIS`, `Timer1MIS` and `TIMINT1` show after
   timer 1 expires?
7. Why does leaving test mode use the current masked status rather than
   the status at the moment test mode was entered?

## 14. Progress

| Topic | Level | Evidence from this session |
|---|---|---|
| How software identifies the device | Can explain | Derived the four peripheral ID bytes from Table 3-5 and Figure 3-1 |
| ID registers in DML | Can explain; implemented from a sketch | Chose `constant` with a reason from §3.2.8, explained `size 4`, added seven registers from a one-line example |
| Specification checks versus model choices in tests | Can implement independently | Separated and labelled the bits 31:8 checks without being asked |
| Memory-space mapping | Can explain; implemented from an outline | Predicted translation and rejection correctly; wrote the test from an outline that supplied the API calls |
| Bank access rules (`partial`, `overlapping`) | Can explain | Predicted all eight results before and after the change |
| Reserved and non-word access policy | Can explain | Proposed the policy from Table A-1; implemented the override from a sketch |
| Integration test mode | Can explain | Traced all three outputs in both modes and placed `RIS`/`MIS` before the multiplexer |
| Single output update site | Can implement independently | Designed `update_outputs()` and its event table, then implemented it; the tutor supplied the masking requirement found by the trial build |
| Predicting all three interrupt levels | Can explain | Predicted every recorded call in the seven step 6 stages and the four status pairs correctly |
| Mutation checks | Can explain | Performed the suggested check and predicted the failing step |
| Writing tests from scenarios | Can implement independently | Built the step 6 scenario and timings from a seven-step outline |

## 15. Next lesson

Lesson 8, *Validating against software*, starts from
[the lesson 7 snapshot](../snapshots/lesson-07-end.dml). Follow
[the lesson 8 prompt](../prompts/lesson-08-start.md) to walk through what
the Linux `timer-sp804` driver writes and reads, and check the model
against that sequence.
