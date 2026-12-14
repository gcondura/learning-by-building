# Running mode

Running mode is for learning away from the keyboard: on a walk, while
commuting, or when reading code is not possible. It is a conversation, with
little or no code, that prepares the next desk session. Paste this text
after the lesson prompt if the agent does not pick it up from the file.

```text
Work in running mode for this lesson.

Talk me through the topic as a conversation I could follow by ear. Assume I
know only what earlier chapters in lessons/ record.

- Start with the problem: what would go wrong for software, or for a
  simulation, without this piece of hardware behavior?
- Define every hardware term and acronym the first time it comes up.
- Build the intuition with one concrete scenario from the SP804, such as
  an operating system asking for a tick every millisecond, before the
  formal names.
- Keep code and long lists out unless there is no other way; describe
  registers and fields in words.
- Stop and ask me to predict what happens before you tell me.
- Say plainly when you are simplifying, and what the full story is.
- Connect the idea to real hardware, to the Linux driver's point of view,
  to Simics, and to DML, in that order.
- Ground hardware facts in ARM DDI 0271D and say which section, so I can
  check later.

Finish with: the mental model in two or three sentences, the questions
still open, and the desk-mode exercise that should come next.
```
