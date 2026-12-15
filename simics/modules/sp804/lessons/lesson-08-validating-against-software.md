# Lesson 8: Validating against software

Hardware references are to the [ARM Dual-Timer Module (SP804) Technical
Reference Manual](https://documentation-service.arm.com/static/5e8e2102fd977155116a4aef),
ARM DDI 0271D. Software references are to Linux v7.3 (tag `v7.3`, commit
`c03c1a14507dfaf8b856c2608f9ac216021fc222`):
`drivers/clocksource/timer-sp804.c`, `timer-sp.h`, `mmio.c`,
`timer-probe.c`, `drivers/of/platform.c` and `drivers/amba/bus.c`. That
code is GPL-2.0. We read it and describe its behavior in our own words;
none of it is copied here or in the tests. Experiments used Simics Base
7.113.0 (build 7214).

**How this session ran.** The learner asked the agent to finish the
lesson. The agent read the sources, wrote the predictions into the test
comments, wrote and ran the tests, and wrote this chapter. The learner did
not predict or implement anything in this session. Section 14 records
that.

## 1. Objective

Start with [lesson 7](lesson-07-identification-and-integration.md). The
model's behavior does not change in this lesson. What changes is how we
know it is right. Until now every test came from the manual. Now five
tests replay the register sequences of real software, the Linux
`timer-sp804` driver, through a memory space. They check `Value`, `RIS`,
`MIS` and the three interrupt outputs at each step. Each place where the
driver depends on a choice the model made, rather than on something
DDI 0271D guarantees, is listed in section 5.

## 2. The hardware, as the driver sees it

### Who touches the device, in what order

1. **Bus code reads the ID registers.** The device tree node for an SP804
   lists `"arm,sp804", "arm,primecell"`. Because of the second string, the
   generic platform code (`drivers/of/platform.c`,
   `of_platform_bus_create` and `of_amba_device_create`) creates an AMBA
   device for it. Unless the device tree gives `arm,primecell-periphid`,
   `amba_device_add` calls `amba_read_periphid` (`drivers/amba/bus.c`).
   That function makes eight 32-bit reads at the end of the region, at
   size − `0x20` and size − `0x10`. It keeps only bits 7:0 of each read and
   accepts the device if the PrimeCell ID is `0xB105F00D` (§§3.2.8–3.2.9).
   The timer driver itself never reads the ID registers. It finds the
   device by its `compatible` string (`TIMER_OF_DECLARE`, called from
   `timer_probe`), which runs early in boot, before the platform code.
2. **The timer driver disables both timers.** `sp804_of_init` writes
   Control = `0x00` to timer 1 and timer 2. Which timer gets which role
   depends on the device tree property `arm,sp804-has-irq`. If it is 2,
   timer 2 is the clockevent and timer 1 the clocksource. Otherwise timer 1
   is the clockevent and timer 2 the clocksource. Only the first interrupt
   in the node is used.
3. **Clockevent set-up.** `sp804_clockevents_init` computes
   reload = rate / `HZ`, rounded to the nearest integer, and writes
   Control = `0x00`. The minimum programmable delta is `0xF` ticks and the
   maximum `0xFFFFFFFF`.
4. **Clocksource set-up.** `sp804_clocksource_and_sched_clock_init` writes
   Control = `0x00`, then Load = `0xFFFFFFFF`, then Value = `0xFFFFFFFF`
   (a read-only register), then Control = `0xC2`.
   `clocksource_mmio_readl_down` and `sp804_read` read `Value`, invert it
   and keep 32 bits, which turns the down-counter into an up-counter. On
   32-bit Arm, the delay timer reads it the same way.
5. **Periodic ticks.** `sp804_set_periodic` writes Control = `0x00`, then
   Load = reload, then Control = `0xE2`.
6. **One-shot events.** `set_state_oneshot` is `sp804_shutdown`, which
   writes Control = `0x00`. Each `sp804_set_next_event(n)` then writes
   Load = n followed by Control = `0xA3`. Nothing disables the timer
   between events.
7. **Interrupt handler.** `sp804_timer_interrupt` writes 1 to `IntClr` and
   calls the kernel's event handler. It never reads `RIS` or `MIS`.

The driver never touches `BGLoad`, `RIS`, `MIS`, `TimerITCR` or
`TimerITOP`. The `ris`, `mis` and `bgload` fields of its `sp804_clkevt`
structure are never assigned for the Arm variant.

### Every Control value, bit by bit (Table 3-2)

| Value | 7 TimerEn | 6 TimerMode | 5 IntEnable | 4 reserved | 3:2 TimerPre | 1 TimerSize | 0 OneShot | Meaning |
|---|---|---|---|---|---|---|---|---|
| `0x00` | 0 | 0 free-running | 0 | 0 | 00 ÷1 | 0 16-bit | 0 | Stopped and masked. Also selects 16 bits |
| `0xC2` | 1 | 1 periodic | 0 | 0 | 00 ÷1 | 1 32-bit | 0 | Clocksource: counts, never interrupts |
| `0xE2` | 1 | 1 periodic | 1 | 0 | 00 ÷1 | 1 32-bit | 0 | Periodic tick |
| `0xA3` | 1 | 0 (ignored) | 1 | 0 | 00 ÷1 | 1 32-bit | 1 | One-shot event |

Reserved bit 4 and bits 31:8 are always zero, as the Preface ("Register
fields") requires. The prescaler is always ÷1, because the driver passes
the clock rate unchanged to the timekeeping core. Mode, size and prescale
only ever change with the timer disabled, as the §3.2.3 caution requires.
The one case where Control is written while enabled is `0xA3` over
`0xA3`, which changes no setting.

### What the driver expects of each register

| Register | Driver expects | Guaranteed by |
|---|---|---|
| `Control` | The four values above take effect as decoded | Table 3-2; §2.2.6 |
| `Load` | The written value is what `Value` shows. Writing it restarts a running count, including a halted one-shot | §§2.1, 3.2.1, 3.2.2; §2.2.6 "One-shot mode can be retriggered" |
| `Value` | Decrements once per `TIMCLK` edge at ÷1. In periodic mode it reloads from `Load` | §§2.2.6, 3.2.2 |
| `Value` write | Nothing. The driver writes it, but `Load` has already set the count | Table 3-1 lists it as Read; the manual does not say what a write does |
| `IntClr` | Any write lowers the interrupt at once | §§2.2.7, 3.2.4 |
| Interrupt line | High when the count reaches zero with IntEnable = 1, low otherwise | §§2.2.7, 3.2.6; Figure 2-1 for `TIMINTC` |
| ID registers | Bits 7:0 give `0x00141804` and `0xB105F00D` | §§3.2.8–3.2.9 |

## 3. New terms

- **Clocksource:** the Linux abstraction for a counter that the kernel
  reads to tell the time. It must count up at a known rate and wrap
  cleanly at a known width, here 32 bits.
- **sched_clock:** a fast Linux clock for the scheduler. On this driver it
  reads the same register as the clocksource.
- **Clockevent device:** the Linux abstraction for a timer that interrupts
  after a programmed delay, either periodically (a fixed tick rate `HZ`)
  or once per programmed event (one-shot, used by tickless kernels).
- **`HZ`:** the kernel's periodic tick rate in ticks per second, set when
  the kernel is built.
- **Delta (min/max):** the shortest and longest delay, in timer ticks,
  that the driver lets the kernel program for one event.
- **Device tree:** a description of the hardware that the boot loader
  passes to the kernel. Each node has a `compatible` string that selects
  a driver.
- **AMBA / PrimeCell device:** a Linux bus type for Arm peripherals that
  carry the PrimeCell ID. The bus code identifies them from their ID
  registers.
- **Driver replay test:** a test that makes the same register accesses as
  a driver, in the same order, and checks the device's responses.

## 4. Mental model

A driver is a second specification, written by someone who tried it on
hardware. Each access it makes falls into one of three cases:

1. **The manual guarantees the result.** The model must match it; if it
   doesn't, that's a bug.
2. **The manual is silent and the model chose a behavior.** The model's
   result is one possible answer. Hardware might give another, so record
   what the driver would see in each case.
3. **The driver never does it.** It's untested by software, which tells
   you which open questions matter in practice.

## 5. Modeling decisions

The lesson changed no behavior. The work was classifying each step of the
driver.

### Where the driver relies on a model choice

| # | Driver step | Model result | What the manual says | Could hardware differ? |
|---|---|---|---|---|
| 1 | Clocksource in periodic mode with Load = `0xFFFFFFFF` | Reload shows on the tick that reaches zero. `Value` never shows 0, so the inverted count goes from `0xFFFFFFFE` to 0 and the core sees 2 counts for 1 tick (lesson 3 choice) | Table 2-1: the periodic interval is Load ticks, i.e. 2³² − 1 here. It does not say whether 0 is visible for a tick | Yes. If 0 is visible for one tick, hardware would count like free-running mode. The difference is 1 count in 2³² ticks, about 1 µs every 71.6 minutes at 1 MHz. The kernel would not notice |
| 2 | Load written while Control = `0x00` (16-bit), then Control selects 32 bits | A Load whose low 16 bits are zero (for example `0x10000`) raises RIS during the write. The interrupt then fires at the Control write, one period early (lesson 4 choice) | §2.2.8 note and §3.2.1 only say Load = 0 interrupts at once. §3.2.1 loads the counter at the next enabled `TIMCLK` edge, which may come before or after the Control write | Yes, and the result depends on timing. In the model it affects a periodic reload such as rate 6.5536 MHz with `HZ` = 100. It also affects the first one-shot event after a shutdown whose low half is zero |
| 3 | A one-shot expires and the next event writes Load | The counter holds 0 with TimerEn still 1, and the Load write retriggers it | §2.2.6: the counter halts and can be retriggered by a Load write. It does not say whether TimerEn clears | No. The driver rewrites Control = `0xA3` after every Load, so it works either way |
| 4 | Load written to a running timer | `Value` and the count restart at the write | §3.2.1: the counter loads at the next enabled `TIMCLK` edge, while `Value` shows the new value at once | By up to one tick (lesson 1 simplification). Each event and the first periodic tick could come one tick later on hardware |
| 5 | Value = `0xFFFFFFFF` written during clocksource set-up | Ignored, with a spec-viol log | Table 3-1 lists Value as Read only and says nothing about writes | Unknown. Load has just set the same value, so the driver gets the same result either way |
| 6 | Same Control value written while enabled | No restart and no spec-viol | §3.2.3 forbids changing mode, size or prescale while running. Nothing changes here | Not expected to |
| 7 | The clock rate the driver passes to the kernel | One `timclk_frequency`, every edge enabled | §2.2.4: `TIMCLKENX` can skip edges (Table 2-1, `TIMCLKENXDIV`) | Only if a board gates `TIMCLKENX`; the device tree clock rate must then already include it |

### Where the manual guarantees the result

- **A pending interrupt survives a shutdown.** Control = `0x00` clears
  IntEnable, which lowers MIS and the output (§3.2.6). Only `IntClr`
  clears RIS (§3.2.4). The next `0xE2` or `0xA3` write sets IntEnable
  again, so the output rises at once, before the new countdown has run.
  The kernel then sees one early interrupt. Hardware and model agree.
- **Handler latency doesn't shift periodic ticks.** The counter keeps
  reloading whether or not the interrupt is cleared (§2.2.6).
- **The masked clocksource never disturbs `TIMINTC`.** The clocksource
  timer sets RIS at each wrap, but with IntEnable = 0 its MIS stays 0. So a
  board that wires only the combined output `TIMINTC` (Figure 2-1) still
  sees only the clockevent timer.
- **ID reads take only bits 7:0.** That makes the model's zero bits 31:8
  (lesson 7) invisible to Linux. The reads are 32-bit word reads, which
  the model's word-only rule allows.

### Open questions this answers

- **Reserved Control bits:** the driver never writes them, so storing
  them as written does not affect Linux. Not changed.
- **BGLoad in free-running, one-shot and 16-bit modes:** the driver never
  uses BGLoad.
- **Reserved bits of `TimerITCR` and `TimerITOP`:** the driver never
  touches them.
- **A width change that exposes zero while enabled:** Linux never changes
  width while enabled. Finding 2 is the related case that does happen: a
  Load written in 16-bit mode.

### Alternative considered for finding 2

Two ways to remove the early interrupt were considered:

- Check the zero load only when the timer is enabled.
- Check it with the width selected at the next Control write.

Either one would contradict the lesson 4 tests, which treat a disabled
Load = 0 as an immediate interrupt. The manual cannot decide between
them. The behavior is kept and documented in the code and in the module
README.

## 6. The DML

No DML construct is new. The only change to `sp804.dml` is comments:

- the header says the lesson 8 model is unchanged in behavior;
- `timer_load` notes finding 2;
- `current_value` notes findings 1 and 3;
- `timer_control` notes the four values Linux writes.

## 7. Running it

From `simics/`:

```bash
source .venv/bin/activate
```

```bash
make sp804
```

```bash
./bin/test-runner modules/sp804/test
```

The last command prints `Ran 34 tests in 1 suites` and
`All tests completed successfully.`

Each replay test runs a 1 MHz clock. With `TIMCLK` also at 1 MHz, one
timer tick is one cycle, so the expected cycle numbers can be read
straight off the driver's values. The runs of 2³² ticks finish quickly, because
Simics jumps from one posted event to the next.

## 8. Tests

The shared helper [`driver_fixture.py`](../test/driver_fixture.py) maps
one SP804 at `0x10000000` in a 4 KB memory space and records all three
outputs. It has one method per driver function: `probe`,
`clocksource_init`, `clocksource_read`, `clockevent_init`, `shutdown`,
`set_periodic`, `set_next_event` and `acknowledge`, plus `amba_ids` for
the bus code. All accesses are 32-bit, like `readl` and `writel`. The
suite traps spec-viol logs, so any unexpected one fails a test. The only
one the driver causes is the Value write, which `clocksource_init`
expects.

| Test | Checks | Source |
|---|---|---|
| [`s-driver-probe.py`](../test/s-driver-probe.py) | Reset Control `0x20`; the AMBA ID read gives `0x00141804` and `0xB105F00D`; probe writes `0x00` to both timers, which hold `0xFFFFFFFF` with RIS and MIS 0 | §§3.2.3, 3.2.6, 3.2.8–3.2.9; `amba_read_periphid`, `sp804_of_init` |
| [`s-driver-clocksource.py`](../test/s-driver-clocksource.py) | Control `0xC2`; the inverted count is 0 at enable and N after N ticks; across the wrap it reads `0xFFFFFFFE`, then 0, a delta of 2 (model choice); RIS2 = 1, MIS2 = 0 and no output edges; 5 ticks later it reads 5 | §§2.2.6, 2.2.7, 3.2.2, 3.2.6; Table 2-1 |
| [`s-driver-clockevent-periodic.py`](../test/s-driver-clockevent-periodic.py) | Reload 10000; Value 1 one tick before zero; `TIMINT1` and `TIMINTC` rise at 10000 and fall at the `IntClr` write; latency does not shift the next tick; a missed acknowledge keeps the level; shutdown while pending lowers the output but keeps RIS; re-enabling raises it at once | §§2.2.6, 2.2.7, 3.2.1–3.2.6; Table 2-1 |
| [`s-driver-clockevent-oneshot.py`](../test/s-driver-clockevent-oneshot.py) | 5000-tick event; halt at 0 with TimerEn still set (model choice); minimum delta of 15 ticks; reprogramming before expiry cancels the old deadline; a stale interrupt on re-arm; maximum delta `0xFFFFFFFF` | §§2.1, 2.2.6, 2.2.7, 3.2.1–3.2.6 |
| [`s-driver-load-before-size.py`](../test/s-driver-load-before-size.py) | Reload `0x10000`: early raise at the Control write (model choice), then the real period 10000 cycles after enable; one-shot `0x20000` after a shutdown raises early; `0x30000` re-armed in 32-bit mode does not | §2.2.8 note, §3.2.1, Table 2-1 |

Each test comment says whether a check comes from the manual or is a
model choice.

## 9. Predictions and results

The agent wrote its predictions into the test comments before running
each test. All five tests passed on their first run, so every predicted
value, status and output edge matched the model.

**Mutation check.** The agent removed the line in `timer_load` that
restarts a running count. The prediction was that the one-shot replay
would fail at the minimum-delta step. It failed, along with
`s-driver-load-before-size.py` and seven earlier tests. The line was then
restored, and all 34 tests passed again.

## 10. Mistakes and how they were found

- `gh api` could not read `torvalds/linux`, because this session's GitHub
  access is limited to the project repository. Instead, the files came
  from `raw.githubusercontent.com` at the `v7.3` tag, and `git ls-remote`
  gave the commit hash.
- The first mutation build failed with `No module named 'ply'`. Shell
  state does not carry over between commands, so `.venv` was not active.
  The same mistake is listed in AGENTS.md.
- A test comment first cited §2.2.1 for "a running counter restarts on a
  Load write". The sentence is in §2.1 (Overview, p. 2-2). Corrected
  before committing.
- The agent began writing the lesson alone, against the tutor rules in
  AGENTS.md. The learner then asked it to finish the lesson.

## 11. Simplifications

This lesson adds no new simplifications. It records how Linux meets the
existing ones; the code comments and the module README match:

- Periodic reload shown on the tick that reaches zero (lesson 3): this
  makes the Linux clocksource skip one count per wrap.
- Zero-load check uses the width selected at the Load write (lesson 4):
  this gives an early interrupt for Linux loads with a zero low half.
- Immediate Load (lesson 1): Linux events may come one tick earlier than
  on hardware.
- A halted one-shot keeps TimerEn set (lesson 3): Linux does not depend
  on it.
- Reserved Control bits stored as written (lesson 3): Linux never writes
  them.

The replay helper models only the Arm variant of the driver. The
HiSilicon 64-bit variant (`hisilicon,sp804`, a different register map) is
not an SP804 as described in DDI 0271D. The Integrator/CP variant
(`arm,integrator-cp-timer`) uses the same register writes.

## 12. Remaining questions

Lesson 8 ends the outline. These are carried into follow-up work:

- Should a Load written while disabled check for zero with the width
  selected when counting starts (finding 2)? Only hardware can settle it.
- Is `Value` = 0 visible for one tick before a periodic reload (finding 1)?
- What does a write to the read-only `Value` do on hardware?
- Should a one written to a reserved bit of `TimerITCR` or `TimerITOP` log
  a spec-viol?
- Should inquiry (debugger) accesses follow the same rules as real
  accesses?
- How should restore recompute the outputs from a pre-lesson-6
  checkpoint with `TIMINT1` high?
- When should separate `TIMCLKEN1` and `TIMCLKEN2` inputs replace the
  shared clock?

## 13. Self-check

1. Decode `0xE2` and `0xA3` bit by bit. Why is TimerMode 0 harmless in
   `0xA3`?
2. Who reads the SP804 ID registers under Linux, and which bits do they
   keep?
3. Why does the clocksource use Load = `0xFFFFFFFF`, and what does the
   model show at the wrap that free-running mode would not?
4. After a shutdown with an interrupt pending, what are RIS, MIS and
   `TIMINT1`? What happens at the next `set_next_event`, and which manual
   sections guarantee it?
5. Why does Load = `0x10000` raise early in `set_periodic` but
   Load = `0x30000` not in a later `set_next_event`?
6. Which steps of the driver follow the §3.2.3 caution, and how?
7. Why does the clocksource timer never affect `TIMINTC`?

## 14. Progress

The agent did this lesson's work at the learner's request. The session
did not show the learner explaining, implementing, testing or debugging
the new material, so no new level is claimed. Levels from lessons 1 to 7
are unchanged.

| Topic | Level | Evidence from this session |
|---|---|---|
| What the Linux driver writes and reads | Encountered | Read with the agent's summary; no learner explanation yet |
| Decoding driver Control values with Table 3-2 | Encountered | The agent decoded them; see section 2 |
| Guaranteed behavior versus model choices in a driver sequence | Encountered | The agent's table in section 5; the learner did not classify steps |
| Turning a driver sequence into a test | Encountered | The agent wrote the five tests |
| Predicting Value, RIS, MIS and the outputs in a replay | Encountered | The agent's predictions only. Earlier evidence: lessons 6 and 7 |

To reach "can explain", answer the self-check without the chapter. To
reach "can implement independently", write a sixth replay from section 2
yourself, for example the `arm,sp804-has-irq = <2>` swap with timer 2 as
the clockevent.

## 15. Next lesson

There is no lesson 9: lesson 8 completes the outline, and the final model
is [the lesson 8 snapshot](../snapshots/lesson-08-end.dml). Follow-up work
for anyone extending the project:

- **Boot Linux on the model.** Add the SP804 to a Simics Arm platform with
  an interrupt controller and boot a kernel that uses `arm,sp804`. The
  replay tests check the register sequences; a boot checks timekeeping
  end to end.
- **Settle finding 2.** Decide which width the zero-load check should use
  for a disabled timer, with evidence from hardware or a reference
  design, and update the lesson 4 tests if the answer changes.
- **Independent `TIMCLKEN1` and `TIMCLKEN2`.** Model the clock enables as
  inputs so each timer can count at its own rate (§2.2.4, Table 2-1).
- **Reserved Control bits.** Store only implemented bits, as `TimerITCR`
  does, if a driver is ever found that writes them.
- **Checkpoint migration.** Recompute `TIMINTC` when restoring a
  pre-lesson-6 checkpoint, using `update_outputs()`.
- **Inquiry accesses.** Decide whether debugger accesses should follow the
  word-only and reserved-address rules.
- **The `arm,sp804-has-irq = <2>` swap.** Replay it as an exercise, with
  timer 2 as the clockevent.
