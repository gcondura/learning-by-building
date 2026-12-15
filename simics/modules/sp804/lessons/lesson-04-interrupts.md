# Lesson 4: Interrupts

Source of hardware behavior: *ARM Dual-Timer Module (SP804) Technical
Reference Manual*, ARM DDI 0271D (cited as "DDI 0271D"). Language and
simulator references: the DML 1.4 reference manual and the Simics
documentation shipped with Simics Base 7 (cited as "DML §x.y", and "API"
for the API Reference Manual). No open-source code was read in this
lesson.

## 1. Objective

Timer 1 can now tell another device that the countdown expired, even if
software never reads the counter. At the start of the lesson
`IntEnable` was stored but unused, and nothing happened when the count
reached zero. Now:

- `Timer1RIS` (`0x10`) latches 1 when the active count arrives at zero;
- `Timer1MIS` (`0x14`) reads RIS AND `IntEnable`;
- any write to `Timer1IntClr` (`0x0C`) clears RIS;
- the output `TIMINT1` is a Simics signal whose level follows MIS, so a
  connected receiver sees one `signal_raise` and one `signal_lower` per
  interrupt;
- a `Load` write whose active count is 0 sets RIS at once;
- `Value` is still computed on read. One posted event, at the next zero
  arrival, is the model's first use of the Simics event queue.

## 2. The hardware

An interrupt is a signal that asks for attention. Timer 1 drives its
interrupt output, `TIMINT1`, high to make that request; it is active HIGH
and goes to the interrupt controller (DDI 0271D, §A.2, Table A-2). The
request stays high until software clears or masks it.

Figure 2-9 and §§3.2.4–3.2.6 explain the path from the counter to the
pin. When the active count reaches zero, raw interrupt status (RIS)
remembers the expiration. This kind of one-bit memory is called a latch.
Any write to `IntClr` clears it (§3.2.4); the value written is ignored.
Masked interrupt status (MIS) is the logical AND of RIS and `IntEnable`,
and it is "the same value which is passed to the interrupt output pin"
(§3.2.6). The output follows MIS, so enabling interrupts while RIS is set
raises the output during the control write. RIS and MIS use bit 0 only;
bits [31:1] are reserved (Tables 3-3 and 3-4).

**Which text to trust.** The first sentence of §2.2.7 says an interrupt
is generated "if IntEnable=1 and the counter reaches" zero. Figure 2-9
and §3.2.6 put the mask after RIS. The two agree once §2.2.7 is read as
describing what reaches the pin: RIS sets whether or not `IntEnable` is
set, and MIS and the pin depend on `IntEnable`. The model follows
Figure 2-9.

**When.** "Reaches zero" means `0x00000000` in 32-bit mode and
`0xXXXX0000` in 16-bit mode: the top half is ignored (§2.2.7). Assertion
is timed from an enabled `TIMCLK` edge. Clearing is not: a write to
`IntClr` deasserts the output immediately, in the bus clock domain,
without waiting for a timer edge (§2.2.7, Figure 2-8).

**When each mode arrives at zero** (§2.2.6), with `Load` = 5 and no
prescale. Each arrival sets RIS, but RIS changes from 0 to 1 only if
software cleared it since the previous arrival; otherwise the arrival
changes nothing. The scheduling in section 5 depends on that difference.

| Mode | Zero arrivals |
|---|---|
| Periodic | 5, 10, 15, … (the reload tick; lesson 3 shows the reload in place of 0) |
| One-shot | 5 only; the count then stays at 0 |
| Free-running, 16-bit | 5, then every 65 536 ticks: 65 541, 131 077, … |

**`Load` = 0.** A note in §2.2.8, repeated in §3.2.1, says the minimum
valid `Load` is 1 and that setting it to 0 generates an interrupt
immediately. §3.2.1 also says a direct `Load` write reaches the counter
at the next enabled `TIMCLK` edge. Read together, "immediately" most
plausibly means without counting down: the counter is loaded with 0 and
the usual zero detection fires.

## 3. New terms

- **Interrupt**: a signal from a device that asks the processor to stop
  and run a handler.
- **Interrupt controller**: the device that collects interrupt signals
  and presents them to the processor (Table A-2 names it as the
  destination of `TIMINTX`).
- **Assert, deassert**: drive a signal to its active level, or release
  it. **Active HIGH** means 1 is the active level.
- **Level interrupt**: the signal stays asserted until software removes
  the cause. An **edge interrupt** is a single pulse. `TIMINTX` is a level.
