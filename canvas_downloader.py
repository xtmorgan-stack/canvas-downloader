#!/usr/bin/env python3
"""
Canvas File Downloader
Scans modules (pages, files), assignments tab, and external PDF links.
"""

import os
import re
import sys
import time
import urllib.parse
from pathlib import Path

try:
    import requests
except ImportError:
    sys.exit("Run:  pip3 install requests beautifulsoup4")

try:
    from bs4 import BeautifulSoup
except ImportError:
    sys.exit("Run:  pip3 install requests beautifulsoup4")

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / ".env")
except ImportError:
    sys.exit("Run:  pip3 install python-dotenv")

API_TOKEN = os.environ.get("CANVAS_API_TOKEN")
if not API_TOKEN:
    sys.exit(
        "✗ CANVAS_API_TOKEN not set. Create a .env file next to this script "
        "with:\n    CANVAS_API_TOKEN=your_token_here"
    )

CANVAS_URL = (os.environ.get("CANVAS_BASE_URL") or "").rstrip("/")
if not CANVAS_URL:
    sys.exit(
        "✗ CANVAS_BASE_URL not set. Add your university's Canvas address to .env, "
        "e.g.\n    CANVAS_BASE_URL=https://canvas.youruni.edu"
    )
BASE_URL = f"{CANVAS_URL}/api/v1"

# Where files are saved: "<root>/<YYYY Sem N>/<course>/<week>/".
# Point your Claude Cowork project at the course folders inside this root.
UNIVERSITY_ROOT = os.path.expanduser(os.environ.get("CANVAS_OUTPUT_DIR") or "~/Canvas")

ACCEPTED_EXTENSIONS = {
    ".pdf", ".pptx", ".ppt", ".key",
    ".docx", ".doc",
    ".xlsx", ".xls",
    ".zip",
    ".mp4", ".mov", ".m4a",
}

VIDEO_EXTENSIONS = {".mp4", ".mov", ".m4a"}

# Transcribe lecture recordings to .txt using local Whisper (free, runs on-device)
TRANSCRIBE_VIDEOS = True
WHISPER_MODEL = "base"  # tiny/base/small = faster, medium/large = more accurate
DELETE_VIDEO_AFTER_TRANSCRIBE = True  # keep only the transcript to save disk space

# Optional: restrict to one Canvas term (see README for how to find yours).
# Unset = every active course.
TARGET_TERM_ID = int(os.environ["CANVAS_TERM_ID"]) if os.environ.get("CANVAS_TERM_ID") else None

SKIP_COURSE_PATTERNS = [
    r"hub", r"portal", r"careers", r"employability",
    r"student life", r"maths in business", r"work integrated",
    r"BRC", r"business 2%",
]

# Domains to skip when downloading external PDFs
SKIP_EXTERNAL_DOMAINS = {
    "leganto", "exlibrisgroup", "youtube", "youtu.be",
    "vimeo", "zoom", "kaltura", "instructuremedia",
    "ed.com", "perusall", "turnitin", "gradescope",
}

DOWNLOAD_DELAY = 0.5


