# Study assistant: what the instructions do

[PROJECT_INSTRUCTIONS.md](PROJECT_INSTRUCTIONS.md) is the text you paste into a Claude project's instructions box. Setup steps are in the [README](README.md). This page explains what each part does so you can change it.

| Section | Effect |
|:--|:--|
| **My constraints** | Fixes the note length (two handwritten A4 pages), the learning style (examples and plain English) and the rule that Claude flags deadlines on its own |
| **Semester overview** | Runs automatically in the first chat and builds a table of due dates, quizzes, weightings and weekly topics, with any clashes flagged |
| **Weekly workflow** | `do this week` or `week 5` reads that week's folder and writes `_notes/week-05.md` in a fixed structure, ending with 5 MCQs and hidden answers |
| **Exam prep** | `exam prep` reads every note and builds a topic map, 5 likely themes, 3 questions per theme, and flags thin weeks |

## Good habits
- **One chat per week.** Name it "Week 5" so you can find it later.
- **Run the downloader first**, so the week's files are in the folder before you ask.
- **Handwrite the notes**, then try the MCQs without looking at the answers.
- **Ask follow-ups in the same chat** ("explain framework X with a different example", "quiz me harder").
- **Check dates and weightings** against the official unit outline.

## Ideas to extend it
- Add a rule: "After each week, list 3 things I should ask my tutor."
- Add an assessment helper: "When I say `assignment`, read the brief and rubric and make a plan with milestones working back from the due date."
- Swap the MCQs for flashcards or short-answer questions.
- Add lecture transcripts (turn on `TRANSCRIBE_VIDEOS`) so Claude can use what was said, not only the slides.

## Limits
Claude only knows what's in the folder. Scanned images and some video-only content may not be readable. If a week's notes look thin, check the folder for missing files.
