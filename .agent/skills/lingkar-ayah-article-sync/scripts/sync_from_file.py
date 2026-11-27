#!/usr/bin/env python3
"""
Lingkar Ayah Article Sync - From File Export
Parses articles from an exported WhatsApp chat file (Markdown/TXT)
and synchronizes them with lingkarayah.id WordPress website,
setting the publication date to match the series date.

Usage:
    python sync_from_file.py [--file PATH] [--dry-run] [--status publish|draft] [--force-update]
"""

import os
import sys
import json
import re
import html
import time
import argparse
import urllib.request
import urllib.error

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(SCRIPT_DIR)
SKILLS_DIR = os.path.dirname(SKILL_DIR)
WP_CONNECTOR_DIR = os.path.join(SKILLS_DIR, "wordpress-connector")
TOKEN_ENV_PATH = os.path.join(WP_CONNECTOR_DIR, "token.env")

DEFAULT_EXPORT_PATH = r"C:\Users\ROCHIYAT\Downloads\ARSIP ARTIKEL LAI\chat.md"
DEFAULT_CATEGORY_ID = 1  # Artikel

MONTH_MAP = {
    'januari': 1, 'februari': 2, 'maret': 3, 'april': 4,
    'mei': 5, 'juni': 6, 'juli': 7, 'agustus': 8,
    'september': 9, 'oktober': 10, 'november': 11, 'desember': 12,
    'january': 1, 'february': 2, 'march': 3, 'may': 5, 'june': 6,
    'july': 7, 'august': 8, 'october': 10, 'december': 12
}

def load_wp_config():
    config = {
        "WP_URL": os.environ.get("WP_URL"),
        "WP_USER": os.environ.get("WP_USER"),
        "WP_APP_PASS": os.environ.get("WP_APP_PASS"),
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

def make_wp_request(endpoint, method="GET", data=None, retries=3):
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
        "Content-Type": "application/json",
    }

    body = None
    if data is not None:
        body = json.dumps(data).encode("utf-8")

    import ssl
    ctx = ssl.create_default_context()

    for attempt in range(1, retries + 1):
        req = urllib.request.Request(url, data=body, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, context=ctx, timeout=30) as resp:
                resp_data = resp.read().decode("utf-8")
                if resp_data:
                    return json.loads(resp_data)
                return {"status": resp.status}
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8")
            try:
                err_json = json.loads(err_body)
                return err_json
            except Exception:
                return {"error": e.code, "details": err_body}
        except Exception as e:
            if attempt < retries:
                time.sleep(2 * attempt)
                continue
            return {"error": str(e)}
    return {"error": "Max retries reached"}

def parse_indonesian_date(date_str):
    date_str = date_str.strip()
    m = re.search(r'(\d{1,2})\s+([a-zA-Z]+)\s+(\d{4})', date_str)
    if not m:
        return None
    day = int(m.group(1))
    month_name = m.group(2).lower()
    year = int(m.group(3))
    month = MONTH_MAP.get(month_name)
    if not month:
        return None
    return f"{year:04d}-{month:02d}-{day:02d}T07:00:00"

def normalize_title(t):
    if not t:
        return ""
    t = html.unescape(t)
    t = re.sub(r'[\u2010-\u2015\u2212]', '-', t)
    t = re.sub(r'[\u2018\u2019]', "'", t)
    t = re.sub(r'[\u201c\u201d]', '"', t)
    t = re.sub(r'[^a-zA-Z0-9\s]', '', t)
    t = re.sub(r'\s+', ' ', t).strip().lower()
    return t

def fetch_existing_wp_posts():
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

