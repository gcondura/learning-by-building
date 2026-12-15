# Lesson 8 start prompt

Paste the text below into a new agent session opened on this repository.
Fill in "About me" first, or delete those lines.

```text
Lesson 8 of the SP804 project: validating against software.

Use the teaching revision already recorded for this session. If none,
run git fetch --no-tags origin main once from simics/ and record the
hash from git rev-parse FETCH_HEAD. If the fetch fails, warn me and use
git rev-parse origin/main instead. If unavailable, ask for the files.
Use git show <recorded-commit>:<path> for AGENTS.md, BRIEF.md and all
prompts and templates. They supersede older teaching rules here. Stay
on my branch and preserve my model, tests and work in progress.

Start with two or three questions from the Self-check in the lesson 7
chapter. Wait for my answers and discuss them before introducing new material.

Let me edit unless I explicitly ask you to. Review each change with me.
Before every build, test or experiment, ask for my prediction, wait for
my answer and compare it with the result.

About me (fill in or delete):
- Background: <for example, software engineer with no hardware experience>
- Pace: <for example, one hour through the first replayed driver sequence>
- Mode: desk. Follow simics/modules/sp804/prompts/desk-mode.md.

Objective:
Walk through what the Linux timer-sp804 driver writes and reads, and check
the model against those sequences: the clocksource (a free-running counter
software reads) and the clockevent device in periodic and one-shot modes.
Record every place where the driver relies on behavior the model chose
rather than behavior the manual guarantees.

Read first, with me:
- Linux drivers/clocksource/timer-sp804.c and timer-sp.h (GPL-2.0: read
  only, never copy code or comments; describe the behavior in our own
  words and cite file and function). The module README gives the address.
  Note which kernel version or commit was read.
- ARM DDI 0271D chapter 3 for every register the driver touches, and
  Table 3-2 for each Control value it writes. Decode each value bit by bit
  before predicting its effect.
- Check whether the driver, or the bus code that probes it, reads the
  identification registers (§§3.2.8–3.2.9).

Start from:
- Personal branch from sp804-lesson-07 after publication.
- Snapshot: simics/modules/sp804/snapshots/lesson-07-end.dml.
- Startup script: none yet. Tests create their own devices, clocks and,
  where they need one, a memory space.
- From simics/, activate .venv, build with make sp804 and check the
  baseline with ./bin/test-runner modules/sp804/test.
- The 29 passing tests in simics/modules/sp804/test/ are
  - s-access-size.py
  - s-id-registers.py
  - s-integration-test.py
  - s-load.py
  - s-memory-map.py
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
lessons/lesson-07-identification-and-integration.md):
- Can independently implement the periodic and one-shot counting
  formulas used when reading Value (lesson 3).
- Can explain exact edge counting from integer cycles and how to
  re-base a running counter, including two timers sharing one clock
  (lessons 3, 5 and 6).
- The zero-arrival event and rescheduling after every state change:
  implemented with guidance in lesson 4; can explain (lesson 5).
- Raw versus masked status, a level interrupt, clearing through IntClr:
  can explain.
- Reusing a timer with DML templates while keeping the bank's register
  names: can implement independently (lesson 6).
- Checkpoint compatibility of internal names: can explain (lesson 6).
  Keep the bank register names, the connect names, the saved variable
  names and the saved event names stable.
- How software identifies the device from the peripheral and PrimeCell
  IDs: can explain (lesson 7).
- ID registers with the constant template: can explain; implemented from
  a sketch (lesson 7).
- Memory-space mapping: can explain, including which object rejects an
  access outside the mapping and which handles a reserved address;
  implemented from an outline (lesson 7).
- partial, overlapping and the unmapped_read/unmapped_write override:
  can explain; the override implemented from a sketch (lesson 7).
- Integration test mode and the single output update site
  update_outputs(): can implement independently (lesson 7).
- Predicting TIMINT1, TIMINT2 and TIMINTC, including in test mode: can
  explain, shown through predictions (lessons 6 and 7).
- Separating specification checks from model choices in tests: can
  implement independently (lesson 7).
- Writing tests from a scenario outline: can implement independently.
- Mutation checks: can explain; performed and predicted when suggested.

Open questions carried over:
- Timer1Control and Timer2Control still store reserved bits as written
  (lesson 3). Does the driver ever write them? The lesson 7 TimerITCR
  mask shows the fix.
- Should a one written to a reserved bit of TimerITCR or TimerITOP log a
  spec-viol?
- Should inquiry (debugger) accesses follow the same rules as real
  accesses? A reserved inquiry read throws; a narrow one returns bytes.
- What if changing width exposes zero while the timer is enabled?
- What does BGLoad do in free-running, one-shot and 16-bit modes? Does
  the driver use BGLoad at all?
- How should restore recompute the outputs from a pre-lesson-6
  checkpoint with TIMINT1 high? update_outputs() is now the place.
- When should separate TIMCLKEN1 and TIMCLKEN2 inputs replace the
  assumption that both prescalers see all TIMCLK edges?

New question for lesson 8:
- For each driver step, is the result the model gives guaranteed by
  ARM DDI 0271D, or one of the model's documented choices (module README,
  "Known simplifications")? Would the driver behave differently on
  hardware?

By the end I should be able to:
- explain what the driver expects of each register it touches, citing the
  manual section that guarantees it;
- turn a driver sequence into a test independently;
- predict Value, RIS, MIS and the interrupt levels at each step of a
  replayed sequence before running it.

Done when:
- Tests in simics/modules/sp804/test/ replay, through a memory space, the
  driver's clocksource setup and read, and its clockevent setup in
  periodic and one-shot modes, checking values and interrupts.
- The full suite passes with ./bin/test-runner modules/sp804/test.
- Write lessons/lesson-08-validating-against-software.md from
  prompts/lesson-summary.md and save snapshots/lesson-08-end.dml.
  Lesson 8 is the last lesson in the current outline: instead of a next
  prompt, list follow-up work in the chapter's "Next lesson" section.
- Update the module README lesson table and known simplifications.
- Commit in small steps that name the sources.
```
