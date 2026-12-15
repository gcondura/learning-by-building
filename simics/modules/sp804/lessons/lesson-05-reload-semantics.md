# Lesson 5: Reload semantics

Source of hardware behavior: *ARM Dual-Timer Module (SP804) Technical
Reference Manual*, ARM DDI 0271D (cited as "DDI 0271D"). Language and
simulator references: the DML 1.4 reference manual and the Simics
documentation shipped with Simics Base 7 (cited as "DML §x.y"). No
open-source code was read in this lesson.

## 1. Objective

Timer 1 now has two ways to set its reload value. At the start of the
lesson only `Timer1Load` (`0x00`) existed, and every write restarted the
count. Now:

- `Timer1BGLoad` (`0x18`) sets the value used at the next periodic reload
  without touching the running countdown;
- `Timer1Load` and `Timer1BGLoad` always read back the same value;
- a `Load` write followed by a `BGLoad` write in the same cycle gives a
  countdown from the `Load` value and later periods from the `BGLoad`
  value;
- the zero-arrival event stays correct after a `BGLoad` write, including
  when the timer holds zero and its next arrival depends on the reload
  value;
- a `BGLoad` write of 0 does not interrupt at once.

The model's code changed by one register of about fifteen lines. The
work of the lesson was deciding what that register must do to a model
that computes `Value` on read.

## 2. The hardware

In periodic mode the counter counts down to zero, sets raw interrupt
status (RIS), reloads from `TimerXLoad`, and starts again (DDI 0271D,
§§2.2.6–2.2.8). Masked interrupt status (MIS) reflects RIS when interrupts
are enabled and reads zero otherwise (§§3.2.5–3.2.6). A direct write sets
both the starting count and the reload value. They can later differ.

The SP804 gives software two addresses for that one value:

- **A direct `TimerXLoad` write restarts the count.** §3.2.1 says the
  current count takes the new value at the next rising edge of `TIMCLK`
  enabled by `TIMCLKENX`. `TIMCLK` is the timer's input clock; `TIMCLKENX`
  is that timer's clock enable, and an *enabled* edge is a rising edge on
  which it is high (§2.1). §3.2.2 adds that `Value` shows the new value
  straight away, before that edge.
- **A `TimerXBGLoad` write changes only future reloads.** §3.2.7 calls it
  "an alternative method of accessing the TimerXLoad Register"; the only
  difference is that the counter does not restart. §2.2.6 describes the
  effect while the timer runs: `TimerXLoad` takes the new value, the
  counter keeps decrementing to zero, and from then on every reload uses
  the new value. "BG" stands for background.
- **Both read back the same value.** §3.2.7: a read of `TimerXBGLoad`
  returns what `TimerXLoad` returns. Timer 1's `BGLoad` is at `Base+0x18`
  and resets to 0 (Table 3-1).
- **Writing both before one enabled edge** (§3.2.1, pp. 3-4 and 3-5): on
  that edge the `TimerXLoad` value replaces the count; afterwards every
  reload uses the `TimerXBGLoad` value, and `TimerXLoad` reads back the
  `TimerXBGLoad` value. "The value read from TimerXLoad is always the value
  that takes effect for Periodic mode after the next time the counter
  reaches zero."

The use case is a driver that wants to change a periodic tick rate
without disturbing the tick in progress: writing `Load` would cut the
current period short, writing `BGLoad` lets it finish.

Two statements in the manual pull in different directions for a
`BGLoad` write of 0. §2.2.6 says the counter carries on to zero and only
then reloads. The note in §3.2.1 says an interrupt is generated at once
if `TimerXLoad` "is set to 0", and §3.2.1 also says a `BGLoad` write
sets `TimerXLoad`. Section 5 records the choice.

The “Periodic mode” paragraph in §2.2.6 selects periodic mode with
`TimerMode` = 0, which contradicts Table 3-2. The model has followed
Table 3-2 since lesson 3.

## 3. New terms

