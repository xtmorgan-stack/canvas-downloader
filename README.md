# Beat the Canvas grind

Four subjects. Forty Canvas pages. Slides buried in modules called "Resources (NEW) v2". A tutorial sheet that's only linked from a page that's only linked from a *different* page.

You didn't enrol to be a professional link-clicker. This repo automates the whole boring bit, hands off:

1. **Link once.** Point a Claude Cowork project at your subject folder. Done forever.
2. **Run one command** (or schedule it). The script pulls every slide, tutorial, reading and lecture recording from Canvas straight into that folder, organised by week. No logging in, no waiting for the Okta Verify push every time: you authenticate once to create a token and the script uses that from then on.
3. **Ask for "Week 5 notes".** Cowork already sees the new files, so there's nothing to upload or hand over. It writes a two-page, plain-English cheat sheet with five quiz questions. Say "exam prep" before the exam.
4. **Handwrite the notes anyway.** That's the bit that actually makes it stick. The tool just removes the boring part.

Same degree, far less clicking.

**The idea:** one folder per subject → one Claude project per subject → one chat per week.

```
Canvas ──(canvas_downloader.py)──▶  2026 Sem 2/
                                      ABCD1234 - Unit Name/
                                        Week 01 - Intro/   Week 02 - .../   Assessments/
                                                │
                       Claude Cowork project (one per subject, pointed at that folder)
                                                │
                       chat "Week 5"  ──▶  _notes/week-05.md  (≈700 words + 5 MCQs)
                       chat "exam prep" ─▶  _notes/exam-prep.md
```

## Quick start

### 1. Get the files
You need Python 3 and a Canvas account.

```bash
git clone https://github.com/xtmorgan-stack/canvas-downloader.git
cd canvas-downloader
pip3 install -r requirements.txt
cp .env.example .env
```

1. In Canvas: **Account → Settings → New Access Token**. Copy the token into `.env` as `CANVAS_API_TOKEN=...`. `.env` is git-ignored. Never share or commit it.
   You only do the login and 2FA step once, to create the token. After that the script talks to Canvas directly, so there's no Okta Verify prompt on each run. (Treat the token like a password. If it leaks, delete it in the same Canvas settings page. Some universities restrict tokens, so check yours allows them.)
2. Open `canvas_downloader.py` and edit the settings near the top:

| Setting | What to put |
|:--|:--|
| `BASE_URL` | Your university's Canvas API, e.g. `https://canvas.youruni.edu/api/v1`. The script is set up for `canvas.sydney.edu.au`. |
| `UNIVERSITY_ROOT` | The folder where subject folders should be saved. |
| `TARGET_TERM_ID` | Your current semester's Canvas term ID, or `None` for all active courses. To find it, log in to Canvas in your browser and open `https://YOUR-CANVAS/api/v1/courses?include[]=term`. Each course shows an `enrollment_term_id`. |
| `SKIP_COURSE_PATTERNS` | Words in course names to ignore (hubs, portals, careers pages). |
| `TRANSCRIBE_VIDEOS` | `True` turns lecture recordings into `.txt` with local [Whisper](https://github.com/openai/whisper) (needs `pip3 install openai-whisper`). `False` skips it. |

3. Run it:
```bash
python3 canvas_downloader.py
```
Re-run it each week. Files you already have are skipped, so it only fetches what's new.

**Want it fully hands-off?** Schedule the command to run weekly (for example with `cron` or launchd on a Mac) and your folders update themselves. Test it by hand first, and keep your Mac awake and online at the scheduled time.

### 2. Set up Claude (once per subject)
1. In the Claude desktop app, create a **new project** for the subject and link it to that subject's folder. You only do this once: the downloader writes new files into the same folder, so Claude sees them automatically.
2. Open the project's instructions box (**Set project instructions**) and paste in [PROJECT_INSTRUCTIONS.md](PROJECT_INSTRUCTIONS.md).
3. Replace `[UNIT CODE]`, `[UNIT NAME]` and `[YOUR UNIVERSITY]` in the first line.

Menu names can change as the app updates. If yours differ, the goal is the same: a project that can see the folder and carries these instructions.

### 3. Each week
1. Run `python3 canvas_downloader.py`.
2. Open the subject's project and start a **new chat** called "Week N".
3. Say `do this week`. Claude reads that week's folder and writes `_notes/week-NN.md`.
4. Handwrite the notes yourself and do the 5 MCQs. The handwriting is where the remembering happens.
5. Before the exam, say `exam prep`.

The first chat in a new project also builds `_notes/semester-overview.md`, a table of every due date, quiz and weighting. Check it against the official unit outline.

## Why this beats clicking around Canvas
- **Project = the whole unit.** Instructions and files stay put, so you never re-explain the unit or your note style.
- **Chat = one week.** Context stays focused, and old weeks don't clutter new ones.
- **Notes live in files** (`_notes/*.md`), not in chats, so `exam prep` can read all of them at once.

## Make it yours
Edit the instructions in your project: note length, learning style ("explain with analogies"), quiz type (short answer, flashcards), or add "flag anything on the assessment rubric".

## Troubleshooting
| Problem | Fix |
|:--|:--|
| `CANVAS_API_TOKEN not set` | The `.env` file must sit next to the script and contain `CANVAS_API_TOKEN=...` |
| Authentication failed (401) | Token expired or wrong. Make a new one in Canvas. |
| `No matching courses found` | Wrong `TARGET_TERM_ID`. Set it to `None` to see everything. |
| A file shows 🔒 or fails | Your instructor has locked it. Open it in Canvas and download manually. |
| Files land in a strange place | Check `UNIVERSITY_ROOT`. |
| `pip3` says "externally managed" | Use a virtual environment: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`, then run `.venv/bin/python canvas_downloader.py`. |

## The fine print (keep the joke, skip the trouble)
- It uses the official Canvas API with **your own token** and only reaches what your account can already see.
- Check your university's acceptable-use policy for automated tools and its **generative AI policy**. This is for **studying**, not for handing in. Submitting AI-written work as your own is the one way this goes badly. Don't.
- Claude can misread slides or dates. Verify anything that matters (deadlines, weightings, marking criteria).
- Not affiliated with Instructure or any university.
