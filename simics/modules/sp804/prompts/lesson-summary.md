# Lesson summary template

At the end of a lesson, ask the agent to write the chapter with the text
below. The chapter is saved as `simics/modules/sp804/lessons/lesson-NN-<slug>.md`.

```text
Ask me for my notes first. What can I explain in my own words? What
surprised me? What still needs work? Wait for my answers and use them
to write lessons/lesson-NN-<slug>.md. Distinguish my predictions and
changes from yours. Let me check the chapter before we commit.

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
15. Next lesson: the objective and starting snapshot. In the final
    chapter, list follow-up work and link to the finished snapshot.

Do not claim the learner mastered a topic unless the session showed it by
explanation, implementation, testing, or debugging.

List the chapter, snapshot, README lesson table and any tests or scripts
to commit. Include the next prompt only if another lesson follows.
For maintainers, update the starting points in the root README
and follow the publishing steps in [AGENTS.md](../../../../AGENTS.md)
after merging.
```
