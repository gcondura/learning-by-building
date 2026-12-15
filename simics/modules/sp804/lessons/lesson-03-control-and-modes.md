# Lesson 3: Control and modes

Source of hardware behavior: *ARM Dual-Timer Module (SP804) Technical
Reference Manual*, ARM DDI 0271D (cited as "DDI 0271D"). Language and
simulator references: the DML 1.4 reference manual and the Simics
documentation shipped with Simics Base 7 (cited as "DML §x.y" and "API"
for the API Reference Manual). The Linux `timer-sp804` driver was read,
not copied, as evidence for how software uses the mode bit and `Load`.

## 1. Objective

At the start of the lesson only `TimerEn` in `Timer1Control` had an
effect, and the counter always ran in 32-bit free-running mode. Now every
counting field of `Timer1Control` acts:

- the register has named fields, and still resets to `0x20`: 16-bit,
  free-running, prescale 1, interrupt enable set, timer disabled;
- `TimerSize` selects a 16-bit or 32-bit counter. In 16-bit mode only the
  low half counts and wraps to `0xFFFF`; the high half keeps its value;
- `TimerPre` divides the timer clock by 1, 16 or 256;
- `TimerMode` selects free-running or periodic mode. Periodic mode reloads
  from `Load` every `Load` ticks;
- `OneShot` halts the counter at 0 until `Load` is written again;
- changing these settings, or the timer clock frequency, while the timer
  runs keeps the ticks already counted;
- ticks are counted exactly, from integer Simics cycles, instead of from a
  floating-point time.

`IntEnable` is stored but has no effect until lesson 4.

## 2. The hardware

**The prescaler** (DDI 0271D §2.2.5) divides the enabled timer clock
before it reaches the counter. With a divisor of 16 the counter
decrements once every 16 enabled `TIMCLK` cycles; `TIMCLK` itself keeps
its rate. `TimerPre`, bits [3:2] of `TimerXControl`, selects 1 (`00`),
16 (`01`) or 256 (`10`); `11` is undefined (Table 3-2, §2.2.8 Table 2-1).
At 1 MHz the counter then decrements every 1 µs, 16 µs or 256 µs.

**Three modes** (§2.2.6). What happens when the count reaches 0 differs:

| Mode | At zero |
|---|---|
| Free-running | Wraps to the largest value for the counter size (`0xFFFF` or `0xFFFFFFFF`) and keeps counting |
| Periodic | Reloads from `Load` and counts down again |
| One-shot | Stops at 0 until software writes `Load` again |

`OneShot` (bit 0) overrides `TimerMode` (bit 6): with `OneShot` set the
timer is one-shot whatever `TimerMode` says (§2.2.6). Writing `Load`
retriggers a halted one-shot (§2.2.6).

**The interval** (§2.2.8, Table 2-1). For periodic and one-shot modes the
manual gives the interval as the timer clock period, times the prescale
divisor, times `TimerXLoad`. There is no "+1". The note in §2.2.8 adds
that the minimum valid `Load` is 1, and that `Load` = 0 raises the
interrupt at once (lesson 4).

**Counter size** (Table 3-2, §3.2.2). `TimerSize` (bit 1) is 0 for a
16-bit counter, the reset state, and 1 for 32-bit. The note in §3.2.2 says
the top 16 bits of `TimerXValue` are not set to 0 in 16-bit mode: after a
switch from 32-bit to 16-bit mode without a new `Load` write they can
still hold a nonzero value.

**The `TimerMode` contradiction.** Table 3-2 says `TimerMode` = 0 is
free-running and 1 is periodic. The paragraphs "Free-running mode" and
"Periodic mode" in §2.2.6 say the opposite. Three observations support
the choice to follow Table 3-2.

1. The reset summary in §2.2.6 explicitly pairs free-running mode with
   `TimerMode = 0`. That conflicts with the free-running instructions
   in the same section. The reset value `0x20` (Table 3-1) has bit 6 clear.