- **Latch**: a one-bit memory that an event sets and only an explicit
  action clears. RIS is a latch.
- **Raw, masked status**: raw records that the event happened; masked is
  raw AND the enable bit, and is what reaches the pin (§3.2.5, §3.2.6).
- **PCLK**: the bus clock that register accesses run on, separate from
  `TIMCLK` (§2.2.7).
- **Arrival at zero**: in this chapter, the moment the active count
  *becomes* 0, by a tick or by a `Load` write. Being at zero is not an
  arrival.
- **Connect** (DML): an attribute that holds a reference to another
  object, through which the device calls that object's interfaces
  (DML §3.6.9).
- **Interface**: a named set of functions an object implements for
  others to call (DML §3.6.9.1).
- **`signal` interface**: the Simics interface for a level wire, with two
  calls, `signal_raise` and `signal_lower`, which must alternate (API,
  `signal`).
- **Event queue**: a clock's ordered list of callbacks waiting for future
  cycles. Simulated time jumps from one event to the next.
- **Post, remove**: schedule an event a number of cycles ahead; cancel
  it (DML §4.18).
- **In-memory snapshot**: a saved copy of the simulation state kept in
  the running Simics process (`take-snapshot`, `restore-snapshot`).
- **`pyobj`**: the Python module shipped with Simics for defining Simics
  classes in Python; the tests use it for a signal receiver.

## 4. Mental model

```text
          arrival at 0                         IntEnable
 counter ─────────────► RIS (latch) ──AND──◄──────┘
                         ▲    │          └──► MIS ══ TIMINT1 ──► receiver
       any IntClr write ─┘    │                     (signal_raise / lower,
       clears it              │                      only on a change)
                              └─ read as Timer1RIS

Value : computed on read, as in lessons 2 and 3
RIS   : set by one posted event at the next arrival,
        or by a Load write whose active count is 0
```

One rule keeps the event correct: **after any state change, throw the
future away and compute it again from now.** `timer1_schedule()` removes
the event, then posts it again only if the timer is enabled, `TIMCLK`
runs (`timclk_frequency` > 0), RIS is clear, and an arrival is coming. So
at most one event is ever queued, and none while RIS is set.

## 5. Modeling decisions

A read can calculate the count at the present cycle. It cannot cause a
signal to change at a future cycle when nobody reads the device. A
Simics event schedules a callback on the clock for that cycle. The model
needs at most one pending expiration. While RIS is set, further
expirations leave the latch unchanged. Clearing RIS schedules the next
arrival from the current count, preserving the timer's original rhythm.

**Store RIS, compute MIS.** RIS is state: an event sets it and only
`IntClr` clears it, so it lives in `Timer1RIS.val` and is checkpointed
with the bank. MIS is derived from RIS and `IntEnable`; storing it too
would give two copies of one fact that a `Control` write could make
disagree. `timer1_masked()` computes it for both the register and the
pin.

**One update path for the pin.** `timer1_update_irq()` passes MIS to
`set_level`, which calls the receiver only when the level changes. Every
place that can change RIS or `IntEnable` calls it: the event, the `Load`
write, the `Control` write and the `IntClr` write.

### How many ticks remain?

Let `mask` select the active 16 or 32 bits and let `low = Value & mask`.
The counting modes come from DDI 0271D §2.2.6 and Table 3-2.

| Mode | Positive active count | Held zero |
|---|---|---|
| Free-running | `low` | `mask + 1` |
| One-shot | `low` | No arrival |
| Periodic | `low` | `1 + (Load & mask)` |

In [the model](../sp804.dml), `timer1_ticks_to_zero` returns `low` if
`low != 0` or one-shot mode is selected. That covers four cells because
a halted one-shot returns zero, the marker for no future arrival. Every
real delay is at least one tick.

A periodic timer entering the mode at zero takes one tick to reload.
With a reload of five, the first expiration is six ticks away: leaving
zero is not an arrival. The exception is a reload of zero. We interpret
the note in §2.2.8 to mean each such reload counts as an arrival. The
same expression gives one tick.

### Which queue cycle?

The prescaler divides the timer clock (TIMCLK) by a divisor `d`. Its
tick boundaries stay aligned to cycle zero (§2.2.5 and the
[lesson 3 model](lesson-03-control-and-modes.md)). If `K` divided ticks
have elapsed and `T` remain, the target timer edge is `N = (K + T) * d`.
For queue frequency `hz` and timer frequency `f`, the first qualifying
cycle is `ceil(N * hz / f)`. Rounding down could signal an expiration
before the timer reached zero. A stopped clock (`f = 0`) has no next edge.