- **Background load (`TimerXBGLoad`):** a write path to the reload value
  that leaves the running countdown alone (§3.2.7).
- **Enabled `TIMCLK` edge:** a rising edge of the timer clock on which
  the timer's clock enable `TIMCLKENX` is high. The model treats every
  `TIMCLK` edge as enabled.
- **Restart versus next period:** a restart replaces the count now; a
  next-period change only affects what happens when the count next
  reaches zero.
- **Shared storage, two write paths:** one stored value reachable at two
  addresses whose writes have different side effects.
- **Pseudo-register (informal):** a DML register with no state of its
  own and no checkpointed attribute, whose value comes from elsewhere.
  Here it is built from `configuration = "none"` and a `get()` override.
- **Mutation check:** deliberately breaking the model to confirm a test
  fails, and fails for the expected reason.

## 4. Mental model

The model stores a reference point (a count and the cycle it was valid
at) and a reload value, and computes `Value` from them on every read. The
reload value applies to *every* reload after the reference point.

A `Load` write starts a new countdown. For a running timer, a `BGLoad`
write first computes the current count using the old reload value and
saves it with the current cycle. Only then does it change the reload
value. After either write, the model rechecks the schedule. While RIS
is set, no further zero-arrival event is needed.

## 5. Modeling decisions

### Why `BGLoad` must re-base

Before writing any code the learner predicted what happens if a `BGLoad`
write only stored the value. Take a periodic, 32-bit timer with
prescale 1, `Load` = 10, 25 ticks after enabling:

| | Formula | `Value` |
|---|---|---:|
| Before the write | 10 − ((25 − 10) mod 10) | 5 |
| After storing 100, no re-base | 100 − ((25 − 10) mod 100) | 85 |

The new period is applied backwards to reloads that already happened.
With a re-base, the reference count becomes 5 at tick 25. The periodic
branch of `timer1_current_value` gives 100 at tick 30 and every 100 ticks
after that.

The interrupt prediction assumes software cleared RIS after ticks 10
and 20. If the write only changed storage, the event already scheduled
for tick 30 would fire while `Value` read 80. Clearing RIS at tick 30
would then schedule tick 110 instead of 130. The actual value test
leaves RIS set from tick 10, so it checks the count without a queued
event at tick 30. Step 5 tests interrupt timing separately.

### Why `BGLoad` must reschedule

With five ticks remaining, changing the period preserves the next
deadline. There is an exception when the active count is zero. In the
model, a periodic timer holding a zero count reloads on the next
tick, so `timer1_ticks_to_zero` returns `1 + Load` (lesson 4). A `BGLoad`
write then moves the next arrival. The write calls `timer1_schedule()`
anyway, following the lesson 4 rule to reschedule after every state
change.

### Immediate load, kept

The lesson prompt asked whether to keep the immediate `Load` of lesson 1
or to load the counter at the next enabled `TIMCLK` edge. The learner
kept the immediate load:

- `Value` already shows the new value at once (§3.2.2), so a delayed load
  would show only in timing;
- the manual does not say whether the loading edge also decrements, or
  how it lines up with the prescaler (§2.2.5 leaves that open), so a
  delayed model would invent behavior;
- a pending load would need saved state and probably a second event.

The "both before one edge" case needs no pending state either: the
`Load` write sets the count and the reload value, and the `BGLoad` write,
zero ticks later, re-bases to that same count and replaces the reload
value.

### Reverse order: last write wins (interpretation)

§3.2.1 leaves the write order unstated. Under an order-free reading,
`BGLoad` = 20 then `Load` = 10 would
count from 10 and reload 20; the model counts from 10 and reloads 10.

An order-free implementation would need to remember a prior `BGLoad`
write until the next enabled edge. The manual leaves the implementation
open. §3.2.7 describes one stored value with two write paths,
and the §3.2.1 outcome follows from that if `BGLoad` is written last. The
model keeps the shared value: the last write wins, and a `Load` write
also loads the count. This was not checked against hardware or another
implementation.

### `BGLoad` = 0 does not interrupt at once (interpretation)

