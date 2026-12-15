# SP804 dual timer: the module

This module is the device model the lessons build, one behavior at a time.
At the start of lesson 1 it is an empty device that builds and loads; by
the end of lesson 8 it models both timers of the Arm SP804 closely enough
for the Linux `timer-sp804` driver's expectations.

## Sources

| Source | Where | Used for | Licence |
|---|---|---|---|
| *ARM Dual-Timer Module (SP804) Technical Reference Manual*, ARM DDI 0271D, issue D (23 January 2004), revision r1p0 | PDF from Arm's documentation service: <https://documentation-service.arm.com/static/5e8e2102fd977155116a4aef> (checked 2026-12-12: serves issue D, r1p0, identical to the copy the maintainer supplied) | Register map, reset values, behavior. Cited as "DDI 0271D §x.y" | Arm documentation terms: cite, do not copy large passages |
| DML 1.4 reference manual and Simics documentation | Shipped with the public Simics release 2026.42 (Simics Base 7). After setup, run `./documentation` from `simics/` or start `./simics` and enter `help`. | Language and simulator reference | Intel licence: cite, do not copy |
| Linux `drivers/clocksource/timer-sp804.c` and `timer-sp.h` | <https://github.com/torvalds/linux/blob/master/drivers/clocksource/timer-sp804.c> | How a real driver programs the device (lesson 8) | GPL-2.0: read only |
| QEMU `hw/timer/arm_timer.c` | <https://gitlab.com/qemu-project/qemu/-/blob/master/hw/timer/arm_timer.c> | Another simulator's model of the same device, for comparison | GPL: read only |

The manual is not stored in this repository. Download your own copy from the address above.

## Build, test, run

Install Simics and set up the project once (see the top-level
[`README.md`](../../../README.md)). Then, from `simics/`:

```bash
source .venv/bin/activate
```

```bash
make sp804
```

```bash
./bin/test-runner modules/sp804/test
```

```bash
./simics --batch-mode modules/sp804/test/s-load.py -e quit
```

```bash
./simics
```

Inside an interactive session, load the module and create a device:

```text
simics> load-module sp804
simics> @SIM_create_object("sp804", "timer")
simics> quit
```

After rebuilding, quit Simics and start it again: a running session keeps
the module it loaded first.

## Files

| Path | What it is |
|---|---|
| `sp804.dml` | The model you edit during a lesson |
| `Makefile` | Module build file |
| `snapshots/` | `lesson-00-start.dml`, then `lesson-NN-end.dml` for each finished lesson. Lesson N starts from lesson N-1's end snapshot |
| `lessons/` | One chapter per lesson |
| `prompts/` | Lesson prompt templates, mode templates, and one start prompt per lesson |
| `test/` | Tests run by `./bin/test-runner` |

