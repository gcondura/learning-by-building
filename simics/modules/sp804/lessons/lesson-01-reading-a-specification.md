# Lesson 1: Reading a specification

Source of hardware behavior: *ARM Dual-Timer Module (SP804) Technical
Reference Manual*, ARM DDI 0271D (cited as "DDI 0271D"). Language and
simulator references: the DML 1.4 reference manual and the Simics
documentation shipped with Simics Base 7 (cited as "DML §x.y").

## 1. Objective

At the start of the lesson the `sp804` device loaded but had no registers,
so software could not reach it at all. Now it has timer 1's first two
registers, reachable by simulated bus accesses:

- `Timer1Load` at offset `0x00`: read/write, resets to `0x00000000`;
- `Timer1Value` at offset `0x04`: read-only, resets to `0xFFFFFFFF`.

Writing `Load` sets `Value` to the same number at once. Nothing counts
yet.

## 2. The hardware

The SP804 is a timer peripheral: two independent down-counters that can
raise an interrupt when they reach zero (DDI 0271D §1.1, §1.2, §2.1). After
reaching zero a counter wraps around (free-running mode), reloads
(periodic mode), or stops (one-shot mode); those modes come in lesson 3.

Software controls the device only through registers at fixed offsets from
the device's base address (Table 3-1). The manual's Preface, "Register
fields", sets the default rules that apply unless a register's own section
says otherwise:

- registers reset to 0;
- registers are read/write;
- only word (32-bit) reads and writes are allowed;
- reserved addresses must not be accessed, because the result is
  unpredictable; reserved bits must be written as 0 and ignored on read. The
  manual does not promise that they read as 0.

`Timer1Value` is an exception to two of these defaults: it is read-only
and resets to `0xFFFFFFFF` (Table 3-1, and the reset summary in §2.2.3).

Table 3-1 has five columns: **Address** (`Base+offset`), **Type** (Read,
Write, or Read/write), **Width** (how many bits are in use), **Reset
value**, and **Name**. Width is not the access size. `Timer1Control` has a
width of 8, yet it is still read as a whole word; bits 31:8 are reserved
(Table 3-2).

**Load** (§3.2.1) holds the value the counter starts from. **Value**
(§3.2.2) shows the current count. The two sections seem to disagree about
when a `Load` write takes effect:

- §3.2.1: the count resets to the new value at the next enabled rising edge
  of `TIMCLK`;
- §3.2.2: `Value` shows the new value at once, in the `PCLK` domain,
  without waiting for `TIMCLK`.

They describe different things. The internal counter runs on `TIMCLK`;
register accesses run on `PCLK` (§2.2.4). Software only ever sees what a
read of `Value` returns, and §3.2.2 says that read returns the new value at
once.

The bus interface explains the access-size rule. Table A-1 lists the APB
signals the device receives: address bits `PADDR[11:2]` only, 32-bit read
and write data buses, and no signal that carries the access size. The
device cannot tell a byte access from a word access, or `0x04` from
`0x05`. Twelve address bits also explain the 4 KB region the device
occupies.

## 3. New terms

- **Peripheral**: a hardware device next to the processor, such as a timer
  or a UART.
- **Register**: a small named storage location in a device that the
  processor reads or writes at a memory address (memory-mapped I/O). Reads
  and writes can have side effects, like a property getter or setter.
- **Base address, offset**: where the device starts in the address space,
  and where a register sits relative to that start.
- **Word, halfword, byte**: 32, 16, and 8 bits (DDI 0271D Preface).
- **Reset value**: what a register holds after the device is reset.
- **Reserved**: an address or bit with no defined meaning that software
  must leave alone.
- **AMBA, APB**: Arm's family of on-chip bus standards, and its simple
  peripheral bus. The SP804 is an APB *slave*: it answers accesses and never
  starts them (§1.1).
- **FRC** (Free Running Counter): the manual's name for each of the two
  timers (§2.1).
- **Down counter**: a number that decreases by one on each tick of its
  clock.
- **`PCLK`, `TIMCLK`**: the bus clock that times register accesses, and the
  timer clock that drives counting (§2.2.4).
- **Rising edge**: the moment a clock signal goes from 0 to 1, when clocked
  logic acts.
- **Clock domain**: the part of a design whose actions are synchronized by
  one clock.
- **Bank** (DML §3.6.6): a group of registers that a DML device exposes to
  the simulated system through the `io_memory` interface. In Simics a bank
  is its own object; bank `regs` of device `timer` is `timer.bank.regs`.
- **Register** (DML §3.6.7): an object holding an integer value, with a
  size in bytes and, when mapped, an offset in its bank.
- **Template**: a reusable piece of behavior that an object instantiates
  with `is` (DML §3.7).