§2.2.6 is the passage written about `BGLoad`, and it says the current
countdown is unaffected. The §3.2.1 note sits in the section on direct
`Load` writes. The model therefore applies the immediate-zero rule only
to `Load`. A `BGLoad` write of 0 lets the countdown finish and raise as
usual; after that the timer holds zero and, with periodic `Load` = 0,
arrives at zero on every tick (the lesson 4 interpretation).

### One value, no second copy

By default, a DML register has a checkpointed attribute (DML §3.6.7.3).
Here `get()` returns `Timer1Load.val`, so even if the attribute were
present, reading it would return the shared value. An attribute write
would use the default setter and update the unused `BGLoad.val`.
Suppressing the attribute leaves only `Load` responsible for saving and
restoring the reload value.

### Alternatives considered

- **Delay the load to the next enabled edge.** Rejected above.
- **Store a separate `BGLoad` value and a pending flag** for the reverse
  order. Rejected as unsupported by the manual.
- **Keep `BGLoad` as an ordinary register mirroring `Load`.** Rejected:
  every `Load` write would need to update the copy, and both copies would
  be checkpointed.

## 6. The DML

The new register combines a configuration parameter with three register
templates. Earlier lessons already used `read` and `write`.

```dml
register Timer1BGLoad size 4 @ 0x18 is (read, write, get) {
    param configuration = "none";

    method get() -> (uint64) {
        return regs.Timer1Load.val;
    }

    method write(uint64 value) {
        if (timer1_enabled())
            timer1_rebase();
        regs.Timer1Load.val = value;
        timer1_schedule();
    }
}
```

- **`param configuration = "none"`** (DML §4.14, register objects; the
  values are defined under attribute objects in §4.4): suppresses
  the attribute Simics would otherwise create for the register, so the
  register is not checkpointed. `"pseudo"` would keep the attribute but
  not save it.
- **`get` template and `get()` override** (DML §4.16.3): the side-effect
  free read used for checkpointing and inspection. Here it returns
  `Load`'s value.
- **`read` template without an override** (DML §4.16.9): the default
  `read()` "retrieve[s] the value using the get method", so a bus read of
  `0x18` returns `Load` through `get()`.
- **`write` template with an override** (DML §4.16.10, used since
  lesson 1): the only method with side effects.

The model re-bases only while the timer is enabled. A disabled timer
already holds its count in `Timer1Value.val`. Register-only tests can
therefore use the device without a clock.

The comment above `Timer1Load` was rewritten to state the kept
simplification precisely (section 11).

## 7. Running it

From `simics/`, with the virtual environment active:

```bash
source .venv/bin/activate
make sp804
./bin/test-runner modules/sp804/test
```

With the first `BGLoad` test written and `0x18` not yet mapped, the run
failed on the first `bgload.write(100)` with a trapped `spec-viol` log:

```text
4 byte write access at offset 0x18 in regs
outside registers or misaligned access
```

At the end of the lesson the test run prints:

```text
Ran 20 tests in 1 suites in ... seconds.
All tests completed successfully.
```

## 8. Tests

`interrupt_fixture.py` gained a `bgload` register handle in `Timer`.

| Test | What it checks | Manual |
|---|---|---|
| `s-timer1-bgload.py` | Periodic 32-bit, `Load` 10, `BGLoad` 100 at tick 25: `Value` stays 5; `Load` and `BGLoad` read 100; `Value` 4, 1, 100, 99, 1, 100 at ticks 26, 29, 30, 31, 129, 130. Then `Load` 10 and `BGLoad` 20 in one cycle: `Value` 10, both read 20; `Value` 9, 1, 20, 19, 1, 20 at offsets 1, 9, 10, 11, 29, 30. Then `BGLoad` 20 and `Load` 10 in one cycle (model choice): `Value` 10, both read 10, reload to 10 | §§2.2.6, 3.2.1, 3.2.7 |
| `s-timer1-bgload-interrupt.py` | Two timers from cycle 0, `Load` 5. `BGLoad` 10 at cycle 3 keeps one pending event; raises at 5 and, after a clear, at 15. A timer holding zero (`Load` 0 while disabled, cleared, re-enabled at 3) with `BGLoad` 7 written at 3 raises at 11, not 4 | §§2.2.6–2.2.8, 3.2.1, 3.2.7 |
| `s-timer1-bgload-zero.py` | Model choice: `BGLoad` 0 at cycle 3 raises nothing; the raise stays at 5; after a clear the held zero raises again at 6 | §§2.2.6, 2.2.8, 3.2.1 |

