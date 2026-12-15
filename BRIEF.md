# Brief: Learning by Building

This brief describes the project and its sources. For a lesson, use the
[tutoring instructions](README.md#start-your-tutoring-session) and ask the
agent to read [`AGENTS.md`](AGENTS.md) and this brief from the same
revision of the project's `main` branch.

## Goal

Build a free, public learning project that teaches device modeling in the
Intel® Simics® Simulator (public release) with DML 1.4, by modeling a real,
publicly documented peripheral step by step.

Every lesson leaves the learner with:

- a model that builds and loads;
- tests that pass for the behavior added so far;
- a short chapter explaining the hardware concept, the modeling decision, and
  the DML used;
- a snapshot of the finished code and a prompt for the next lesson,
  or a list of follow-up projects after lesson 8.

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

The checklist below was first written from general knowledge and has been
checked against ARM DDI 0271D (issue D, revision r1p0), Table 3-1 and
sections 2.2 to 4.3. The offsets were right; the reset values, widths,
control fields, and the manual's own inconsistencies were added or
corrected after that check.

| Offset (timer 1 / timer 2) | Register | Access | Reset | Purpose |
|---|---|---|---|---|
| `0x00` / `0x20` | `TimerXLoad` | read/write | `0x00000000` | Value the counter starts from and, in periodic mode, reloads from (§3.2.1) |
| `0x04` / `0x24` | `TimerXValue` | read-only | `0xFFFFFFFF` | Current counter value (§3.2.2) |
| `0x08` / `0x28` | `TimerXControl` | read/write, 8 bits used | `0x20` | Enable, mode, interrupt enable, prescale, size, one-shot (§3.2.3) |
| `0x0C` / `0x2C` | `TimerXIntClr` | write-only | none | Any write clears the interrupt (§3.2.4) |
| `0x10` / `0x30` | `TimerXRIS` | read-only, bit 0 | `0x0` | Raw interrupt status (§3.2.5) |
| `0x14` / `0x34` | `TimerXMIS` | read-only, bit 0 | `0x0` | Raw status AND IntEnable; the level on `TIMINTX` (§3.2.6) |
| `0x18` / `0x38` | `TimerXBGLoad` | read/write | `0x00000000` | Sets the next reload value without restarting; reads return `TimerXLoad` (§3.2.7) |
| `0x40`–`0xEFC` | reserved | | | Must not be accessed (Preface, "Register fields") |
| `0xF00` | `TimerITCR` | read/write, bit 0 | `0x0` | Integration test enable (§4.3.1) |
| `0xF04` | `TimerITOP` | write-only, bits 1:0 | `0x0` | Drives `TIMINT1`/`TIMINT2` in test mode (§4.3.2) |
| `0xF08`–`0xFDC` | reserved | | | Must not be accessed |
| `0xFE0`–`0xFEC` | `TimerPeriphID0`–`3` | read-only, 8 bits | `0x04`, `0x18`, `0x14`, `0x00` | Part number `0x804`, designer `0x41`, revision 1, configuration 0 (§3.2.8) |
| `0xFF0`–`0xFFC` | `TimerPCellID0`–`3` | read-only, 8 bits | `0x0D`, `0xF0`, `0x05`, `0xB1` | PrimeCell ID `0xB105F00D` (§3.2.9) |

`TimerXControl` fields (Table 3-2), with reset values:

| Bit | Field | Reset | Meaning |
|---|---|---|---|
| 7 | `TimerEn` | 0 | 1 = counter enabled |
| 6 | `TimerMode` | 0 | 0 = free-running, 1 = periodic |
| 5 | `IntEnable` | 1 | 1 = interrupt enabled |
| 4 | reserved | 0 | |
| 3:2 | `TimerPre` | `00` | `00` = divide by 1, `01` = by 16, `10` = by 256, `11` = undefined |
| 1 | `TimerSize` | 0 | 0 = 16-bit, 1 = 32-bit |
| 0 | `OneShot` | 0 | 0 = wrapping, 1 = one-shot (overrides `TimerMode`) |

Points the first checklist missed:

- **The manual contradicts itself on `TimerMode`.** Table 3-2 and the reset
  summary in §2.2.6 say 0 is free-running; the "Free-running mode" and
  "Periodic mode" paragraphs of §2.2.6 say the opposite. The project
  follows Table 3-2, which agrees with the reset state and with how the
  Linux driver sets periodic mode (bit 6). In lesson 3, ask the learner
  to compare the passages before sharing this interpretation.
- **A third interrupt output.** Besides `TIMINT1` and `TIMINT2` there is a
  combined output `TIMINTC`, the OR of the two (Figure 2-1, Table A-2).
- **`Load` = 0** raises the interrupt immediately; the minimum valid load is
  1 (§2.2.8 note, §3.2.1).
- **Writing `BGLoad` also changes `Load`**, and reading either returns the
  same value (§3.2.1, §3.2.7).
- **16-bit mode** decrements only the low 16 bits; the high 16 bits of
  `Value` keep whatever they held until the next `Load` write (§3.2.2).
- **Changing mode, size, or prescale while enabled is unpredictable** in
  hardware (§3.2.3 caution); the model must pick and document a behavior.
- **Clocks.** Counting uses `TIMCLK` gated by a per-timer enable
  `TIMCLKENX`, then the prescaler (§2.2.4, §2.2.5). The model will take one
  effective frequency per timer as a parameter: a documented
  simplification.
- **Access size.** Registers are word (32-bit) access only unless stated
  (Preface, "Register fields"); the ID registers say so explicitly
  (§3.2.8 note). The device occupies a 4 KB region.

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

Start each lesson in a new agent session. The tutor reads the lesson
prompt and teaching templates from the revision selected at the start of
the session. The learner keeps the model and tests on a personal branch.

1. Use the [starting tag and current prompt](README.md#lesson-starting-points).
   Start with the learner's background in lesson 1 or two or three questions
   from the preceding chapter's Self-check in later lessons.
2. Compare `sp804.dml` with the starting snapshot and preserve work in
   progress. Ask for predictions before every build, test and experiment.
3. Read the relevant manual sections together and agree on the behavior.
4. The learner edits the model and tests. The tutor reviews each change
   before the build. Restart Simics and compare results with predictions.
5. Run the full suite. Write a chapter from the learner's notes and the
   session, citing the manual sections used.
6. Save the snapshot, prepare the next prompt or final follow-up list,
   and commit.

### What a lesson prompt contains

A chat cannot see the repository, so chat prompts had to carry the whole
project state. An agent reads the files itself, so a lesson prompt stays short:

- the lesson's objective and the behavior to add;
- the manual sections to read;
- the starting snapshot and the startup script to use;
- what the learner should be able to explain and implement afterwards;
- the expected tests, chapter, snapshot and next prompt or final follow-up;
- a placeholder for the learner's background and pace, which a reader fills
  in.

The full tutoring rules are in `AGENTS.md`.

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
