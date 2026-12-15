# Lesson 3 — Control and modes

## The same interval, two outcomes

A tick is one chance for the counter to decrement after clock division.
With `Load = 5`, both periodic and one-shot modes reach zero on the fifth
tick. The difference is what software reads at that instant.

| Ticks since loading | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| Periodic | 5 | 4 | 3 | 2 | 1 | 5 | 4 | 3 |
| One-shot | 5 | 4 | 3 | 2 | 1 | 0 | 0 | 0 |

The *ARM Dual-Timer Module (SP804) Technical Reference Manual* (DDI 0271D,
§2.2.8, Table 2-1) gives both modes the same interval of `Load` ticks.
Section 2.2.6 describes the reload without specifying what a simultaneous
read sees. Our periodic model exposes the reload on the tick that reaches
zero. Leaving zero visible for a full tick would stretch the period to six
ticks. A one-shot halts instead, so zero stays visible.

A zero held **before** entering periodic mode is a separate case. Suppose
a free-running timer loaded with 3 reaches zero and software disables it,
selects periodic mode and enables it again. Enabling consumes no tick.
The model reads 0 immediately, 3 one tick later and 2 after two ticks.
The [periodic test](../test/s-timer1-periodic.py) caught an earlier
implementation that returned 3 immediately.

## Restarting a one-shot

Section 2.2.6 says that `OneShot` overrides `TimerMode` and that writing
`Load` retriggers a one-shot. Table 3-2 describes `TimerEn` as a read/write
bit and specifies no automatic clear. We model the halt by keeping the
active count at zero and leaving `TimerEn` set. Toggling that bit alone
resumes from zero. Writing 7 to `Load` while enabled gives 5 after two
ticks, following our immediate-load simplification.

In 16-bit mode only the low half reaches zero. We interpret §3.2.2 as
allowing all 32 loaded bits to appear in `Value`. The
[one-shot test](../test/s-timer1-oneshot.py) checks that a load of
`0x12340003` settles at `0x12340000`.
