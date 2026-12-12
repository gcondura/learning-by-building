# Brief: Learning by Building

This brief starts a new, self-contained learning project. Give it to a fresh
AI session as the first message, together with the rules below.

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
        ├── prompts/           the AI tutor prompt used for each lesson
        └── test/
```

## Already in place

- `simics/scripts/install-simics.sh` downloads, verifies, and installs the
  public Simics release and sets up the project: run
  `simics/scripts/install-simics.sh --help`.
- `LICENSE` (MIT) and `LICENSE-docs` (CC BY 4.0).

The README should keep this acknowledgment: the project is built and tested
with the public release of the Intel® Simics® Simulator; it is an independent
project, not affiliated with, sponsored by, or endorsed by Intel; Intel and
Simics are trademarks of Intel Corporation or its subsidiaries.

## How each lesson is written

1. Start a new AI conversation with the lesson's prompt from `prompts/`.
2. Read the relevant part of the manual first, then predict the behavior.
3. Change the model in small steps: edit, build, restart Simics, test.
4. Add tests for the new behavior and run the full suite.
5. Write the chapter in `lessons/`, citing the manual sections used.
6. Save the snapshot, write the next lesson's prompt, and commit.