The model splits out whole seconds before multiplying, as
`timclk_edges` does: `N / f` whole seconds give `(N / f) * hz` cycles,
and the remainder `(N % f) * hz` is divided by `f` and rounded up with a
comparison instead of adding `f - 1`. Edge indices and intermediate
products must fit in 64 unsigned bits, and the resulting cycle must fit
in `cycles_t`.

The delay is never 0. With `K = floor(E(now) / d)`, `E(now) < (K + 1) * d
<= N`, so `now` does not qualify and the posted delay is at least one
cycle.

### Cost: no event while RIS is set

Another expiration while RIS = 1 changes nothing software can see: the
SP804 keeps one pending bit, not a count of expirations. So
`timer1_schedule()` posts nothing while RIS is set, and `IntClr` calls it
after clearing. For periodic `Load` = 0 at 1 MHz this avoids a million
callbacks per simulated second while an interrupt is pending.

### `Load` = 0 and the active count

A `Load` write whose active count is 0 sets RIS during the write, then
`timer1_schedule()` sees RIS = 1 and posts nothing. In 16-bit mode
`Load = 0x12340000` therefore interrupts, which matches §2.2.7's
`0xXXXX0000`. A `Control` write that switches 32-bit to 16-bit mode while
`Value` = `0x00010000` does not: a `Load` write delivers a new count,
whereas changing the width only changes which bits are active.

### Alternatives considered

- **`after N cycles: method()`** (DML §3.20.11) instead of an event
  object. Rejected: the model needs a named event it can `remove()` and
  check with `posted()`.
- **`simple_time_event`**, with time in seconds. Rejected: lesson 3
  showed what a `double` does to an exact tick boundary.
- **Keep posting events while RIS is set.** Rejected: invisible to
  software and costly for `Load` = 0.
- **Literal reading of "set to 0"** (only `Load` = `0x00000000`).
  Rejected in favor of the active count, which agrees with §2.2.7.

## 6. The DML

Write-only and read-only registers (DML §5.2.4 `read_only`, §5.2.5
`write_only`). `write_only` logs a specification violation and returns 0
on a read. Overriding `write` without calling `default(value)` stores
nothing: for `IntClr` the write itself is the action.

```dml
register Timer1IntClr size 4 @ 0x0C is (write_only, write) {
    method write(uint64 value) {
        regs.Timer1RIS.val = 0;
        timer1_update_irq();
        timer1_schedule();
    }
}

register Timer1MIS size 4 @ 0x14 is (read_only, read) {
    method read() -> (uint64) {
        return timer1_masked();
    }
}
```

A connect with a signal interface (DML §3.6.9 *Connects*, §3.6.9.1
*Interfaces*, §5.5.2 `signal_connect`). The template declares
`interface signal`, keeps the level in the saved variable `signal.high`,
and provides `set_level`, which calls the receiver only on a change and
does nothing when no receiver is connected:

```dml
connect TIMINT1 is signal_connect {
    param documentation = "Timer 1 interrupt receiver.";
}

method timer1_update_irq() {
    TIMINT1.set_level(timer1_masked());
}
```

An event object (DML §3.6.11 *Events*, §4.17 *Event objects*, §4.18
*Event templates*). `simple_cycle_event` carries no data and counts in
cycles; `post(cycles)` schedules it relative to now, `remove()` cancels
every posted instance, and the template supplies checkpointing:

```dml
event timer1_zero is simple_cycle_event {
    method event() {
        regs.Timer1RIS.val = 1;
        timer1_update_irq();
        timer1_schedule();
    }
}
```

The scheduling method, called last in every state change:

```dml
method timer1_schedule() {
    if (!SIM_object_clock(dev.obj))
        return;
    timer1_zero.remove();
    if (!timer1_enabled() || regs.Timer1RIS.val != 0 || timclk_frequency.val == 0)
        return;

    local uint64 ticks = timer1_ticks_to_zero(timer1_current_value());
    if (ticks == 0)
        return;
    local cycles_t now = SIM_cycle_count(dev.obj);
    local uint64 divisor = timer1_divisor();
    local uint64 current = timclk_edges(now) / divisor;
    timer1_zero.post(timclk_cycle_of_edge((current + ticks) * divisor) - now);
}
```