class CanvasClient:
    def __init__(self, token):
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {token}",
            "User-Agent": "CanvasDownloader/1.0",
        })

    def get(self, path, params=None):
        url = path if path.startswith("http") else BASE_URL + path
        r = self.session.get(url, params=params, timeout=30)
        r.raise_for_status()
        return r.json()

    def get_all(self, path, params=None):
        url = path if path.startswith("http") else BASE_URL + path
        results = []
        next_url = url
        while next_url:
            r = self.session.get(next_url, params=params, timeout=30)
            r.raise_for_status()
            data = r.json()
            if isinstance(data, list):
                results.extend(data)
            params = None
            link = r.headers.get("Link", "")
            match = re.search(r'<([^>]+)>;\s*rel="next"', link)
            next_url = match.group(1) if match else None
        return results

    def _try_download(self, url, dest_path, use_auth, extra_headers=None):
        """Single download attempt against one candidate URL."""
        headers = dict(extra_headers or {})
        if not use_auth:
            headers.setdefault("User-Agent", "Mozilla/5.0")
            r = requests.get(url, stream=True, timeout=30, headers=headers, allow_redirects=True)
        else:
            r = self.session.get(url, stream=True, timeout=60, headers=headers, allow_redirects=True)
        r.raise_for_status()
        content_type = r.headers.get("content-type", "")
        if "text/html" in content_type and not url.endswith(".pdf"):
            raise ValueError("got HTML instead of a file (likely locked/login page)")
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        with open(dest_path, "wb") as f:
            for chunk in r.iter_content(chunk_size=65536):
                f.write(chunk)
        if dest_path.stat().st_size < 500:
            dest_path.unlink()
            raise ValueError("downloaded file was suspiciously small (likely an error page)")
        return True

    def download_file(self, url, dest_path, use_auth=True, file_id=None, course_id=None, verifier=None):
        """Try the primary URL, then fall back through alternate Canvas download
        routes if it 404s or bounces to HTML — this happens when a file's default
        link is locked/stale even though the file itself is still accessible another way."""
        candidates = [(url, use_auth, {})]

        if file_id:
            base = f"{BASE_URL}/files/{file_id}/download?download_frd=1"
            if verifier:
                candidates.append((f"{base}&verifier={verifier}", True, {}))
            candidates.append((base, True, {}))
            if course_id:
                candidates.append(
                    (f"{BASE_URL}/courses/{course_id}/files/{file_id}/download?download_frd=1", True, {})
                )
            # Try the same file/download endpoint with no auth header at all —
            # some locked-course files are actually public and a Bearer token
            # on the request is what trips the 404.
            candidates.append((base, False, {"User-Agent": "Mozilla/5.0"}))
            # Try the public-facing course file page, which sometimes serves the
            # file inline even when the API download route is blocked.
            if course_id:
                candidates.append(
                    (f"{CANVAS_URL}/courses/{course_id}/files/{file_id}/download?download_frd=1",
                     True, {})
                )

        seen = set()
        last_err = None
        for cand_url, cand_auth, extra_headers in candidates:
            if cand_url in seen:
                continue
            seen.add(cand_url)
            try:
                if self._try_download(cand_url, dest_path, cand_auth, extra_headers):
                    return True
            except Exception as e:
                last_err = e
                continue
        print(f" [failed after {len(seen)} route(s) tried: {last_err}]")
        return False


def file_download_url(info, file_id):
    """Return a usable download URL, falling back to the API endpoint."""
    url = info.get("url", "")
    if url:
        return url
    return f"{BASE_URL}/files/{file_id}/download?download_frd=1"


def file_verifier(info):
    """Pull the 'verifier' query param out of the file's own url, if present,
    so alternate download routes can reuse it."""
    url = info.get("url", "")
    if not url:
        return None
    qs = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    v = qs.get("verifier")
    return v[0] if v else None


def file_lock_reason(info):
    """Return a human-readable reason a file is locked/restricted, based on the
    Canvas file metadata fields, or None if the file doesn't appear locked."""
    if not info:
        return None
    if info.get("locked_for_user"):
        return info.get("lock_explanation") or "locked_for_user=True (no explanation given by Canvas)"
    if info.get("locked"):
        return "file is marked locked by the instructor"
    lock_at = info.get("lock_at")
    unlock_at = info.get("unlock_at")
    if lock_at or unlock_at:
        return f"file has a lock window (unlock_at={unlock_at}, lock_at={lock_at})"
    return None


