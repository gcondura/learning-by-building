# Lesson 4 start prompt

Paste the text below into a new agent session opened on this repository.
Fill in "About me" first, or delete what you do not want to say.

```text
Lesson 4 of the SP804 project: interrupts.

Use the teaching revision already recorded for this session. If none,
run git fetch --no-tags origin main once from simics/ and record the
hash from git rev-parse FETCH_HEAD. If the fetch fails, warn me and use
git rev-parse origin/main instead. If unavailable, ask for the files.
Use git show <recorded-commit>:<path> for AGENTS.md, BRIEF.md and all
prompts and templates. They supersede older teaching rules here. Stay
on my branch and preserve my model, tests and work in progress.

Start with two or three questions from the Self-check in the lesson 3
chapter. Wait for my answers and discuss them before introducing new material.

Let me edit unless I explicitly ask you to. Review each change with me.
Before every build, test or experiment, ask for my prediction, wait for
my answer and compare it with the result.

About me (fill in or delete):
- Background: <for example: software engineer, no hardware experience>
- Pace: <for example: one hour; stop after the first passing test>
- Mode: desk; follow simics/modules/sp804/prompts/desk-mode.md.

Objective:
Give timer 1 its interrupt: TimerXRIS (raw status) sets when the count
reaches 0, TimerXMIS is RIS AND IntEnable, any write to TimerXIntClr
clears it, and the level output TIMINT1 follows MIS on a signal
connected to a receiver. Load = 0 interrupts at once. Keep
compute-on-read for Value and add the first event: one event at the next
zero crossing.

Read first, with me (ARM DDI 0271D; I have my own copy):
- 2.2.7 and Figures 2-8 and 2-9: interrupt generation and its timing.
- The note in 2.2.8: Load = 0 and the minimum valid Load.
- 3.2.4 TimerXIntClr, 3.2.5 TimerXRIS, 3.2.6 TimerXMIS, and the
  IntEnable bit in 3.2.3 (Table 3-2).
- A.2: the interrupt signals TIMINT1, TIMINT2 and TIMINTC.
Also, from the DML 1.4 reference manual shipped with Simics: 3.6.11
Events, 4.17 Event objects, 4.18 Event templates, 3.20.11 After
Statements, 3.6.9 Connects and 3.6.9.1 Interfaces, and 5.5 Signal related
templates; and the signal interface in the Simics API Reference Manual.

Start from:
- Personal branch from the previous tag: sp804-lesson-03.
- Snapshot: simics/modules/sp804/snapshots/lesson-03-end.dml. Run make sp804.
- Startup script: none yet; tests create the device and a clock themselves.
- Tests that already pass (11): test/s-load.py; test/s-timer1-registers.py;
  test/s-timer1-counting.py; test/s-timer1-size.py (16-bit wrap, high
  half); test/s-timer1-prescale.py (1, 16, 256, undefined 11);
  test/s-timer1-exact-ticks.py (1000 consecutive boundaries);
  test/s-timer1-periodic.py; test/s-timer1-oneshot.py;
  test/s-timer1-timclk-slower.py and test/s-timer1-timclk-faster.py
  (TIMCLK and the queue clock differ); test/s-timer1-reconfigure.py (live
  changes keep elapsed ticks).

Already established in earlier lessons
(lessons/lesson-01-reading-a-specification.md,
lessons/lesson-02-counting-in-simulated-time.md,
lessons/lesson-03-control-and-modes.md):
- Simulated time, clocks, the queue attribute; compute on read versus
  tick per cycle: can explain.
- TimerXControl fields and the TimerMode contradiction (the model follows
  Table 3-2): can explain.
- 16-bit wrap, prescale, periodic reload and one-shot halt on
  compute-on-read: can implement independently (from a sketch).
- Exact edge counting from integer Simics cycles, and why floating-point
  time lost a tick at cycle 249: implemented from a sketch; can explain.
- Re-basing on live changes, an attribute set override, log spec_viol,
  DML fields: implemented once each.
- Checkpoint state versus software-visible state: can explain.
- Predicting Value for any mode, size and prescale: shown.
- DML events and after statements: encountered, not yet used.

Open questions carried over:
- RIS must change at the zero crossing without a read, so compute-on-read
  alone cannot drive it. Post one event at the next zero crossing. Which
  state changes must cancel and repost it? Lesson 3 lists Load writes,
  enable, disable, re-base, Control changes and timclk_frequency changes.
- When does each mode interrupt? Free-running at each pass through 0;
  periodic on the reload tick (the model shows the reload in place of 0,
  Table 2-1); one-shot once, then halted.
- Load = 0 interrupts at once (2.2.8 note). The model now holds zero in
  periodic mode; decide what Value and RIS do.
- IntEnable is stored but unused; it masks MIS, not RIS.
- The event's state must survive a checkpoint. Is a DML event object
  checkpointed by itself, or does the model recompute it on restore?
- The absolute prescaler grid and the one-tick-early first tick after an
  enable (lesson 3 simplifications) also decide when the interrupt fires.
- For lesson 5: the periodic formula applies the current Load to past
  reloads; a BGLoad write will need a re-base or an event.
- Accesses that are not 32 bits wide: kept for lesson 7.

By the end I should be able to:
- explain raw versus masked status, a level interrupt, and why clearing
  is a write to a separate register;
- implement a zero-crossing event on top of compute-on-read and keep it
  correct across Load, enable, disable and reconfiguration;
- predict when RIS, MIS and TIMINT1 change for any mode before running a
  test.

Done when:
- tests in simics/modules/sp804/test/ check: RIS sets when the count
  reaches 0 in each mode; MIS = RIS AND IntEnable; the signal is raised
  and lowered with MIS; a write to IntClr clears it; masking hides MIS but
  not RIS; Load = 0 interrupts at once. The whole suite passes with
  ./bin/test-runner modules/sp804/test;
- lessons/lesson-04-interrupts.md is written from prompts/lesson-summary.md;
- snapshots/lesson-04-end.dml holds the finished model;
- prompts/lesson-05-start.md is written from prompts/lesson-start.md;
- the lesson table in simics/modules/sp804/README.md is updated;
- the work is committed in small steps that name their sources.
```
