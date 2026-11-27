---
name: LinkedIn Connector
description: Interact with LinkedIn (linkedin.com) via local Chrome browser automation (Playwright). Supports profile login, status check, and feed posting.
---

# LinkedIn Connector Skill

Manage publishing updates and monitoring interactions on `linkedin.com` using local persistent Chrome browser profiles.

## Features

1. **Local Persistent Chrome Profile**:
   - Stores session cookies (`li_at`) and credentials locally in `browser_profile_<account>/`.
   - Supports 2FA and manual login once without exposing passwords in chat.
2. **Multi-Account Support**:
   - Default account: `rochiyat` (`https://www.linkedin.com/in/rochiyat/`).
   - Easily switch or add accounts with `--account <name>`.
3. **Feed Posting**:
   - Automated posting to personal or company feed via `--text "..."`.

---

## Commands & Usage

Run these commands using the project virtual environment `.venv\Scripts\python.exe`:

### 1. `login`
Opens a visible Chrome window to log in once:
```bash
# Akun Rochiyat (default)
.venv\Scripts\python.exe .agent/skills/linkedin-connector/linkedin_manager.py login

# Akun lain
.venv\Scripts\python.exe .agent/skills/linkedin-connector/linkedin_manager.py login --account <name>
```
- Enter your email and password.
- Complete 2FA or CAPTCHA verification if requested.
- Once you reach the LinkedIn feed, the script will automatically detect login and save the session.

### 2. `status`
Checks if the local profile is currently logged in:
```bash
# Akun Rochiyat (default)
.venv\Scripts\python.exe .agent/skills/linkedin-connector/linkedin_manager.py status

# Akun lain
.venv\Scripts\python.exe .agent/skills/linkedin-connector/linkedin_manager.py status --account <name>
```

### 3. `post`
Publishes an update post to your LinkedIn feed:
```bash
# Posting dengan preview jendela browser
.venv\Scripts\python.exe .agent/skills/linkedin-connector/linkedin_manager.py post --text "Halo LinkedIn! Senang bisa berbagi insight hari ini."

# Posting headless di background
.venv\Scripts\python.exe .agent/skills/linkedin-connector/linkedin_manager.py post --text "Update mingguan..." --headless
```