def transcribe_video(video_path):
    """Transcribe a video/audio file to a .txt file using local Whisper. Returns True on success."""
    import subprocess
    txt_path = video_path.with_suffix(".txt")
    if txt_path.exists():
        return True
    try:
        result = subprocess.run(
            ["whisper", str(video_path), "--model", WHISPER_MODEL,
             "--output_format", "txt", "--output_dir", str(video_path.parent),
             "--fp16", "False"],
            capture_output=True, text=True, timeout=1800
        )
        if result.returncode != 0:
            print(f"      [whisper failed: {result.stderr[-300:]}]")
            return False
        generated = video_path.parent / (video_path.stem + ".txt")
        if generated.exists():
            return True
        return False
    except FileNotFoundError:
        print("      [whisper not installed — run: pip3 install openai-whisper]")
        return False
    except Exception as e:
        print(f"      [transcribe error: {e}]")
        return False


def warn(msg):
    print(f"    ⚠ {msg}", file=sys.stderr)


def sanitize(name):
    name = re.sub(r'[<>:"/\\|?*]', '_', name)
    name = re.sub(r'\s+', ' ', name).strip()
    return name[:80]


def should_skip_external(url):
    domain = urllib.parse.urlparse(url).netloc.lower()
    return any(s in domain for s in SKIP_EXTERNAL_DOMAINS)


def extract_week_folder(module_name):
    m = re.search(r'\bw(\d+)\b', module_name, re.IGNORECASE)
    if m and not re.search(r'week', module_name, re.IGNORECASE):
        num = m.group(1).zfill(2)
        rest = re.sub(r'\bw\d+\s*[:\-]?\s*', '', module_name, flags=re.IGNORECASE).strip()
        return f"Week {num} - {sanitize(rest)}" if rest else f"Week {num}"
    m = re.search(r'week\s*(\d+)', module_name, re.IGNORECASE)
    if m:
        num = m.group(1).zfill(2)
        rest = re.sub(r'week\s*\d+\s*[:\-]?\s*', '', module_name, flags=re.IGNORECASE).strip()
        return f"Week {num} - {sanitize(rest)}" if rest else f"Week {num}"
    m = re.search(r'sess(?:ion)?\s*(\d+)', module_name, re.IGNORECASE)
    if m:
        num = m.group(1).zfill(2)
        rest = re.sub(r'sess(?:ion)?\s*\d+\s*[:\-]?\s*', '', module_name, flags=re.IGNORECASE).strip()
        return f"Week {num} - {sanitize(rest)}" if rest else f"Week {num}"
    m = re.search(r'topic\s*(\d+)', module_name, re.IGNORECASE)
    if m:
        num = m.group(1).zfill(2)
        rest = re.sub(r'topic\s*\d+\s*[:\-]?\s*', '', module_name, flags=re.IGNORECASE).strip()
        return f"Topic {num} - {sanitize(rest)}" if rest else f"Topic {num}"
    m = re.search(r'module\s*(\d+)', module_name, re.IGNORECASE)
    if m:
        num = m.group(1).zfill(2)
        rest = re.sub(r'module\s*\d+\s*[:\-]?\s*', '', module_name, flags=re.IGNORECASE).strip()
        return f"Module {num} - {sanitize(rest)}" if rest else f"Module {num}"
    lower = module_name.lower()
    if any(k in lower for k in ["about", "overview", "welcome", "unit info", "information", "quick links", "introduction"]):
        return "Unit Info"
    if "assessment" in lower or "assignment" in lower:
        return "Assessments"
    if "resource" in lower:
        return "Resources"
    if "template" in lower:
        return None
    return sanitize(module_name)[:50]


def course_folder_name(course):
    code = re.sub(r'\s*\(.*?\)', '', course["course_code"]).strip()
    name = re.sub(r'\s*\(.*?\)', '', course["name"]).strip()
    name = re.sub(r'^' + re.escape(code) + r'\s+', '', name).strip()
    return sanitize(f"{code} - {name}")


