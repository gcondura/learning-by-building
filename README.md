# Learning by Building

A free, step-by-step project for learning device modeling in the Intel®
Simics® Simulator with DML 1.4, built around a real, publicly documented
peripheral: the Arm SP804 dual timer.

**All eight lessons are complete.** The model of the SP804 is checked
against the register sequences of the Linux `timer-sp804` driver; the
follow-up work is listed at the end of
[lesson 8](simics/modules/sp804/lessons/lesson-08-validating-against-software.md#15-next-lesson).
The project plan and rules are in [`BRIEF.md`](BRIEF.md) and [`AGENTS.md`](AGENTS.md).
The device model, the lesson table, and the sources are in
[`simics/modules/sp804/`](simics/modules/sp804/README.md).

## Start a lesson

Each Git tag saves the whole project at a lesson boundary. Start from the
previous tag so you get the prompt and earlier tests without the solution.

| To begin | Start from | What you get |
|---|---|---|
| [Lesson 1](simics/modules/sp804/prompts/lesson-01-start.md) | `sp804-lesson-00` | Setup, empty device and load test |
| [Lesson 2](simics/modules/sp804/prompts/lesson-02-start.md) | `sp804-lesson-01` | Completed lesson 1, chapter and register tests |
| [Lesson 3](simics/modules/sp804/prompts/lesson-03-start.md) | `sp804-lesson-02` | Completed lesson 2, chapter and counting tests |
| [Lesson 4](simics/modules/sp804/prompts/lesson-04-start.md) | `sp804-lesson-03` | Completed lesson 3, chapter and mode, size and prescale tests |
| [Lesson 5](simics/modules/sp804/prompts/lesson-05-start.md) | `sp804-lesson-04` | Completed lesson 4, chapter and interrupt tests |
| [Lesson 6](simics/modules/sp804/prompts/lesson-06-start.md) | `sp804-lesson-05` | Completed lesson 5, chapter and background load tests |
| [Lesson 7](simics/modules/sp804/prompts/lesson-07-start.md) | `sp804-lesson-06` | Completed lesson 6, chapter and tests for both timers and their combined interrupt |
| [Lesson 8](simics/modules/sp804/prompts/lesson-08-start.md) | `sp804-lesson-07` | Completed lesson 7, chapter and identification, memory-map, access-size and integration test tests |
| The finished project | `sp804-lesson-08` | Completed lesson 8, chapter and Linux driver replay tests |

After cloning, run these commands from `simics/` to start lesson 1 on
your own branch.

```bash
git fetch origin --tags
git switch -c my-lesson-01 sp804-lesson-00
```

Set up Simics (below), open the repository with your coding agent and paste
the contents of `modules/sp804/prompts/lesson-01-start.md` from your branch.

When you finish, commit your work on your branch. Compare your model with
the reference solution, then start lesson 2 from that solution.

```bash
git diff HEAD sp804-lesson-01 -- modules/sp804/sp804.dml
git switch -c my-lesson-02 sp804-lesson-01
```

Your work stays on `my-lesson-01`. Use the lesson 2 prompt on the new branch.

You also need your own copy of the *ARM Dual-Timer Module (SP804)
Technical Reference Manual*, ARM DDI 0271D, a free PDF from Arm:
<https://documentation-service.arm.com/static/5e8e2102fd977155116a4aef>.

## Get Simics

Building and running the project requires the public release of the Simics
simulator, which is not included here. The install script downloads,
verifies, and installs it, and sets up the Simics project:

```bash
simics/scripts/install-simics.sh --help
```

You must accept Intel's license agreement for the simulator; the script asks
you to confirm with `--accept-license`.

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
