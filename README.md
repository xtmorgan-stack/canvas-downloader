# Canvas Downloader

Four subjects, forty Canvas pages, one command.

It pulls every slide, tutorial, reading and lecture recording out of Canvas into organised subject and week folders. A Claude Cowork project linked to those folders turns each week into notes when you ask. You authenticate once with an API token, so there's no Okta Verify push on every run.

```
Canvas ──▶ canvas_downloader.py ──▶  ~/Canvas/2026 Sem 2/
                                       ABCD1234 - Unit Name/
                                         Week 01 - Intro/
                                         Week 02 - .../
                                         Assessments/
                                                 │
                              Claude Cowork project (linked once per subject)
                                                 │
                       "Week 5 notes"  ──▶  _notes/week-05.md   (≈700 words + 5 MCQs)
                       "exam prep"     ──▶  _notes/exam-prep.md
```

## How it works

- **One-time auth.** A personal Canvas API token in `.env`. You log in (and 2FA) once to create it, then the script talks to the REST API directly.
- **Thorough discovery.** Walks each course's modules (files, pages, embedded links and iframes) and assignment descriptions, following Canvas's `Link`-header pagination so nothing is cut off at page one.
- **Week routing that survives messy units.** The week folder comes from the module name or the page title (`Week`, `Session`, `Topic`, `Module N`), so units that nest every week inside one "Weekly Content" module still land in the right place.
- **Downloads that don't give up on the first 404.** If a file's link is locked or stale, it retries up to five alternate Canvas routes (with and without the file verifier or auth header) and reports Canvas's own lock reason when a file is genuinely restricted.
- **Idempotent.** Existing files are skipped, so a weekly re-run only fetches what's new.
- **Local transcription (optional).** Lecture recordings become `.txt` via [Whisper](https://github.com/openai/whisper) running on your machine, and the video can be deleted afterwards.
- **Failures are loud, not silent.** Anything it can't read is printed as a warning with the reason.

## Quick start

```bash
git clone https://github.com/xtmorgan-stack/canvas-downloader.git
cd canvas-downloader
pip3 install -r requirements.txt
cp .env.example .env      # then fill it in
python3 canvas_downloader.py
```

Create the token in Canvas under **Account → Settings → New Access Token**. Treat it like a password. If it ever leaks, delete it on the same page. Some universities restrict tokens, so check yours allows them.

| `.env` setting | Meaning |
|:--|:--|
| `CANVAS_API_TOKEN` | **Required.** Your access token |
| `CANVAS_BASE_URL` | **Required.** Your Canvas address, e.g. `https://canvas.youruni.edu` |
| `CANVAS_TERM_ID` | Optional. Limit to one term. Leave unset for all active courses |
| `CANVAS_OUTPUT_DIR` | Optional. Where files are saved (default `~/Canvas`) |

To find your term ID, log in to Canvas and open `https://canvas.youruni.edu/api/v1/courses?include[]=term`. Each course lists its `enrollment_term_id`.

`TRANSCRIBE_VIDEOS`, `SKIP_COURSE_PATTERNS` and the accepted file types are plain constants at the top of the script. Transcription needs `pip3 install openai-whisper`.

For fully hands-off use, schedule the command weekly (`cron` or launchd on a Mac). Test it by hand first, and keep the machine awake and online at the scheduled time.

## The Claude side

1. In the Claude desktop app, create a project per subject and link it to that subject's folder. This is a one-off. The downloader writes into the same folder, so new files appear automatically.
2. Paste [PROJECT_INSTRUCTIONS.md](PROJECT_INSTRUCTIONS.md) into the project's instructions and fill in the three placeholders.
3. Weekly: run the script, open a chat called "Week N", say `do this week`. Before exams, say `exam prep`.

[STUDY_ASSISTANT.md](STUDY_ASSISTANT.md) explains each part of the instructions and how to tweak them. Menu names in the app change over time, but the goal stays the same: a project that can see the folder and carries those instructions.

## Troubleshooting

| Problem | Fix |
|:--|:--|
| `CANVAS_API_TOKEN` or `CANVAS_BASE_URL` not set | `.env` must sit next to the script with both values |
| Authentication failed | Token expired or wrong. Create a new one |
| `No matching courses found` | Wrong `CANVAS_TERM_ID`. Unset it to see everything |
| A file shows 🔒 or fails | Your instructor has locked it. Download it manually |
| `pip3` says "externally managed" | `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`, then run with `.venv/bin/python` |

## Responsible use

- It uses the official Canvas API with your own token and only reaches what your account can already see.
- Check your university's rules on automated tools and generative AI. This is for studying, not for handing in. Submitting AI-written work as your own is the one way this goes badly.
- Claude can misread slides or dates. Verify deadlines, weightings and marking criteria against the unit outline.

MIT licensed. Not affiliated with Instructure or any university.