def parse_articles_from_file(file_path):
    print(f"→ Parsing articles from: {file_path}...")
    if not os.path.exists(file_path):
        print(f"[ERROR] File not found: {file_path}", file=sys.stderr)
        sys.exit(1)

    with open(file_path, 'r', encoding='utf-8') as f:
        raw_text = f.read()

    # Split by WhatsApp message headers
    message_blocks = re.split(r'\n\[\d{1,2}:\d{2}\s+(?:AM|PM)\]\s+\*\*You:\*\*\s+(?:\[Forwarded\]\s*)?', raw_text)
    
    articles = []

    for idx, block in enumerate(message_blocks):
        block = block.strip()
        if not block:
            continue

        seri_match = re.search(r'Seri\s+(\d+)\s*(?:[-–—\n]\s*|\s+)(\d{1,2}\s+[a-zA-Z]+\s+\d{4})', block)
        if not seri_match:
            continue

        seri_num = int(seri_match.group(1))
        seri_date_str = seri_match.group(2).strip()
        iso_date = parse_indonesian_date(seri_date_str)
        full_seri = f"Seri {seri_num} – {seri_date_str}"

        content_after_seri = block[:seri_match.start()] + block[seri_match.end():]
        content_after_seri = content_after_seri.strip()

        lines = [l.strip() for l in content_after_seri.split('\n') if l.strip()]
        if not lines:
            continue

        raw_title_line = lines[0]
        clean_title = raw_title_line.strip('“"\'«”»*_# ')

        body_lines = content_after_seri.split('\n')
        body_start_idx = 0
        for i, bl in enumerate(body_lines):
            if raw_title_line in bl or clean_title in bl:
                body_start_idx = i + 1
                break
        body_text = '\n'.join(body_lines[body_start_idx:]).strip()

        footer_keywords = [
            "Donasi untuk Lingkar Ayah Indonesia",
            "Bank Syariah Indonesia",
            "lingkarayah.id",
            "Baca tulisan lainnya di lingkarayah.id",
            "----------------------------------------------------------------",
        ]
        cleaned_body_lines = []
        for bl in body_text.split('\n'):
            if any(kw in bl for kw in footer_keywords):
                continue
            cleaned_body_lines.append(bl)
        body_text = '\n'.join(cleaned_body_lines).strip()

        quote_text = ""
        qm1 = re.search(r'«([^»]+)»', body_text)
        if qm1:
            quote_text = qm1.group(1).strip()
            body_text = body_text.replace(qm1.group(0), '').strip()
        else:
            qm2 = re.search(r'(?:^|\n)>\s*“?([^”\n]+(?:”\s*[-–—]\s*[^\\n]+)?)', body_text)
            if qm2:
                quote_text = qm2.group(1).strip()
                body_text = body_text.replace(qm2.group(0), '').strip()
            else:
                qm3 = re.search(r'[“"«]([^”"»]+)[”"»]\s*[-–—]\s*Lingkar Ayah(?: Indonesia)?', body_text)
                if qm3:
                    quote_text = qm3.group(0).strip()
                    body_text = body_text.replace(qm3.group(0), '').strip()

        paragraphs = [p.strip() for p in body_text.split('\n\n') if p.strip()]
        html_parts = []

        html_parts.append(f'<!-- wp:paragraph -->\n<p class="wp-block-paragraph"><em>{full_seri}</em></p>\n<!-- /wp:paragraph -->')

        for p in paragraphs:
            if p in ['---', '***', '___']:
                continue

            is_heading = False
            heading_text = ""

            if (p.startswith("*") and p.endswith("*") and len(p.split("\n")) == 1) or \
               re.match(r'^(?:[\U00010000-\U0010ffff]|\*?[A-E]\.\*?|📌|🌑|🔥|🛑|🌱|💡|👉)\s+', p):
                is_heading = True
                heading_text = p.strip('*_# ')
            elif p.strip('*_# ') in ["Penutup", "Refleksi", "Catatan Akhir"]:
                is_heading = True
                heading_text = p.strip('*_# ')

            if is_heading and len(p.split("\n")) <= 2:
                html_parts.append(f'<!-- wp:heading -->\n<h2 class="wp-block-heading"><strong>{heading_text}</strong></h2>\n<!-- /wp:heading -->')
            else:
                p_formatted = re.sub(r'\*([^\*\n]+)\*', r'<strong>\1</strong>', p)
                p_formatted = p_formatted.replace('\n', '<br>')
                html_parts.append(f'<!-- wp:paragraph -->\n<p class="wp-block-paragraph">{p_formatted}</p>\n<!-- /wp:paragraph -->')

        if quote_text:
            quote_clean = quote_text.replace('\n', '<br>').strip('“"\' ')
            html_parts.append(f'<!-- wp:quote -->\n<blockquote class="wp-block-quote is-layout-flow wp-block-quote-is-layout-flow">\n<p class="wp-block-paragraph">“{quote_clean}”</p>\n</blockquote>\n<!-- /wp:quote -->')

        final_html = '\n\n'.join(html_parts)

        articles.append({
            'seri': seri_num,
            'date_str': seri_date_str,
            'iso_date': iso_date,
            'full_seri': full_seri,
            'title': clean_title,
            'html': final_html,
        })

    # Sort articles chronologically by series number ascending
    articles.sort(key=lambda x: (x['seri'], x['date_str']))
    print(f"✓ Extracted {len(articles)} valid articles from file (Seri {articles[0]['seri']} s/d Seri {articles[-1]['seri']}).\n")
    return articles

