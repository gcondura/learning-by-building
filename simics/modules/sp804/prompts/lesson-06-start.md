# Lesson 6 start prompt

Paste the text below into a new agent session opened on this repository.
Fill in "About me" first, or delete what you do not want to say.

```text
Lesson 6 of the SP804 project: two timers.

Use the teaching revision already recorded for this session. If none,
run git fetch --no-tags origin main once from simics/ and record the
hash from git rev-parse FETCH_HEAD. If the fetch fails, warn me and use
git rev-parse origin/main instead. If unavailable, ask for the files.
Use git show <recorded-commit>:<path> for AGENTS.md, BRIEF.md and all
prompts and templates. They supersede older teaching rules here. Stay
on my branch and preserve my model, tests and work in progress.

Start with two or three questions from the Self-check in the lesson 5
chapter. Wait for my answers and discuss them before introducing new material.

Let me edit unless I explicitly ask you to. Review each change with me.
Before every build, test or experiment, ask for my prediction, wait for
my answer and compare it with the result.

About me (fill in or delete):
- Background: <for example: software engineer, no hardware experience>
- Pace: <for example: one hour; stop after the first passing test>
- Mode: desk; follow simics/modules/sp804/prompts/desk-mode.md.

Objective:
Add timer 2 (registers 0x20-0x38) by reusing timer 1's code rather than
copying it, with its own interrupt output TIMINT2, and add the combined
output TIMINTC, the OR of TIMINT1 and TIMINT2 (Figure 2-1). Every
existing timer 1 behavior must hold for timer 2, and the two timers must
not affect each other.

Read first, with me (ARM DDI 0271D; I have my own copy):
- 1.2 Features, and Figure 2-1 (block diagram, p. 2-4): the OR gate
  that forms TIMINTC, and what the two counters share.
- 2.2.2 Free-running counter blocks: two identical counters, one TIMCLK,
  separate clock enables.
- Table 3-1: the timer 2 offsets and reset values.
- A.2, Table A-2: TIMINT1, TIMINT2 and TIMINTC.
DML 1.4 reference manual: §3.7 Templates and §3.17.2 Template
Declarations; §3.6.12 Groups and §4.3 Group objects; §3.20.15 Foreach
Statements. Check object arrays in §3.14 Object Declarations before
choosing between a template and an array.

Start from:
- Personal branch from the previous tag: sp804-lesson-05.
- Snapshot: simics/modules/sp804/snapshots/lesson-05-end.dml. Run make sp804.
- Startup script: none yet; tests create the device and a clock themselves.
- Tests that already pass (20): the 11 lesson 1-3 tests (s-load.py,
  s-timer1-registers.py, -counting, -size, -prescale, -exact-ticks,
  -periodic, -oneshot, -timclk-slower, -timclk-faster, -reconfigure); the
  6 lesson 4 tests (s-timer1-interrupt-registers.py, -signal, -timing,
  -reschedule, -snapshot, s-timer1-load-zero.py); and from lesson 5:
  s-timer1-bgload.py (Value keeps counting, reloads, readback, both write
  orders), s-timer1-bgload-interrupt.py (raise cycles after BGLoad,
  including a held zero) and s-timer1-bgload-zero.py (BGLoad = 0 does
  not interrupt at once). test/interrupt_fixture.py is a shared helper
  with a recording receiver and handles for the registers used by
  interrupt tests.

Already established in earlier lessons
(lessons/lesson-01-reading-a-specification.md to
lessons/lesson-05-reload-semantics.md):
- Can independently implement the periodic and one-shot counting
  formulas used when reading Value (lesson 3).
- Can explain exact edge counting from integer cycles and how to
  re-base a running counter (lessons 3 and 5).
- The zero-arrival event and rescheduling after every state change:
  implemented with guidance in lesson 4; can explain, including when a
  change moves the next arrival (lesson 5).
- Raw versus masked status, a level interrupt, clearing through IntClr:
  can explain.
- connect, signal_connect and set_level: implemented from a sketch.
- Can predict Value for both write orders tested in lesson 5 and
  explain RIS and the next raise for the BGLoad interrupt scenarios
  tested there.
- configuration = "none" and get() for a register without its own state:
  implemented from a sketch; can explain.
- Writing tests from a scenario outline: can implement independently.
- Mutation checks: can explain; performed when suggested.

Open questions carried over:
- A width change while enabled that exposes a zero is tested only while
  disabled.
- BGLoad in free-running and one-shot modes, and BGLoad reloads in
  16-bit mode, are not tested.
- Reusing timer 1's code may change names. Check which names existing
  tests and checkpoints depend on, including the TIMINT1 connection,
  the event and register attributes such as regs_Timer1Load. Decide
  which names must stay stable.
- timclk_frequency models the common TIMCLK (2.2.2). Each timer has its
  own clock enable, TIMCLKEN1 and TIMCLKEN2, which the model does not
  have; decide whether one attribute is still enough.
- For lesson 7: accesses that are not 32 bits wide. A partial write to
  BGLoad merges with Load's value through get() (DML §4.13, partial).

By the end I should be able to:
- explain what in the SP804 is shared between the timers and what is
  per timer, citing the manual;
- implement a second instance of a timer with a DML template or object
  array, without copying code;
- predict TIMINT1, TIMINT2 and TIMINTC for any mix of timer states before
  running a test.

Done when:
- tests in simics/modules/sp804/test/ check: timer 2's registers and
  reset values; timer 2 counts, reloads and interrupts like timer 1;
  writes to one timer do not change the other; TIMINTC is raised while
  either masked interrupt is set and lowered only when both are clear.
  The whole suite passes with ./bin/test-runner modules/sp804/test;
- lessons/lesson-06-two-timers.md is written from
  prompts/lesson-summary.md;
- snapshots/lesson-06-end.dml holds the finished model;
- prompts/lesson-07-start.md is written from prompts/lesson-start.md;
- the lesson table in simics/modules/sp804/README.md is updated;
- the work is committed in small steps that name their sources.
```
