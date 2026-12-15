# Lesson 4: Interrupts

## Objective

Timer 1 can now tell another device that the countdown expired even if
software never reads the counter.

## The hardware

An interrupt is a signal that asks for attention. Timer 1 drives its
interrupt output, `TIMINT1`, high to make that request (ARM DDI 0271D,
Table A-2). The request stays high until software clears or masks it.

Figure 2-9 and §§3.2.4–3.2.6 explain the path from the counter to the pin.
When the active count reaches zero, raw interrupt status (RIS) remembers
the expiration. This kind of one-bit memory is called a latch. Any write
to `IntClr` clears it. Masked interrupt status (MIS) is the logical AND of
RIS and `IntEnable`. The output follows MIS, so enabling interrupts while
RIS is set raises the output during the control write.

## Modeling decisions

A read can calculate the count at the present cycle. It cannot cause a
signal to change at a future cycle when nobody reads the device. A Simics
event schedules a callback on the clock for that cycle. The model needs
at most one pending expiration. While RIS is set, further expirations
leave the latch unchanged. Clearing RIS schedules the next arrival from
the current count, preserving the timer's original rhythm.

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
With a reload of five, the first expiration is six ticks away. The
exception is a reload of zero. We interpret the note in §2.2.8 to mean
each such reload counts as an arrival. The same expression gives one tick.

### Which queue cycle?

The prescaler divides the timer clock (TIMCLK) by a divisor `d`. Its
tick boundaries stay aligned to cycle zero (§2.2.5 and the
[lesson 3 model](lesson-03-control-and-modes.md)). If `K` divided ticks
have elapsed and `T` remain, the target timer edge is `N = (K + T) * d`.
For queue frequency `hz` and timer frequency `f`, the first qualifying
cycle is `ceil(N * hz / f)`. Rounding down could signal an expiration
before the timer reached zero. A stopped clock (`f = 0`) has no next edge.

The model splits out whole seconds before multiplying. Edge indices and
intermediate products must fit in 64 unsigned bits, and the resulting
cycle must fit in `cycles_t`.

## Tests and results

The [timing test](../test/s-timer1-interrupt-timing.py) checks both the
receiver's timestamps and the timer's entries in `clock.time_queue`
(Simics Reference Manual, `clock` class). A redundant callback while RIS
is set could leave the receiver silent. Counting queued events catches
that error. With a period of five, the callback at cycle 5 leaves no
event queued. Clearing at cycle 12 schedules the next raise at 15.

The [rescheduling test](../test/s-timer1-interrupt-reschedule.py) starts
four timers together. Each has two ticks left at cycle 3. All four
predictions matched the measured output transitions.

| Change at cycle 3 | Next raise | Reason |
|---|---:|---|
| Write Load = 10 | 13 | A fresh countdown starts at 3. |
| Disable for 100 cycles | 105 | No event remains while disabled. Two ticks remain at 103. |
| Divide by 16 | 32 | The next two ticks fall at 16 and 32. |
| Switch to one-shot | 5 | The count expires once. Clearing leaves the queue empty. |

The [snapshot test](../test/s-timer1-interrupt-snapshot.py) saves the
simulation at cycle 3 and observes the raise at 5. Restoring brings back
cycle 3, clear RIS and MIS, and exactly one pending event. The Python
recorder's history survives the restore, so we clear that history before
checking the second raise at cycle 5. This exercises an in-memory snapshot.

## Simplifications

The `SIM_object_clock` guard in `timer1_schedule` lets register-only tests
create a disabled timer without a Simics clock. It has no hardware
counterpart. The model also keeps lesson 3's choice to preserve the count
across live control changes, which §3.2.3 cautions are unpredictable on
the hardware.
