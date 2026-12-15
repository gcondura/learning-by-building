# Lesson 3 start prompt

Paste the text below into a new agent session opened on this repository.
Fill in "About me" first, or delete what you do not want to say.

```text
Lesson 3 of the SP804 project: control and modes.

Use the teaching revision already recorded for this session. If none,
run git fetch --no-tags origin main once from simics/ and record the
hash from git rev-parse FETCH_HEAD. If the fetch fails, warn me and use
git rev-parse origin/main instead. If unavailable, ask for the files.
Use git show <recorded-commit>:<path> for AGENTS.md, BRIEF.md and all
prompts and templates. They supersede older teaching rules here. Stay
on my branch and preserve my model, tests and work in progress.

Start with two or three questions from the Self-check in the lesson 2
chapter. Wait for my answers and discuss them before introducing new material.

Let me edit unless I explicitly ask you to. Review each change with me.
Before every build, test or experiment, ask for my prediction, wait for
my answer and compare it with the result.

About me (fill in or delete):
- Background: <for example: software engineer, no hardware experience>
- Pace: <for example: one hour; stop after the first passing test>
- Mode: desk; follow simics/modules/sp804/prompts/desk-mode.md.

Objective:
Give Timer1Control all of its fields: free-running, periodic and one-shot
modes; 16- and 32-bit counter sizes; prescale 1, 16 and 256. Keep the
compute-on-read design from lesson 2 and decide where each mode fits it.
Interrupt enable (IntEnable) is stored but has no effect until lesson 4.

Read first, with me (ARM DDI 0271D; I have my own copy):
- 2.2.5: the prescaler and the effective timer clock rate.
- 2.2.6: free-running, periodic and one-shot modes, and the reset state
  (16-bit, free-running, prescale 1).
- 2.2.8 and Table 2-1: programming the interval and the prescale settings.
- The note in 3.2.2 about Value in 16-bit mode.
- 3.2.3 and Table 3-2: every field of TimerXControl. Ask me to write
  down the TimerMode value for each mode from the table, then compare
  it with the reset summary and both mode descriptions in 2.2.6.
  Wait for my reading before explaining yours.
Also, from the DML 1.4 reference manual shipped with Simics: 3.6.7.4
Fields, 4.15 Field objects, and 4.16 Templates for registers and fields.

Start from:
- Personal branch from the previous tag: sp804-lesson-02.
- Snapshot: simics/modules/sp804/snapshots/lesson-02-end.dml. Run make sp804.
- Startup script: none yet; tests create the device and a clock themselves.
- Tests that already pass: test/s-load.py; test/s-timer1-registers.py;
  test/s-timer1-counting.py (Control resets to 0x20; enable, hold and
  resume; reload while enabled; 32-bit wrap).

Already established in earlier lessons
(lessons/lesson-01-reading-a-specification.md,
lessons/lesson-02-counting-in-simulated-time.md):
- Simulated time, clock objects and the queue attribute: can explain.
- Compute on read versus tick per cycle, and edge counting with
  floor(now*f) - floor(base*f): can explain.
- Enable, hold, wrap and reload with compute-on-read: can implement
  independently (from a sketch).
- DML uint64_attr attribute, saved variable and read override:
  implemented once each.
- Tests with a clock, queue and SIM_continue: can implement independently.
- DML events and after statements: encountered.

Open questions carried over:
- The reset state is 16-bit mode, but lesson 2 counts in 32 bits. Lesson
  3 removes that simplification.
- The lesson 2 wrap test assumes 32-bit counting. Once TimerSize is
  implemented, explicitly select 32-bit mode in that test and add a
  separate test for the 16-bit reset behavior. Otherwise the existing wrap
  test will fail for the right hardware reason.
- Changing timclk_frequency while the timer is enabled rescales ticks
  already counted. Does a prescale change while enabled have the same
  problem, and how should the model handle both?
- The Timer1Value attribute shows the stored base, not the live count.
  Decide whether its get should return the live count.
- The tests run TIMCLK and the queue clock both at 1 MHz. Add a test where
  they differ.
- Periodic and one-shot: can Value still be computed on read, or does a
  mode need an event? (One event at the zero crossing comes in lesson 4.)
- Accesses that are not 32 bits wide: kept for lesson 7.

By the end I should be able to:
- explain each TimerXControl field and justify the TimerMode values
  the model uses with evidence from the manual;
- implement periodic reload, one-shot halt and 16-bit wrap on top of
  compute-on-read;
- predict Value after N timer clock cycles for any mode, size and
  prescale before running a test.

Done when:
- tests in simics/modules/sp804/test/ check: Control resets to 0x20;
  periodic reloads from Load; one-shot halts at 0; 16-bit wraps to 0xFFFF
  and keeps the high half; prescale stretches the period by 16 and 256.
  The whole suite passes with ./bin/test-runner modules/sp804/test;
- lessons/lesson-03-control-and-modes.md is written from
  prompts/lesson-summary.md;
- snapshots/lesson-03-end.dml holds the finished model;
- prompts/lesson-04-start.md is written from prompts/lesson-start.md;
- the lesson table in simics/modules/sp804/README.md is updated;
- the work is committed in small steps that name their sources.
```
