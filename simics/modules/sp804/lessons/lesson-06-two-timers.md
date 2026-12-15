# Lesson 6: Two timers

Hardware references are to the [ARM Dual-Timer Module (SP804) Technical
Reference Manual](https://documentation-service.arm.com/static/5e8e2102fd977155116a4aef),
ARM DDI 0271D. DML references are to the Device Modeling Language 1.4
reference manual shipped with Simics Base 7. The checkpoint experiment
used Simics 7 build 7214. We used no open-source device code.

## 1. Objective

Start with [lesson 5](lesson-05-reload-semantics.md) and make a second
countdown run on the same device. Software can now program either timer
without disturbing the other. A receiver can listen to either individual
interrupt or to a single combined interrupt. The original timer 1 tests
and a saved countdown give us two ways to check what survived the change.

## 2. The hardware

Trace the two paths in Figure 2-1 (p. 2-4) from left to right.
Sections 2.2.2 and 2.2.4 explain how two counters can run at different
rates even though they share a clock.

| Shared by the module | Independent for each timer |
|---|---|
| Bus clock `PCLK` times register accesses | Seven registers hold or expose each timer's state |
| Counting clock `TIMCLK` supplies rising edges | `TIMCLKEN1` and `TIMCLKEN2` select which edges count |
| Both receive the same source clock | Each `TimerPre` selects a prescaler of 1, 16 or 256 before its counter (§2.2.5, Table 3-2) |
| Combined output `TIMINTC` | Outputs `TIMINT1` and `TIMINT2` (Table A-2) |

We predicted that adding `0x20` to each timer 1 offset would give the
timer 2 map with identical reset values. Table 3-1 (p. 3-2) confirms
all seven entries. Offsets are bytes from the device's base address.

| Timer 1 offset | Timer 2 offset | Timer 2 register | Reset |
|---|---|---|---|
| `0x00` | `0x20` | `Timer2Load` | `0x00000000` |
| `0x04` | `0x24` | `Timer2Value` | `0xFFFFFFFF` |
| `0x08` | `0x28` | `Timer2Control` | `0x20` |
| `0x0C` | `0x2C` | `Timer2IntClr` | Write-only, no reset value |
| `0x10` | `0x30` | `Timer2RIS` | 0 |
| `0x14` | `0x34` | `Timer2MIS` | 0 |
| `0x18` | `0x38` | `Timer2BGLoad` | 0 |

Reaching zero sets raw interrupt status (RIS). Masked interrupt status
(MIS) is RIS AND the interrupt enable bit `IntEnable`. MIS drives the
individual output. Any write to that timer's `IntClr` clears its pending
interrupt (§§2.2.7, 3.2.4–3.2.6). Figure 2-1 and Table A-2 show the
combined output. It is high whenever either individual output is high.

| Case | State after the action | MIS1 | MIS2 | TIMINTC |
|---|---|---:|---:|---:|
| 1 | Both expired, only timer 2 unmasked | 0 | 1 | 1 |
| 2 | Both expired and unmasked, then clear timer 1 | 0 | 1 | 1 |
| 3 | Clear timer 2 as well | 0 | 0 | 0 |
| 4 | Only timer 1 expired and its interrupt is masked | 0 | 0 | 0 |

In cases 1–3, combining raw status would happen to give the same answers.
Only case 4 has a pending raw interrupt with **both outputs low**. That
is the case to try first when testing the choice of inputs to the OR.

## 3. New terms

- A **clock enable** lets an input clock edge reach a particular prescaler.
  A **prescaler** counts accepted edges to produce slower counter ticks.
- An **active-high** signal requests service at level 1. A logical **OR**
  produces 1 when at least one input is 1, including when both are 1.
- A **register bank** is the Simics object that serves register accesses.
  An **attribute** is a named property of a Simics object.
- A DML **group** gives related objects a place in the object hierarchy.
  A **template** supplies declarations and behavior to each object that
  uses it. An **object array** declares several objects indexed by number.
- To **re-base** a counter, save its current count and the cycle at which
  that count was observed. Future calculations start from this pair.
- A **checkpoint** saves a simulation's configuration, including pending
  events on the clock. An **event class** names the operation Simics must
  find again to deliver a saved event.
- A **mutation check** deliberately introduces one mistake, verifies that
  a test detects it, then restores the correct model.

## 4. Mental model

Think of two independent countdowns listening to one clock. Follow the
signal from each pending bit through its own mask **before** joining them.

```text
          +-> enable 1 -> prescaler 1 -> counter 1 -> RIS1 AND IntEnable1 -> TIMINT1 --+
TIMCLK ---+                                                                          OR -> TIMINTC
          +-> enable 2 -> prescaler 2 -> counter 2 -> RIS2 AND IntEnable2 -> TIMINT2 --+
```

Clearing one pending bit cannot lower the combined line while the other
timer still requests service. The drawing shows hardware. Section 11
explains which clock inputs the model omits.

## 5. Modeling decisions

### Find the public names before moving registers

The existing tests use `bank.Timer1RIS`, match `Timer1Value` in log
messages, and connect to `dev.TIMINT1`. We also wanted to keep
`timclk_frequency`. The bank itself is an object in this Simics release.
We tried a temporary register inside `bank regs` and rebuilt after each
change (DML §§3.6.12, 4.1.1).

```dml
group timer2 {
    register Timer2Load size 4 @ 0x20;
}
```

| Experiment | Predicted and observed attribute on `dev.bank.regs` |
|---|---|
| Plain group | `timer2_Timer2Load` |
| Same register with `param name = "Timer2Load";` in its body | `timer2_Timer2Load` |

There was no child object `dev.bank.regs.timer2`. Naming the register
explicitly left the group prefix intact. We removed the prototype.

### Keep the register map visible

An array of groups (DML §3.14) makes the offset arithmetic easy.
Two named groups using a template (§§3.6.12, 3.7) make the connections
to the two existing sets of names easy to inspect. Putting registers
inside either design raises the naming problem. We chose named groups
for the counter methods and kept the registers directly on the bank.

Each timer still has seven register declarations and a group listing
the registers and other objects its methods need. Compare those lines
with Table 3-1. The small amount of repetition lets a reviewer check
each name and offset directly. Register behavior, counting arithmetic,
event scheduling and interrupt handling each have one implementation.
Each timer owns its state. A wiring error can still compile, which is
why the isolation test uses two timers on **one** device.

### Keep the names used by saved simulations

Timer 1 retains `base_cycles` and `timer1_zero`. Timer 2 adds
`timer2_base_cycles` and `timer2_zero`. The saved cycle belongs with
the stored count. Changing its name risks losing that pairing on restore.
We tested the event name separately. The checkpoint actually contains
`timer1_zero`, and changing it prevented the entire configuration from
loading (§9). We did not try renaming the saved cycle independently.

### Update all outputs from one place

In normal operation four paths can change the inputs to MIS. Each
already calls `update_irq()` after the change.

| Path | Effect | Source |
|---|---|---|
| Expiration event | Set RIS | §2.2.7 |
| Direct Load write with an active count of zero | Set RIS immediately in this model | §§2.2.8, 3.2.1 |
| IntClr write | Clear RIS | §3.2.4 |
| Control write | Can change IntEnable | Table 3-2, §3.2.6 |

Calling `update_combined()` there covers both timers. It reads the two
masked values even when no individual receiver is connected. Direct
Simics attribute changes take a different path (§11).

### Change one frequency without rewriting elapsed time

One `timclk_frequency` represents the shared source (§2.2.2). Each
prescaler remains independent. When the frequency changes, first re-base
each running timer using the old frequency. Store the new frequency
once, then reschedule each running timer. Each saved count now describes
the same instant, even when the two deadlines differ.

## 6. The DML

The excerpts below come from [the model](../sp804.dml). DML §3.7 and
§3.17.2 describe templates and their declarations. A register selects its
behavior and supplies the counter object as a parameter.

```dml
register Timer2Load size 4 @ 0x20 is timer_load { param counter = timer2; }
```

The declaration `group timer2 is timer_counter` (DML §3.6.12) binds the
shared methods to specific objects. Three lines inside that group
explain why a timer 2 write must leave timer 1 alone.

```dml
param irq = TIMINT2;
param origin_cycle = dev.timer2_base_cycles;
param expiry = timer2_zero;
```

Inside the Control template, `this.name` (DML §4.1.1) identifies the
register executing the write. The two undefined-prescale warnings can
therefore be distinguished even though they come from the same bank.

The standard library's `signal_connect` (DML §5.5.2) stores the level
in `signal.high`. The receiver sees a transition only when the level
changes. The two one-bit results of `masked()` make bitwise OR sufficient.

```dml
method update_combined() {
    TIMINTC.set_level(timer1.masked() | timer2.masked());
}
```

## 7. Running it

From `simics/`, use a fresh process after rebuilding.

```bash
source .venv/bin/activate
make sp804
./simics --batch-mode -e '@SIM_create_object("sp804", "dev", [])' \
    -e '@print(sorted(a for a in dir(conf.dev.bank.regs) if "Timer" in a))' -e quit
./bin/test-runner modules/sp804/test
```

The build produces `sp804.so`. The listing shows six attributes per timer.
Each `BGLoad` uses the corresponding `Load` storage and has
`configuration = "none"` (lesson 5). The suite reported 25 passing tests.

```text
['Timer1Control', 'Timer1IntClr', 'Timer1Load', 'Timer1MIS', 'Timer1RIS', 'Timer1Value', 'Timer2Control', 'Timer2IntClr', 'Timer2Load', 'Timer2MIS', 'Timer2RIS', 'Timer2Value']
```

### Reproduce the one-off checkpoint check

Use a clean lesson 6 model on a personal branch. The following blocks
run in the same shell from `simics/`. They keep scripts and generated
files in a fresh temporary directory. The procedure rebuilds two
versions of the module, so run it separately from the regular suite.
The Simics Reference Manual describes `write-configuration` and
`read-configuration`. We leave receivers disconnected so the new
process needs no Python recorder class.

```bash
source .venv/bin/activate
d=$(mktemp -d)
export SP804_CHECKPOINT="$d/l5.ckpt"
cat > "$d/save.py" <<'PY'
import os
import cli
import dev_util
import simics

clk = simics.pre_conf_object('clk', 'clock')
clk.freq_mhz = 1
timer = simics.pre_conf_object('timer', 'sp804')
timer.queue = clk
simics.SIM_add_configuration([clk, timer], None)
clk = simics.SIM_get_object('clk')
bank = simics.SIM_get_object('timer').bank.regs

def reg(offset):
    return dev_util.Register_LE(bank, offset, size=4)

reg(0x00).write(10)
reg(0x08).write(0xE2)
simics.SIM_continue(4)
print('cycle', simics.SIM_cycle_count(clk), 'Timer1Value', reg(0x04).read())
print('clk.time_queue', clk.time_queue)
checkpoint = os.environ['SP804_CHECKPOINT']
cli.run_command(f'write-configuration "{checkpoint}"')
PY
cat > "$d/load.py" <<'PY'
import os
import cli
import dev_util
import simics

checkpoint = os.environ['SP804_CHECKPOINT']
cli.run_command(f'read-configuration "{checkpoint}"')
clk = simics.SIM_get_object('clk')
timer = simics.SIM_get_object('timer')

def read(offset):
    return dev_util.Register_LE(timer.bank.regs, offset, size=4).read()

print('cycle', simics.SIM_cycle_count(clk), 'Timer1Value', read(0x04))
print('clk.time_queue', clk.time_queue)
print('Timer2 Load Value Control RIS', [hex(read(n)) for n in (0x20, 0x24, 0x28, 0x30)])
print('TIMINTC', timer.TIMINTC)
for cycle in (9, 10):
    simics.SIM_continue(cycle - simics.SIM_cycle_count(clk))
    print('cycle', simics.SIM_cycle_count(clk), 'Timer1RIS', read(0x10))
PY
```

Save a periodic 32-bit timer with interrupts enabled (`0xE2`, Table
3-2). Four cycles into a ten-tick period, predict what the queue holds.
The guard below checks that the working model matches the committed
version before temporarily replacing it. The exit trap restores the
source if an intermediate command fails. Rebuild after any interruption.

```bash
(
    set -e
    model=modules/sp804/sp804.dml
    git diff --exit-code HEAD -- "$model"
    git diff --cached --exit-code -- "$model"
    trap 'git checkout -- "$model"' EXIT
    cp modules/sp804/snapshots/lesson-05-end.dml "$model"
    make sp804
    ./simics --batch-mode "$d/save.py" -e quit
    zgrep timer1_zero "$d/l5.ckpt/config.gz"
    git checkout -- "$model"
    make sp804
    ./simics --batch-mode "$d/load.py" -e quit

    # Deliberately break the saved event name. This restore should fail.
    sed -i 's/timer1_zero/timer1_expiry/g' "$model"
    make sp804
    rc=0
    ./simics --batch-mode "$d/load.py" -e quit || rc=$?
    echo "Simics exit status $rc"
    git checkout -- "$model"
    trap - EXIT
    make sp804
    ./simics --batch-mode "$d/load.py" -e quit
    git status --porcelain
)
```

Section 9 gives the expected output and the failure message. A clean
checkout produces no final status lines. Recreating the checkpoint
keeps a version-specific Simics file out of the repository.

## 8. Tests

The [interrupt fixture](../test/interrupt_fixture.py) defaults to timer 1.
Selecting timer 2 adds `0x20` to each offset and connects the recorder to
`TIMINT2`. Each fixture instance creates a device. The three dual-timer
tests therefore create one device explicitly and attach separate recorders
to its outputs. Each recorder saves the direction and cycle of a transition.

| New test | What it checks | DDI 0271D |
|---|---|---|
| [s-timer2-registers.py](../test/s-timer2-registers.py) | Reset values, Load readback through Value and BGLoad, and the model's register-specific warning for the undefined prescaler | Tables 3-1, 3-2, §§3.2.1–3.2.2, 3.2.7 |
| [s-timer2-interrupt.py](../test/s-timer2-interrupt.py) | Periodic countdown, reload, clear and second raise on TIMINT2 | §§2.2.6–2.2.7, 3.2.4, Table A-2 |
| [s-timers-isolation.py](../test/s-timers-isolation.py) | Programming, expiration, clearing and disabling one counter leave the other running independently | §2.2.2, Table 3-1 |
| [s-timers-timclk.py](../test/s-timers-timclk.py) | Both timers keep elapsed ticks and get new deadlines when their shared clock changes rate | §2.2.2 and the rate-change choice in §5 above |
| [s-timers-timintc.py](../test/s-timers-timintc.py) | A masked expiration, overlapping requests, both clears and the next periodic raise | Figure 2-1, §§3.2.4–3.2.6, Table A-2 |

## 9. Predictions and results

The naming experiments in §5 matched both predictions. The refactor
kept all 20 existing tests green. The first timer 2 test confirmed that
writing 100 to Load while disabled immediately exposes 100 in Value.
The suite then had 21 tests.

### Steps 1 and 2. Diagnostics and readback

We expected the new warning check to fail. The bank logged a specification
violation but its text lacked `Timer2Control`, so only 20 of 21 passed.
Adding `this.name` preserved the substring `TimerPre` used by timer 1.
Both warnings named their register and all 21 passed. Correcting the Load
comment changed no behavior, as predicted. The build and 21 tests passed.

### Step 3. Timer 2 alone

The fixture's default preserved 21 passes. With Load 5, a 1 MHz queue
clock and one timer tick per cycle, the new test gave 22 passes.

- **(a–b)** Predicted and observed Value was 3 at cycle 2, 5 at cycle 5
  and 3 at cycle 7. Periodic reload is visible on the zero tick (§2.2.6).
- **(c–d)** After clearing at 7, the receiver had recorded
  `[('raise', 5), ('lower', 7)]`. The next raise was at 10 as predicted.
  Clearing acknowledges the interrupt while the three remaining ticks
  continue (§3.2.4).
- **(e)** We predicted that wiring timer 2 to `TIMINT1` would leave the
  status checks intact but fail the call-list assertion in
  `expect_raise(5)` with an empty list. This was a prediction only.

### Step 4. Isolation

**(f–g)** Timer 1 starts at 5 and timer 2 at 8. Rewriting timer 2's
Load with 8 at cycle 2 restarts only its countdown (§3.2.1). Timer 1
reads 3 immediately afterwards. Timer 2 reads 5 at cycle 5 and 2 at
cycle 8. Timer 1 reloads at 5, counts once more and holds 4 after being
disabled at 6. Every prediction matched. At cycle 5 before clearing,
only timer 1 had raised. At 10 its history was
`[('raise', 5), ('lower', 5)]` and timer 2's was `[('raise', 10)]`.

**(h) Mutation 1.** Binding timer 2's `origin_cycle` to `dev.base_cycles`
made the cycle 2 read of Timer1Value fail first, exactly as predicted.
It returned 5 instead of 3. The write reset both time references while
timer 1's existing event stayed in the queue. Checking only the first
interrupt cycle would miss that error. The mutation gave 22/23 passes.
Restoring the binding gave 23/23.

### Step 5. One rate change

**(i–j)** Start from 10 and 20. At cycle 4 double TIMCLK from 1 to
2 MHz and leave the queue at 1 MHz. By cycle 6 each timer has counted
four old-rate ticks and four new-rate ticks. The predicted and observed
counts were 2 and 12. The receivers recorded raises at cycles 7 and 12.

**(k) Mutation 2.** Removing the guarded `timer2.rebase()` while retaining
`timer2.schedule()` left the second origin at zero. At cycle 6,
`timclk_edges(6) - timclk_edges(0)` now counts 12 ticks at the new rate.
The observed timer 2 count was 8 and the raise occurred at 10, both as
predicted. Timer 1 still read 2 and raised at 7. Only this test failed
(23/24). Restoring the re-base gave 24/24.

### Step 6. The combined interrupt

All 24 previous tests passed with the combined output added. None
connected a receiver to it. **(l)** The new test brought the total to
25. All predicted histories matched. Each arrow records a raise or
lower at the indicated cycle. The rows are cumulative.

| Cycle and action | TIMINT1 | TIMINT2 | TIMINTC |
|---|---|---|---|
| 3, timer 1 expires masked | — | — | — |
| 5, timer 2 expires | — | ↑5 | ↑5 |
| 6, unmask timer 1 | ↑6 | ↑5 | ↑5 |
| 7, clear timer 1 | ↑6 ↓7 | ↑5 | ↑5 |
| 8, clear timer 2 | ↑6 ↓7 | ↑5 ↓8 | ↑5 ↓8 |
| 9, timer 1 expires again | ↑6 ↓7 ↑9 | ↑5 ↓8 | ↑5 ↓8 ↑9 |

**(m–n)** With Load 3, timer 1 reaches zero at 3, 6 and 9. RIS sets
at 3 and stays set through 6. Unmasking immediately exposes it
(§3.2.6). No second event is needed while RIS remains set. The clear
at 7 lets the next arrival at 9 set RIS again.

**(o) Mutation 3.** Combining `timer1.raw_reg.val | timer2.raw_reg.val`
instead of the two masked values gave 24/25 passes. As predicted, case 4
failed first at cycle 3. The combined recorder had `[('raise', 3)]`
when we expected `[]`. Restoring the masked calculation gave 25/25.

### Step 7. Checkpoint compatibility

**(p)** The save and normal restore printed the same two lines.

```text
cycle 4 Timer1Value 6
clk.time_queue [[<the sp804 'timer'>, 'timer1_zero', None, None, 6]]
```

The final 6 means six cycles remaining. Inside `config.gz` we found
the serialized event and its name.

```text
events: ((timer,"timer1_zero",NIL,NIL,6))
```

The new registers had their reset values. The new connection had no
receiver. Timer 1 expired on schedule. All matched our predictions.

```text
Timer2 Load Value Control RIS ['0x0', '0xffffffff', '0x20', '0x0']
TIMINTC None
cycle 9 Timer1RIS 0
cycle 10 Timer1RIS 1
```

**(q) Mutation 4.** We predicted that renaming `timer1_zero` to
`timer1_expiry` would lose the event. We underestimated the damage.
The entire restore failed. Simics deleted the partially created objects
and exited with status 1. The exact error was

```text
Failed reading configuration: Error writing '[[<the sp804 'timer'>, 'timer1_zero', None, None, 6]]' to the "events" attribute in the 'clk.vtime.cycles' object of the 'cycle-counter' class: Adding event for timer: timer1_zero has not been registered as an event class in sp804
This has left the configuration system in an inconsistent state.
Restarting Simics is recommended.
```

Restoring the event name, rebuilding and starting a fresh process
allowed the same checkpoint to load and expire at cycle 10 again.

**(r) Reasoning only.** An event waiting for a future expiration differs
from an interrupt already high. In the latter case a lesson 5 checkpoint
can save `TIMINT1` high but contains no `TIMINTC.signal.high`. We expect
the new level to default low. Connecting a receiver later only signals
a raise if the saved level is high (DML §5.5.2 and the shipped
`signal_connect` implementation). That receiver would miss the existing
request. The experiment in (p) checked a disconnected attribute and a
future expiration. It did not test migration of an asserted interrupt.

## 10. Mistakes and how they were found

- The starting question called the attribute `regs_Timer1Load`.
  The bank example in DML §3.6.7.3 led us to check the owner. In this
  release it is `Timer1Load` on `dev.bank.regs`. The tutor's
  `list-attributes dev.bank.regs substr = Timer` returned an empty table.
  Python's `dir` on the bank showed the names (§7).
- The first refactor produced conflicting definitions of `init_val` and
  `configuration`. Explicitly inheriting `register` in the register
  templates established which defaults the template overrides (DML §3.7).
- The tutor and the old comment classified immediate readback as a
  simplification. Reading §§3.2.1–3.2.2 together separated the visible
  Value update from the internal load. Only the timing of counting is
  simplified here.
- The tutor's first isolation outline pointed to cycle 0. Writing zero
  over an existing zero origin changes nothing. Rewriting Timer2Load
  after two elapsed ticks exposed the shared-base error.
- We treated the event name as a private implementation detail. The
  failed restore and the saved `events` entry show why it must stay stable.

## 11. Simplifications

1. **Clock enables.** One `timclk_frequency` models shared TIMCLK.
   We omit `TIMCLKEN1` and `TIMCLKEN2` (§§2.2.2, 2.2.4). Both prescalers
   receive the same enabled edges. This supports different divisors
   without simulating two independently gated streams of clock edges.
2. **Restored and injected state.** Direct Simics attribute writes bypass
   the register methods and output updates. Restoring an older checkpoint
   does not recompute TIMINTC for an already pending unmasked interrupt.
   A migration fix needs a separate restore test for a high signal before
   changing how saved signal levels are reconstructed.

Both timers inherit the [earlier modeling choices](../README.md#known-simplifications).
In particular, Value reflects a Load write immediately (§3.2.2).
Hardware loads the counter on the next rising TIMCLK edge with its clock
enable high (§3.2.1). Counting from the next divided tick after the write
can put the model's first decrement and interrupt about one enabled edge
early. The manual gives no exact difference.

## 12. Remaining questions

- What should partial accesses do, especially a partial BGLoad write
  that merges bytes with Load through `get()`?
- What if a width change exposes zero while the timer is running?
- How does BGLoad behave in free-running, one-shot and 16-bit modes?
- How should we restore TIMINTC from a checkpoint with only TIMINT1 high?
- When do we need separate TIMCLKEN1 and TIMCLKEN2 inputs?
- How will integration test mode take over all three outputs and return
  them to normal interrupt handling (§4.3)?

## 13. Self-check

1. Which inputs let two counters sharing TIMCLK run at different rates?
2. Why keep explicit register declarations when both timers use templates?
3. Which pending interrupt arrangement distinguishes raw OR from masked OR?
4. Why does writing Load at cycle 2 reveal a bug that cycle 0 hides?
5. Why must both re-bases precede the assignment to `timclk_frequency`?
6. How could a renamed event break a restore even with all registers intact?

## 14. Progress

| Topic | Level | Evidence from this session |
|---|---|---|
| Shared and per-timer resources | Can explain | Sorted the signals and counters from Figure 2-1 and §§2.2.2, 2.2.4 |
| Reuse with DML templates | Can implement independently | Designed and implemented the refactor after the naming experiment, preserved public names and passed 20/20 |
| Grouped register names | Can explain | Predicted and ran both naming experiments |
| TIMINTC as the OR of masked outputs | Can explain | Implemented from a sketch and traced the four paths to the single update site |
| Predicting all three outputs | Can explain | Predicted the histories in (g) and (l) correctly |
| Re-basing two timers | Can explain | Traced (k) through `timclk_edges` |
| Mutation checks | Can explain | Performed suggested checks (h), (k), (o) and (q), predicted (e) only and underestimated the scope of (q) |
| Checkpoint compatibility of internal names | Can explain | Checked (p), (q) and the saved event in `config.gz`, reasoned through (r) |
| Writing tests from scenarios | Can implement independently | Wrote five new tests from supplied scenarios |

## 15. Next lesson

Lesson 7, *Identification and integration*, starts from
[the lesson 6 snapshot](../snapshots/lesson-06-end.dml). Follow
[the lesson 7 prompt](../prompts/lesson-07-start.md) to add identification
and integration test registers, map the bank into a memory space and
test access sizes and reserved addresses.