def term_folder_name(course):
    """Normalize whatever Canvas calls the term into 'YYYY Sem N' / 'YYYY Intensive Month' /
    'YYYY PASS' / 'YYYY Sem N Exchange', so every term gets a consistent folder name."""
    code = (course.get("course_code") or "")
    name = (course.get("name") or "")
    term = course.get("term") or {}
    term_name = term.get("name") or ""
    start = course.get("start_at") or term.get("start_at") or ""
    year = start[:4] if start[:4].isdigit() else "Unknown Year"

    combined = f"{code} {name}".upper()
    if "PASS" in combined:
        label = "PASS"
    else:
        m = re.search(r'sem(?:ester)?\s*(\d)', term_name, re.IGNORECASE)
        if m:
            label = f"Sem {m.group(1)}"
        else:
            m = re.search(r'intensive\s*([a-zA-Z]+)', term_name, re.IGNORECASE)
            if m:
                label = f"Intensive {m.group(1).capitalize()}"
            elif term_name and term_name.strip().lower() != "default term":
                label = sanitize(term_name)
            else:
                label = "Other"
        if "exchange" in term_name.lower():
            label += " Exchange"
    return f"{year} {label}"


def should_skip_course(course):
    combined = (course.get("name", "") + " " + course.get("course_code", "")).lower()
    return any(re.search(p, combined, re.IGNORECASE) for p in SKIP_COURSE_PATTERNS)


def extract_file_links_from_html(html, client, course_id):
    """Extract Canvas-hosted files AND external PDFs from HTML body."""
    soup = BeautifulSoup(html, "html.parser")
    found = []
    seen_ids = set()
    seen_urls = set()

    # 1. Canvas files via data-api-endpoint attribute (most reliable)
    for el in soup.find_all(attrs={"data-api-endpoint": True}):
        endpoint = el.get("data-api-endpoint", "")
        file_match = re.search(r'/files/(\d+)', endpoint)
        if file_match:
            file_id = file_match.group(1)
            if file_id in seen_ids:
                continue
            seen_ids.add(file_id)
            try:
                info = client.get(f"/files/{file_id}")
                ext = Path(info.get("filename", "")).suffix.lower()
                if ext in ACCEPTED_EXTENSIONS:
                    found.append({
                        "url": file_download_url(info, file_id),
                        "filename": sanitize(info.get("display_name") or info.get("filename", f"file_{file_id}")),
                        "external": False,
                        "file_id": file_id,
                        "course_id": course_id,
                        "verifier": file_verifier(info),
                        "lock_reason": file_lock_reason(info),
                    })
            except Exception as e:
                warn(f"could not read file {file_id}: {e}")

    # 2. Canvas files via href links
    for a in soup.find_all("a", href=True):
        href = a["href"]
        file_match = re.search(r'/files/(\d+)', href)
        if file_match:
            file_id = file_match.group(1)
            if file_id in seen_ids:
                continue
            seen_ids.add(file_id)
            try:
                info = client.get(f"/files/{file_id}")
                ext = Path(info.get("filename", "")).suffix.lower()
                if ext in ACCEPTED_EXTENSIONS:
                    found.append({
                        "url": file_download_url(info, file_id),
                        "filename": sanitize(info.get("display_name") or info.get("filename", f"file_{file_id}")),
                        "external": False,
                        "file_id": file_id,
                        "course_id": course_id,
                        "verifier": file_verifier(info),
                        "lock_reason": file_lock_reason(info),
                    })
            except Exception as e:
                warn(f"could not read file {file_id}: {e}")
            continue

        # 3. External direct PDF/file links
        parsed = urllib.parse.urlparse(href)
        ext = Path(parsed.path).suffix.lower()
        if ext in ACCEPTED_EXTENSIONS and href.startswith("http"):
            if href not in seen_urls and not should_skip_external(href):
                seen_urls.add(href)
                # Use title attribute or last path segment as filename
                title = a.get("title", "")
                if title and Path(title).suffix.lower() in ACCEPTED_EXTENSIONS:
                    filename = sanitize(title)
                else:
                    filename = sanitize(Path(parsed.path).name or "file")
                if not filename.lower().endswith(ext):
                    filename += ext
                found.append({
                    "url": href,
                    "filename": filename,
                    "external": True,
                })

    # 4. iframes
    for iframe in soup.find_all("iframe", src=True):
        src = iframe["src"]
        file_match = re.search(r'/files/(\d+)', src)
        if file_match:
            file_id = file_match.group(1)
            if file_id in seen_ids:
                continue
            seen_ids.add(file_id)
            try:
                info = client.get(f"/files/{file_id}")
                ext = Path(info.get("filename", "")).suffix.lower()
                if ext in ACCEPTED_EXTENSIONS:
                    found.append({
                        "url": file_download_url(info, file_id),
                        "filename": sanitize(info.get("display_name") or info.get("filename", f"file_{file_id}")),
                        "external": False,
                        "file_id": file_id,
                        "course_id": course_id,
                        "verifier": file_verifier(info),
                        "lock_reason": file_lock_reason(info),
                    })
            except Exception as e:
                warn(f"could not read file {file_id}: {e}")

    return found