def sync_from_file(file_path=DEFAULT_EXPORT_PATH, dry_run=False, post_status="publish", force_update=False):
    print("================================================================")
    print("       LINGKAR AYAH INDONESIA - FILE EXPORT TO WORDPRESS        ")
    print("================================================================")
    print(f"Source File  : {file_path}")
    print(f"Mode         : {'DRY RUN (Preview Only)' if dry_run else 'LIVE EXECUTION'}")
    print(f"Target Status: {post_status}")
    print(f"Force Update : {force_update}")
    print("----------------------------------------------------------------")

    existing_posts = fetch_existing_wp_posts()
    articles = parse_articles_from_file(file_path)

    summary = []
    new_count = 0
    updated_count = 0
    uptodate_count = 0
    failed_count = 0

    for i, art in enumerate(articles, 1):
        title = art["title"]
        series = art["full_seri"]
        iso_date = art["iso_date"]
        norm_title = normalize_title(title)

        existing_post = existing_posts.get(norm_title)
        if not existing_post:
            for k, v in existing_posts.items():
                if len(norm_title) > 15 and (norm_title in k or k in norm_title):
                    existing_post = v
                    break

        if existing_post:
            post_id = existing_post["id"]
            post_url = existing_post.get("link", "-")
            existing_content = existing_post.get("content", {}).get("rendered", "")
            existing_date = existing_post.get("date", "")

            has_series_already = f"seri {art['seri']}" in existing_content.lower()
            date_matches = existing_date.startswith(iso_date[:10]) if (iso_date and existing_date) else True

            if has_series_already and date_matches and not force_update:
                print(f"[{i}/{len(articles)}] UP-TO-DATE: {series} - '{title}' [ID: {post_id}]")
                summary.append({
                    "series": series,
                    "title": title,
                    "action": "UP-TO-DATE",
                    "id": post_id,
                    "url": post_url,
                })
                uptodate_count += 1
                continue

            action_desc = "UPDATE (Adding Series Header & Date)"
            if dry_run:
                print(f"[{i}/{len(articles)}] WOULD UPDATE (Dry-Run): {series} - '{title}' [ID: {post_id}] | Date: {iso_date}")
                summary.append({
                    "series": series,
                    "title": title,
                    "action": f"WOULD {action_desc} (Dry-Run)",
                    "id": post_id,
                    "url": post_url,
                })
                updated_count += 1
            else:
                print(f"[{i}/{len(articles)}] UPDATING: {series} - '{title}' [ID: {post_id}] | Date: {iso_date}...")
                payload = {
                    "content": art["html"],
                    "categories": [DEFAULT_CATEGORY_ID],
                }
                if iso_date:
                    payload["date"] = iso_date

                res = make_wp_request(f"posts/{post_id}", method="POST", data=payload)
                if isinstance(res, dict) and "id" in res:
                    print(f"   ✓ Updated! ID: {post_id} | Date: {res.get('date')} | URL: {post_url}")
                    summary.append({
                        "series": series,
                        "title": title,
                        "action": "UPDATED",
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
                time.sleep(0.3)

        else:
            if dry_run:
                print(f"[{i}/{len(articles)}] WOULD PUBLISH NEW (Dry-Run): {series} - '{title}' | Date: {iso_date}")
                summary.append({
                    "series": series,
                    "title": title,
                    "action": "WOULD PUBLISH NEW (Dry-Run)",
                    "url": "-",
                })
                new_count += 1
            else:
                print(f"[{i}/{len(articles)}] PUBLISHING NEW: {series} - '{title}' | Date: {iso_date}...")
                payload = {
                    "title": title,
                    "content": art["html"],
                    "status": post_status,
                    "categories": [DEFAULT_CATEGORY_ID],
                }
                if iso_date:
                    payload["date"] = iso_date

                res = make_wp_request("posts", method="POST", data=payload)
                if isinstance(res, dict) and "id" in res:
                    new_id = res.get("id")
                    new_url = res.get("link")
                    print(f"   ✓ Published! ID: {new_id} | Date: {res.get('date')} | URL: {new_url}")
                    summary.append({
                        "series": series,
                        "title": title,
                        "action": f"PUBLISHED ({post_status.upper()})",
                        "id": new_id,
                        "url": new_url,
                    })
                    existing_posts[norm_title] = res
                    new_count += 1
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
                time.sleep(0.3)

    print("\n================================================================")
    print("                       SUMMARY REPORT                           ")
    print("================================================================")
    print(f"Total Evaluated : {len(articles)}")
    print(f"New Published   : {new_count}")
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
    parser = argparse.ArgumentParser(description="Sync Lingkar Ayah WhatsApp chat export to WordPress")
    parser.add_argument("--file", default=DEFAULT_EXPORT_PATH, help="Path to chat.md / export file")
    parser.add_argument("--dry-run", action="store_true", help="Preview actions without posting")
    parser.add_argument("--status", choices=["publish", "draft"], default="publish", help="WordPress post status (default: publish)")
    parser.add_argument("--force-update", action="store_true", help="Force update existing articles")

    args = parser.parse_args()
    sync_from_file(file_path=args.file, dry_run=args.dry_run, post_status=args.status, force_update=args.force_update)

if __name__ == "__main__":
    main()
