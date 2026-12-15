# Lesson start template

Copy this file to `lesson-NN-start.md` and fill in every `<...>` field to
write the prompt for lesson NN. The finished prompt is what a learner pastes
into a new agent session. Keep it short: the agent reads the repository
itself, and the tutoring rules are already in [`AGENTS.md`](../../../../AGENTS.md).

```text
Lesson NN of the SP804 project: <lesson title>.

Use the teaching revision already recorded for this session. If none,
run git fetch --no-tags origin main once from simics/ and record the
hash from git rev-parse FETCH_HEAD. If the fetch fails, warn me and use
git rev-parse origin/main instead. If unavailable, ask for the files.
Use git show <recorded-commit>:<path> for AGENTS.md, BRIEF.md and all
prompts and templates. They supersede older teaching rules here. Stay
on my branch and preserve my model, tests and work in progress.

In lesson 1, ask about my background. From lesson 2 on, open with two
or three questions from the previous chapter's Self-check. Wait for my
answers and discuss them before introducing new material.

Let me edit unless I explicitly ask you to. Review each change with me.
Before every build, test or experiment, ask for my prediction, wait for
my answer and compare it with the result.

About me (fill in or delete):
- Background: <for example: software engineer, no hardware experience>
- Pace: <for example: one hour, stop after the first working test>
- Mode: <desk or running>. Follow simics/modules/sp804/prompts/<mode>-mode.md.

Objective:
<one or two sentences: the behavior the model gains in this lesson>

Read first, with me:
- ARM DDI 0271D <section numbers and titles>
- <DML 1.4 reference manual or Simics documentation chapters, if any>

Start from:
- Personal branch from the previous tag: sp804-lesson-<previous two-digit number>.
- Snapshot: simics/modules/sp804/snapshots/<lesson-NN-1-end.dml or lesson-00-start.dml>
- Startup script: <simics/modules/sp804/... or "none yet">
- Tests that already pass: <list, or "none yet">

Already established in earlier lessons:
- <concept, with the chapter in lessons/ that records it>

Open questions carried over:
- <question from the previous chapter's "Remaining questions">

By the end I should be able to:
- explain <concept> in my own words;
- implement <behavior> without help;
- predict <observable result> before running it.

Done when:
- the new behavior has tests in simics/modules/sp804/test/ and the full suite
  passes with ./bin/test-runner;
- lessons/lesson-NN-<slug>.md uses my notes and prompts/lesson-summary.md;
- snapshots/lesson-NN-end.dml holds the finished model;
- prompts/lesson-<NN+1>-start.md is written from this template, or the
  final chapter lists follow-up work if the outline is complete;
- the lesson table in simics/modules/sp804/README.md is updated;
- the work is committed in small steps that name their sources.
```

## Notes for whoever fills this in

- Take the objective, manual sections, and expected tests from the lesson
  table in [`../README.md`](../README.md); change the table if the lesson
  changed.
- List only what earlier sessions actually showed. "Encountered" is not
  "can explain".
- Carry the previous chapter's remaining questions forward, or say they were
  resolved.
