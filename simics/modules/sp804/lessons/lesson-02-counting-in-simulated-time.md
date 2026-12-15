# Lesson 2: Counting in simulated time

Source of hardware behavior: *ARM Dual-Timer Module (SP804) Technical
Reference Manual*, ARM DDI 0271D (cited as "DDI 0271D"). Language and
simulator references: the DML 1.4 reference manual and the Simics
documentation shipped with Simics Base 7 (cited as "DML §x.y", "MBUG" for
the Model Builder User's Guide, and "API" for the API Reference Manual).

## 1. Objective

At the start of the lesson, `Timer1Value` changed only when software wrote
`Timer1Load`. Now timer 1 counts:

- `Timer1Control` at offset `0x08` exists, resets to `0x20`, and its
  `TimerEn` bit (bit 7) starts and stops the counter;
- while `TimerEn` is set, `Value` drops by one on every timer clock edge;
- while `TimerEn` is clear, `Value` holds; setting it again continues from
  the held value;
- after 0 the count wraps to `0xFFFFFFFF` (32-bit free-running mode);
- writing `Load` while the timer runs restarts the count from the new
  value.

## 2. The hardware

Each of the two timers is a down-counter driven by its own timer clock,
`TIMCLK`, gated by an enable, `TIMCLKENX` (DDI 0271D §2.2.2, §2.2.4). The
counter changes only on a rising edge of `TIMCLK` where the enable is high.
The rate at which the counter actually decrements, after gating and the
prescaler, is what the manual calls the *effective timer clock rate*.
Register accesses run on the bus clock `PCLK`; the two clocks are
independent.

In free-running mode (§2.2.6) the counter decrements to 0 and then wraps to
its maximum value and keeps counting. Clearing `TimerEn` stops it where it
is; setting `TimerEn` again continues from that value. The top of §2.2.6
also gives the reset state: free-running, 16-bit, prescale 1, timer
disabled, which matches the reset value `0x20` of `TimerXControl` in
Table 3-1 and Table 3-2.

§2.2.8 gives the programming sequence: write the interval to `Load`, then
set the mode bits and `TimerEn` in `Control`. `TimerEn` is bit 7 of
`Timer1Control` (§3.2.3, Table 3-2); the other bits (mode, size, prescale,
interrupt enable) are lesson 3 and lesson 4 material.

## 3. New terms

- **Simulated time**: the time inside the simulation, advanced by Simics
  as it runs the model, unrelated to wall-clock time.
- **Clock object, queue**: an object that makes simulated time advance and
  holds an event queue. Processors and objects of class `clock` are clocks
  (MBUG §26.9.2).
- **`queue` attribute**: the attribute that assigns a clock to an object.
  Objects without one inherit their parent's clock (MBUG §34.5).
- **Time domain**: all objects that share the same queue (MBUG §26.9.2).
- **`SIM_time(obj)`**: the current simulated time at `obj`'s clock, in
  seconds, as a `double` (API, `SIM_time`).
- **Event**: a callback placed on a clock's queue to run after a delay in
  simulated time (DML §3.6.11, §4.17, §4.18).
- **`after` statement**: DML shorthand for posting a one-shot event that
  calls a method (DML §3.20.11).
- **Saved variable**: a DML variable that is automatically checkpointed
  (DML §3.12).
- **Attribute**: a named, typed value on a Simics object, readable and
  writable from scripts and saved in checkpoints (DML §3.6.8).
- **Effective timer clock rate**: the rate at which the counter decrements,
  after `TIMCLKENX` gating and the prescaler (DDI 0271D §2.2.4).
- **Free-running mode**: the counter wraps at 0 and keeps counting
  (DDI 0271D §2.2.6).

## 4. Mental model

```text
Value(now) = base_value - (edges(now) - edges(base_time))   (mod 2^32)
edges(t)   = floor(t * f)            f = timclk_frequency in Hz
```

The model never counts. It remembers where the count was and when, and
works out the current count from the clock whenever software asks. Every
state change (enable, disable, Load) moves that reference point.

## 5. Modeling decisions

- **Compute on read, not tick on every cycle.** Updating `Value` on every
  tick would post one event per timer clock cycle: a million events per
  simulated second at 1 MHz, mostly to keep a number current that
  software rarely reads. Computing `Value` from `SIM_time` on read costs
  nothing while time passes. Events become necessary only when something
  must happen at a specific moment, such as the interrupt at zero in
  lesson 4, and then one event at the zero crossing is enough.
- **State kept.** The base value is stored in `Timer1Value.val`, which
  software cannot write because the register is `read_only`. The base time
  is a saved variable `base_time`. Whether the timer runs is `TimerEn` in
  `Timer1Control.val`. All three are checkpointed.
- **Count clock edges, not elapsed time.** `ticks = floor(now·f) −
  floor(base·f)` counts the `TIMCLK` edges crossed since the reference
  point, so a disable or enable halfway through a cycle neither loses nor
  gains a partial tick. The cast to `uint64` truncates, which equals
  `floor` for non-negative times.
- **Disable captures, enable restarts the reference.** On a 1→0 change of
  `TimerEn` the current count is stored as the new base; on 0→1 `base_time`
  is set to now. Time spent disabled is never counted.
- **Load while running restarts the interval.** A `Load` write sets the
  base value and, if the timer is enabled, sets `base_time` to now.
  Otherwise ticks from before the write would be subtracted from the new
  value.
- **No `SIM_time` while disabled.** The register test creates the device
  without a clock. Because the model reads the clock only when `TimerEn` is
  set, those accesses still work.
- **`TIMCLK` frequency is an attribute.** `timclk_frequency` (default
  1 MHz) is a user-configurable `uint64_attr` (DML §3.6.8), separate from
  the frequency of the device's queue clock. In the tests both are 1 MHz.
- **`Timer1Control` stores the whole word.** It resets to `0x20` as Table
  3-1 says, and keeps every bit written, but only `TimerEn` has an effect.
- **The one-tick `Load` delay stays out.** §3.2.1 says the counter loads at
  the next enabled `TIMCLK` edge. The model starts counting from the write
  itself. This decision answered the open question from lesson 1.

## 6. The DML

A user-configurable attribute with a default (DML §3.6.8). The
`uint64_attr` template stores the value in `val` and initializes it from
`init_val`:

```dml
attribute timclk_frequency is uint64_attr {
    param documentation = "Effective TIMCLK frequency in Hz (ARM DDI 0271D,"
        + " §2.2.2). Set before enabling the timer.";
    param init_val = 1000000;
}
```

A saved variable: internal state that is checkpointed without being a
user-facing attribute (DML §3.12):

```dml
saved double base_time;
```

A custom read. Instantiating the `read` template lets a register override
`read()` (DML §4.16.9); `read_only` still rejects software writes:

```dml
register Timer1Value size 4 @ 0x04 is (read_only, read) {
    param init_val = 0xFFFFFFFF;

    method read() -> (uint64) {
        return timer1_current_value();
    }
}
```

Simulated time from DML. `SIM_time` is always available in DML; `dev.obj`
is the device's Simics object (API, `SIM_time`):

```dml
local uint64 ticks = cast(SIM_time(dev.obj) * f, uint64)
    - cast(base_time * f, uint64);
return (regs.Timer1Value.val - ticks) & 0xFFFFFFFF;
```

Acting on a bit change. The `write` override compares the old and new
`TimerEn` around `default(value)` (DML §4.16.10, §3.10.4):

```dml
method write(uint64 value) {
    local bool was_enabled = timer1_enabled();
    local bool enable = (value & TIMER_EN) != 0;
    if (was_enabled && !enable)
        regs.Timer1Value.val = timer1_current_value();
    default(value);
    if (!was_enabled && enable)
        base_time = SIM_time(dev.obj);
}
```

Read, but not used yet: event objects and their templates (DML §3.6.11,
§4.17, §4.18) and `after` statements (DML §3.20.11). They are the
alternative design, and lesson 4 needs them for the interrupt at zero.

## 7. Running it

From `simics/`, with the virtual environment active:

```bash
source .venv/bin/activate
make sp804
./bin/test-runner modules/sp804/test
```

The build ends with `CCLD    sp804.so`. Without the virtual environment
`make` fails with `ModuleNotFoundError: No module named 'ply'`. The test
run ends with:

```text
Ran 3 tests in 1 suites in ... seconds.
All tests completed successfully.
```

## 8. Tests

`test/s-timer1-counting.py` creates a `clock` object at 1 MHz, sets it as
the timer's `queue`, and advances time with `simics.SIM_continue(n)`,
which runs `n` cycles of that clock (here `n` µs). In order:

| Check | Manual statement |
|---|---|
| `Control` reads `0x20` after reset | Table 3-1, Table 3-2 |
| `Load` 100, 30 µs with `TimerEn` clear: `Value` stays 100 | §2.2.6 (disabled timer does not count) |
| Set `TimerEn`, 30 µs: `Value` is 70 | §2.2.4, §2.2.6 (one decrement per effective clock) |
| Clear `TimerEn`, 50 µs: `Value` stays 70 | §2.2.6 (disable holds) |
| Set `TimerEn`, 10 µs: `Value` is 60 | §2.2.6 (re-enable continues) |
| `Load` 100 while enabled, 10 µs: `Value` is 90 | §3.2.1, §3.2.2 |
| `Load` 10, enable, 11 µs: `Value` is `0xFFFFFFFF` | §2.2.6 (free-running wrap, 32-bit) |

`test/s-load.py` and `test/s-timer1-registers.py` from earlier lessons
still pass unchanged.

## 9. Predictions and results

| Experiment | Prediction | Result |
|---|---|---|
| 1 MHz, `Value` 100, enabled for 30 µs, 100 µs, 101 µs, 150 µs | 70, 0, `0xFFFFFFFF`, `0xFFFFFFCE` | Confirmed by reasoning; the 30 µs and wrap cases by test |
| Enable at 0, disable at 30, re-enable at 80, read at 90 µs | 60; the 50 µs disabled count for nothing | As predicted (test "resumed from the held count") |
| Add only `Timer1Control` and the new test, no counting logic | Reset and disabled checks pass; first enabled check fails, expected 70, got 100 | `Expected 70 = 0x46`, `Got 100 = 0x64` at "Value after 30 enabled cycles" |
| Why `Timer1Value.val` is safe as the base | Software cannot write it (`read_only`) | Confirmed |
| Why the clockless register test survives | Disabled accesses never call `SIM_time` | Confirmed: suite passes |
| Full implementation | All three tests pass | All tests completed successfully |

## 10. Mistakes and how they were found

- **Building without the virtual environment.** The first validation build
  failed with `No module named 'ply'`. `AGENTS.md` lists this; activating
  `.venv` fixed it.
- The learner's own steps built and passed on the first try in this
  session; no other mistakes were recorded.

## 11. Simplifications

These match the comments in `sp804.dml`.

- **32-bit only** (file header): the hardware resets in 16-bit mode
  (§2.2.6, Table 3-2 `TimerSize` = 0), but the model always counts in
  32 bits. Lesson 3.
- **Only `TimerEn` acts** (comment above `Timer1Control`): the register
  stores every bit, but mode, size, prescale and interrupt enable have no
  effect. Lessons 3 and 4.
- **Immediate `Load`** (comment above `Timer1Load`): counting restarts
  from the write, not from the next enabled `TIMCLK` edge (§3.2.1).
- **`SIM_time` precision** (comment in `timer1_current_value`): `SIM_time`
  is a `double`, and the API manual warns that its precision degrades
  over long runs. A picosecond-clock cycle count would avoid this.

## 12. Remaining questions

- **Changing `timclk_frequency` while enabled.** The edges already counted
  would be rescaled. The documentation says to set it before enabling;
  should the model capture the count when the frequency changes?
- **The `Timer1Value` attribute shows the base, not the live count.**
  Checkpoints stay consistent because `base_time` is saved too, but an
  inspector reading the attribute sees the stored base. Decide whether
  `get` should return the live count.
- **TIMCLK and the queue clock differ.** The tests run both at 1 MHz. A
  test with another `timclk_frequency` would show that they are
  independent.
- **Periodic and one-shot modes, 16-bit size, prescale** (lesson 3): do
  they fit the compute-on-read formula, and where does the formula need an
  event?
- **Accesses that are not 32 bits wide** (lesson 7), carried over from
  lesson 1.

## 13. Self-check

1. What is simulated time in Simics, and how does a device get it?
2. With `TIMCLK` at 1 MHz and `Value` 100, what does `Value` read after
   150 µs enabled, and why?
3. What three pieces of state does compute-on-read need, and where does
   this model keep each one?
4. Why would updating `Value` on every tick be expensive, and when does a
   timer model need an event anyway?
5. Why is the elapsed count `floor(now·f) − floor(base·f)` and not
   `floor((now − base)·f)`?
6. What would go wrong if a `Load` write while enabled did not reset
   `base_time`?

## 14. Progress

| Topic | Level shown in this session |
|---|---|
| Simulated time, clocks and the `queue` attribute | Can explain |
| Free-running countdown, hold and resume (§2.2.6) | Can explain; predicted values before running |
| Compute on read versus tick per cycle | Can explain |
| Edge counting for partial cycles | Can explain |
| Enable, hold, wrap and reload with compute-on-read | Can implement independently (from a sketch) |
| DML attribute with `uint64_attr` and `init_val` | Implemented once |
| DML saved variable | Implemented once |
| `read` template override | Implemented once |
| Simics tests with a `clock`, `queue` and `SIM_continue` | Can implement independently |
| DML events and `after` | Encountered |

## 15. Next lesson

Lesson 3, *Control and modes*: all of `TimerXControl`, with free-running,
periodic and one-shot modes, 16- and 32-bit sizes, and prescale 1, 16 and
256. It starts from
[`snapshots/lesson-02-end.dml`](../snapshots/lesson-02-end.dml); its prompt
is [`prompts/lesson-03-start.md`](../prompts/lesson-03-start.md).