**Order matters.** `timer1_schedule()` reads the final state, so each
caller runs it after its own changes: after `base_cycles` in the `Load`
write, at the end of the `Control` write, after `default(value)` in
`timclk_frequency.set` (and not during a checkpoint restore, which brings
back the posted event itself), after clearing RIS in `IntClr`, and after
setting RIS in `event()`.

## 7. Running it

From `simics/`, with the virtual environment active:

```bash
source .venv/bin/activate
make sp804
./bin/test-runner modules/sp804/test
```

At the end of the lesson the build ends with `CCLD    sp804.so` and the
test run prints:

```text
Ran 17 tests in 1 suites in ... seconds.
All tests completed successfully.
```

The tests use a receiver class defined in Python with `pyobj`; it is
created like any other object and connected through the `TIMINT1`
attribute:

```python
class signal_recorder(pyobj.ConfObject):
    def _initialize(self):
        super()._initialize()
        self.calls = []

    class signal(pyobj.Interface):
        def signal_raise(self):
            self._up.calls.append('raise')

        def signal_lower(self):
            self._up.calls.append('lower')
```

## 8. Tests

`interrupt_fixture.py` is a helper module, not a test: its name does not
start with `s-`, so the test runner does not run it. It defines a
recording receiver that timestamps each call with the clock's cycle
count, and a `Timer` helper that starts periodic, 32-bit, `Load` = 5 at
the current cycle.

| Test | What it checks | Manual |
|---|---|---|
| `s-timer1-interrupt-registers.py` | RIS and MIS reset to 0; with RIS forced to 1, MIS follows `IntEnable`; writes to RIS and MIS log `spec_viol` and change nothing; `IntClr` clears with 0 and with `0xFFFFFFFF`; a read of `IntClr` returns 0 and logs `spec_viol`. Creates the device with no receiver | §§3.2.4–3.2.6, Tables 3-3, 3-4 |
| `s-timer1-interrupt-signal.py` | `TIMINT1` follows MIS: forcing RIS through the attribute makes no call; `Control` and `IntClr` writes raise and lower only on a change; repeated writes do not raise twice | §3.2.6, Table A-2 |
| `s-timer1-interrupt-timing.py` | Exact raise cycles: periodic at 5 and, after a clear at 12, at 15; divide by 16 from cycle 15 at 80; 3 MHz `TIMCLK` at 82; stopping and restarting `TIMCLK` at 96; a cleared one-shot stays quiet; periodic from a held zero after one reload tick plus five; 16-bit free-running again 65 536 cycles later; masked expiry sets RIS with no call, and enabling raises. `clock.time_queue` shows one event before each raise and none while RIS is set | §§2.2.5–2.2.7, Figure 2-8 |
| `s-timer1-interrupt-reschedule.py` | Four timers, each two ticks from zero at cycle 3: a `Load` write, a disable for 100 cycles, a prescale change and a switch to one-shot each move the next raise | §§2.2.5–2.2.7, 3.2.1, 3.2.3 |
| `s-timer1-interrupt-snapshot.py` | A snapshot at cycle 3 restores cycle 3, clear RIS and MIS, and one pending event; the replay raises at 5 again | §2.2.7 |
| `s-timer1-load-zero.py` | `Load` = 0 raises at once, also while disabled; a second zero write does not raise again; periodic `Load` = 0 raises again one tick after a clear; free-running 32-bit raises again after 2^32 ticks; `0x12340000` in 16-bit mode interrupts; a width change exposing a zero does not | §§2.2.7–2.2.8, 3.2.1 |

The eleven tests from lessons 1 to 3 pass unchanged.

The timing test checks both the receiver's timestamps and the timer's
entries in `clock.time_queue` (Simics Reference Manual, `clock` class). A
redundant callback while RIS is set could leave the receiver silent.
Counting queued events catches that error.

## 9. Predictions and results

Reading the manual (step 1, reasoned, then confirmed by the tests above):

| Question | Prediction | Result |
|---|---|---|
| Count reaches 0 with `IntEnable` = 0 | RIS 1, MIS 0, `TIMINT1` low; setting `IntEnable` later raises at once | As predicted (masked case in the timing test) |
| Zero arrivals, `Load` = 5 | Periodic 5, 10, 15; one-shot 5; 16-bit free-running 5, 65 541. RIS stays set until cleared | As predicted |
| One-shot, `IntClr` at tick 7 | RIS stays 0: being at zero is not an arrival | As predicted |
| `Load` = 0 | Immediately, also while disabled; "not the same as an expiration" | Kept the timing; the tutor argued from §3.2.1 that it is the same zero detection, reached by a write, and the learner adopted that |

