#!/usr/bin/env python3
"""
Local Wispr Flow MCP Server for Gemini / Antigravity.
Zero external dependencies - uses standard library only.
Reads directly from local Wispr Flow database and transcript files.
"""

import sys
import os
import json
import sqlite3
import datetime
from pathlib import Path

# Paths
WISPR_DIR = Path(os.environ.get("APPDATA", "")) / "Wispr Flow"
DB_PATH = WISPR_DIR / "flow.sqlite"
MEETINGS_DIR = WISPR_DIR / "meetings"


def get_db_connection():
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Wispr Flow database not found at {DB_PATH}")
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def format_timestamp_wib(iso_or_millis):
    if not iso_or_millis:
        return "-"
    try:
        if isinstance(iso_or_millis, (int, float)):
            dt = datetime.datetime.fromtimestamp(iso_or_millis / 1000.0, tz=datetime.timezone.utc)
        elif isinstance(iso_or_millis, str):
            cleaned = iso_or_millis.split("+")[0].strip()
            dt = datetime.datetime.fromisoformat(cleaned).replace(tzinfo=datetime.timezone.utc)
        else:
            return str(iso_or_millis)
        # Convert to UTC+7 (WIB)
        wib = dt.astimezone(datetime.timezone(datetime.timedelta(hours=7)))
        return wib.strftime("%Y-%m-%d %H:%M WIB")
    except Exception:
        return str(iso_or_millis)


def resolve_speaker_names(speaker_map_raw):
    """
    Parses speakerMap JSON and builds a mapping from speaker_id -> human name.
    """
    mapping = {}
    if not speaker_map_raw:
        return mapping
    try:
        data = json.loads(speaker_map_raw) if isinstance(speaker_map_raw, str) else speaker_map_raw
        people = data.get("people", {})
        assignments = data.get("assignments", {})
        for spk_id, assign in assignments.items():
            person_id = (
                assign.get("consensus")
                or assign.get("user")
                or assign.get("dom")
                or assign.get("llm")
            )
            if person_id and person_id in people:
                name = people[person_id].get("name")
                if name:
                    mapping[str(spk_id)] = name
    except Exception:
        pass
    return mapping


def find_meeting_row(cursor, identifier):
    """
    Finds a meeting by exact UUID, exact shareSlug, or partial title match.
    """
    # 1. Exact id
    cursor.execute("SELECT * FROM Meetings WHERE id = ? LIMIT 1;", (identifier,))
    row = cursor.fetchone()
    if row:
        return row

    # 2. Exact shareSlug
    cursor.execute("SELECT * FROM Meetings WHERE shareSlug = ? LIMIT 1;", (identifier,))
    row = cursor.fetchone()
    if row:
        return row

    # 3. Case-insensitive title match
    cursor.execute("SELECT * FROM Meetings WHERE title LIKE ? ORDER BY createdAt DESC LIMIT 1;", (f"%{identifier}%",))
    return cursor.fetchone()


# --- Tool Implementations ---

