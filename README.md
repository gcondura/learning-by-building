# Learning by Building

Learn how hardware works by modeling the Arm SP804 dual timer. These eight
lessons are for software developers with no prior hardware experience.

An AI coding agent tutors you as you read the timer manual, predict what
will happen and write the model in Device Modeling Language (DML) 1.4 for
the Intel® Simics® Simulator. You start with two registers and finish by
replaying the Linux driver's register accesses.

**[Start lesson 1](#start-a-lesson)** · [All eight lessons](#lesson-starting-points) · [Model and sources](simics/modules/sp804/README.md) · [34 tests](simics/modules/sp804/test/)

## Start a lesson

Keep this README open on GitHub’s `main` branch. You’ll use the current
tutoring instructions here even after switching to a lesson’s starting code.

### What you need

- A Linux machine with Git, Bash, curl, tar, sha384sum, Make, GCC and
  Python 3.10 or later with `venv` and `ensurepip`.
- An AI coding agent that can read your checkout and run commands.
- Your own copy of the [Arm SP804 manual, ARM DDI 0271D (PDF)](https://documentation-service.arm.com/static/5e8e2102fd977155116a4aef).

### Get the lesson 1 starting code

Run these commands in a terminal. The new branch contains an empty device
and one test that checks whether Simics can load it.

```bash
git clone https://github.com/gcondura/learning-by-building.git
cd learning-by-building
git fetch origin --tags
git switch -c my-lesson-01 sp804-lesson-00
```

### Get Simics

Read [Intel’s licence agreement](https://www.intel.com/content/dam/develop/external/us/en/documents/isim-tools-license-agreement.pdf).
If you accept it, run this once from the repository root. The script checks
the downloads, installs Simics under your home directory and sets up the
project. Run `simics/scripts/install-simics.sh --help` for other options.

```bash
simics/scripts/install-simics.sh --accept-license --install-dir "$HOME/simics" --setup-project
```

The package manager may skip an unsigned optional package. Check that the
script confirms Simics Base is installed and prints the next steps.

### Build and test

Before building, predict what the compiler will do with a device that has
no registers. Before running the test, predict whether Simics can load it.
Start in the repository root.

```bash
cd simics
source .venv/bin/activate
make sp804
./bin/test-runner modules/sp804/test
```

Expect **one passing test** at the start of lesson 1 and **34** on the
finished project. In each new shell, enter `simics/` and activate the
environment again before building.

### Start your tutoring session

Open the repository root in your coding agent and give it access to the
manual. Paste the following instructions together with the text block from
the [lesson 1 prompt](simics/modules/sp804/prompts/lesson-01-start.md).
Fill in “About me” or delete it. For later lessons, use the same instructions
with the corresponding prompt from the [table below](#lesson-starting-points).

```text
Read AGENTS.md and BRIEF.md in this checkout and act as my tutor.
In lesson 1, ask about my background. From lesson 2 on, start with two
or three questions from the previous chapter’s Self-check. Wait for my
answers and discuss them before introducing new material.
Cite ARM DDI 0271D by section and page or table. If your explanation
conflicts with the manual, correct it. If two passages disagree, let me
compare them before you explain your interpretation.
Let me write the changes unless I explicitly ask you to edit. Review each
change with me. Before every build, test or experiment, ask for my
prediction and wait. Compare the result with it and run the full suite.
At the end, ask for my notes and help me turn them into a chapter.
Save the snapshot and prepare the next prompt, or list follow-up work
after lesson 8.
```

### Continue to the next lesson

Commit your work on your own branch. From `simics/`, compare your model
with the lesson 1 solution, then start lesson 2 on a new branch.

```bash
git diff HEAD sp804-lesson-01 -- modules/sp804/sp804.dml
git switch -c my-lesson-02 sp804-lesson-01
```

Your work stays on `my-lesson-01`. Start a new agent session with the
[lesson 2 prompt](simics/modules/sp804/prompts/lesson-02-start.md) and the
[tutoring instructions](#start-your-tutoring-session) from `main`.

## Lesson starting points

Each tag preserves the code, tests and documents at a lesson boundary.
Use the preceding tag for the starting code and the links here for the
current prompts. For example, lesson 3 starts from `sp804-lesson-02`.

| To begin | Start from | What you get |
|---|---|---|
| [Lesson 1](simics/modules/sp804/prompts/lesson-01-start.md) | `sp804-lesson-00` | Setup, empty device and load test |
| [Lesson 2](simics/modules/sp804/prompts/lesson-02-start.md) | `sp804-lesson-01` | Completed lesson 1, chapter and register tests |
| [Lesson 3](simics/modules/sp804/prompts/lesson-03-start.md) | `sp804-lesson-02` | Completed lesson 2, chapter and counting tests |
| [Lesson 4](simics/modules/sp804/prompts/lesson-04-start.md) | `sp804-lesson-03` | Completed lesson 3, chapter and mode, size and prescale tests |
| [Lesson 5](simics/modules/sp804/prompts/lesson-05-start.md) | `sp804-lesson-04` | Completed lesson 4, chapter and interrupt tests |
| [Lesson 6](simics/modules/sp804/prompts/lesson-06-start.md) | `sp804-lesson-05` | Completed lesson 5, chapter and background load tests |
| [Lesson 7](simics/modules/sp804/prompts/lesson-07-start.md) | `sp804-lesson-06` | Completed lesson 6, chapter and tests for both timers and their combined interrupt |
| [Lesson 8](simics/modules/sp804/prompts/lesson-08-start.md) | `sp804-lesson-07` | Completed lesson 7, chapter and identification, memory-map, access-size and integration tests |
| The finished project | `sp804-lesson-08` | Completed lesson 8, chapter and Linux driver replay tests |

See the [project plan](BRIEF.md), [tutoring rules](AGENTS.md) and
[follow-up work after lesson 8](simics/modules/sp804/lessons/lesson-08-validating-against-software.md#15-next-lesson).
The five driver tests replay register sequences. Booting Linux on the model
is a follow-up project.

## About Simics

The project is built and tested with the public release of the Intel® Simics®
Simulator. It is an independent project, not affiliated with, sponsored by, or
endorsed by Intel. Intel and Simics are trademarks of Intel Corporation or its
subsidiaries.

## Licence

| Content | Licence | File |
|---|---|---|
| Code: DML, Python, scripts, Simics startup scripts, and build files | MIT | [`LICENSE`](LICENSE) |
| Documentation: every Markdown file | CC BY 4.0 | [`LICENSE-docs`](LICENSE-docs) |

Simics itself is not covered by these licences.