2. In Linux v7.3, [`sp804_set_periodic()` in timer-sp804.c](https://github.com/torvalds/linux/blob/v7.3/drivers/clocksource/timer-sp804.c#L196-L205)
   selects periodic mode using [`TIMER_CTRL_PERIODIC` from timer-sp.h](https://github.com/torvalds/linux/blob/v7.3/drivers/clocksource/timer-sp.h#L26),
   which sets bit 6.
3. The lesson 2 test enabled the timer with bit 6 clear and saw a
   free-running wrap. This only shows what our model already assumed, so
   it is the weakest of the three.

**Reconfiguring a running timer** (§3.2.3 caution). Software must disable
the timer before changing mode, size or prescale. Doing it while enabled
gives unpredictable results, so the model is free to choose a behavior, as
long as it documents it.

## 3. New terms

- **Prescaler**: a clock divider placed before the counter; it passes on
  one pulse for every N input pulses (DDI 0271D §2.2.5).
- **Tick**: in this chapter, one decrement opportunity after the
  prescaler, that is, one pulse of the divided clock.
- **Periodic mode**: the counter reloads from `Load` at zero, giving a
  fixed interval (§2.2.6).
- **One-shot mode**: the counter stops at zero; a `Load` write retriggers
  it (§2.2.6).
- **Counter size, high half**: in 16-bit mode only bits [15:0] count;
  bits [31:16] of `Value` are left as they were (§3.2.2).
- **Width mask**: `0xFFFF` or `0xFFFFFFFF`, the bits that count in the
  current size. The model uses it to share code between sizes.
- **Interpretation**: a choice the model makes where the manual is
  ambiguous, as opposed to a *simplification*, where the model knowingly
  differs from the manual.
- **Re-base**: saving the current count and the current cycle as a new
  reference point, so that later settings apply only to later ticks.
- **Field** (DML): a named bit range of a register. It has no storage of
  its own; its `val` is a bit slice of the register's value
  (DML §3.6.7.4, §4.15).
- **Specification violation log** (`spec_viol`): the DML log type for
  software doing something the specification forbids or leaves undefined
  (DML §3.20.12).
- **Cycle count** (`SIM_cycle_count`, `cycles_t`): the number of cycles
  the device's clock has run, an exact integer (API, `SIM_cycle_count`).
- **`cycle` interface**: the interface a clock implements; its
  `get_frequency()` returns the clock's frequency in Hz (API, `cycle`).
- **Checkpoint**: a saved copy of the simulation state, made of all
  attributes and saved variables, that Simics can restore later.

## 4. Mental model

```text
ticks = floor(E(now) / div) - floor(E(base_cycles) / div)
E(c)  = number of TIMCLK edges in the first c clock cycles   (integer)

free-running:  Value = high(base) | low(base - ticks)
one-shot:      Value = ticks >= low(base) ? high(base) | 0 : base - ticks
periodic:      first = max(low(base), 1)
               Value = ticks < first ? base - ticks
                                     : Load - (ticks - first) mod low(Load)
```

Here `low()` and `high()` split a value by the width mask. The lesson 2
idea is unchanged: remember where the count was and when, then work out
the count whenever software asks. The mode only changes the arithmetic,
and the reference point moves on every state change: enable, disable,
`Load` write, a change to the counting settings, a change to the timer
clock frequency. No mode needed an event.

With `Load` = 5, the modes diverge only at the tick that reaches zero:

| Ticks since loading | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| Periodic | 5 | 4 | 3 | 2 | 1 | 5 | 4 | 3 |
| One-shot | 5 | 4 | 3 | 2 | 1 | 0 | 0 | 0 |

Both reach zero on tick 5, the interval of Table 2-1. A one-shot shows
the 0; a periodic timer shows the reload in its place.

## 5. Modeling decisions

- **Follow Table 3-2 for `TimerMode`.** See section 2.
- **Fields name bits; the register keeps the word.** `Timer1Control`
  keeps its own `write` method, so writes do not descend into the fields
  (DML §3.6.7.4). The fields are only names to read from. The register
  still stores every bit, reserved bits included.
- **Load supplies all 32 bits in 16-bit mode (interpretation A).** The
  §3.2.2 note only says the high half is not cleared. Two readings fit: a
  `Load` write copies all 32 bits into `Value` (A), or only the low 16 bits
  with the high half cleared (B). The model uses A. It needs no special
  case, and the paragraph before the note says `Value` takes the loaded
  value at once. `Load = 0x12340005` then wraps to `0x1234FFFF` in 16-bit
  mode. A periodic reload also copies all 32 bits of `Load`. Real software
  avoids the question; the Linux driver uses 32-bit mode.
- **An absolute prescaler grid.** §2.2.5 does not say when the prescaler's
  internal count starts or restarts. The model divides the edge count
  since cycle 0, so divided ticks fall on multiples of 16 or 256 edges,
  however often the timer is enabled or loaded. Enabling at 10 µs with
  divide-by-16 gives the first tick at 16 µs. Hardware whose prescaler
  restarted on enable would tick at 26 µs.
- **`TimerPre = 11` divides by 256** and logs a `spec_viol` message on
  every `Control` write that holds it.
- **Count edges in integers.** Lesson 2 computed `floor(SIM_time * f)`.
  `SIM_time` is a `double`, and 249 cycles at 1 MHz is 0.000249 s, which
  a `double` stores slightly low; the product floors to 248. The model now
  takes `SIM_cycle_count()` and the clock frequency from its `cycle`
  interface, and computes the edge count exactly. It splits the cycle
  count into whole seconds and leftover cycles, so that
  `cycles × timclk_frequency` cannot overflow 64 bits on long runs.
- **Periodic period is `Load` ticks (reading (ii)).** Two readings were
  possible: 0 stays visible for one tick and the period is `Load` + 1 (i),
  or the reload replaces 0 on the tick that reaches it and the period is
  `Load` (ii). Table 2-1 gives `Load` with no +1, and the Linux driver
  writes the number of ticks per interrupt straight into `Load`. The model
  uses (ii). It also gives periodic and one-shot the same interval.
- **The first countdown uses the held count.** After a disable and
  re-enable, the count continues from the held value, not from `Load`.
  Only later periods use `Load`.
- **A held zero reloads on the next tick.** Software may legally reach 0
  in free-running mode, disable, select periodic mode and enable again.
  Enabling consumes no tick, so the model reads 0 at once, then the reload
  one tick later. In the formula, the first countdown lasts at least one
  tick.
- **`Load = 0` in periodic mode holds zero.** The modulo would divide by
  zero; the model returns the loaded value instead. The immediate
  interrupt of §2.2.8 is lesson 4.
- **A halted one-shot keeps `TimerEn` set.** Table 3-2 describes no
  automatic clear, so `Control` still reads `0xA1` or `0xA3` after the
  halt. Toggling `TimerEn` alone does not retrigger; only a `Load` write
  does, as §2.2.6 says.
- **Re-base on a live change.** A `Control` write that changes `TimerMode`,
  `TimerPre`, `TimerSize` or `OneShot` while the timer stays enabled first
  computes the count under the old settings, stores it with the current
  cycle, then applies the new settings. It also logs `spec_viol`, because
  §3.2.3 tells software not to do this. `IntEnable` and the reserved bits
  do not affect counting and do not re-base. A disable re-bases as before.
  Thanks to the absolute grid, a re-base does not move the divided-tick
  boundaries.
- **Re-base on a timer clock change.** Setting `timclk_frequency` while
  the timer runs re-bases first, so ticks already counted keep their old
  rate. During checkpoint restore the setter must not re-base, or the
  restored pair would be changed; it checks `SIM_object_is_configured()` and
  `SIM_is_restoring_state()`.
- **The `Timer1Value` attribute stays stored state.** A checkpoint saves
  `Timer1Value.val` with `base_cycles`. If the attribute returned the live
  count, a checkpoint taken at cycle 30 from base 100 would save 70 with
  base cycle 0; after restore a read at cycle 30 would subtract the 30
  ticks again and return 40. Keeping the stored base restores 70. The
  attribute is internal state; software sees the live count through the
  register read.

## 6. The DML

Fields (DML §3.6.7.4 *Fields*, §3.14.2 *Field Declarations*, §4.15
*Field objects*). `@ [7]` is short for `@ [7:7]`; the most significant bit
comes first:

```dml
register Timer1Control size 4 @ 0x08 is write {
    param init_val = 0x20;

    field TimerEn   @ [7];
    field TimerMode @ [6];
    field IntEnable @ [5];
    field TimerPre  @ [3:2];
    field TimerSize @ [1];
    field OneShot   @ [0];
    ...
}
```

The fields add no storage and no reset value: the register's
`init_val = 0x20` still gives `IntEnable.val` = 1 after reset. Reading a
field by name replaces a mask:

```dml
method timer1_enabled() -> (bool) {
    return regs.Timer1Control.TimerEn.val == 1;
}
```

Inside the register's `write`, `value` is the incoming word, which is not
stored until `default(value)`, so the old value is `this.val` and the new
enable bit still needs a mask. Comparing the two finds a live change:

```dml
local bool changed = ((this.val ^ value) & COUNT_SETTINGS) != 0;
```

A log statement for a specification violation (DML §3.20.12 *Log
Statements*):

```dml
log spec_viol: "TimerPre = 11 is undefined; using divide by 256";
```

Calling the Simics API through an interface. The DML declarations of the
`cycle` interface come from an API import; `SIM_c_get_interface` takes the
interface name as a string. `CYCLE_INTERFACE` is not defined in DML:

```dml
import "simics/model-iface/cycle.dml";
...
local conf_object_t *clk = SIM_object_clock(dev.obj);
local const cycle_interface_t *iface = SIM_c_get_interface(clk, "cycle");
local uint64 hz = iface->get_frequency(clk);
```

A saved variable of a Simics type (DML §3.12):

```dml
saved cycles_t base_cycles;
```

Overriding an attribute setter (DML §3.6.8, §4.4 *Attribute objects*,
§4.5 *Attribute templates*). `uint64_attr` provides `set`; the override
runs its own code, then calls the template's version with `default`:

```dml
attribute timclk_frequency is uint64_attr {
    param init_val = 1000000;

    method set(attr_value_t value) throws {
        if (SIM_object_is_configured(dev.obj) && !SIM_is_restoring_state(dev.obj)
            && timer1_enabled() && SIM_attr_is_uint64(value)
            && SIM_attr_integer(value) != this.val)
            timer1_rebase();
        default(value);
    }
}
```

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
Ran 11 tests in 1 suites in ... seconds.
All tests completed successfully.
```

## 8. Tests

Every new test creates a `clock` as the device's `queue` and advances time
with `simics.SIM_continue(n)`.

| Test | What it checks | Manual |
|---|---|---|
| `s-timer1-counting.py` (changed) | The lesson 2 wrap check now selects 32-bit mode; it still expects `0xFFFFFFFF` | Table 3-2 `TimerSize` |
| `s-timer1-size.py` | `Control` resets to `0x20` (16-bit); `Load` 10 wraps to `0x0000FFFF`; `Load` `0x12340005` wraps to `0x1234FFFF`; a high half left from 32-bit mode survives: `0x00010000` gives `0x0001FFFF` | §2.2.6 reset state, §3.2.2 note |
| `s-timer1-prescale.py` | Divide by 256: 2560 cycles give 10 ticks. Divide by 16: no tick after 15 cycles, one after 16, 50 after 800. `TimerPre = 11` logs `spec_viol` and divides by 256. Each phase starts on a divided-tick boundary | §2.2.5, Table 3-2 |
| `s-timer1-exact-ticks.py` | 1000 consecutive cycles at divide by 1 each lose exactly one count | §2.2.6 |
| `s-timer1-periodic.py` | `Load` 5 reads 5, 4, 3, 3 after 5, 6, 7, 12 ticks; resuming from a held 2 reloads from `Load`; a 16-bit reload restores `Load`'s high half; a zero low half and `Load` = 0 hold zero; a held zero reloads one tick after enabling | §2.2.6, Table 2-1, §3.2.2 |
| `s-timer1-oneshot.py` | `Load` 5 reads 1, 0, 0, 0 after 4, 5, 6, 100 ticks; `TimerEn` stays set; toggling `TimerEn` does not retrigger; a `Load` write does; a 16-bit halt keeps the high half; `OneShot` overrides `TimerMode` | §2.2.6, Table 3-2 |
| `s-timer1-timclk-slower.py` | Queue clock 3 MHz, TIMCLK 1 MHz: `Value` = 1000 − ⌊n/3⌋ over 30 cycles | §2.2.6 |
| `s-timer1-timclk-faster.py` | Queue clock 1 MHz, TIMCLK 4 MHz: `Value` = 1000 − 4n over 10 cycles | §2.2.6 |
| `s-timer1-reconfigure.py` | Switching to divide-by-16 at cycle 1000 keeps 99000, logs `spec_viol`, ticks next at cycle 1008 and reads 98990 at 1160; a TIMCLK change keeps the count; clearing `IntEnable` does not change counting | §3.2.3 caution |

`s-load.py` and `s-timer1-registers.py` pass unchanged.

## 9. Predictions and results

| Experiment | Prediction | Result |
|---|---|---|
| 1 MHz, divide by 16, `Load` 100, 800 µs | 50 | 50 (prescale test) |
| `IntEnable.val` after reset, with no field `init_val` | 1 | `Control` reads `0x20`, so the fields do not reset the register |
| 16-bit, `Load` 10, 11 ticks | `0x0000FFFF` | As predicted |
| 16-bit, `Load` `0x12340005`, 6 ticks | `0x1234FFFF`, under interpretation A | As predicted |
| Build the size change before fixing the tests | The lesson 2 wrap check fails: expected `0xFFFFFFFF`, got `0xFFFF` | Exactly that |
| 32-bit `0x00010000`, switch to 16-bit, 1 tick | `0x0001FFFF` | As predicted |
| Divide by 16: 15, 16 and 800 cycles | 100, 99, 50 | As predicted |
| Divide by 256: 2560 cycles | 90 | As predicted |
| Divide by 16, enable at 10 µs, 6 cycles | Model 99; hardware restarting its prescaler 100 | Not tested; recorded as a simplification |
| Integer `1000000 / 256` instead of 3906.25 | 91: nine ticks instead of ten | Reasoned; the test enables at 0 so it would catch it |
| Sweep 1000 cycles before the integer fix | First failure at cycle 249: expected 99751, got 99752 | Exactly that |
| After the integer fix, divide by 256 at 2560 cycles | Still 90 | As predicted |
| Periodic `Load` 5 after 5, 6, 7, 12 ticks | Reading (i): 0, 5, 4, 5. Reading (ii): 5, 4, 3, 3 | 5, 4, 3, 3 |
| Periodic: run 3, disable, re-enable, run 4 | (ii): 3 | 3 |
| Periodic from a held zero, before the fix | Should read 0, 3, 2 after 0, 1, 2 ticks | Read 3, 2, 1; the regression failed with expected 0, got 3. After the fix: 0, 3, 2 |
| One-shot `Load` 5 after 4, 5, 6, 100 ticks | 1, 0, 0, 0 | As predicted |
| 16-bit one-shot `Load` `0x12340003`, 10 ticks | `0x12340000` | As predicted |
| Halted one-shot, `Load` 7, 2 ticks | 5 | As predicted |
| Halted one-shot, toggle `TimerEn`, 3 ticks | 0 | As predicted |
| `OneShot` and `TimerMode` set, `Load` 5, 7 ticks | 0 | As predicted |
| Queue 3 MHz, TIMCLK 1 MHz | First decrement at cycle 3 | As predicted |
| Divide by 1 for 1000 cycles, then by 16 for 160 | 99000 before; 99928 without re-basing; 98990 with it | Regression failed with 99928, then passed with 98990 |
| Checkpoint at cycle 30 from base 100 | Live attribute would restore 40; stored attribute restores 70 | Reasoned. A separate save and restore in two Simics processes (periodic, divide by 16, 2 MHz TIMCLK, `Load` 100) read 75 at the save and 13 500 cycles later, both before saving and after restoring |

## 10. Mistakes and how they were found

- **The lesson 2 wrap test failed for the right reason.** Once
  `TimerSize` acted, the reset state counted in 16 bits. The test was
  changed to select 32-bit mode, and the 16-bit behavior got its own test.
- **Floating-point time lost a tick at cycle 249.** The lesson 2 formula
  floored `SIM_time × f`, and its comment expected trouble only on long
  runs. A review with values the tests did not use found the first miss
  at cycle 249; a Python sweep of the same arithmetic missed 23,103 of the
  first 2 million cycle boundaries. Every hand-picked test value (10, 30,
  2560…) happened to round the right way. A test sweeping consecutive
  boundaries now guards it. Lesson: a floor at exact boundaries needs a
  sweep, not one instant.
- **A held zero jumped to `Load` without a tick.** The first periodic
  formula put tick 0 in the reload branch when the held count was 0. It
  was found by review, reproduced in Simics, and fixed with a minimum
  first countdown of one tick.
- **Live changes rewrote the past.** Without a re-base, a prescale change
  divided all ticks since the last reference point by the new divisor.
  The reconfiguration test showed 99928 instead of 98990.
- **DML build errors in the prototype of the integer fix.**
  `CYCLE_INTERFACE` is an unknown identifier in DML; the interface name is
  the string `"cycle"`. The `cycle.dml` API file had to be imported.
- **A wrong section reference.** The tutor first pointed to DML §3.13 for
  log statements; they are in §3.20.12.
- **Verifying the wrong commit.** One verification ran in a clone that had
  not yet fetched the learner's commit. Each verification since then
  fetches, fast-forwards and checks the commit hash first.

## 11. Simplifications

These match the comments in `sp804.dml` and the table in the module
README.

- **Immediate `Load`** (comment above `Timer1Load`, since lesson 1): the
  count restarts from the write, not from the next enabled `TIMCLK` edge
  (§3.2.1).
- **Reserved `Control` bits are stored as written** (comment above
  `Timer1Control`).
- **Interpretation A for 16-bit loads** (comments in
  `timer1_current_value`): a `Load` write and a periodic reload supply all
  32 bits (§3.2.2).
- **Absolute prescaler grid** (comment in `timer1_current_value`): §2.2.5
  does not say when the prescaler restarts; divided ticks stay aligned to
  cycle 0.
- **`TimerPre = 11` divides by 256** with a `spec_viol` log (comment in
  `timer1_divisor`, Table 3-2).
- **Periodic reload on the zero tick** (reading (ii), Table 2-1), and a
  held zero reloads one tick after enabling.
- **`Load = 0` holds zero** in periodic mode, with no interrupt yet
  (§2.2.8 note; lesson 4).
- **A halted one-shot keeps `TimerEn` set; only a `Load` write
  retriggers** (§2.2.6, Table 3-2).
- **Live reconfiguration keeps elapsed ticks and logs `spec_viol`**
  (§3.2.3 caution).
- **Fixed queue clock rate, 64-bit counts** (comment above
  `timclk_edges`): a change to the clock's own frequency is not handled.
  The edge count and the products in `timclk_edges` must fit in 64 bits.
- **No `TIMCLKENX`** (since lesson 2): `timclk_frequency` stands for the
  enabled timer clock rate (§2.2.4).
- **The `Timer1Value` attribute is the stored base**, not the live count
  (comment above `Timer1Value`).

## 12. Remaining questions

- **The interrupt needs an event.** `RIS` must become 1 at the moment the
  count reaches 0, and the `TIMINT1` output must change then, without a
  read. Compute-on-read cannot do that. Lesson 4 posts one event at the
  next zero crossing. It must be cancelled and posted again on every
  `Load` write, enable, disable, re-base, `Control` change and
  `timclk_frequency` change.
- **When does each mode interrupt?** Free-running at each wrap through 0;
  periodic on the reload tick (reading (ii)); one-shot once.
  `Load = 0` interrupts at once (§2.2.8 note).
- **`IntEnable` is stored but unused.**
- **`BGLoad` (lesson 5).** The periodic formula applies the current `Load`
  to every reload since the reference point. Today a `Load` write also
  moves the reference point, so this is harmless. A `BGLoad` write changes
  `Load` without restarting the count; it will need a re-base, or an
  event, so that past periods keep the old value.
- **Accesses that are not 32 bits wide** (lesson 7), carried over from
  lesson 1.

## 13. Self-check

1. What does each counting field of `TimerXControl` do, and what is its
   reset value?
2. Where does DDI 0271D contradict itself about `TimerMode`, and which
   evidence decides it?
3. With TIMCLK at 1 MHz, divide by 16, 16-bit mode and `Load`
   `0xABCD0003`, what does `Value` read after 64 µs in free-running,
   periodic and one-shot mode?
4. Why is `floor(SIM_time × f)` wrong at cycle 249, and why did the tests
   not notice?
5. Why does the periodic formula use the held count for the first
   countdown but `Load` afterwards?
6. What goes wrong if a prescale change while enabled does not re-base?
7. Why must the `Timer1Value` attribute not return the live count?

## 14. Progress

| Topic | Level shown in this session |
|---|---|
| `TimerXControl` fields and the `TimerMode` contradiction | Can explain |
| DML `field` declarations and a register-level `write` | Implemented once, from a given snippet |
| 16-bit wrap keeping the high half; interpretation A | Can implement independently (from a sketch) |
| Prescaler, the undefined encoding, `log spec_viol` | Can implement independently; `spec_viol` implemented once |
| Exact edge counting from Simics cycles | Implemented from a sketch; can explain |
| Periodic reload and one-shot halt on compute-on-read | Can implement independently (derived the formulas) |
| Re-basing on live changes; attribute `set` override | Implemented once |
| Checkpoint state versus software-visible state | Can explain |
| Predicting `Value` for any mode, size and prescale | Shown: every prediction for modes, sizes and prescales matched |
| Finding boundary bugs (floating-point floor, held zero) | Encountered: the tutor found both; the learner reproduced and fixed them |
| DML events and `after` | Encountered (lesson 2); still unused |

## 15. Next lesson

Lesson 4, *Interrupts*: raw and masked interrupt status, `IntEnable`,
clearing by a write to `IntClr`, and a level interrupt output `TIMINT1`
connected to a receiver. It starts from
[`snapshots/lesson-03-end.dml`](../snapshots/lesson-03-end.dml); its prompt
is [`prompts/lesson-04-start.md`](../prompts/lesson-04-start.md).