def tool_list_meetings(arguments):
    limit = int(arguments.get("limit", 10))
    limit = max(1, min(limit, 50))
    query = arguments.get("query", "").strip()

    conn = get_db_connection()
    cursor = conn.cursor()

    if query:
        cursor.execute(
            """
            SELECT id, title, createdAt, endedAt, participantNames, shareSlug,
                   length(notes) as notes_len, length(summary) as summary_len
            FROM Meetings
            WHERE (isDeleted IS NULL OR isDeleted = 0)
              AND title IS NOT NULL AND title != ''
              AND (title LIKE ? OR participantNames LIKE ?)
            ORDER BY createdAt DESC
            LIMIT ?;
            """,
            (f"%{query}%", f"%{query}%", limit)
        )
    else:
        cursor.execute(
            """
            SELECT id, title, createdAt, endedAt, participantNames, shareSlug,
                   length(notes) as notes_len, length(summary) as summary_len
            FROM Meetings
            WHERE (isDeleted IS NULL OR isDeleted = 0)
              AND title IS NOT NULL AND title != ''
            ORDER BY createdAt DESC
            LIMIT ?;
            """,
            (limit,)
        )

    rows = cursor.fetchall()
    conn.close()

    if not rows:
        return "Tidak ada meeting yang ditemukan di Wispr Flow."

    output = [f"### Daftar Meeting Wispr Flow (Total: {len(rows)})\n"]
    for r in rows:
        title = r["title"]
        m_id = r["id"]
        created = format_timestamp_wib(r["createdAt"])
        slug = r["shareSlug"]
        share_url = f"https://notes.wisprflow.ai/shared/{slug}" if slug else "-"

        participants_str = "-"
        if r["participantNames"]:
            try:
                parts = json.loads(r["participantNames"])
                if parts:
                    participants_str = ", ".join(parts)
            except Exception:
                participants_str = str(r["participantNames"])

        has_summary = "Ya" if (r["summary_len"] or 0) > 0 else "Tidak"
        has_notes = "Ya" if (r["notes_len"] or 0) > 0 else "Tidak"

        output.append(f"- **{title}**")
        output.append(f"  - **ID**: `{m_id}`")
        output.append(f"  - **Waktu**: {created}")
        output.append(f"  - **Peserta**: {participants_str}")
        output.append(f"  - **Summary**: {has_summary} | **Notes**: {has_notes}")
        if slug:
            output.append(f"  - **Link**: {share_url}")
        output.append("")

    return "\n".join(output)


def tool_get_meeting(arguments):
    meeting_id = arguments.get("meeting_id", "").strip()
    if not meeting_id:
        return "Parameter 'meeting_id' wajib diisi."

    conn = get_db_connection()
    cursor = conn.cursor()
    row = find_meeting_row(cursor, meeting_id)
    conn.close()

    if not row:
        return f"Meeting dengan ID/Slug/Judul '{meeting_id}' tidak ditemukan di Wispr Flow."

    title = row["title"]
    m_id = row["id"]
    created = format_timestamp_wib(row["createdAt"])
    slug = row["shareSlug"]
    share_url = f"https://notes.wisprflow.ai/shared/{slug}" if slug else "-"

    participants_str = "-"
    if row["participantNames"]:
        try:
            parts = json.loads(row["participantNames"])
            if parts:
                participants_str = ", ".join(parts)
        except Exception:
            participants_str = str(row["participantNames"])

    summary = row["summary"] or "*(Belum ada ringkasan)*"
    notes = row["notes"] or "*(Belum ada catatan)*"

    res = [
        f"# {title}",
        f"- **Meeting ID**: `{m_id}`",
        f"- **Tanggal/Waktu**: {created}",
        f"- **Peserta**: {participants_str}",
        f"- **Share URL**: {share_url}",
        "",
        "## AI Summary",
        summary.strip(),
        "",
        "## Meeting Notes",
        notes.strip()
    ]
    return "\n".join(res)


def tool_get_transcript(arguments):
    meeting_id = arguments.get("meeting_id", "").strip()
    if not meeting_id:
        return "Parameter 'meeting_id' wajib diisi."

    conn = get_db_connection()
    cursor = conn.cursor()
    row = find_meeting_row(cursor, meeting_id)

    if not row:
        conn.close()
        return f"Meeting '{meeting_id}' tidak ditemukan di database Wispr Flow."

    actual_id = row["id"]
    title = row["title"]
    speaker_map = resolve_speaker_names(row["speakerMap"])
    conn.close()

    m_dir = MEETINGS_DIR / actual_id
    refined_path = m_dir / "refined.ndjson"
    live_path = m_dir / "live.ndjson"

    transcript_file = None
    transcript_type = "Refined"
    if refined_path.exists():
        transcript_file = refined_path
    elif live_path.exists():
        transcript_file = live_path
        transcript_type = "Live (Raw)"
    else:
        return f"File transkrip tidak ditemukan untuk meeting '{title}' (ID: `{actual_id}`)."

    max_lines = int(arguments.get("max_utterances", 500))
    speaker_labels = arguments.get("speaker_labels", True)

    lines = []
    with open(transcript_file, "r", encoding="utf-8", errors="replace") as f:
        for i, line in enumerate(f):
            if i >= max_lines:
                lines.append(f"\n*(Transkrip dipotong pada {max_lines} ujaran...)*")
                break
            line = line.strip()
            if not line:
                continue
            try:
                item = json.loads(line)
                ts = item.get("timestamp", "")
                text = item.get("text", "").strip()
                spk_info = item.get("speaker", {})
                spk_id = str(spk_info.get("id", ""))

                name = speaker_map.get(spk_id) or (f"Speaker {spk_id}" if spk_id else "Speaker")

                if speaker_labels:
                    lines.append(f"[{ts}] **{name}**: {text}")
                else:
                    lines.append(f"[{ts}] {text}")
            except Exception:
                continue

    header = f"### Transkrip Meeting: {title} ({transcript_type})\n**Total Baris**: {len(lines)}\n"
    return header + "\n".join(lines)


