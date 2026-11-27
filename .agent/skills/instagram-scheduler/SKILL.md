---
name: Instagram Scheduler
description: Connects to Instagram Web and schedules carousel posts (Chapter 1 and Chapter 2) from design folders at 06:15 AM daily into https://www.instagram.com/scheduled_content/. Uses local persistent Chrome profile for secure authentication.
---

# Instagram Scheduler Skill

Automates uploading and scheduling Instagram carousels directly from local folders (such as `D:\PROJECT\MYSELF\DESIGN\LAI`) to Instagram Web ([instagram.com/scheduled_content](https://www.instagram.com/scheduled_content/)) using local Playwright browser automation.

## Features

1. **Local Persistent Chrome Profile**:
   - Saves cookies and session locally in `browser_profile/`.
   - Supports 2FA and manual login once without risking account security.
2. **Carousel & Caption Auto-Detection**:
   - Automatically detects `chapter_1*` and `chapter_2*` slides.
   - Automatically parses `captions.md` for Chapter 1 and Chapter 2 copy.
3. **4:5 Aspect Ratio Enforcement**:
   - Automatically chooses Portrait 4:5 crop on Instagram Web.
4. **Daily 06:15 AM Scheduling**:
   - Computes successive dates starting from tomorrow (or a specified date) at **06:15 AM**.
   - Toggles Instagram's native *Schedule this post* under Advanced Settings.
5. **Scheduled Content Page Integration**:
   - All posts are scheduled natively on Instagram and viewable in [instagram.com/scheduled_content](https://www.instagram.com/scheduled_content/) as well as the mobile app's Scheduled Content section.

## Multi-Account Support

Supports multiple Instagram accounts (e.g. `@lingkarayah.id` and `@rochiyat`) via `--account <name>` (default: `lingkarayah`):
- Default profile: `.agent/skills/instagram-scheduler/browser_profile/` (`lingkarayah`)
- Profile per akun: `.agent/skills/instagram-scheduler/browser_profile_<account>/` (misal: `browser_profile_rochiyat/`)

---

## Commands & Usage

Run these commands using the project virtual environment `.venv\Scripts\python.exe`:

### 1. One-Time Login
Opens a visible Google Chrome window to log in to Instagram:
```bash
# Default (@lingkarayah.id)
.venv\Scripts\python.exe .agent/skills/instagram-scheduler/scripts/instagram_scheduler.py login

# Akun Rochiyat (@rochiyat)
.venv\Scripts\python.exe .agent/skills/instagram-scheduler/scripts/instagram_scheduler.py login --account rochiyat
```
- Enter your username and password.
- Complete 2FA if enabled.
- Click "Save info" when prompted.
- The script will automatically detect login and persist the session.

### 2. Check Login Status
Verify if the stored profile is currently logged in:
```bash
# Default (@lingkarayah.id)
.venv\Scripts\python.exe .agent/skills/instagram-scheduler/scripts/instagram_scheduler.py status

# Akun Rochiyat (@rochiyat)
.venv\Scripts\python.exe .agent/skills/instagram-scheduler/scripts/instagram_scheduler.py status --account rochiyat
```

### 3. Schedule a Single Carousel Folder
Schedule Chapter 1 and Chapter 2 for a specific folder:
```bash
# Preview first (Dry-Run)
.venv\Scripts\python.exe .agent/skills/instagram-scheduler/scripts/instagram_scheduler.py schedule-folder "D:\PROJECT\MYSELF\DESIGN\LAI\2026057 - 2026058" --dry-run

# Live Execution (Starts tomorrow at 06:15 AM)
.venv\Scripts\python.exe .agent/skills/instagram-scheduler/scripts/instagram_scheduler.py schedule-folder "D:\PROJECT\MYSELF\DESIGN\LAI\2026057 - 2026058"

# With specific start date
.venv\Scripts\python.exe .agent/skills/instagram-scheduler/scripts/instagram_scheduler.py schedule-folder "D:\PROJECT\MYSELF\DESIGN\LAI\2026057 - 2026058" --start-date 2026-09-20
```

### 4. Schedule All Folders in Batch
Queue all carousel folders in `D:\PROJECT\MYSELF\DESIGN\LAI` sequentially:
```bash
# Preview entire schedule
.venv\Scripts\python.exe .agent/skills/instagram-scheduler/scripts/instagram_scheduler.py schedule-all --dry-run

# Live schedule all folders
.venv\Scripts\python.exe .agent/skills/instagram-scheduler/scripts/instagram_scheduler.py schedule-all
```

### 5. View Scheduled Content
Opens the Instagram scheduled content page to view active scheduled posts:
```bash
.venv\Scripts\python.exe .agent/skills/instagram-scheduler/scripts/instagram_scheduler.py list
```
