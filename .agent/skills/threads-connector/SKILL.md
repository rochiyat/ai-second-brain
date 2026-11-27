---
name: Threads Connector (Option B)
description: Interact with Meta Threads (threads.net) via local Chrome browser automation (Playwright). No developer account or API token needed.
---

# Threads Connector Skill (Option B)

Manage publishing threads and monitoring interactions on `threads.net` using local persistent Chrome browser profiles.

## Multi-Account Support

You can switch between multiple accounts (such as `@lingkarayah.id` and `@rochiyat`) using the `--account` parameter (default: `lingkarayah`):
- Default profile: `.agent/skills/threads-connector/browser_profile/` (`lingkarayah`)
- Additional profiles: `.agent/skills/threads-connector/browser_profile_<account>/` (e.g. `browser_profile_rochiyat/`)

## Commands

### 1. `login`
Opens a Chrome browser window to login once for the specified account:
```bash
# Default (lingkarayah)
.venv\Scripts\python.exe .agent/skills/threads-connector/threads_manager.py login

# Akun Rochiyat
.venv\Scripts\python.exe .agent/skills/threads-connector/threads_manager.py login --account rochiyat
```

### 2. `status`
Checks if the specified account profile is currently logged in:
```bash
# Default (lingkarayah)
.venv\Scripts\python.exe .agent/skills/threads-connector/threads_manager.py status

# Akun Rochiyat
.venv\Scripts\python.exe .agent/skills/threads-connector/threads_manager.py status --account rochiyat
```

### 3. `post`
Publishes a single post to Threads:
```bash
# Default account
.venv\Scripts\python.exe .agent/skills/threads-connector/threads_manager.py post --text "Isi postingan..."

# Akun Rochiyat
.venv\Scripts\python.exe .agent/skills/threads-connector/threads_manager.py post --account rochiyat --text "Isi postingan..."
```

### 4. `post-thread`
Publishes a multi-part connected thread:
```bash
.venv\Scripts\python.exe .agent/skills/threads-connector/threads_manager.py post-thread --account rochiyat --file path/to/thread.json
```