[Start a lesson on your own branch](../../../README.md#start-a-lesson)
from the preceding tag. The tagged model already matches the starting
snapshot. Use the [session prompt](../../../README.md#start-your-tutoring-session)
from `main` to load the current teaching materials. Compare the snapshot
with your model before resuming and preserve any work in progress.

## Lessons

Section numbers refer to ARM DDI 0271D.

| # | Lesson | Objective | Manual sections | Starts from | Expected tests | Status |
|---|---|---|---|---|---|---|
| 1 | Reading a specification | Read the register map; add timer 1's `Load` and `Value` registers with their reset values. Writing `Load` sets `Value` at once; `Value` is read-only | Preface "Register fields"; 1.1–1.3; 2.1; 2.2.3; 3.1 (Table 3-1); 3.2.1; 3.2.2 | `snapshots/lesson-00-start.dml` | Reset values (`Load` = 0, `Value` = `0xFFFFFFFF`); `Load` reads back what was written; `Value` equals `Load` after a write; writes to `Value` change nothing | Done: [chapter](lessons/lesson-01-reading-a-specification.md), `test/s-timer1-registers.py` |
| 2 | Counting in simulated time | `Value` counts down at the timer clock rate once `TimerEn` is set; disabling holds the value. Compare computing the value on read with updating it on every tick | 2.2.2; 2.2.4; 2.2.6 (free-running, 32-bit only); 2.2.8; 3.2.3 (`TimerEn`) | `snapshots/lesson-01-end.dml` | After N timer clock cycles `Value` dropped by N; no change while disabled; resumes from the held value; wraps from 0 to `0xFFFFFFFF` | Done: [chapter](lessons/lesson-02-counting-in-simulated-time.md), `test/s-timer1-counting.py` |
| 3 | Control and modes | All of `TimerXControl`: reset value `0x20`; free-running, periodic, and one-shot; 16- and 32-bit; prescale 1, 16, 256. Meet the manual's `TimerMode` contradiction | 2.2.5; 2.2.6; 2.2.8 (Table 2-1); 3.2.2 note; 3.2.3 (Table 3-2) | `snapshots/lesson-02-end.dml` | Control resets to `0x20`; periodic reloads from `Load`; one-shot halts at 0; 16-bit wraps to `0xFFFF` and keeps the high half; prescale stretches the period by 16 and 256 | Done: [chapter](lessons/lesson-03-control-and-modes.md), `test/s-timer1-size.py`, `s-timer1-prescale.py`, `s-timer1-exact-ticks.py`, `s-timer1-periodic.py`, `s-timer1-oneshot.py`, `s-timer1-timclk-slower.py`, `s-timer1-timclk-faster.py`, `s-timer1-reconfigure.py` |
| 4 | Interrupts | Raw and masked status, `IntEnable`, clearing by any write to `IntClr`, and a level interrupt output `TIMINT1` connected to a receiver. `Load` = 0 interrupts at once | 2.2.7 (Figures 2-8, 2-9); 2.2.8 note; 3.2.4–3.2.6; A.2 | `snapshots/lesson-03-end.dml` | RIS sets when the count reaches 0; MIS = RIS AND `IntEnable`; the signal is raised and lowered with MIS; `IntClr` clears it; masking hides MIS but not RIS | Done: [chapter](lessons/lesson-04-interrupts.md), `test/s-timer1-interrupt-registers.py`, `s-timer1-interrupt-signal.py`, `s-timer1-interrupt-timing.py`, `s-timer1-interrupt-reschedule.py`, `s-timer1-interrupt-snapshot.py`, `s-timer1-load-zero.py` |
| 5 | Reload semantics | `Load` restarts the count. `BGLoad` sets the value for the next and subsequent periodic reloads without restarting the count. Both read back the same value | 2.1; 2.2.6 (periodic); 3.2.1; 3.2.7 | `snapshots/lesson-04-end.dml` | `BGLoad` write leaves `Value` counting; the next two reloads use it; reading `Load` after a `BGLoad` write returns it; `Load` then `BGLoad` before a tick | Done: [chapter](lessons/lesson-05-reload-semantics.md), [`s-timer1-bgload.py`](test/s-timer1-bgload.py), [`s-timer1-bgload-interrupt.py`](test/s-timer1-bgload-interrupt.py), [`s-timer1-bgload-zero.py`](test/s-timer1-bgload-zero.py) |
| 6 | Two timers | Reuse timer 1 behavior for timer 2 and combine the masked outputs on `TIMINTC` | 1.2, Figure 2-1, 2.2.2, 2.2.4, 2.2.6, Table 3-1, 3.2.4–3.2.6, Table A-2 | `snapshots/lesson-05-end.dml` | Timer 2 reset, reload and interrupts, isolation, a shared clock rate change and combined interrupt transitions | Done — [chapter](lessons/lesson-06-two-timers.md), [`s-timer2-interrupt.py`](test/s-timer2-interrupt.py), [`s-timer2-registers.py`](test/s-timer2-registers.py), [`s-timers-isolation.py`](test/s-timers-isolation.py), [`s-timers-timclk.py`](test/s-timers-timclk.py), [`s-timers-timintc.py`](test/s-timers-timintc.py) |
| 7 | Identification and integration | Peripheral and PrimeCell ID registers; the integration test registers; mapping the device into a memory space; allowed access sizes and reserved addresses | Preface "Register fields"; 2.2.9; 3.2.8; 3.2.9; 4.1; 4.3 | `snapshots/lesson-06-end.dml` | ID registers read `0x04 0x18 0x14 0x00 0x0D 0xF0 0x05 0xB1`; integration mode drives the three outputs and returns control to the timers, mapped accesses reach the device, and non-word and reserved accesses behave as documented in the model | Done: [chapter](lessons/lesson-07-identification-and-integration.md), [`s-id-registers.py`](test/s-id-registers.py), [`s-memory-map.py`](test/s-memory-map.py), [`s-access-size.py`](test/s-access-size.py), [`s-integration-test.py`](test/s-integration-test.py) |
| 8 | Validating against software | Walk through what the Linux driver writes and reads, and check the model against that sequence | All of chapter 3; 2.2.6–2.2.8; Linux v7.3 `timer-sp804.c`, `timer-sp.h` and `drivers/amba/bus.c` | `snapshots/lesson-07-end.dml` | A test replays the driver's clocksource and clockevent setup (periodic and one-shot) and checks values and interrupts | Done: [chapter](lessons/lesson-08-validating-against-software.md), [`s-driver-probe.py`](test/s-driver-probe.py), [`s-driver-clocksource.py`](test/s-driver-clocksource.py), [`s-driver-clockevent-periodic.py`](test/s-driver-clockevent-periodic.py), [`s-driver-clockevent-oneshot.py`](test/s-driver-clockevent-oneshot.py), [`s-driver-load-before-size.py`](test/s-driver-load-before-size.py) |

## Known simplifications

Each lesson adds the simplifications it makes here, and in the code and
chapter.

| Since | Simplification | Manual | Revisit |
|---|---|---|---|
| Lesson 1 | A `Load` write sets `Value` at once and, in lesson 2, restarts counting from the write. Hardware also shows the new value at once, but loads the internal counter only at the next enabled `TIMCLK` edge | DDI 0271D §3.2.1, §3.2.2 | Kept in lesson 5: the first decrement and interrupt can come about one enabled edge earlier than on hardware; the manual does not specify the exact difference |
| Lesson 1 | Accesses narrower than 32 bits are not rejected: Simics's default bank handling reads or merges the bytes and logs only at level 4. The manual allows word accesses only | Preface "Register fields"; Table A-1 | Resolved in lesson 7: non-word accesses no longer reach registers; see below |
| Lesson 2 | The counter always runs in 32-bit free-running mode, although the hardware resets in 16-bit mode; only `TimerEn` in the Control register has an effect | DDI 0271D §2.2.6, Table 3-2 | Resolved in lesson 3 |
| Lesson 2 | `Value` is computed from `SIM_time`, a `double` whose precision degrades on long runs | Simics API Reference, `SIM_time` | Resolved in lesson 3: the model counts integer cycles; floating-point time lost a tick as early as cycle 249 |
| Lesson 3 | In 16-bit mode a `Load` write and a periodic reload supply all 32 bits of `Value`; only the low half counts (interpretation A of an ambiguous note) | DDI 0271D §3.2.2 note | Not planned |
| Lesson 3 | The prescaler's divided ticks stay aligned to cycle 0, across enables and `Load` writes; the manual does not say when the prescaler restarts | DDI 0271D §2.2.5 | Not planned |
| Lesson 3 | `TimerPre` = `11` divides by 256 and logs a specification violation | DDI 0271D Table 3-2 | Not planned |
| Lesson 3 | Periodic mode shows the reload on the tick that reaches 0, so the period is `Load` ticks; a zero held on entering periodic mode reloads one tick later | DDI 0271D §2.2.6, Table 2-1 | Kept in lesson 4: leaving a held zero is not an interrupt; the first interrupt comes `1 + Load` ticks after enabling. Lesson 8: the Linux clocksource (periodic, `Load` = `0xFFFFFFFF`) skips one count per wrap |
| Lesson 3 | `Load` = 0 holds zero in periodic mode, with no interrupt | DDI 0271D §2.2.8 note | Resolved in lesson 4: the write interrupts at once; see below |
| Lesson 3 | A halted one-shot keeps `TimerEn` set; only a `Load` write retriggers it | DDI 0271D §2.2.6, Table 3-2 | Not planned. Lesson 8: Linux rewrites Control after each `Load`, so it works either way |
| Lesson 3 | Changing mode, size or prescale while enabled preserves elapsed ticks and logs a specification violation. Hardware behavior is unpredictable. A `timclk_frequency` change preserves elapsed ticks for both running timers without this warning | DDI 0271D §3.2.3 caution, §2.2.2 | Not planned |
| Lesson 3 | The queue clock's frequency is assumed fixed; edge counts must fit in 64 bits | Simics API Reference, `cycle` interface | Not planned |
| Lesson 3 | Reserved bits of `Timer1Control` and `Timer2Control` are stored as written | DDI 0271D Table 3-2 | Kept in lesson 8: Linux writes only `0x00`, `0xC2`, `0xE2` and `0xA3`, never a reserved bit; the `TimerITCR` mask shows the fix |
| Lesson 3 | The `Timer1Value` and `Timer2Value` attributes store the base counts for checkpoints. Software reads compute the live counts | Simics checkpointing | Not planned |
| Lesson 4 | A `Load` write whose active count is 0 sets RIS during the write, also while the timer is disabled (interpretation: hardware loads the counter at the next enabled `TIMCLK` edge). `0x12340000` in 16-bit mode counts; a width change that exposes a zero does not | DDI 0271D §2.2.7, §2.2.8 note, §3.2.1 | Kept in lesson 5 with the immediate load. Lesson 8: Linux writes `Load` while Control = 0 selects 16 bits, so a load such as `0x10000` interrupts early in the model; hardware is unspecified |
| Lesson 4 | Periodic `Load` = 0 arrives at zero on every tick: after a clear, RIS sets again one tick later (interpretation) | DDI 0271D §2.2.8 note | Not planned |
| Lesson 4 | An interrupt is raised on the first queue cycle at or after the `TIMCLK` edge that reaches zero; a posted event is not moved if the queue clock's own frequency changes | DDI 0271D §2.2.7; Simics API Reference, `cycle` interface | Not planned |
| Lesson 4 | A disabled timer may have no Simics clock, for register-only tests; scheduling is skipped. No hardware counterpart | Model convenience | Not planned |
| Lesson 5 | `Load` and `BGLoad` share one stored value and the last write wins: `BGLoad` then `Load` in the same cycle counts from and reloads the `Load` value (interpretation) | DDI 0271D §3.2.1, §3.2.7 | Not planned |
| Lesson 5 | A `BGLoad` write of 0 does not interrupt at once; the countdown finishes and raises as usual (interpretation). Only a direct `Load` write of 0 raises immediately | DDI 0271D §2.2.6, §3.2.1 note | Not planned |
| Lesson 4 | Lesson 4 implemented only `TIMINT1`. Integration test registers cannot yet drive the outputs | DDI 0271D Table A-2, §4.3 | Lesson 6 added `TIMINT2` and `TIMINTC`. Resolved in lesson 7: `TimerITCR` and `TimerITOP` select the outputs |
| Lesson 6 | One `timclk_frequency` models shared TIMCLK. Both prescalers see the same enabled edges because the model omits the separate `TIMCLKEN1` and `TIMCLKEN2` inputs | DDI 0271D §§2.2.2, 2.2.4 | Revisit for independent clock gating |
| Lesson 6 | Restoring a pre-lesson-6 checkpoint with an interrupt already high does not recompute `TIMINTC`. Direct Simics attribute writes bypass output updates | DML §5.5.2, [checkpoint reasoning](lessons/lesson-06-two-timers.md#step-7-checkpoint-compatibility) | Test an asserted interrupt before adding migration support |
| Lesson 7 | Bits 31:8 of the identification registers read as zero; the manual leaves them undefined | DDI 0271D Tables 3-6 to 3-13 | Not planned |
| Lesson 7 | Non-word accesses (partial or spanning several registers) do not reach registers. The real device cannot tell them from word accesses | DDI 0271D Preface "Register fields"; Table A-1; DML §4.13 | Not planned |
| Lesson 7 | Reserved and non-word accesses complete: reads return 0, writes are ignored, and the bank logs a spec-viol. The manual calls the result unpredictable; the APB interface has no error signal | DDI 0271D Preface "Register fields"; Table A-1 | Not planned |
| Lesson 7 | Inquiry (debugger) accesses keep the DML defaults: a reserved inquiry read throws, a narrow one still returns register bytes | DML §4.13 | Open question |
| Lesson 7 | Reserved bits of `TimerITCR` and `TimerITOP` are dropped on write and read as zero, without a log. `TimerITOP` reads return 0 with a spec-viol | DDI 0271D Tables 4-1, 4-2 | Not planned |
| Lesson 8 | Writes to the read-only `Value` registers are ignored with a spec-viol. Linux writes `0xFFFFFFFF` to its clocksource `Value` once, just after the same `Load` write | DDI 0271D Table 3-1 | Not planned |
