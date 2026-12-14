# Lesson summary template

At the end of a lesson, ask the agent to write the chapter with the text
below. The chapter is saved as `simics/modules/sp804/lessons/lesson-NN-<slug>.md`.

```text
Write the chapter for this lesson as lessons/lesson-NN-<slug>.md.

It is a permanent record a later reader follows without this conversation,
so write it from what happened in the session and from the sources, in
plain Markdown, and cite ARM DDI 0271D by section and table number wherever
the hardware behavior comes from the manual. Do not copy long passages from
any source; describe them in your own words.

Use these sections, leaving out any that are empty:

1. Objective: what the model can do now that it could not before.
2. The hardware: the behavior added, explained before any code, with the
   manual sections it comes from.
3. New terms: every hardware, Simics, or DML term introduced, defined in
   one or two sentences.
4. Mental model: the one picture the reader should keep.
5. Modeling decisions: how the hardware maps onto the model and why; the
   alternatives that were considered.
6. The DML: each construct introduced, with the smallest example from the
   model and a pointer to the DML 1.4 reference manual section.
7. Running it: the build, run, and test commands used, and what they print.
8. Tests: what each new test checks and which manual statement it checks.
9. Predictions and results: what was predicted before each experiment and
   what happened.
10. Mistakes and how they were found: build errors, wrong assumptions,
    debugging steps.
11. Simplifications: every place the model differs from the manual on
    purpose, and why. These must match the comments in the code.
12. Remaining questions: what is still open, to carry into the next lesson.
13. Self-check: five or so questions a reader should be able to answer.
14. Progress: for each topic, one of "encountered", "can explain", or
    "can implement independently", based only on what the session showed.
15. Next lesson: the objective, and the snapshot it starts from.

Do not claim the learner mastered a topic unless the session showed it by
explanation, implementation, testing, or debugging.

Then list the files that should be committed: the chapter, the snapshot,
the next lesson's prompt, the README lesson table, and any test or script.
For maintainers, include the next lesson's starting tag in the root README
and follow the publishing steps in [AGENTS.md](../../../../AGENTS.md)
after merging.
```
