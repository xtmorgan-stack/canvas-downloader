# Canvas Downloader

A Python script that downloads course materials from a Canvas LMS site into a tidy folder structure: one folder per subject, one subfolder per week.

It scans:

- **Modules**: files and pages (including PDFs/slides linked inside pages)
- **Assignments tab**: files linked from assignment descriptions
- **External PDF links** found in pages
- **Lecture recordings**: optionally transcribed to `.txt` with local [Whisper](https://github.com/openai/whisper)

Output looks like this:

```
2026 Sem 2/
  ABCD1234 - Some Unit/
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
   You log in (and do 2FA) once to create it. After that the script uses the token, so there's no login prompt on each run.

3. Copy `.env.example` to `.env` and fill it in:

   ```
   CANVAS_API_TOKEN=your_token_here
   CANVAS_BASE_URL=https://canvas.youruni.edu
   ```

   `.env` is git-ignored. **Never commit your token.** Some universities restrict tokens, so check yours allows them.

4. Optional settings in `.env`:
   - `CANVAS_TERM_ID`: limit to one term. Leave it out for all active courses. To find yours, open `https://canvas.youruni.edu/api/v1/courses?include[]=term` while logged in and look for `enrollment_term_id`.
   - `CANVAS_OUTPUT_DIR`: where files are saved (default `~/Canvas`).

   `TRANSCRIBE_VIDEOS` and `SKIP_COURSE_PATTERNS` are constants at the top of `canvas_downloader.py`. Transcription needs `pip3 install openai-whisper`.

5. Run it:

   ```bash
   python3 canvas_downloader.py
   ```

Already-downloaded files are skipped, so you can re-run it weekly to pick up new content. You can also schedule it (`cron` or launchd on a Mac) to run on its own.

## How it works

- Follows Canvas's pagination, so long modules and course lists aren't cut off.
- Picks the week folder from the module name or the page title (Week, Session, Topic, Module N), which handles units that put every week inside one "Weekly Content" module.
- If a file's link is locked or stale, it retries up to five alternate Canvas download routes, and prints Canvas's own reason when a file really is restricted.
- Anything it can't read is printed as a warning with the reason.

## Using it with Claude Cowork

The folder layout is designed to map straight onto Claude Cowork:

- **Each subject = one Cowork project.** Link the project to that subject's folder (e.g. `ABCD1234 - Some Unit/`). You only do this once, because the script writes new files into the same folder.
- **Each week = one chat inside that project.** Start a new chat per week ("Week 05 - summarise the readings and quiz me"). This keeps context focused on that week while the project holds the full unit's materials.

Suggested weekly routine:

1. Run `python3 canvas_downloader.py` to pull the latest files.
2. Open the subject's project in Cowork.
3. Start a new chat called "Week N" and ask for summaries, flashcards, practice questions, or help drafting against the assessment brief.

Lecture recordings are transcribed to `.txt` (when `TRANSCRIBE_VIDEOS = True`), so Claude can read them too.

If you want the project to write weekly notes for you, paste [PROJECT_INSTRUCTIONS.md](PROJECT_INSTRUCTIONS.md) into the project's instructions. [STUDY_ASSISTANT.md](STUDY_ASSISTANT.md) explains what each part does.

## Notes

- Uses the official Canvas REST API with your own token; it only accesses what your account can already see.
- Check your university's acceptable-use and generative AI policies before using automated tools. This is for studying, not for handing in AI-written work.
- MIT licensed. Not affiliated with Instructure or any university.
