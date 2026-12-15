# Lesson 7 start prompt

Paste the text below into a new agent session opened on this repository.
Fill in "About me" first, or delete those lines.

```text
Lesson 7 of the SP804 project: identification and integration.

Use the teaching revision already recorded for this session. If none,
run git fetch --no-tags origin main once from simics/ and record the
hash from git rev-parse FETCH_HEAD. If the fetch fails, warn me and use
git rev-parse origin/main instead. If unavailable, ask for the files.
Use git show <recorded-commit>:<path> for AGENTS.md, BRIEF.md and all
prompts and templates. They supersede older teaching rules here. Stay
on my branch and preserve my model, tests and work in progress.

Start with two or three questions from the Self-check in the lesson 6
chapter. Wait for my answers and discuss them before introducing new material.

Let me edit unless I explicitly ask you to. Review each change with me.
Before every build, test or experiment, ask for my prediction, wait for
my answer and compare it with the result.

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
- DML 1.4 reference manual: §3.6.6 Register Banks, §3.6.7.1 Mapping
  Addresses To Registers, §4.13 Bank objects (the partial and overlapping
  parameters, unmapped_read and unmapped_write) and §5.5.2 signal_connect.
  Check the shipped Simics Reference Manual entry for memory-space and its
  map attribute before writing the test.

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

Already established in earlier lessons
(lessons/lesson-01-reading-a-specification.md to
lessons/lesson-06-two-timers.md):
- Can independently implement the periodic and one-shot counting
  formulas used when reading Value (lesson 3).
- Can explain exact edge counting from integer cycles and how to
  re-base a running counter (lessons 3 and 5), including two timers
  sharing one clock (lesson 6).
- The zero-arrival event and rescheduling after every state change:
  implemented with guidance in lesson 4; can explain, including when a
  change moves the next arrival (lesson 5).
- Raw versus masked status, a level interrupt, clearing through IntClr:
  can explain.
- connect, signal_connect and set_level: implemented from a sketch
  (lesson 4); TIMINTC as the OR of the masked outputs implemented from a
  sketch, with the single update site in update_irq() explained
  (lesson 6).
- Can predict Value for both write orders tested in lesson 5 and
  explain RIS and the next raise for the BGLoad interrupt scenarios
  tested there.
- Which resources the two timers share and which belong to each timer,
  from Figure 2-1 and §§2.2.2 and 2.2.4: can explain (lesson 6).
- Predicting TIMINT1, TIMINT2 and TIMINTC for a mix of timer states:
  can explain, shown through predictions (lesson 6).
- configuration = "none" and get() for a register without its own state:
  implemented from a sketch; can explain (lesson 5).
- Reusing a timer with DML templates while keeping the bank's register
  names: can implement independently (lesson 6).
- Attribute names of registers inside groups: can explain (lesson 6).
- Checkpoint compatibility of internal names: can explain (lesson 6),
  shown by restoring a lesson 5 checkpoint and by renaming its pending
  event. Renaming a saved variable and checkpoint migration are not
  tested. Keep the bank register names, the connect names, the saved
  variable names and the saved event names stable.
- Writing tests from a scenario outline: can implement independently.
- Mutation checks: can explain; performed when suggested.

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
  address order (0x04 0x18 0x14 0x00 0x0D 0xF0 0x05 0xB1, from the
  module README; confirm each value against Table 3-1 and
  §§3.2.8–3.2.9 before writing the test), check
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