The seventeen tests from lessons 1 to 4 pass unchanged.

## 9. Predictions and results

Reading the manual (step 1):

| Question | Prediction | Result |
|---|---|---|
| `BGLoad` 100 stored without re-base, tick 25: `Value` | 85; should be 5 | Predicted from the formula. The tutor reported 85 with re-basing removed. The working model read 5 |
| Already posted event if earlier interrupts were cleared and the write only stores 100 | Still fires at tick 30, while `Value` reads 80 | Not run. Clearing at tick 30 would schedule tick 110 |
| What the write must do | Re-base, then store | Implemented |
| Load then `BGLoad` in one cycle | Needs no pending state under immediate load | Confirmed in step 4 |

Building and testing:

| Step | Prediction | Result |
|---|---|---|
| 1: new test, `0x18` unmapped | Fails on the first `BGLoad` write with an access error | As predicted: trapped `spec-viol`, 17 passed, 1 failed |
| 2: add `Timer1BGLoad` | All 18 pass | As predicted |
| 2: without the re-base | First failure: `Value` 85 instead of 5 | Tutor reported this failure. No separate learner run |
| 2: without `configuration = "none"` | Suite passes; the attribute reads 100 through `get()` | The tutor agreed with the reasoning. The learner did not run this variant |
| 3: second reload | Passes unchanged; `Value` 1 at 129, 100 at 130; without re-base 80 at 130 | Passed with re-base. The prediction of 80 was not run |
| 4: `Load` 10 then `BGLoad` 20 | `Value` 10; reloads to 20 at +10 and +30; `Load` reads 20 | Passed |
| 4: reverse order | Model reloads 10; §3.2.1 read order-free says 20 | Recorded as a model choice and tested |
| 5: `BGLoad` 10 at cycle 3 | RIS 0, MIS 0, one event; raises at 5 and 15 | Passed |
| 5: held zero, `BGLoad` 7 at cycle 3 | Raise at 11 (reload at 4, then seven ticks); 4 without the reschedule | Passed; the second half was confirmed by the mutation check below |
| 6: `BGLoad` 0 at cycle 3 | RIS stays 0; raise at 5; after a clear, again at 6 | Passed |

Mutation check: with `timer1_schedule()` removed from `Timer1BGLoad.write`,
exactly one of 19 tests failed. The receiver recorded a raise at cycle 4,
and `held.expect_raise(11)` failed at cycle 10 because RIS was 1. The
call was restored and the suite passed.

## 10. Mistakes and how they were found

- **The unmapped register, on purpose.** The first test ran before the
  register existed, to see how Simics reports it: a `spec-viol` log that
  the test harness turns into a failure.
- **The reverse order looked like a mismatch.** The learner read §3.2.1
  as order-free and found that the model disagrees for `BGLoad` then
  `Load`. Comparing it with §3.2.7 turned it into an explicit
  interpretation with its own test, not a model change.
- **A missing reschedule can hide behind a correct event count.** The
  queue held one event both before and after the background write.
  Recording the raise cycle exposed the stale deadline in the mutation
  check (§9).

## 11. Simplifications

- **Immediate `Load`, kept** (comment above `Timer1Load`). The model
  starts counting at the next divided tick after the write. Hardware
  loads the count at the next enabled `TIMCLK` edge (§3.2.1), so the
  model's first decrement and interrupt can come about one enabled edge
  earlier. The manual does not specify the exact difference. This closes
  the question carried since lesson 1.