- **Spec violation (`spec-viol`)**: a Simics log type for software doing
  something the specification forbids.

## 4. Mental model

```text
CPU load/store at address A
  -> memory space: A falls in the range mapped to timer.bank.regs
     -> bank regs receives (offset = A - base, size)
        -> the register covering that offset handles the read or write
```

A register map is an API made of fixed-width numbers at fixed addresses.
The bank dispatches on offset; each register is a value with an optional
custom setter.

## 5. Modeling decisions

- **Load write updates Value at once.** The model follows what software
  sees (§3.2.2). There is no counter and no `TIMCLK` yet, so the
  next-edge timing of §3.2.1 has nothing to act on. Lesson 2 revisits it
  when counting exists.
- **Value is `read_only` and logs writes.** DDI 0271D does not say what
  hardware does on a write to `Value`. The model keeps the value and logs a
  spec violation, which makes software that breaks the rule visible.
- **Reset values written out explicitly.** `init_val = 0x00000000` repeats
  the DML default on purpose, so the code can be compared line by line with
  Table 3-1.
- **Access size: not decided yet.** The learner's first preference is to
  flag non-word accesses. This was deferred to lesson 7 (see section 12).

## 6. The DML

Standard templates such as `read_only` become available only after
importing the library (DML chapter 5, introduction):

```dml
import "utility.dml";
```

A bank and a register with its size, offset, and reset value. `size 4 @
0x00` is short for `param size = 4; param offset = 0x00;` (DML §3.6.7,
§3.6.7.1). `init_val` is the reset value; it is a parameter of the
`init_val` template that every register inherits (DML §4.16.11):

```dml
bank regs {
    register Timer1Value size 4 @ 0x04 is read_only {
        param init_val = 0xFFFFFFFF;
    }
}
```

`read_only` rejects software writes and logs them; model code can still
change the value (DML §5.2.4).

A side effect on write. Instantiate the `write` template, which an override
needs before it has any effect, and override its one method (DML §4.16.10).
`default(value)` calls the overridden method with the same arguments, much
like `super.write(value)` (DML §3.10.4). Another register is reached by
its path; `.val` is its stored value (DML §3.6.7):

```dml
register Timer1Load size 4 @ 0x00 is write {
    param init_val = 0x00000000;

    method write(uint64 value) {
        default(value);
        regs.Timer1Value.val = value;
    }
}
```

## 7. Running it

From `simics/`, with the virtual environment active
(`source .venv/bin/activate`):

```bash
make sp804
```

The build ends with `CCLD    sp804.so`.

```bash
./simics
```

```text
simics> @SIM_create_object("sp804", "timer")
<the sp804 'timer'>
simics> @hex(conf.timer.bank.regs.Timer1Load)
'0x0'
simics> @hex(conf.timer.bank.regs.Timer1Value)
'0xffffffff'
simics> quit
```

Reading an attribute such as `conf.timer.bank.regs.Timer1Load` inspects
the register; it is not a simulated bus access and triggers no side
effects. DML §3.6.7.3 describes an older attribute naming (`bank0_r1`); in
this Simics version the attribute is on the bank object, named after the
register.

```bash
./bin/test-runner modules/sp804/test
```

```text
Ran 2 tests in 1 suites in ... seconds.
All tests completed successfully.
```

Run `test-runner` from `simics/`. Run from the repository root it prints
`No tests`, which is easy to mistake for a pass.

## 8. Tests

