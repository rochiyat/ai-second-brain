#!/usr/bin/env python3
"""
Lingkar Ayah Article Sync
Fetches parenting articles from the WhatsApp Lingkar Ayah Indonesia Channel,
checks for duplicates on WordPress (lingkarayah.id), and posts new articles.

Usage:
    python sync_articles.py [--limit 10|20|all] [--dry-run] [--status publish|draft]
"""

import os
import sys
import json
import re
import html
import argparse
import subprocess
import urllib.request
import urllib.error

# Ensure UTF-8 output on Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Default Paths & Configuration
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(SCRIPT_DIR)
SKILLS_DIR = os.path.dirname(SKILL_DIR)
WP_CONNECTOR_DIR = os.path.join(SKILLS_DIR, "wordpress-connector")
TOKEN_ENV_PATH = os.path.join(WP_CONNECTOR_DIR, "token.env")
WHATSAPP_MCP_DIR = r"C:\Users\ROCHIYAT\whatsapp-mcp-v2"
WHATSAPP_MCP_EXE = os.path.join(WHATSAPP_MCP_DIR, "whatsapp-mcp.exe")

CHANNEL_JID = "120363356311008400@newsletter" # Lingkar Ayah Indonesia Channel JID
DEFAULT_CATEGORY_ID = 1 # Artikel

def load_wp_config():
    config = {
        "WP_URL": os.environ.get("WP_URL"),
        "WP_USER": os.environ.get("WP_USER"),
        "WP_APP_PASS": os.environ.get("WP_APP_PASS")
    }
    if os.path.exists(TOKEN_ENV_PATH):
        with open(TOKEN_ENV_PATH, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    config[k.strip()] = v.strip().strip("'\"")
    if not config["WP_URL"] or not config["WP_USER"] or not config["WP_APP_PASS"]:
        print(f"[ERROR] Missing config in {TOKEN_ENV_PATH} or environment variables.", file=sys.stderr)
        sys.exit(1)
    config["WP_URL"] = config["WP_URL"].rstrip("/")
    return config

def make_wp_request(endpoint, method="GET", data=None):
    config = load_wp_config()
    url = f"{config['WP_URL']}/wp-json/wp/v2/{endpoint.lstrip('/')}"
    
    import base64
    user = config["WP_USER"]
    password = config["WP_APP_PASS"]
    auth_str = f"{user}:{password}"
    b64_auth = base64.b64encode(auth_str.encode("utf-8")).decode("utf-8")
    
    headers = {
        "Authorization": f"Basic {b64_auth}",
        "User-Agent": "Mozilla/5.0 lingkar-ayah-article-sync/1.0",
        "Accept": "application/json",
        "Content-Type": "application/json"
    }
    
    body = None
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    import ssl
    ctx = ssl.create_default_context()
    
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=30) as resp:
            resp_data = resp.read().decode("utf-8")
            if resp_data:
                return json.loads(resp_data)
            return {"status": resp.status}
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8")
        try:
            return json.loads(err_body)
        except Exception:
            return {"error": e.code, "details": err_body}
    except Exception as e:
        return {"error": str(e)}

def normalize_title(t):
    """Normalize article title for loose matching."""
    if not t:
        return ""
    t = html.unescape(t)
    t = re.sub(r'[\u2010-\u2015\u2212]', '-', t)  # normalize hyphens/dashes
    t = re.sub(r'[\u2018\u2019]', "'", t)          # normalize curly single quotes
    t = re.sub(r'[\u201c\u201d]', '"', t)          # normalize curly double quotes
    t = re.sub(r'\s+', ' ', t).strip().lower()
    return t

def fetch_existing_wp_posts():
    """Fetch all published and draft posts from WordPress with pagination."""
    print("→ Fetching existing posts from lingkarayah.id...")
    page = 1
    post_map = {}
    total_fetched = 0

    while True:
        posts = make_wp_request(f"posts?per_page=100&page={page}&status=any")
        if not isinstance(posts, list) or len(posts) == 0:
            break
        total_fetched += len(posts)
        for p in posts:
            raw_title = p.get("title", {}).get("rendered", "")
            norm_title = normalize_title(raw_title)
            if norm_title:
                post_map[norm_title] = p
        if len(posts) < 100:
            break
        page += 1

    print(f"✓ Found {total_fetched} existing articles on WordPress ({len(post_map)} unique titles).")
    return post_map

