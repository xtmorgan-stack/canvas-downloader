# Study assistant template

Copy-paste instructions that turn a Claude project into a study assistant for one unit. Pair it with the Canvas downloader in this repo, which fills the unit folder with slides, tutorials and readings.

## How to set it up (about 5 minutes)

1. Run `canvas_downloader.py` (see the main README). You get one folder per subject with `Week 01 ...`, `Week 02 ...` subfolders.
2. In Claude Cowork, create **one project per subject** and point it at that subject's folder.
3. Open the project's **Set project instructions** box and paste in [PROJECT_INSTRUCTIONS.md](PROJECT_INSTRUCTIONS.md).
4. Replace the three placeholders in the first line: `[UNIT CODE]`, `[UNIT NAME]`, `[YOUR UNIVERSITY]`.
5. Start **one chat per week**.

## Using it

| You say | Claude does |
|:--|:--|
| *(first chat in the project)* | Builds `_notes/semester-overview.md`: every due date, quiz, weighting and weekly topic, plus any clashes |
| `do this week` or `week 5` | Reads that week's folder and writes `_notes/week-05.md`: core concepts, key terms, a plain-English example, links to earlier weeks, what's due soon, then 5 MCQs with hidden answers |
| `exam prep` | Reads all your notes and writes `_notes/exam-prep.md`: topic map, 5 likely exam themes, 3 questions each, and a flag on any weeks with thin notes |

## Make it yours

- **Note length:** the 600-800 words is sized to two handwritten A4 pages. Change it to suit.
- **Learning style:** edit the "I learn better from..." line (for example, ask for diagrams, analogies or worked problems).
- **Quiz format:** swap "5 MCQs" for short-answer questions or flashcards.

## Tips

- Keep the notes short and handwrite them. The writing is where most of the remembering happens.
- Check anything important (due dates, weightings) against the official unit outline. Claude can misread a slide.
- Don't submit AI-written text as your own work. Check your university's AI policy.