Status registers (step 2):

| Operation | RIS | MIS | Result |
|---|---:|---:|---|
| Reset | 0 | 0 | As predicted |
| Force RIS to 1 | 1 | 1 | As predicted |
| `Control` = `0x00` | 1 | 0 | As predicted |
| `Control` = `0x20` | 1 | 1 | As predicted |
| `IntClr` write | 0 | 0 | As predicted |
| Read `IntClr` | returns 0, logs `spec_viol` | | As predicted |

Output signal (step 3):

| Operation | Predicted calls | Result |
|---|---|---|
| Create with `TIMINT1` unset | creation succeeds | As predicted |
| Force RIS to 1 | `[]` | As predicted |
| `Control` = `0x00` | `[]` | As predicted |
| `Control` = `0x20` | `raise` | As predicted |
| `IntClr`, twice | `raise, lower`, then no change | As predicted |

Event timing (step 4), 1 MHz clock and `TIMCLK` unless stated:

| Scenario | Predicted | Result |
|---|---:|---:|
| The 13 earlier tests | pass | pass |
| Periodic `Load` 5: RIS at cycle 4, raise | 0, cycle 5 | 0, cycle 5 |
| Clear at tick 12, next raise | 15 | 15 |
| Divide by 16, enabled at 15 | 80 | 80 |
| 3 MHz `TIMCLK`, enabled at 80 | 82 | 82 |

Rescheduling (step 5), periodic `Load` 5 enabled at 0, change at cycle 3:

| Change | Predicted raise | Result |
|---|---:|---:|
| `Load` = 10 | 13 | 13 |
| Disabled for 100 cycles | 105 | 105 |
| Divide by 16 | 32 | 32 |
| Switch to one-shot | 5 | 5 |
| Snapshot at 3, restore | 5, with cycle 3, RIS and MIS clear, one event | As predicted |

`Load` = 0 (step 6):

| Scenario | Predicted | Result |
|---|---|---|
| Disabled, write at cycle 10 | raise at 10, RIS 1, no event | As predicted |
| Periodic, clear at 12 | raise 10, lower 12, raise 13 | As predicted |
| Free-running 32-bit, then clear | next raise 4 294 967 296 cycles later | As predicted |
| Zero again while RIS = 1 | no call | As predicted |
| 16-bit `0x12340000` | RIS 1 | As predicted |
| Width change exposing a zero | no interrupt | As predicted |
| The 16 earlier tests | pass | pass |

A checkpoint written to disk at cycle 3 and read in a new Simics process
also restored cycle 3, RIS 0 and one queued event, and RIS set at cycle 5.
This was a one-off check run by the tutor, not a test in the suite.

## 10. Mistakes and how they were found

- **`Load` = 0 as a separate mechanism.** The first reading treated it
  as a special case unrelated to counting. §3.2.1 says a `Load` write
  reaches the counter on a `TIMCLK` edge, the same edge that times the
  interrupt, so the model treats it as the zero detector reached by a
  write. That also settled the 16-bit and width-change cases.
- **Results from a checkout the session could not see.** The step 2
  results were first reported from the learner's own clone while the
  session's checkout was still at the lesson 3 tag. From then on each
  step was pushed, fetched, fast-forwarded and verified by commit hash
  before the build and the suite were run in the session.
- **An unchecked claim left to a test.** The tutor believed a `connect`
  is optional by default but had not checked DML §3.6.9; the register
  test, which creates the device without a receiver, showed creation
  succeeds.
- No pushed step failed its build or its tests in the session. Any
  failures before pushing were not reported.

## 11. Simplifications

These match the comments in `sp804.dml` and the table in the module
README. Interpretations are choices where the manual is ambiguous;
simplifications knowingly differ from it.

- **`Load` = 0 interrupts on the write, even while disabled**
  (interpretation; comment in `Timer1Load.write`). §3.2.1 loads the
  counter on the next enabled `TIMCLK` edge, and the manual does not say
  whether that happens with `TimerEn` = 0. The model already shows a
  `Load` write in `Value` at once (lesson 1), so the interrupt follows it.
- **The active count decides** (interpretation; same comment): a `Load`
  value whose active bits are 0 interrupts, as §2.2.7's `0xXXXX0000`
  suggests; a width change that exposes a zero does not.
- **Periodic `Load` = 0 arrives on every tick** (interpretation of the
  §2.2.8 note; comment in `timer1_ticks_to_zero`). After a clear, RIS sets
  again one tick later.
