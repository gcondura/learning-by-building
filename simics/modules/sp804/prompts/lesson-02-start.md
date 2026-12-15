# Lesson 2 start prompt

Paste the text below into a new agent session opened on this repository.
Fill in "About me" first, or delete what you do not want to say.

```text
Lesson 2 of the SP804 project: counting in simulated time.

Use the teaching revision already recorded for this session. If none,
run git fetch --no-tags origin main once from simics/ and record the
hash from git rev-parse FETCH_HEAD. If the fetch fails, warn me and use
git rev-parse origin/main instead. If unavailable, ask for the files.
Use git show <recorded-commit>:<path> for AGENTS.md, BRIEF.md and all
prompts and templates. They supersede older teaching rules here. Stay
on my branch and preserve my model, tests and work in progress.

Start with two or three questions from the Self-check in the lesson 1
chapter. Wait for my answers and discuss them before introducing new material.

Let me edit unless I explicitly ask you to. Review each change with me.
Before every build, test or experiment, ask for my prediction, wait for
my answer and compare it with the result.

About me (fill in or delete):
- Background: <for example: software engineer, no hardware experience>
- Pace: <for example: one hour; stop after the first passing test>
- Mode: desk; follow simics/modules/sp804/prompts/desk-mode.md.

Objective:
Make Timer1Value count down by one per effective timer clock cycle while
TimerEn (bit 7 of Timer1Control, offset 0x08) is set, hold its value while
TimerEn is clear, and wrap from 0 to 0xFFFFFFFF. Free-running, 32-bit
counting only; the other modes, sizes and the prescaler come in lesson 3.
Compare two ways to model it: compute Value from simulated time when it is
read, or update it on every tick.

Read first, with me (ARM DDI 0271D; I have my own copy):
- 2.2.2 and 2.2.4: the counter blocks, TIMCLK, TIMCLKENX, and the
  "effective timer clock rate".
- 2.2.6, "Free-running mode": decrement, wrap, disable holds, re-enable
  continues. Note the reset state at the top of 2.2.6.
- 2.2.8: programming the timer interval.
- 3.2.3, Table 3-2: TimerEn only; the reset value of the whole register.
Also, from the DML 1.4 reference manual shipped with Simics: 3.6.11
Events and 4.17-4.18 Event objects and templates; 3.20.11 After
Statements; 3.12 Saved variables; 3.6.8 Attributes (for a clock
frequency parameter). And from the Simics documentation: how a device
gets simulated time through a clock object and its queue attribute.

Start from:
- Snapshot: simics/modules/sp804/snapshots/lesson-01-end.dml (already in place
  on a fresh branch from sp804-lesson-01). Run make sp804.
- Startup script: none yet; tests create the device themselves.
- Tests that already pass: test/s-load.py; test/s-timer1-registers.py
  (reset values, Load readback, Value follows a Load write, Value is
  read-only).

Already established in earlier lessons
(lessons/lesson-01-reading-a-specification.md):
- Reading Table 3-1 and the Preface default rules: can explain.
- PCLK versus TIMCLK, and why Value shows a Load write at once (3.2.2):
  can explain.
- DML bank and registers with size, offset, init_val, read_only: can
  implement independently.
- Overriding write with is write and default(value): can explain;
  implemented once with one correction.
- Tests with stest, dev_util.Register_LE and expect_log_mgr: can
  implement independently.

Open questions carried over:
- 3.2.1 says a Load write reaches the counter at the next enabled TIMCLK
  edge. Now that the counter runs, does the model need that one-tick
  delay, or can the load stay immediate? Decide and record it.
- The reset state is 16-bit mode (TimerSize = 0, 2.2.6), but this lesson
  counts in 32 bits. Mark that as a simplification until lesson 3, or
  handle it now.
- Timer1Control needs only TimerEn in this lesson, but its reset value is
  0x20 (Table 3-1). Decide how much of the register to add now.
- Accesses that are not 32 bits wide: Simics currently accepts them and
  logs only at level 4. Kept for lesson 7.

By the end I should be able to:
- explain what simulated time is in Simics and how a device gets it;
- explain the trade-off between computing Value on read and updating it
  on every tick, and say which the model uses and why;
- implement enable, hold, and wrap for a 32-bit free-running counter;
- predict Value after N timer clock cycles before running a test.

Done when:
- tests in simics/modules/sp804/test/ check: after N timer clock cycles
  Value dropped by N; no change while disabled; counting resumes from the
  held value; Value wraps from 0 to 0xFFFFFFFF. The whole suite passes
  with ./bin/test-runner modules/sp804/test;
- lessons/lesson-02-counting-in-simulated-time.md is written from
  prompts/lesson-summary.md;
- snapshots/lesson-02-end.dml holds the finished model;
- prompts/lesson-03-start.md is written from prompts/lesson-start.md;
- the lesson table in simics/modules/sp804/README.md is updated;
- the work is committed in small steps that name their sources.
```