- **Last write wins** (interpretation; tested in `s-timer1-bgload.py`).
  `BGLoad` then `Load` in the same cycle counts from and reloads the
  `Load` value (§§3.2.1, 3.2.7).
- **`BGLoad` = 0 does not interrupt at once** (interpretation; comment in
  `Timer1BGLoad.write`). Only a direct `Load` write of 0 raises
  immediately (§§2.2.6, 3.2.1).

## 12. Remaining questions

- **A width change while enabled** that exposes a zero is still tested
  only with the timer disabled (carried from lesson 4).
- **`BGLoad` outside periodic mode.** In free-running and one-shot modes
  a `BGLoad` write should only change the stored value. The model
  re-bases and stores, which should leave `Value` unchanged, but no test
  checks it.
- **`BGLoad` in 16-bit mode.** By the lesson 3 interpretation a reload
  supplies all 32 bits; a `BGLoad` reload should too. Not tested.
- **Narrow accesses to `BGLoad` (lesson 7).** DDI 0271D, Preface,
  “Register fields”, specifies word accesses unless stated otherwise.
  DML §4.13 (`partial`, enabled by default) says a partial write merges
  the incoming bits with the value from `get()` before calling `write()`.
  Here that means `Timer1Load.val`. Verify the device's handling of
  narrow accesses at `0x18` and enforce the documented access width.
- **Two timers (lesson 6).** The `timer1_*` methods, the event, the
  connect and now `BGLoad` need a second instance, and `TIMINTC` is the OR
  of the two outputs.

## 13. Self-check

1. Why does a `BGLoad` write need a re-base in a compute-on-read model,
   when a hardware counter would simply keep counting?
2. Periodic, `Load` = 10, enabled at tick 0; `BGLoad` = 100 at tick 25.
   What does `Value` read at ticks 29, 30 and 130?
3. In which state does a `BGLoad` write move the next zero arrival, and
   why?
4. `Load` = 10 and `BGLoad` = 20 in one cycle; then the same values in
   the opposite order. What does each give, and which part comes from the
   manual and which from the model?
5. What do `configuration = "none"` and the `get()` override each
   prevent?
6. Why does a `BGLoad` write of 0 not interrupt at once in this model,
   and what happens when the countdown ends?
7. What does a mutation check show that a passing test does not?

## 14. Progress

| Topic | Level | Evidence from this session |
|---|---|---|
| Restart versus changing the next period | Can explain | Derived 85 at tick 25 and 80 at tick 30 for a storage-only write |
| Re-basing before a reload change | Can explain | Identified the required order before receiving the register sketch and implemented it from that sketch |
| When a write moves the next zero arrival | Can explain | Identified held zero when prompted to examine `timer1_ticks_to_zero()` |
| `configuration = "none"`, `get()` and default `read()` | Can explain | Implemented from a sketch and traced the attribute read through `get()` |
| Predicting `Value` after mixed writes | Can explain | Predicted the current count, readback and reloads for both orders |
| Predicting RIS and the next raise | Can explain | Predicted the cycles in steps 5 and 6, including the held-zero case |
| Writing tests from supplied scenarios | Can implement independently | Wrote three tests using existing examples, supplied timings and fixture guidance. The tutor supplied the fixture line |
| Interpreting ambiguous write order | Can explain | Compared the two readings of the tutor's reverse-order example and tested the chosen interpretation |
| Mutation checks | Can explain | Performed the suggested mutation and traced the failure at cycle 10 to the raise at cycle 4 |
| Timing of the internal load | Can explain | Explained why the model keeps the immediate load |

## 15. Next lesson

Lesson 6, *Two timers*: model timer 2 by reusing timer 1's code, and add
the combined interrupt output `TIMINTC`. It starts from
[`snapshots/lesson-05-end.dml`](../snapshots/lesson-05-end.dml); its prompt
is [`prompts/lesson-06-start.md`](../prompts/lesson-06-start.md).