Test conventions (Model Builder User's Guide, "Writing Model Tests"): a
directory with a `SUITEINFO` file is a suite; each `s-*.py` file is one
test, run in its own Simics process, so every file starts with a freshly
reset device.

`test/s-timer1-registers.py` uses `dev_util.Register_LE`, which performs
real little-endian bus accesses through the bank's `io_memory` interface
(Simics API reference, `dev_util`). In order, it checks:

| Check | Manual statement |
|---|---|
| `Load` reads 0 after reset | Table 3-1 |
| `Value` reads `0xFFFFFFFF` after reset | Table 3-1, §2.2.3 |
| `Load` reads back 100 after writing 100 | Table 3-1 (read/write), Preface |
| `Value` reads 100 straight after the `Load` write | §3.2.2 |
| Writing `0x1234` to `Value` logs a `spec-viol` and changes neither register | Table 3-1 (read-only), §3.2.2; DML §5.2.4.2 |

All five checks share one file because they form one sequence on one
device; separate files would cost a Simics start-up each and add nothing.
`stest` makes a test fail on any `spec-viol` log, so the expected one is
wrapped in `stest.expect_log_mgr(obj=bank, log_type='spec-viol',
regex='Timer1Value')`. That also checks the log is really emitted.

`test/s-load.py`, from lesson 0, still checks that the device can be
created.

## 9. Predictions and results

| Experiment | Prediction | Result |
|---|---|---|
| 1-byte read at `Base+0x04` on hardware | Probably the low byte on a little-endian system, but not guaranteed; maybe an error | The manual promises nothing; the device cannot see the size (Table A-1), so the bus bridge decides |
| `make sp804` with `is read_only` and no import | Fails: unknown template | `error: unknown template: 'read_only'` |
| Build with the import; read both attributes | Builds; `0x0` and `0xffffffff` | As predicted |
| Write 100 to `Load`, read `Load` and `Value` | Both 100 | `0x64`, `0x64` |
| Write `0x1234` to `Value` | Unchanged; `spec-viol` at log level 1, then level 2 | Unchanged; `[timer.bank.regs spec-viol] Write to read-only register regs.Timer1Value (value written = 0x1234, contents = 0x64).` Later writes logged at level 2 |
| Plain `val.write(0x1234)` in a test | The test fails because `stest` traps spec violations | `stest.TestFailure: Trap on spec-viol log` |

## 10. Mistakes and how they were found

- **Missing import.** `read_only` was used before `import "utility.dml";`.
  The learner predicted the failure; the compiler confirmed it.
- **`default()` without its argument.** The first override called
  `default();`. The compiler said `error: wrong number of method
  arguments`. DML §3.10.4 explains that `default` is a call to the
  overridden method, so it takes that method's arguments: `default(value)`.
- **Test runner run from the wrong directory.** Running it from the
  repository root printed `No tests`. Running it from `simics/` gave the
  real result.
- **Unwrapped spec violation in the test.** The first test run failed on
  the expected `spec-viol` log, as predicted; `stest.expect_log_mgr` made
  the expectation explicit.

## 11. Simplifications

- **Load write timing** (code comment above `Timer1Load`): a `Load` write
  sets `Value` immediately. Hardware shows the new value in `Value` at once
  too (§3.2.2), but loads the internal counter only at the next enabled
  `TIMCLK` edge (§3.2.1). The model has no internal counter yet; lesson 2
  decides how to treat it.

## 12. Remaining questions

- **Accesses that are not 32 bits wide (lesson 7).** The manual allows
  only word accesses, and the device cannot see the size (Table A-1). The
  model currently accepts narrow accesses as Simics's default handles them,
  as checked at the end of this lesson: a 1-byte read at `0x04` returns
  that byte of `Value`, a 1-byte read at `0x05` returns the next byte, and
  a 1-byte write at `0x01` changes only that byte of `Load` (and so of
  `Value`). They are reported only as `info` messages at log level 4. The
  learner's preference is to flag them; decide in lesson 7.
- **Next-edge timing of a `Load` write (lesson 2).** Once the counter runs,
  does the model need to delay the reload to the next timer clock edge, or
  can it stay immediate?

## 13. Self-check

1. What four defaults does the Preface "Register fields" set, and which two
   does `Timer1Value` override?
2. Table 3-1 gives `Timer1Control` a width of 8. What does a software read
   of `Base+0x08` return in bits 31:8, and what may software assume about
   them?
3. §3.2.1 and §3.2.2 seem to disagree about when a `Load` write takes
   effect. Why do they not, and which one does software observe?
4. Why can no software access reach a DML register unless the register is
   in a bank?
5. In the `Timer1Load` override, what does `default(value)` call, and why
   does `default();` fail to compile?
6. A test writes to a `read_only` register without `expect_log_mgr`. What
   does `test-runner` report, and why is that a useful default?

## 14. Progress

| Topic | Level shown in this session |
|---|---|
| Reading a register map: offset, type, width, reset value (Table 3-1) | Can explain |
| Default register rules (Preface, "Register fields") | Can explain |
| Two clock domains and the `Load`/`Value` timing (§3.2.1, §3.2.2) | Can explain |
| Write-only command registers (§3.2.4) | Encountered |
| APB bus signals and why only word accesses are allowed (Table A-1) | Encountered |
| DML bank and register with size, offset, `init_val` | Can implement independently |
| `read_only` template | Can implement independently |
| `write` template override with `default(value)` | Can explain; implemented with one correction (the `default` argument) |
| Simics tests with `stest`, `dev_util`, and `expect_log_mgr` | Can implement independently |
| Simics handling of narrow accesses | Encountered |

## 15. Next lesson

Lesson 2, *Counting in simulated time*: `Value` counts down at the timer
clock rate once `TimerEn` is set, and holds while disabled. It starts from
[`snapshots/lesson-01-end.dml`](../snapshots/lesson-01-end.dml); its
prompt is [`prompts/lesson-02-start.md`](../prompts/lesson-02-start.md).
