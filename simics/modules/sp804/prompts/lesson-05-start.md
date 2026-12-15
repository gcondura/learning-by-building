# Lesson 5 start prompt

Paste the text below into a new agent session opened on this repository.
Fill in "About me" first, or delete what you do not want to say.

```text
Lesson 5 of the SP804 project: reload semantics.

Use the teaching revision already recorded for this session. If none,
run git fetch --no-tags origin main once from simics/ and record the
hash from git rev-parse FETCH_HEAD. If the fetch fails, warn me and use
git rev-parse origin/main instead. If unavailable, ask for the files.
Use git show <recorded-commit>:<path> for AGENTS.md, BRIEF.md and all
prompts and templates. They supersede older teaching rules here. Stay
on my branch and preserve my model, tests and work in progress.

Start with two or three questions from the Self-check in the lesson 4
chapter. Wait for my answers and discuss them before introducing new material.

Let me edit unless I explicitly ask you to. Review each change with me.
Before every build, test or experiment, ask for my prediction, wait for
my answer and compare it with the result.

About me (fill in or delete):
- Background: <for example: software engineer, no hardware experience>
- Pace: <for example: one hour; stop after the first passing test>
- Mode: desk; follow simics/modules/sp804/prompts/desk-mode.md.

Objective:
Add timer 1's TimerXBGLoad register (0x18). A Load write restarts the
count; a BGLoad write changes only the value used at the next periodic
reload, without restarting. Reading either register returns the same
value. Decide whether to keep the immediate Load of lesson 1 or to load
the counter at the next enabled TIMCLK edge, and keep the zero-arrival
event correct either way.

Read first, with me (ARM DDI 0271D; I have my own copy):
- 2.1 Overview, and "Periodic mode" in 2.2.6.
- 3.2.1 TimerXLoad: the next-edge load, the note on Load = 0, and the
  paragraphs on writing both Load and BGLoad before an enabled edge.
- 3.2.7 TimerXBGLoad.
No new DML constructs are planned. If the delayed load needs a second
event, revisit DML 1.4 §4.18 Event templates.

Start from:
- Personal branch from the previous tag: sp804-lesson-04.
- Snapshot: simics/modules/sp804/snapshots/lesson-04-end.dml. Run make sp804.
- Startup script: none yet; tests create the device and a clock themselves.
- Tests that already pass (17): the 11 lesson 1-3 tests (s-load.py,
  s-timer1-registers.py, -counting, -size, -prescale, -exact-ticks,
  -periodic, -oneshot, -timclk-slower, -timclk-faster, -reconfigure), and
  from lesson 4: s-timer1-interrupt-registers.py (RIS, MIS, IntClr);
  s-timer1-interrupt-signal.py (TIMINT1 follows MIS);
  s-timer1-interrupt-timing.py (exact raise cycles, clock.time_queue);
  s-timer1-interrupt-reschedule.py (Load, disable, prescale and mode
  changes move the event); s-timer1-interrupt-snapshot.py;
  s-timer1-load-zero.py. test/interrupt_fixture.py is a shared helper
  with a recording receiver.

Already established in earlier lessons
(lessons/lesson-01-reading-a-specification.md to
lessons/lesson-04-interrupts.md):
- Compute on read, exact edge counting from integer cycles, re-basing on
  live changes: can implement independently.
- Predicting Value for any mode, size and prescale: shown.
- Raw versus masked status, a level interrupt, clearing through IntClr:
  can explain.
- connect, signal_connect and set_level: implemented from a sketch.
- Inverse edge formula and ticks-to-zero table: can derive
  independently.
- The zero-arrival event (no event while RIS is set, reschedule after
  every state change): implemented and tested with design guidance;
  fully independent design not yet shown.
- Events across snapshots and checkpoints: can explain.
- Predicting RIS, MIS and TIMINT1 timing: shown.

Open questions carried over:
- The periodic formula applies the current Load to every reload since the
  reference point. Does a re-base at a BGLoad write keep past periods
  right, and does the posted event need to move?
- On hardware a Load write reaches the counter on the next enabled TIMCLK
  edge (3.2.1); the model loads at once (lesson 1 simplification). If the
  model delays it, the Load = 0 interrupt moves to that edge too.
- Load and BGLoad both written before an edge: the Load value replaces
  the count, and later reloads use the BGLoad value (3.2.1).
- Does BGLoad = 0 interrupt? The 2.2.8 note speaks of TimerXLoad, and a
  BGLoad write also sets Load.
- A width change while enabled that exposes a zero is tested only while
  disabled.
- For lesson 6: two timers and TIMINTC. For lesson 7: accesses that are
  not 32 bits wide.

By the end I should be able to:
- explain the difference between restarting the count and changing the
  next period, and why both registers read the same value;
- implement BGLoad on top of compute-on-read and the zero-arrival event;
- predict Value, RIS and the next raise after any mix of Load and BGLoad
  writes before running a test.

Done when:
- tests in simics/modules/sp804/test/ check: a BGLoad write leaves Value
  counting; the next reload uses it; reading Load after a BGLoad write
  returns it; Load then BGLoad before a tick; the interrupt timing after
  a BGLoad write. The whole suite passes with
  ./bin/test-runner modules/sp804/test;
- lessons/lesson-05-reload-semantics.md is written from
  prompts/lesson-summary.md;
- snapshots/lesson-05-end.dml holds the finished model;
- prompts/lesson-06-start.md is written from prompts/lesson-start.md;
- the lesson table in simics/modules/sp804/README.md is updated;
- the work is committed in small steps that name their sources.
```
