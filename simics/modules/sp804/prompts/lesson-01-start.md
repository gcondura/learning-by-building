# Lesson 1 start prompt

Paste the text below into a new agent session opened on this repository.
Fill in "About me" first, or delete what you do not want to say.

```text
Lesson 1 of the SP804 project: reading a specification.

Use the teaching revision already recorded for this session. If none,
run git fetch --no-tags origin main once from simics/ and record the
hash from git rev-parse FETCH_HEAD. If the fetch fails, warn me and use
git rev-parse origin/main instead. If unavailable, ask for the files.
Use git show <recorded-commit>:<path> for AGENTS.md, BRIEF.md and all
prompts and templates. They supersede older teaching rules here. Stay
on my branch and preserve my model, tests and work in progress.

Start by asking about my background and what I want to learn before we
open the manual.

Let me edit unless I explicitly ask you to. Review each change with me.
Before every build, test or experiment, ask for my prediction, wait for
my answer and compare it with the result.

About me (fill in or delete):
- Background: <for example: software engineer, no hardware experience>
- Pace: <for example: one hour; stop after the first passing test>
- Mode: desk; follow simics/modules/sp804/prompts/desk-mode.md.

Objective:
Learn to read a peripheral's register map, then give the sp804 device its
first two registers for timer 1: Timer1Load at offset 0x00 (read/write,
resets to 0x00000000) and Timer1Value at offset 0x04 (read-only, resets to
0xFFFFFFFF). Writing Load sets Value to the same number at once. There is
no counting yet: Value only changes when Load is written.

Read first, with me (ARM DDI 0271D; I have my own copy):
- Preface, "Register fields": reset, reserved bits, word-only access.
- 1.1-1.3: what the device is and what it can do.
- 2.1 and 2.2.3: overview and the state after reset.
- 3.1, Table 3-1: the register map. Find every column we need.
- 3.2.1 and 3.2.2: Load and Value.
Also, from the DML 1.4 reference manual shipped with Simics
(from simics/, run ./documentation or ./simics then help): chapter 3, sections 3.6.6
Register Banks and 3.6.7 Registers, and chapter 5, Standard Templates,
section 5.2.4 read_only.

Start from:
- Snapshot: simics/modules/sp804/snapshots/lesson-00-start.dml (already in place
  on a fresh branch from sp804-lesson-00). Run make sp804.
- Startup script: none yet; tests create the device themselves.
- Tests that already pass: test/s-load.py (the device can be created).

Already established:
- Nothing yet. This is the first lesson. Simics is installed and the empty
  device builds and loads (see simics/modules/sp804/README.md).

Open questions to settle in this lesson:
- 3.2.1 says a Load write takes effect at the next enabled timer clock
  edge; 3.2.2 says Value shows the new number at once. Which one does
  software see, and what should the model do while it cannot count yet?
- What should the model do on an access that is not 32 bits wide? Decide
  now or record it as a question for lesson 7.

By the end I should be able to:
- explain what a register map is, and what offset, access type, width,
  and reset value mean, using Table 3-1;
- explain what a bank and a register are in DML, and why the device needs
  a bank before software can reach any register;
- add a read/write and a read-only register with a reset value without
  help;
- write a Simics test that reads and writes a register and checks the
  result, and predict what it prints before running it.

Done when:
- tests in simics/modules/sp804/test/ check: Load resets to 0; Value resets
  to 0xFFFFFFFF; Load reads back what was written; Value equals Load after
  a Load write; a write to Value changes nothing. The whole suite passes
  with ./bin/test-runner modules/sp804/test;
- lessons/lesson-01-reading-a-specification.md is written from
  prompts/lesson-summary.md;
- snapshots/lesson-01-end.dml holds the finished model;
- prompts/lesson-02-start.md is written from prompts/lesson-start.md;
- the lesson table in simics/modules/sp804/README.md is updated;
- the work is committed in small steps that name their sources.
```
