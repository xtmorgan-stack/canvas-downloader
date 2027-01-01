# Canvas Downloader

Goal I had was to improve efficiency with Uni. Each subject I was doing was structured differently on Canvas. Some subjects use modules, some use pages, some just upload a pdf, some attach readings and they all get updated at different times of the week. Anyway a lot of information all over the place. And who like OKTA Verify.

So I built a neat pipeline starting with a python script that downloads course materials from Canvas into a tidy folder structure: one folder per subject, one subfolder per week. Then each subject folder is connected to a Claude Cowork folder so it is has a constant feed of information. You can then query anything you want through Cowork. Saves heaps of time rather than digging through loose files.

The python script scans:

- **Modules**: files and pages (including PDFs/slides linked inside pages)
- **Assignments tab**: files linked from assignment descriptions
- **External PDF links** found in pages
- **Lecture recordings**: transcribed to `.txt` with local [Whisper](https://github.com/openai/whisper)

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

Already-downloaded files are skipped, so you can re-run it however often you like to pick up new content. You can also schedule it (`cron` or launchd on a Mac) to run on its own.

## How it works

- Follows Canvas's pagination, so long modules and course lists aren't cut off. Literally siphones everything out of Canvas.
- Picks the week folder from the module name or the page title (Week, Session, Topic, Module N), which handles units that put every week inside one "Weekly Content" module.
- If a file's link is locked or stale, it retries up to five alternate Canvas download routes, and prints Canvas's own reason when a file really is restricted.
- Anything it can't read is printed as a warning with the reason.

## !!!Using it with Claude Cowork!!!

The folder layout is specifically designed to map straight onto Claude Cowork and this is the real benefit of the automation.

- **Each subject = one Cowork project.** Link the project to that subject's folder (e.g. `INFS3040 - Some Unit/`). You only do this once, because the script writes new files into the same folder.
- **Each week = one chat inside that project.** Start a new chat per week ("Week 05 - summarise the readings and quiz me"). This keeps context focused on that week while the project holds the full unit's materials.
- It writes notes and content into .md files which can be referenced easily later on. For assignments it's great because you have all the content in .md files. and then you are able to plug feedback back into cowork and it will retain that information.

Suggested weekly routine:

1. Run `python3 canvas_downloader.py` in terminal to pull the latest files.
2. Open the subject's project in Cowork.
3. Start a new chat called "Week N" and ask for summaries, flashcards, practice questions, or help drafting against the assessment brief.

Lecture recordings are transcribed to `.txt` (when `TRANSCRIBE_VIDEOS = True`), so Claude can read them too.

If you want the project to write weekly notes for you, paste [PROJECT_INSTRUCTIONS.md](PROJECT_INSTRUCTIONS.md) into the project's instructions. [STUDY_ASSISTANT.md](STUDY_ASSISTANT.md) explains what each part does.

## Notes

- Uses the official Canvas REST API with your own token; it only accesses what your account can already see.
- Not affiliated with Instructure or any university.
