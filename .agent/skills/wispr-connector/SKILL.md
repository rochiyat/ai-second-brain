---
name: Wispr Flow Connector
description: Interact directly with local Wispr Flow meetings, AI summaries, notes, transcripts, and voice dictation history without requiring cloud API keys.
---

# Wispr Flow Connector Skill

Connects directly to the user's local Wispr Flow database and transcript files on Windows (`%APPDATA%\Wispr Flow`).
Zero external dependencies, completely offline, instant response.

## Capabilities

1. **List Meetings**: View recently recorded Wispr Flow meetings with IDs, participants, duration, and web links.
2. **Get Meeting Details**: Fetch the full AI summary, action items, decisions, and notes for any meeting by ID, title, or share slug.
3. **Get Full Transcripts**: Read full speaker-labeled dialogue transcripts (`refined.ndjson`) with resolved speaker names.
4. **Search Meeting Notes**: Full-text search across meeting titles, summaries, and notes.
5. **Get Dictation History**: Read voice dictation logs and application targets.

## Usage (CLI Client)

```bash
# List recent meetings
python .agent/skills/wispr-connector/scripts/wispr_client.py list [--limit N] [--query KEYWORD]

# Get meeting summary & details
python .agent/skills/wispr-connector/scripts/wispr_client.py meeting "<MEETING_ID_OR_TITLE>"

# Get speaker-labeled transcript
python .agent/skills/wispr-connector/scripts/wispr_client.py transcript "<MEETING_ID_OR_TITLE>" [--max 500]

# Search notes and summaries
python .agent/skills/wispr-connector/scripts/wispr_client.py search "<QUERY>"

# View recent voice dictation history
python .agent/skills/wispr-connector/scripts/wispr_client.py dictations [--limit N] [--app APP_NAME]
```

## Global MCP Integration

The MCP server is registered globally in `~/.gemini/config/mcp_config.json`:
- **Server Name**: `wispr-flow`
- **Script**: `C:\Users\ROCHIYAT\.gemini\antigravity-cli\wispr_mcp_server.py`
- **Exposed MCP Tools**:
  - `wispr_list_meetings`
  - `wispr_get_meeting`
  - `wispr_get_transcript`
  - `wispr_search_notes`
  - `wispr_get_dictation_history`
