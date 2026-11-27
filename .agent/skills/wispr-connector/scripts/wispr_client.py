#!/usr/bin/env python3
"""
CLI Client for Wispr Flow local database and transcripts.
Zero external dependencies.
"""

import sys
import os
import argparse
from pathlib import Path

# Force UTF-8 on Windows stdout/stderr
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Add tools to sys.path
root_dir = Path(__file__).resolve().parents[4]
tools_dir = root_dir / "tools"
sys.path.insert(0, str(tools_dir))

import wispr_mcp_server


def main():
    parser = argparse.ArgumentParser(description="Wispr Flow Local CLI Client")
    subparsers = parser.add_subparsers(dest="action", help="Action to perform")

    # list
    list_p = subparsers.add_parser("list", help="List recent meetings")
    list_p.add_argument("--limit", type=int, default=10, help="Max results")
    list_p.add_argument("--query", type=str, default="", help="Filter keyword")

    # meeting
    get_p = subparsers.add_parser("meeting", help="Get meeting details (summary, notes)")
    get_p.add_argument("id", type=str, help="Meeting UUID, shareSlug, or title keyword")

    # transcript
    trans_p = subparsers.add_parser("transcript", help="Get full transcript dialogue")
    trans_p.add_argument("id", type=str, help="Meeting UUID, shareSlug, or title keyword")
    trans_p.add_argument("--max", type=int, default=500, help="Max utterances")

    # search
    search_p = subparsers.add_parser("search", help="Search meeting notes and summaries")
    search_p.add_argument("query", type=str, help="Search query")
    search_p.add_argument("--limit", type=int, default=5, help="Max results")

    # dictations
    dict_p = subparsers.add_parser("dictations", help="Get recent voice dictation history")
    dict_p.add_argument("--limit", type=int, default=10, help="Max results")
    dict_p.add_argument("--app", type=str, default="", help="Filter by target app")

    args = parser.parse_args()

    if args.action == "list":
        print(wispr_mcp_server.tool_list_meetings({"limit": args.limit, "query": args.query}))
    elif args.action == "meeting":
        print(wispr_mcp_server.tool_get_meeting({"meeting_id": args.id}))
    elif args.action == "transcript":
        print(wispr_mcp_server.tool_get_transcript({"meeting_id": args.id, "max_utterances": args.max}))
    elif args.action == "search":
        print(wispr_mcp_server.tool_search_notes({"query": args.query, "limit": args.limit}))
    elif args.action == "dictations":
        print(wispr_mcp_server.tool_get_dictation_history({"limit": args.limit, "app": args.app}))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