def tool_search_notes(arguments):
    query = arguments.get("query", "").strip()
    if not query:
        return "Parameter 'query' wajib diisi."

    limit = int(arguments.get("limit", 5))
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT id, title, createdAt, summary, notes, shareSlug
        FROM Meetings
        WHERE (isDeleted IS NULL OR isDeleted = 0)
          AND (title LIKE ? OR summary LIKE ? OR notes LIKE ?)
        ORDER BY createdAt DESC
        LIMIT ?;
        """,
        (f"%{query}%", f"%{query}%", f"%{query}%", limit)
    )

    rows = cursor.fetchall()
    conn.close()

    if not rows:
        return f"Tidak ditemukan catatan atau ringkasan yang cocok dengan kata kunci: '{query}'."

    output = [f"### Hasil Pencarian Wispr Flow untuk '{query}' ({len(rows)} ditemukan):\n"]
    for r in rows:
        title = r["title"]
        m_id = r["id"]
        created = format_timestamp_wib(r["createdAt"])
        summary = r["summary"] or ""
        notes = r["notes"] or ""

        content = f"{summary}\n{notes}"
        snippet = ""
        idx = content.lower().find(query.lower())
        if idx != -1:
            start = max(0, idx - 80)
            end = min(len(content), idx + 200)
            snippet = ("..." if start > 0 else "") + content[start:end].replace("\n", " ") + ("..." if end < len(content) else "")
        else:
            snippet = summary[:200].replace("\n", " ") + "..."

        output.append(f"- **{title}** (`{m_id}`) - *{created}*")
        output.append(f"  > {snippet}")
        output.append("")

    return "\n".join(output)


def tool_get_dictation_history(arguments):
    limit = int(arguments.get("limit", 10))
    limit = max(1, min(limit, 50))
    app_filter = arguments.get("app", "").strip()

    conn = get_db_connection()
    cursor = conn.cursor()

    if app_filter:
        cursor.execute(
            """
            SELECT formattedText, timestamp, app, duration, numWords
            FROM History
            WHERE app LIKE ? AND formattedText IS NOT NULL AND formattedText != ''
            ORDER BY timestamp DESC
            LIMIT ?;
            """,
            (f"%{app_filter}%", limit)
        )
    else:
        cursor.execute(
            """
            SELECT formattedText, timestamp, app, duration, numWords
            FROM History
            WHERE formattedText IS NOT NULL AND formattedText != ''
            ORDER BY timestamp DESC
            LIMIT ?;
            """,
            (limit,)
        )

    rows = cursor.fetchall()
    conn.close()

    if not rows:
        return "Tidak ada riwayat dikte yang ditemukan."

    output = [f"### Riwayat Dikte Wispr Flow ({len(rows)} item):\n"]
    for r in rows:
        text = r["formattedText"]
        app = r["app"] or "Unknown"
        ts = format_timestamp_wib(r["timestamp"])
        dur = f"{r['duration']:.1f}s" if r["duration"] else "-"
        words = r["numWords"] or "-"

        output.append(f"- **[{ts}] [{app}]** ({dur}, {words} kata)")
        output.append(f"  \"{text.strip()}\"")
        output.append("")

    return "\n".join(output)


TOOLS = [
    {
        "name": "wispr_list_meetings",
        "description": "List recorded meetings from Wispr Flow with IDs, titles, dates, participants, and links",
        "inputSchema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "description": "Max number of meetings to return (default: 10, max: 50)"
                },
                "query": {
                    "type": "string",
                    "description": "Optional search filter for meeting title or participant names"
                }
            }
        },
        "handler": tool_list_meetings
    },
    {
        "name": "wispr_get_meeting",
        "description": "Get detailed meeting notes and AI summary from Wispr Flow by meeting ID, shareSlug, or title",
        "inputSchema": {
            "type": "object",
            "properties": {
                "meeting_id": {
                    "type": "string",
                    "description": "Meeting UUID, shareSlug, or partial title"
                }
            },
            "required": ["meeting_id"]
        },
        "handler": tool_get_meeting
    },
    {
        "name": "wispr_get_transcript",
        "description": "Get full speaker-labeled transcript dialogue for a Wispr Flow meeting",
        "inputSchema": {
            "type": "object",
            "properties": {
                "meeting_id": {
                    "type": "string",
                    "description": "Meeting UUID, shareSlug, or partial title"
                },
                "speaker_labels": {
                    "type": "boolean",
                    "description": "Whether to label utterances with resolved speaker names (default: true)"
                },
                "max_utterances": {
                    "type": "integer",
                    "description": "Max number of dialogue utterances to retrieve (default: 500)"
                }
            },
            "required": ["meeting_id"]
        },
        "handler": tool_get_transcript
    },
    {
        "name": "wispr_search_notes",
        "description": "Search across all Wispr Flow meeting titles, summaries, and notes for keywords or topics",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Keyword or phrase to search"
                },
                "limit": {
                    "type": "integer",
                    "description": "Max number of matching results to return (default: 5)"
                }
            },
            "required": ["query"]
        },
        "handler": tool_search_notes
    },
    {
        "name": "wispr_get_dictation_history",
        "description": "Get recent voice dictation history from Wispr Flow",
        "inputSchema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "description": "Max number of items (default: 10)"
                },
                "app": {
                    "type": "string",
                    "description": "Filter by application name (e.g. 'Code', 'Slack', 'Chrome')"
                }
            }
        },
        "handler": tool_get_dictation_history
    }
]

TOOLS_BY_NAME = {t["name"]: t for t in TOOLS}


def send_response(response_dict):
    body = json.dumps(response_dict)
    sys.stdout.write(body + "\n")
    sys.stdout.flush()


def handle_request(req):
    req_id = req.get("id")
    method = req.get("method")
    params = req.get("params", {})

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {
                    "tools": {}
                },
                "serverInfo": {
                    "name": "wispr-flow",
                    "version": "1.0.0"
                }
            }
        }

    elif method == "notifications/initialized":
        return None

    elif method == "ping":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {}
        }

    elif method == "tools/list":
        tools_decl = [
            {
                "name": t["name"],
                "description": t["description"],
                "inputSchema": t["inputSchema"]
            }
            for t in TOOLS
        ]
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "tools": tools_decl
            }
        }

    elif method == "tools/call":
        tool_name = params.get("name")
        args = params.get("arguments", {})

        if tool_name not in TOOLS_BY_NAME:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": f"Error: Tool '{tool_name}' not found."
                        }
                    ],
                    "isError": True
                }
            }

        try:
            handler = TOOLS_BY_NAME[tool_name]["handler"]
            output_text = handler(args)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": str(output_text)
                        }
                    ],
                    "isError": False
                }
            }
        except Exception as e:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": f"Error executing {tool_name}: {str(e)}"
                        }
                    ],
                    "isError": True
                }
            }

    else:
        if req_id is not None:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {
                    "code": -32601,
                    "message": f"Method '{method}' not found"
                }
            }
        return None


def main():
    # Set stdin/stdout to utf-8
    if sys.platform == "win32":
        import io
        sys.stdin = io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8")
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            res = handle_request(req)
            if res:
                send_response(res)
        except Exception as e:
            sys.stderr.write(f"Error handling message: {e}\n")
            sys.stderr.flush()


if __name__ == "__main__":
    main()