def download_files(client, file_list, dest_dir, stats):
    seen = set()
    unique = []
    for f in file_list:
        key = f["filename"].lower()
        if key not in seen:
            seen.add(key)
            unique.append(f)
    if not unique:
        return
    print(f"\n  📂 {dest_dir.name} ({len(unique)} file(s))")
    for file_info in unique:
        dest_path = dest_dir / file_info["filename"]
        is_video = dest_path.suffix.lower() in VIDEO_EXTENSIONS
        transcript_path = dest_path.with_suffix(".txt")

        if is_video and TRANSCRIBE_VIDEOS and transcript_path.exists():
            print(f"    ↩ Skip (transcribed): {file_info['filename']}")
            stats["skip"] += 1
            continue
        if dest_path.exists() and not (is_video and TRANSCRIBE_VIDEOS):
            print(f"    ↩ Skip (exists): {file_info['filename']}")
            stats["skip"] += 1
            continue

        # Surface *why* a file is locked before even attempting the download,
        # so a 403 isn't a mystery — this comes straight from Canvas's own
        # locked_for_user / lock_explanation / lock_at / unlock_at fields.
        lock_reason = file_info.get("lock_reason")
        if lock_reason:
            print(f"    🔒 {file_info['filename']} — locked: {lock_reason}")

        label = "[ext] " if file_info.get("external") else ""
        print(f"    ↓ {label}{file_info['filename']}", end="", flush=True)
        use_auth = not file_info.get("external", False)
        if client.download_file(
            file_info["url"], dest_path, use_auth=use_auth,
            file_id=file_info.get("file_id"),
            course_id=file_info.get("course_id"),
            verifier=file_info.get("verifier"),
        ):
            size_kb = dest_path.stat().st_size // 1024
            print(f" ({size_kb} KB) ✓")
            stats["done"] += 1

            if is_video and TRANSCRIBE_VIDEOS:
                print(f"      🎙 Transcribing...", end="", flush=True)
                if transcribe_video(dest_path):
                    print(" ✓")
                    if DELETE_VIDEO_AFTER_TRANSCRIBE:
                        dest_path.unlink()
                else:
                    print(" ✗ (video kept)")
        else:
            print(f" ✗ skipped")
            stats["fail"] += 1
        time.sleep(DOWNLOAD_DELAY)


