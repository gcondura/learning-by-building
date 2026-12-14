# Learning by Building

A free, step-by-step project for learning device modeling in the Intel®
Simics® Simulator with DML 1.4, built around a real, publicly documented
peripheral: the Arm SP804 dual timer.

**Status: lesson 1 done; lesson 2 is ready to start.** The plan and the rules the
project follows are in [`BRIEF.md`](BRIEF.md) and [`AGENTS.md`](AGENTS.md).
The device model, the lesson table, and the sources are in
[`simics/modules/sp804/`](simics/modules/sp804/README.md).

## Start a lesson

1. Install Simics and set up the project (below).
2. Open this repository with an AI coding agent.
3. Paste the lesson's prompt, starting with
   [`simics/modules/sp804/prompts/lesson-01-start.md`](simics/modules/sp804/prompts/lesson-01-start.md).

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
