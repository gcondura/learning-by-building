# Learning by Building

A free, step-by-step project for learning device modeling in the Intel®
Simics® Simulator with DML 1.4, built around a real, publicly documented
peripheral: the Arm SP804 dual timer.

**Status: starting.** The plan and the rules the project follows are in
[`BRIEF.md`](BRIEF.md).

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
