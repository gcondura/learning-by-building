# Brief: Learning by Building

This brief starts a new, self-contained learning project. Give it to a fresh
AI agent session as the first message. The standing rules for every session
are in [`AGENTS.md`](AGENTS.md); the agent loads them automatically.

## Goal

Build a free, public learning project that teaches device modeling in the
Intel® Simics® Simulator (public release) with DML 1.4, by modeling a real,
publicly documented peripheral step by step.

Every lesson leaves the learner with:

- a model that builds and loads;
- tests that pass for the behavior added so far;
- a short chapter explaining the hardware concept, the modeling decision, and
  the DML used;
- a snapshot of the code at the end of the lesson, which is also the starting
  point of the next one.

## Source rules

The project must be written from public sources and the author's general
knowledge only.

1. **Allowed sources:** the device's public technical reference manual, the
   public Simics documentation shipped with the public release, the DML 1.4
   reference manual, and public open-source code that uses the device (for
   example, its Linux driver). Cite each source where it is used.
2. **Not allowed:** any non-public documentation and any material that is
   not yours to publish. Design each lesson from the specification.
3. **No vendor files:** do not commit files copied from a Simics installation.
   Files that `project-setup` generates stay ignored.
4. **Verify, don't assume:** check register offsets, reset values, and field
   behavior against the manual. Mark any deliberate simplification in the
   code and the chapter.
5. **Record provenance:** commit from the first day, in small steps, with
   messages that say what was added and from which source.
6. **Respect source licences:** GPL code such as the Linux driver or the QEMU
   model may be read to understand behavior, but none of its code or comments
   may be copied into this MIT-licensed project.

## Sources to obtain

Find the current location of each before the first lesson and record it in
the module README.

| Source | Use | Licence |
|---|---|---|
| *ARM Dual-Timer Module (SP804) Technical Reference Manual*, ARM DDI 0271, on Arm's developer documentation site | The specification: register map, reset values, behavior | Arm documentation terms; cite, do not copy large passages |
| DML 1.4 reference manual and Simics documentation, shipped with the public Simics release (`./simics` then `help`, or the `documentation` folder `project-setup` creates) | Language and simulator reference | Intel licence; cite, do not copy |
| Linux `drivers/clocksource/timer-sp804.c` | How a real driver programs the device | GPL-2.0; read only |
| QEMU `hw/timer/arm_timer.c` | Another simulator's model of the same device | GPL; read only |

## Device: Arm SP804 dual timer

The SP804 is a widely used, publicly documented timer with two independent
down-counters, a choice of counting modes, prescaling, and a level interrupt.
It is documented in the *ARM Dual-Timer Module (SP804) Technical Reference
Manual* (ARM DDI 0271) and driven by the Linux `timer-sp804` driver.

The details below are a starting checklist from general knowledge. **Verify
every item against the manual before implementing it.**

| Offset (timer 1 / timer 2) | Register | Access | Purpose |
|---|---|---|---|
| `0x00` / `0x20` | `TimerXLoad` | read/write | Value the counter reloads from |
| `0x04` / `0x24` | `TimerXValue` | read-only | Current counter value |
| `0x08` / `0x28` | `TimerXControl` | read/write | Enable, mode, size, prescale, interrupt enable |
| `0x0C` / `0x2C` | `TimerXIntClr` | write-only | Any write clears the interrupt |
| `0x10` / `0x30` | `TimerXRIS` | read-only | Raw interrupt status |
| `0x14` / `0x34` | `TimerXMIS` | read-only | Masked interrupt status |
| `0x18` / `0x38` | `TimerXBGLoad` | read/write | Background load: next reload value without restarting |
| `0xF00`–`0xF04` | integration test registers | | Likely out of scope; decide after reading the manual |
| `0xFE0`–`0xFFC` | peripheral and PrimeCell ID registers | read-only | Identify the device to software |

Control register fields to verify: one-shot, timer size (16 or 32 bits),
prescale (divide by 1, 16, or 256), interrupt enable, timer mode
(free-running or periodic), and timer enable, plus the reset value of each.

## Suggested lesson outline

Derive the final plan from the manual; adjust the order if the specification
suggests a better one.

1. **Reading a specification.** Set up the Simics project, read the SP804
   register map, and create a device with one timer's `Load` and `Value`
   registers.