def fetch_channel_raw_messages(limit_count=25):
    """Call whatsapp-mcp.exe to fetch newsletter messages."""
    print(f"→ Fetching messages from WhatsApp Channel (limit: {limit_count})...")
    if not os.path.exists(WHATSAPP_MCP_EXE):
        print(f"[ERROR] whatsapp-mcp.exe not found at {WHATSAPP_MCP_EXE}", file=sys.stderr)
        sys.exit(1)

    cmd = [WHATSAPP_MCP_EXE, "-channel-msgs", CHANNEL_JID, "-channel-limit", str(limit_count)]
    res = subprocess.run(
        cmd,
        cwd=WHATSAPP_MCP_DIR,
        capture_output=True,
        text=True,
        encoding="utf-8"
    )

    if res.returncode != 0:
        print(f"[ERROR] whatsapp-mcp failed: {res.stderr}", file=sys.stderr)
        sys.exit(1)

    # Split by message header lines
    lines = res.stdout.split("\n")
    messages = []
    current = []

    for line in lines:
        if line.startswith("[") and "Date:" in line and "ServerID:" in line:
            if current:
                messages.append("\n".join(current))
                current = []
        current.append(line)
    if current:
        messages.append("\n".join(current))

    print(f"✓ Retrieved {len(messages)} raw messages from channel.")
    return messages

def parse_article(raw_text):
    """
    Parse an article message from Lingkar Ayah channel.
    Returns (clean_title, series_name, html_content) or None if not an article.
    """
    # Check if message contains article markers
    if "Seri " not in raw_text and not re.search(r'\*[A-E]\.\s+', raw_text):
        return None

    # Strip message header (e.g. "[1] Date: 2026-...")
    clean_lines = []
    for line in raw_text.split("\n"):
        if line.startswith("[") and "Date:" in line and "ServerID:" in line:
            continue
        clean_lines.append(line)
    text = "\n".join(clean_lines).strip()

    # Extract Series info
    series_match = re.search(r'(Seri \d+\s*[-–]\s*[\d\w\s]+)', text)
    series_info = series_match.group(1).strip() if series_match else ""

    # Extract Title (between asterisks after Seri line)
    title_match = re.search(r'\*([^\*\n]+)\*', text)
    if not title_match:
        return None
    raw_title = title_match.group(1).strip()
    clean_title = raw_title.replace("*", "").strip()

    # Skip if title looks like an announcement header
    if clean_title.startswith("WEBINAR") or clean_title == "Lingkar Ayah Indonesia":
        return None

    # Remove series and title from body
    body_text = text
    if series_info:
        body_text = body_text.replace(series_info, "", 1)
    if title_match:
        body_text = body_text.replace(title_match.group(0), "", 1)
    body_text = body_text.strip()

    # Remove footer donation / website notes
    footer_keywords = [
        "Donasi untuk Lingkar Ayah Indonesia",
        "Bank Syariah Indonesia",
        "lingkarayah.id",
        "----------------------------------------------------------------"
    ]
    body_lines = body_text.split("\n")
    filtered_body_lines = []
    for bl in body_lines:
        if any(fk in bl for fk in footer_keywords):
            continue
        filtered_body_lines.append(bl)
    body_text = "\n".join(filtered_body_lines).strip()

    # Extract closing quote if present: «...»
    quote_text = ""
    quote_match = re.search(r'«([^»]+)»', body_text)
    if quote_match:
        quote_text = quote_match.group(1).strip()
        body_text = body_text.replace(quote_match.group(0), "").strip()

    # Split paragraphs by double newline
    paragraphs = [p.strip() for p in body_text.split("\n\n") if p.strip()]
    if not paragraphs:
        return None

    html_parts = []

    # Add series note
    if series_info:
        html_parts.append(f'<!-- wp:paragraph -->\n<p class="wp-block-paragraph"><em>{series_info}</em></p>\n<!-- /wp:paragraph -->')

    for p in paragraphs:
        # Check if heading: e.g. *A. Judul* or *Penutup*
        if (p.startswith("*") and p.endswith("*") and len(p.split("\n")) == 1) or \
           (p.startswith("*") and ("A." in p or "B." in p or "C." in p or "D." in p or "E." in p or "Penutup" in p) and len(p.split("\n")) == 1):
            heading_title = p.replace("*", "").strip()
            html_parts.append(f'<!-- wp:heading -->\n<h2 class="wp-block-heading"><strong>{heading_title}</strong></h2>\n<!-- /wp:heading -->')
        else:
            # Format bold
            p_formatted = re.sub(r'\*([^\*\n]+)\*', r'<strong>\1</strong>', p)
            # Replace single newlines with <br>
            p_formatted = p_formatted.replace("\n", "<br>")
            html_parts.append(f'<!-- wp:paragraph -->\n<p class="wp-block-paragraph">{p_formatted}</p>\n<!-- /wp:paragraph -->')

    # Add quote block at end
    if quote_text:
        quote_formatted = quote_text.replace("\n", "<br>")
        html_parts.append(f'<!-- wp:quote -->\n<blockquote class="wp-block-quote is-layout-flow wp-block-quote-is-layout-flow">\n<p class="wp-block-paragraph">“{quote_formatted}”</p>\n</blockquote>\n<!-- /wp:quote -->')

    return clean_title, series_info, "\n\n".join(html_parts)

