# Canvas Downloader

A Python script that downloads course materials from a Canvas LMS site (set up for `canvas.sydney.edu.au`) into a tidy folder structure: one folder per subject, one subfolder per week.

It scans:

- **Modules**: files and pages (including PDFs/slides linked inside pages)
- **Assignments tab**: files linked from assignment descriptions
- **External PDF links** found in pages
- **Lecture recordings**: optionally transcribed to `.txt` with local [Whisper](https://github.com/openai/whisper)

Output looks like this:

```
2026 Sem 2/
  INFS3040 - Some Unit/
    Week 01 - Introduction/
    Week 02 - .../
    Assessments/
```

## Setup

1. Install Python 3 and the dependencies:

   ```bash
   pip3 install -r requirements.txt
   ```

2. Create a Canvas API token: Canvas → Account → Settings → **New Access Token**.

3. Copy `.env.example` to `.env` and paste your token in:

   ```
   CANVAS_API_TOKEN=your_token_here
   ```

   `.env` is git-ignored. **Never commit your token.**

4. Edit the config at the top of `canvas_downloader.py`:
   - `UNIVERSITY_ROOT`: where files should be saved
   - `TARGET_TERM_ID`: your Canvas term ID (set to `None` for all active courses)
   - `SKIP_COURSE_PATTERNS`: courses to ignore

5. Run it:

   ```bash
   python3 canvas_downloader.py
   ```

Already-downloaded files are skipped, so you can re-run it weekly to pick up new content.

## Using it with Claude Cowork

The folder layout is designed to map straight onto Claude Cowork:

- **Each subject = one Cowork project.** Point the project at that subject's folder (e.g. `INFS3040 - Some Unit/`). Claude can then see all the lectures, readings and assessment briefs for that unit in one place.
- **Each week = one chat inside that project.** Start a new chat per week ("Week 05 - summarise the readings and quiz me"). This keeps context focused on that week while the project holds the full unit's materials.

Suggested weekly routine:

1. Run `python3 canvas_downloader.py` to pull the latest files.
2. Open the subject's project in Cowork.
3. Start a new chat called "Week N" and ask for summaries, flashcards, practice questions, or help drafting against the assessment brief.

Lecture recordings are transcribed to `.txt` (when `TRANSCRIBE_VIDEOS = True`), so Claude can read them too.


## Study assistant for Claude Cowork

Want Claude to write your weekly notes and exam prep from these files? See [STUDY_ASSISTANT.md](STUDY_ASSISTANT.md): a ready-to-paste set of project instructions, plus a three-line guide to the weekly workflow.

## Notes

- Uses the official Canvas REST API with your own token; it only accesses what your account can already see.
- Check your university's acceptable-use policy before using automated tools.
- Not affiliated with Instructure or the University of Sydney.
