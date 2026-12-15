# Lesson 7 start prompt

Paste the text below into a new agent session opened on this repository.
Fill in "About me" first, or delete those lines.

```text
Lesson 7 of the SP804 project: identification and integration.

About me (fill in or delete):
- Background: <for example, software engineer with no hardware experience>
- Pace: <for example, one hour through the first identification test>
- Mode: desk. Follow simics/modules/sp804/prompts/desk-mode.md.

Objective:
Add the peripheral and PrimeCell identification (ID) registers and the
integration test registers. Map the bank into a Simics memory space and
define how the model handles access sizes and reserved addresses.

Read first, with me:
- ARM DDI 0271D, Preface "Register fields", §2.2.9 Identification
  Registers, Table 3-1, §3.2.8 Peripheral Identification Registers
  (TimerPeriphID0–3) and §3.2.9 PrimeCell Identification Registers
  (TimerPCellID0–3). Check the access notes as well as the reset values.
- §4.1 Integration test harness overview and §4.3 Test registers
  (TimerITCR and TimerITOP). Trace all three outputs in both modes.
- DML 1.4 reference manual on banks, register access, partial accesses
  and signal_connect (§5.5.2). Check the shipped Simics Reference Manual
  entry for memory-space and its map attribute before writing the test.

Start from:
- Personal branch from sp804-lesson-06 after publication.
- Snapshot: simics/modules/sp804/snapshots/lesson-06-end.dml.
- Startup script: none yet. Tests create their own devices and clocks.
- From simics/, activate .venv, build with make sp804 and check the
  baseline with ./bin/test-runner modules/sp804/test.
- The 25 passing tests in simics/modules/sp804/test/ are
  - s-load.py
  - s-timer1-bgload-interrupt.py
  - s-timer1-bgload-zero.py
  - s-timer1-bgload.py
  - s-timer1-counting.py
  - s-timer1-exact-ticks.py
  - s-timer1-interrupt-registers.py
  - s-timer1-interrupt-reschedule.py
  - s-timer1-interrupt-signal.py
  - s-timer1-interrupt-snapshot.py
  - s-timer1-interrupt-timing.py
  - s-timer1-load-zero.py
  - s-timer1-oneshot.py
  - s-timer1-periodic.py
  - s-timer1-prescale.py
  - s-timer1-reconfigure.py
  - s-timer1-registers.py
  - s-timer1-size.py
  - s-timer1-timclk-faster.py
  - s-timer1-timclk-slower.py
  - s-timer2-interrupt.py
  - s-timer2-registers.py
  - s-timers-isolation.py
  - s-timers-timclk.py
  - s-timers-timintc.py

Already established in earlier lessons:
- Lesson 1 (lessons/lesson-01-reading-a-specification.md) covers the
  register map and direct bank accesses. Lessons 2 and 3 cover simulated
  time, counting modes, width and prescaling.
- Lesson 4 (lessons/lesson-04-interrupts.md) covers raw and masked
  status and level signals. Lesson 5 (lessons/lesson-05-reload-semantics.md)
  explains shared Load and BGLoad storage.
- Lesson 6 (lessons/lesson-06-two-timers.md) covers the shared templates,
  independent counters, shared clock, combined output and checkpoint
  experiment. Keep the bank names and saved event names stable.

Open questions carried over:
- How should partial writes work? A narrow BGLoad write currently merges
  bytes with Load through get(). Distinguish the manual's access rules
  from the model's chosen response to unsupported accesses.
- What if changing width exposes zero while the timer is enabled?
- What does BGLoad do in free-running, one-shot and 16-bit modes?
- How should TIMINTC reflect a high TIMINT1 restored from a pre-lesson-6
  checkpoint? The previous experiment covered a future expiration only.
- When should separate TIMCLKEN1 and TIMCLKEN2 inputs replace the
  assumption that both prescalers see all TIMCLK edges?

New design question for lesson 7:
- When §4.3 lets the test registers drive the outputs, how should
  update_irq() handle a normal expiration, clear or mask change? What
  should drive TIMINT1, TIMINT2 and TIMINTC on leaving test mode?

By the end I should be able to:
- explain how software identifies the device and why test mode exists,
- implement the ID registers and a memory-space mapping independently,
- predict the result of a mapped access and all three interrupt levels
  before running each experiment.

Done when:
- Tests in simics/modules/sp804/test/ read the eight ID registers in
  address order (0x04 0x18 0x14 0x00 0x0D 0xF0 0x05 0xB1), check
  integration test outputs and the return to normal operation, reach
  the bank through a memory space, and exercise the documented handling
  of non-word accesses and reserved addresses.
- The full suite passes with ./bin/test-runner modules/sp804/test.
- Write lessons/lesson-07-identification-and-integration.md from
  prompts/lesson-summary.md, save snapshots/lesson-07-end.dml, and
  write prompts/lesson-08-start.md from prompts/lesson-start.md.
- Update the module README lesson table and known simplifications.
- Commit in small steps that name the sources.
```