def scan_and_download(client):
    print("\n🎓 Canvas File Downloader")
    print("=" * 50)
    try:
        me = client.get("/users/self")
        print(f"✓ Connected as: {me['name']}")
    except Exception as e:
        sys.exit(f"✗ Authentication failed: {e}")

    print("\nFetching courses...")
    all_courses = client.get_all(
        "/courses",
        params={"enrollment_state": "active", "per_page": 50, "include[]": "term"}
    )
    courses = [
        c for c in all_courses
        if (TARGET_TERM_ID is None or c.get("enrollment_term_id") == TARGET_TERM_ID)
        and not should_skip_course(c)
    ]
    if not courses:
        sys.exit("No matching courses found.")

    # Name the output folder from the real term (e.g. "2026 Sem 2").
        output_dir = Path(UNIVERSITY_ROOT) / term_folder_name(courses[0])

    print(f"\nFound {len(courses)} course(s) — saving to: {output_dir}")
    for c in courses:
        print(f"  • {c['name']}")

    stats = {"done": 0, "skip": 0, "fail": 0}

    for course in courses:
        course_id = course["id"]
        folder = output_dir / course_folder_name(course)
        print(f"\n{'='*50}")
        print(f"📚 {course['name']}")
        print(f"   → {folder}")

        # ── MODULES ────────────────────────────────────
        try:
            modules = client.get_all(
                f"/courses/{course_id}/modules",
                params={"per_page": 100, "include[]": ["items", "content_details"]}
            )
        except Exception as e:
            print(f"  ✗ Could not fetch modules: {e}")
            modules = []

        for module in modules:
            module_week_folder = extract_week_folder(module["name"])
            items = module.get("items") or []
            if not items:
                try:
                    items = client.get_all(f"/courses/{course_id}/modules/{module['id']}/items")
                except Exception as e:
                    warn(f"could not list items for module '{module['name']}': {e}")
                    continue

            # Some units (e.g. a "Weekly Content" module) nest every week as a Page *inside* one
            # umbrella module (like "Weekly Content") instead of one module per
            # week. So resolve the destination per-item: prefer a week/session/
            # topic pattern found in the Page's own title, and only fall back
            # to the module-level folder when the item title doesn't match.
            files_by_folder = {}
            for item in items:
                item_type = item.get("type")
                item_folder = module_week_folder
                if item_type == "Page":
                    page_folder = extract_week_folder(item.get("title") or "")
                    if page_folder is not None:
                        item_folder = page_folder
                if item_folder is None:
                    continue

                if item_type == "File":
                    try:
                        info = client.get(item["url"])
                        file_id = str(info.get("id", ""))
                        ext = Path(info.get("filename", "")).suffix.lower()
                        if ext in ACCEPTED_EXTENSIONS:
                            files_by_folder.setdefault(item_folder, []).append({
                                "url": file_download_url(info, file_id),
                                "filename": sanitize(info.get("display_name") or info.get("filename", "file")),
                                "external": False,
                                "file_id": file_id,
                                "course_id": course_id,
                                "verifier": file_verifier(info),
                                "lock_reason": file_lock_reason(info),
                            })
                    except Exception as e:
                        warn(f"skipped file item '{item.get('title')}': {e}")
                elif item_type == "Page":
                    page_url = item.get("url")
                    if not page_url:
                        continue
                    try:
                        page = client.get(page_url)
                        body = page.get("body") or ""
                        if body:
                            found = extract_file_links_from_html(body, client, course_id)
                            if found:
                                files_by_folder.setdefault(item_folder, []).extend(found)
                    except Exception as e:
                        warn(f"skipped page '{item.get('title')}': {e}")

            for folder_name, files_this_folder in files_by_folder.items():
                download_files(client, files_this_folder, folder / folder_name, stats)

        # ── ASSIGNMENTS TAB ────────────────────────────
        print(f"\n  Scanning assignments...")
        assignments_dir = folder / "Assessments"
        try:
            assignments = client.get_all(f"/courses/{course_id}/assignments", params={"per_page": 50})
        except Exception as e:
            warn(f"could not fetch assignments: {e}")
            assignments = []

        assignment_files = []
        for asgn in assignments:
            body = asgn.get("description") or ""
            if body:
                assignment_files.extend(extract_file_links_from_html(body, client, course_id))

        download_files(client, assignment_files, assignments_dir, stats)

    print(f"\n{'='*50}")
    print(f"✅ Done!")
    print(f"   Downloaded : {stats['done']} file(s)")
    print(f"   Skipped    : {stats['skip']} (already existed)")
    print(f"   Failed     : {stats['fail']}")
    print(f"   Saved to   : {output_dir}")


if __name__ == "__main__":
    client = CanvasClient(API_TOKEN)
    scan_and_download(client)