- **Leaving a held zero is not an arrival** (interpretation; same
  comment): a periodic timer enabled at zero reloads after one tick and
  interrupts only when that countdown ends. This settles the lesson 3
  question about the held zero.
- **Assertion is rounded up to a queue cycle.** When `TIMCLK` is faster
  than the queue clock or not a divisor of it, the raise happens on the
  first queue cycle at or after the timer edge; Simics cannot represent a
  time between cycles.
- **The `SIM_object_clock` guard** in `timer1_schedule` lets
  register-only tests create a disabled timer without a Simics clock. It
  has no hardware counterpart.
- **Fixed queue clock rate** (extended from lesson 3): a posted event is
  not moved if the queue clock's own frequency changes.
- **Live control changes keep the count** (lesson 3 choice, §3.2.3
  caution); the event follows the preserved count.
- **Only `TIMINT1` exists.** `TIMINT2` and the combined `TIMINTC` come
  with timer 2 in lesson 6; the integration test registers that drive the
  outputs directly (§4.3) come in lesson 7.

## 12. Remaining questions

- **`BGLoad` (lesson 5).** A `BGLoad` write changes `Load` without
  restarting the count (§3.2.7). The periodic formula applies the current
  `Load` to every reload since the reference point. Does a re-base at the
  `BGLoad` write keep past periods right, and does the posted event need
  to move?
- **The delayed `Load` (lesson 5).** On hardware a `Load` write reaches
  the counter on the next enabled `TIMCLK` edge (§3.2.1), and writes to
  both `Load` and `BGLoad` before that edge combine. Modeling that moves
  the `Load` = 0 interrupt to that edge too.
- **Does `BGLoad` = 0 interrupt?** The §2.2.8 note speaks of `TimerXLoad`
  being set to 0, and a `BGLoad` write also sets `Load`.
- **A width change while enabled** that exposes a zero is tested only with
  the timer disabled. The rule predicts no interrupt and a next arrival
  after `mask + 1` ticks in free-running mode.
- **Two timers (lesson 6).** `timer1_*` methods, the event and the
  connect will need a second instance, and `TIMINTC` is the OR of two
  outputs.
- **Accesses that are not 32 bits wide** (lesson 7), carried over from
  lesson 1.

## 13. Self-check

1. Why does reading `Value` on demand work for the count but not for
   RIS?
2. With `IntEnable` = 0 the count reaches 0, then software sets
   `IntEnable`. What do RIS, MIS and `TIMINT1` do, and which part of the
   manual says so?
3. Why is RIS stored and MIS computed?
4. Periodic, `Load` = 5, divide by 16, enabled at cycle 15 on a 1 MHz
   clock and `TIMCLK`: at which cycle does `TIMINT1` rise, and why not at
   95?
5. Why does the inverse of `timclk_edges` round up, and why is the posted
   delay never 0?
6. Why may the model stop posting events while RIS is set, and which
   register write must then post again?
7. What does a snapshot restore bring back that the Python recorder's
   list does not?

## 14. Progress

| Topic | Level shown in this session |
|---|---|
| Raw versus masked status, a level interrupt, clearing through a separate register | Can explain: predicted every case before reading code |
| `read_only`, `write_only` and a `write` override that stores nothing | Implemented from a sketch |
| `connect`, `signal_connect` and `set_level`; why `signal.high` is saved | Implemented from a sketch; can explain, checked against the template source |
| A Python receiver with `pyobj` | Used from a given snippet; extended it with timestamps and a shared fixture independently |
| The inverse edge formula and the ticks-to-zero table | Can derive independently |
| The zero-arrival event | Implemented with design guidance: the tutor gave the scheduler pseudocode, raised the RIS optimization and listed the callers and their order; the learner wrote the DML |
| Rescheduling on every state change | Implemented and tested with guidance |
| Events across snapshots and checkpoints | Can explain |
| Predicting RIS, MIS and `TIMINT1` timing in any mode | Shown: every prediction in steps 2 to 6 matched |
| Asserting on simulator state (`clock.time_queue`) to catch invisible work | Can implement independently |
| DML `after` statements | Encountered; read and set aside |

## 15. Next lesson

Lesson 5, *Reload semantics*: a `Load` write restarts the count; a
`BGLoad` write changes only the next period; both read back the same
value. It starts from
[`snapshots/lesson-04-end.dml`](../snapshots/lesson-04-end.dml); its prompt
is [`prompts/lesson-05-start.md`](../prompts/lesson-05-start.md).
