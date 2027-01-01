# Canvas Downloader

Hands-off study automation. Canvas files land in organised subject and week folders, and you can point Claude Cowork at them to get notes, summaries and practice questions without digging through loose files.

I built this because every subject on Uni's Canvas was set up differently. Some use modules, some use pages, some just upload a PDF, some attach readings, and they all get updated at different times of the week. Add Okta Verify logins on top and it was a mess. So now one script pulls everything into one tidy structure.

## What it grabs

- **Modules**: files and pages, including PDFs and slides linked inside pages
- **Assignments tab**: files linked from assignment descriptions
- **External PDF links** found in pages
- **Lecture recordings**: transcribed to `.txt` with local [Whisper](https://github.com/openai/whisper), then the video is deleted to save space

Output looks like this:

```
2026 Sem 2/
  INFS3040 - Some Unit/
    Week 01 - Introduction/
    Week 02 - .../
    Unit Info/
    Assessments/
```

Week folders come from the module or page name (Week, W1, Session, Topic or Module followed by a number). Anything that doesn't match goes into Unit Info, Assessments or Resources, or a folder named after the module.

## Setup

1. Install Python 3 and the dependencies:

   ```bash
   pip3 install -r requirements.txt
   ```

   Transcription also needs Whisper and ffmpeg:

   ```bash
   pip3 install openai-whisper
   ```

2. Make a Canvas API token: Canvas → Account → Settings → **New Access Token**. You log in (with 2FA) once to make it. After that the script uses the token, so there's no login prompt on each run.

3. Copy `.env.example` to `.env` and fill it in:

   ```
   CANVAS_API_TOKEN=your_token_here
   CANVAS_BASE_URL=https://canvas.youruni.edu
   ```

   `.env` is git-ignored. **Never commit your token.** Some universities restrict tokens, so check yours allows them.

4. Optional settings, also in `.env`:
   - `CANVAS_TERM_ID`: limit to one term. Leave it out for all active courses. To find yours, open `https://<your-canvas>/api/v1/courses?include[]=term` while logged in and look for `enrollment_term_id`.
   - `CANVAS_OUTPUT_DIR`: where files are saved (default `~/Canvas`).

   A few things are set as constants at the top of `canvas_downloader.py`: `TRANSCRIBE_VIDEOS`, `WHISPER_MODEL`, `DELETE_VIDEO_AFTER_TRANSCRIBE` and `SKIP_COURSE_PATTERNS` (hubs, portals, careers and so on).

5. Run it:

   ```bash
   python3 canvas_downloader.py
   ```

Files that already exist are skipped, so you can re-run it whenever you like to pick up new content. If you want it hands-off, schedule it with `cron` or launchd on a Mac.

## How it works

- Follows Canvas's pagination, so long modules and course lists aren't cut off.
- If a file's link is locked or stale, it tries up to five alternate Canvas download routes. If a file really is restricted, it prints Canvas's own reason.
- Skips external links from known non-file sites (Leganto, YouTube, Vimeo, Zoom, Turnitin, Gradescope and similar).
- Waits half a second between downloads so it's not hammering Canvas.
- Anything it can't download is printed with the reason, and the run summary shows what succeeded, was skipped and failed.

## Using it with Claude Cowork

The folder layout maps straight onto Claude Cowork:

- **Each subject = one Cowork project.** Link the project to that subject's folder (e.g. `INFS3040 - Some Unit/`). You only do this once, because the script writes new files into the same folder.
- **Each week = one chat inside that project.** Start a new chat per week ("Week 05 - summarise the readings and quiz me"). That keeps the chat focused on one week, while the project holds the whole unit's materials.

My weekly routine:

1. Run `python3 canvas_downloader.py` to pull the latest files.
2. Open the subject's project in Cowork.
3. Start a new chat called "Week N" and ask for summaries, flashcards, practice questions, or help drafting against the assessment brief.

Lecture transcripts are `.txt` files, so Claude can read them like anything else.

If you want the project to write weekly notes for you, paste [PROJECT_INSTRUCTIONS.md](PROJECT_INSTRUCTIONS.md) into the project's instructions. [STUDY_ASSISTANT.md](STUDY_ASSISTANT.md) explains what each part does.

## Notes

- Uses the official Canvas REST API with your own token. It only gets what your account can already see.
- Check your university's acceptable-use and generative AI policies before using automated tools. This is for studying, not for handing in AI-written work.
- MIT licensed. Not affiliated with Instructure or any university.