def sync_articles(limit_param="10", dry_run=False, post_status="publish", force_update=False):
    print("================================================================")
    print("           LINGKAR AYAH INDONESIA - ARTICLE SYNC                ")
    print("================================================================")
    print(f"Mode         : {'DRY RUN (Preview Only)' if dry_run else 'LIVE EXECUTION'}")
    print(f"Target Status: {post_status}")
    print(f"Limit Filter : {limit_param}")
    print(f"Force Update : {force_update}")
    print("----------------------------------------------------------------")

    # Determine numeric limit for channel fetch
    if limit_param == "all":
        fetch_count = 100
        article_limit = 9999
    elif limit_param == "20":
        fetch_count = 35
        article_limit = 20
    else:  # default 10
        fetch_count = 20
        article_limit = 10

    # 1. Fetch existing WordPress posts
    existing_posts = fetch_existing_wp_posts()

    # 2. Fetch WhatsApp messages
    raw_messages = fetch_channel_raw_messages(limit_count=fetch_count)

    # 3. Parse and filter articles
    parsed_articles = []
    for raw in raw_messages:
        res = parse_article(raw)
        if res:
            title, series, html_content = res
            parsed_articles.append({
                "title": title,
                "series": series,
                "html": html_content,
            })

    print(f"✓ Identified {len(parsed_articles)} valid articles from channel.")

    # Slice up to requested limit
    target_articles = parsed_articles[:article_limit]
    print(f"✓ Processing {len(target_articles)} articles (based on limit: {limit_param}).\n")

    summary = []
    posted_count = 0
    updated_count = 0
    uptodate_count = 0
    failed_count = 0

    for i, art in enumerate(target_articles, 1):
        title = art["title"]
        series = art["series"]
        norm_title = normalize_title(title)

        existing_post = existing_posts.get(norm_title)

        if existing_post:
            post_id = existing_post["id"]
            post_url = existing_post.get("link", "-")
            existing_content = existing_post.get("content", {}).get("rendered", "")

            # Check if existing content already contains the series line
            has_series_already = series and (series.lower() in existing_content.lower())

            if has_series_already and not force_update:
                print(f"[{i}/{len(target_articles)}] UP-TO-DATE: {series} - '{title}'")
                print(f"   ✓ Post ID {post_id} already has series header.")
                summary.append({
                    "series": series,
                    "title": title,
                    "action": "UP-TO-DATE",
                    "id": post_id,
                    "url": post_url,
                })
                uptodate_count += 1
                continue

            # Existing post is missing the series or force_update is requested
            action_desc = "FORCE UPDATE" if has_series_already else "UPDATE (Missing Series Header)"
            if dry_run:
                print(f"[{i}/{len(target_articles)}] WOULD UPDATE (Dry-Run): {series} - '{title}' [ID: {post_id}]")
                summary.append({
                    "series": series,
                    "title": title,
                    "action": f"WOULD {action_desc} (Dry-Run)",
                    "id": post_id,
                    "url": post_url,
                })
                updated_count += 1
            else:
                print(f"[{i}/{len(target_articles)}] UPDATING: {series} - '{title}' (ID: {post_id})...")
                payload = {
                    "content": art["html"],
                    "categories": [DEFAULT_CATEGORY_ID],
                }
                res = make_wp_request(f"posts/{post_id}", method="POST", data=payload)
                if isinstance(res, dict) and "id" in res:
                    print(f"   ✓ Updated! ID: {post_id} | URL: {post_url}")
                    summary.append({
                        "series": series,
                        "title": title,
                        "action": f"UPDATED ({action_desc})",
                        "id": post_id,
                        "url": post_url,
                    })
                    updated_count += 1
                else:
                    err_msg = res.get("message", str(res)) if isinstance(res, dict) else str(res)
                    print(f"   ✗ UPDATE FAILED: {err_msg}")
                    summary.append({
                        "series": series,
                        "title": title,
                        "action": "UPDATE FAILED",
                        "id": post_id,
                        "url": post_url,
                        "error": err_msg,
                    })
                    failed_count += 1

        else:
            # New article that doesn't exist on WordPress
            if dry_run:
                print(f"[{i}/{len(target_articles)}] WOULD POST NEW (Dry-Run): {series} - '{title}'")
                summary.append({
                    "series": series,
                    "title": title,
                    "action": "WOULD POST NEW (Dry-Run)",
                    "url": "-",
                })
                posted_count += 1
            else:
                print(f"[{i}/{len(target_articles)}] POSTING NEW: {series} - '{title}'...")
                payload = {
                    "title": title,
                    "content": art["html"],
                    "status": post_status,
                    "categories": [DEFAULT_CATEGORY_ID],
                }
                res = make_wp_request("posts", method="POST", data=payload)
                if isinstance(res, dict) and "id" in res:
                    new_id = res.get("id")
                    new_url = res.get("link")
                    print(f"   ✓ Published! ID: {new_id} | URL: {new_url}")
                    summary.append({
                        "series": series,
                        "title": title,
                        "action": f"PUBLISHED ({post_status.upper()})",
                        "id": new_id,
                        "url": new_url,
                    })
                    # Add to existing cache to avoid intra-run duplicates
                    existing_posts[norm_title] = res
                    posted_count += 1
                else:
                    err_msg = res.get("message", str(res)) if isinstance(res, dict) else str(res)
                    print(f"   ✗ PUBLISH FAILED: {err_msg}")
                    summary.append({
                        "series": series,
                        "title": title,
                        "action": "PUBLISH FAILED",
                        "url": "-",
                        "error": err_msg,
                    })
                    failed_count += 1

    print("\n================================================================")
    print("                       SUMMARY REPORT                           ")
    print("================================================================")
    print(f"Total Evaluated : {len(target_articles)}")
    print(f"New Published   : {posted_count}")
    print(f"Updated         : {updated_count}")
    print(f"Up-to-date      : {uptodate_count}")
    print(f"Failed          : {failed_count}")
    print("----------------------------------------------------------------")
    for item in summary:
        print(f"• [{item['action']}] {item['series']}: {item['title']}")
        if item.get("url") != "-":
            print(f"  URL: {item['url']}")
    print("================================================================")

    return summary


def main():
    parser = argparse.ArgumentParser(
        description="Sync WhatsApp Lingkar Ayah Channel articles to WordPress"
    )
    parser.add_argument(
        "--limit",
        choices=["10", "20", "all"],
        default="10",
        help="Number of articles to inspect from channel (default: 10)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview articles to be posted/updated without modifying WordPress",
    )
    parser.add_argument(
        "--status",
        choices=["publish", "draft"],
        default="publish",
        help="WordPress post status for new articles (default: publish)",
    )
    parser.add_argument(
        "--force-update",
        action="store_true",
        help="Force update existing articles even if series header is present",
    )

    args = parser.parse_args()
    sync_articles(
        limit_param=args.limit,
        dry_run=args.dry_run,
        post_status=args.status,
        force_update=args.force_update,
    )


if __name__ == "__main__":
    main()
