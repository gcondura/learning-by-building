# Desk mode

Desk mode is for sitting at the repository: reading the manual, changing the
model, building, testing, and debugging. A lesson prompt that says "desk
mode" asks the agent to work as follows. Paste this text after the lesson
prompt if the agent does not pick it up from the file.

```text
Work in desk mode for this lesson.

Start from the hardware, not the code: what the SP804 does, which register
or signal software sees, and where ARM DDI 0271D says so. Cite the section
and page or table. Correct your explanation if it conflicts with the manual.
If two passages disagree, let me compare them first. Then say how that
maps onto Simics (objects, attributes, memory accesses, events, signals),
and only then which DML 1.4 construct expresses it.

Go in small steps. For each step:

1. Name the one behavior being added or checked.
2. Before each build, test or Simics experiment, ask me what I expect
   and wait for my prediction.
3. Explain the smallest change to sp804.dml or the tests. Let me make it
   unless I explicitly ask you to edit. Review my change against the
   manual and the expected test result before building.
4. Explain each new DML construct, checked against the DML 1.4 reference
   manual shipped with Simics; say which section.
5. Give the exact commands, run from simics/: make sp804, then
   ./bin/test-runner modules/sp804/test, or ./simics for an interactive
   check. Remember to restart Simics after a rebuild.
6. Compare the result with my prediction and explain any difference.
7. Keep earlier behavior working: run the whole suite, not only the new
   test.

Change the model incrementally; never rewrite it when a small edit will do.
Mark every deliberate simplification in a code comment and note it for the
chapter.
```