2. **Counting in simulated time.** Make `Value` count down at the timer clock
   rate. Compare computing the value on read with updating it on every tick.
3. **Control and modes.** Enable, free-running, periodic, and one-shot modes;
   16- and 32-bit counters; prescaling.
4. **Interrupts.** Raw and masked status, interrupt enable, clearing by
   writing `IntClr`, and a level interrupt output connected to a receiver.
5. **Reload semantics.** `Load` versus `BGLoad`: restarting the count versus
   changing the next period.
6. **Two timers.** Model the second timer by reusing the first, without
   duplicating code.
7. **Identification and integration.** ID registers, mapping the device into
   a memory space, and the access sizes the manual allows.
8. **Validating against software.** Walk through what the Linux `timer-sp804`
   driver expects, and check the model's behavior against it.

## Repository layout

```text
README.md            project overview and how to start
AGENTS.md            standing rules for every agent session
BRIEF.md             this brief
LICENSE              MIT, for code
LICENSE-docs         CC BY 4.0, for Markdown documentation
simics/              the Simics project; run project-setup here
├── scripts/
│   └── install-simics.sh
└── modules/
    └── sp804/
        ├── sp804.dml
        ├── README.md          build, test, run, and the lesson table
        ├── lessons/           one chapter per lesson
        ├── snapshots/         code at the start of lesson 1 and the end of each lesson
        ├── prompts/           lesson-start, lesson-summary, mode templates, and one start prompt per lesson
        └── test/
```

## Already in place

- `AGENTS.md`: the standing rules for every agent session.
- `simics/scripts/install-simics.sh` downloads, verifies, and installs the
  public Simics release and sets up the project: run
  `simics/scripts/install-simics.sh --help`.
- `LICENSE` (MIT) and `LICENSE-docs` (CC BY 4.0).

The README should keep this acknowledgment: the project is built and tested
with the public release of the Intel® Simics® Simulator; it is an independent
project, not affiliated with, sponsored by, or endorsed by Intel; Intel and
Simics are trademarks of Intel Corporation or its subsidiaries.

## How each lesson works

Each lesson is one new agent session, started from that lesson's prompt. The
same steps serve the maintainer writing the project and a reader following it
later.

1. Open the repository with an agent and paste
   `simics/modules/sp804/prompts/lesson-NN-start.md`. `AGENTS.md` loads
   automatically and makes the agent act as a tutor.
2. Copy the lesson's starting snapshot over `sp804.dml`, build, and load it.
3. Read the relevant part of the manual first, then predict the behavior.
4. Change the model in small steps: edit, build, restart Simics, test.
5. Add tests for the new behavior and run the full suite.
6. Write the chapter in `lessons/`, citing the manual sections used.
7. Save the snapshot, write the next lesson's prompt, and commit.

### What a lesson prompt contains

A chat cannot see the repository, so chat prompts had to carry the whole
project state. An agent reads the files itself, so a lesson prompt stays short:

- the lesson's objective and the behavior to add;
- the manual sections to read;
- the starting snapshot and the startup script to use;
- what the learner should be able to explain and implement afterwards;
- the definition of done: tests, chapter, snapshot, next prompt;
- a placeholder for the learner's background and pace, which a reader fills
  in.

It does not repeat the tutoring rules; those are in `AGENTS.md`.

## First session

The first session sets the project up; it is not a lesson. In it:

1. Read `AGENTS.md` and this brief.
2. Locate the sources above. Ask the maintainer for the SP804 manual if it
   cannot be downloaded, and verify every item in the register checklist
   against it. Correct this brief where the manual differs.
3. Write generic prompt templates in
   `simics/modules/sp804/prompts/`: `lesson-start.md`, `lesson-summary.md`,
   and the running-mode and desk-mode variants.
4. Turn the lesson outline into a lesson table: objective, manual sections,
   starting snapshot, and expected tests for each lesson.
5. Create `simics/modules/sp804/` with a README (build, test, run, and the
   lesson table), `snapshots/lesson-00-start.dml` (a device that builds and
   loads but has no registers yet), and the module build file.
6. Confirm the empty device builds and loads, write
   `prompts/lesson-01-start.md`, and commit.
