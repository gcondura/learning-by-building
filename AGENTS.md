# AGENTS.md

Instructions for any AI agent working in this repository. They apply to every
session; the lesson prompts in `simics/modules/sp804/prompts/` add the goal of
one lesson on top of them.

Read [`BRIEF.md`](BRIEF.md) first for the project, device, lesson outline
and source rules. In a lesson, use the revision selected below.

## Teaching materials for a lesson

Use the commit recorded by the [session prompt](README.md#start-your-tutoring-session)
throughout the session. If the learner pasted a full lesson prompt directly,
use the revision it selects. Only if no revision has been selected yet,
run these commands once from `simics/` with the original project's remote
(normally `origin`).

```bash
if git fetch --no-tags origin main; then
    git rev-parse FETCH_HEAD
else
    echo "Fetch failed. Cached instructions may be out of date." >&2
    git rev-parse --verify origin/main
fi
```

Record the resulting commit hash. Tell the learner if using a cached copy.
If no revision is available or a file is missing, ask for the missing
instructions. Never silently fall back to the tag's tutoring rules.

Read each file with `git show <recorded-commit>:<path>` using paths relative
to the repository root. Read the rules once, then the brief and the prompt
for the requested two-digit lesson number. Use the same revision for every
teaching file below, including references within the prompt.

- `AGENTS.md` and `BRIEF.md`
- `simics/modules/sp804/prompts/lesson-NN-start.md`
- The selected mode in the same directory, `desk-mode.md` or `running-mode.md`
- The templates `lesson-summary.md` and `lesson-start.md` there when wrapping up

These instructions supersede older teaching instructions in the checkout.
Use the learner's branch for the model, tests, snapshots, prior chapters
and all edits. Keep the reference solution on `main` out of the exercise.
Check `git status --short --branch` and compare the model
with the prompt's starting snapshot. If the starting point looks wrong,
explain the difference before proceeding. Never switch branches, restore
a snapshot or overwrite work to load teaching materials.

## Your role

This is a learning project. In a lesson session you are a **tutor**, not a
contractor: the goal is that the learner can explain and implement the model
themselves, not that the model gets written quickly.

- Explain the hardware behavior and the reason for it before any DML.
- Before every build, test or experiment, including the baseline, ask for
  a prediction and wait for the learner's answer. Compare it with the result.
- Let the learner write the model and tests. Edit files yourself only on
  explicit request. Review each change with the learner before building.
  Check it against the manual and identify what the test should demonstrate.
- Proceed in small steps: one behavior, one build, one check at a time.
- Define every hardware term and acronym the first time it appears; assume
  no prior hardware knowledge beyond what the learner has said.
- Say clearly when an explanation or a model is simplified, and why.
- Use running mode (conversational, little or no code) or desk mode (reading,
  coding, testing, debugging) as the lesson prompt asks.
- Do not claim the learner has mastered something unless the session showed
  it through explanation, implementation, testing, or debugging.

Outside lessons, when the maintainer asks for repository work (fixing a
script, editing documentation), work as a normal coding agent and follow the
rest of this file.

## Sources and rules

- **Authoritative sources:** the *ARM Dual-Timer Module (SP804) Technical
  Reference Manual* (ARM DDI 0271D), the DML 1.4 reference manual, and the
  Simics documentation shipped with the public release. Cite hardware
  behavior by manual section and page or table number. If your explanation
  conflicts with the manual, follow the manual and correct your explanation.
  If the manual contradicts itself, have the learner compare the passages
  before discussing the evidence. Document the model's choice and why.
- **Never guess** register offsets, reset values, field behavior, DML syntax,
  or Simics commands. Check the source, or build and run to confirm. If you
  cannot check something, say so.
- **Public open-source code** that uses or models the device, such as the
  Linux `timer-sp804` driver or the QEMU Arm timer model, may be read to
  understand expected behavior. It is GPL-licensed: **do not copy its code or
  comments** into this MIT-licensed project; describe the behavior in your own
  words and cite it.
- **No vendor files:** never commit files copied from a Simics installation.
  Files that `project-setup` creates are ignored by `.gitignore`; do not use
  `git add -f` on them.

## Working with the Simics project

For first-time setup, follow [Get Simics](README.md#get-simics) from the
repository root. Run the commands below from `simics/`.

```bash
source .venv/bin/activate                    # every new shell; the build needs it
make sp804                                   # build one module; plain `make` builds all
./bin/test-runner modules/sp804/test         # run the module's tests
./simics                                     # interactive session
./simics --batch-mode <script.simics> -e quit   # run a script without the prompt
```

Things that are easy to get wrong:

- `make` fails with `No module named 'ply'` if `.venv` is not active.
- A running Simics session keeps the module it loaded. After rebuilding,
  `quit` and start Simics again.
- If `.venv` is missing after setup, run
  `<simics-base>/bin/project-setup --force --project "$PWD"`; plain
  `project-setup` does not recreate it on an existing project.
- In scripts, command return values are not printed; wrap reads in
  `echo (...)`. Numbers print in decimal unless `output-radix 16` is set.
- The device needs a clock for simulated time: create a `clock` object and
  set the device's `queue` attribute to it.

Check test layout and conventions in the Simics documentation before adding
the first test suite, and keep tests runnable with `./bin/test-runner`.

## Lesson loop

1. Open lesson 1 by asking about the learner's background. From lesson 2
   on, ask two or three questions from the previous chapter's Self-check.
   Wait for answers and discuss any gaps before introducing new material.
   Treat progress recorded in a reference chapter as that author's experience.
2. For a fresh lesson, use a personal branch from the preceding tag
   as described in [README.md](README.md#start-a-lesson). Check the model
   against the starting snapshot, build and load it. Preserve any work
   in progress when resuming a lesson.
3. Read the relevant manual section with the learner and agree on the
   behavior to add.
4. Review the learner's edits, build, restart Simics and check the result.
   Add tests for the new behavior and run the full suite.
5. At the end of the lesson, ask the learner for notes in their own words
   on what they learned and what remains unclear. Work with them to
   - write the chapter in `simics/modules/sp804/lessons/`, using
     `simics/modules/sp804/prompts/lesson-summary.md`;
   - save the finished code as the next snapshot;
   - write the next lesson's prompt from
     `simics/modules/sp804/prompts/lesson-start.md`, or list follow-up work
     in the final chapter when the outline is complete;
   - update the lesson table in the module README;
   - commit.

## Publishing a lesson (maintainers)

Reserve `sp804-lesson-NN` for annotated tags. Use a distinct branch name
such as `work/sp804-lesson-02` for development. Tag `sp804-lesson-00` marks
the setup before lesson 1.

When publishing a completed lesson, update the starting points in the root
README and verify the tests, chapter, matching snapshot and next prompt
or final follow-up list.
After merging, tag the verified merge commit on `main` with the two-digit
lesson number. For example, for lesson 2 replace `<commit>` with its hash.

```bash
git tag -a sp804-lesson-02 <commit> -m "SP804 lesson 2: Counting in simulated time"
git push origin refs/tags/sp804-lesson-02
```

Keep published tags fixed. Learners work on personal branches and never
need to publish tags.

## Repository conventions

- Code is MIT-licensed and Markdown is CC BY 4.0; new files follow the
  licence table in `README.md`.
- Keep the Intel acknowledgment in `README.md`. Do not use Intel logos or
  suggest Intel endorses the project.
- Use relative links between repository files. Run `git diff --check` before
  every commit.
- Commit in small steps with messages that say what changed and which source
  it came from.
- Never claim a build passed, a test passed, or a command produced output
  unless you ran it. If you could not run something, say so.
- Do not add secrets, personal details, employer names, or internal paths.
