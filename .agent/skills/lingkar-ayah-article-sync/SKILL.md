---
name: Lingkar Ayah Article Sync
description: Syncs parenting articles from the WhatsApp Lingkar Ayah Indonesia Channel to the WordPress website (lingkarayah.id). Checks for duplicates on WordPress, formats into clean Gutenberg blocks, and publishes or drafts missing articles.
---

# Lingkar Ayah Article Sync Skill

Automates the synchronization of articles from the official WhatsApp Channel **Lingkar Ayah Indonesia** (`120363356311008400@newsletter`) to the WordPress website [lingkarayah.id](https://lingkarayah.id).

## Capabilities

1. **WhatsApp Channel Ingestion**: Retrieves recent messages from the Lingkar Ayah Indonesia newsletter channel via the local WhatsApp Bridge.
2. **Article Filtering & Parsing**: Filters out non-article announcements, parses series numbering (e.g. *Seri 298*), extracts clean titles, converts subheadings into `<h2>` headings, formats bold styling, and preserves concluding quotes (`«...»`) as styled blockquotes.
3. **Smart Duplicate & Update Handling**: Queries existing posts from WordPress. If an article already exists:
   - If the existing post is missing the series header (e.g. *Seri 298 – 11 September 2026*), it automatically **updates** the WordPress post with the series header and Gutenberg block layout.
   - If the series header is already present, it marks it as **up-to-date** and skips unnecessary updates.
   - If `--force-update` is specified, it forcibly updates existing articles with the latest formatted version.
4. **Flexible Limit**: Supports parameters for `10` (default), `20`, or `all` articles.
5. **Publish / Draft Control**: Supports direct publishing or creating as drafts for editorial review.
6. **Dry-Run Mode**: Allows previewing which articles will be posted/updated and which are up-to-date without making changes.

## Prerequisites

* **WhatsApp Bridge**: `whatsapp-mcp.exe` running locally or configured at `C:\Users\ROCHIYAT\whatsapp-mcp-v2`.
* **WordPress Credentials**: Application password configured in `.agent/skills/wordpress-connector/token.env`:
  ```env
  WP_URL=https://lingkarayah.id
  WP_USER=adminla
  WP_APP_PASS=xxxx xxxx xxxx xxxx xxxx xxxx
  ```

## Usage & CLI Commands

From the workspace root (`ai-second-brain`):

### 1. Default Run (10 Articles, Live Publish)
```bash
python .agent/skills/lingkar-ayah-article-sync/scripts/sync_articles.py
```

### 2. Dry-Run / Preview Mode (No changes made)
```bash
python .agent/skills/lingkar-ayah-article-sync/scripts/sync_articles.py --limit 10 --dry-run
```

### 3. Fetch 20 Articles or All Available
```bash
# Sync 20 articles
python .agent/skills/lingkar-ayah-article-sync/scripts/sync_articles.py --limit 20

# Sync all available articles in channel history
python .agent/skills/lingkar-ayah-article-sync/scripts/sync_articles.py --limit all
```

### 4. Save as Draft Instead of Publish
```bash
python .agent/skills/lingkar-ayah-article-sync/scripts/sync_articles.py --limit 10 --status draft
```

### 5. Force Update Existing Articles
```bash
python .agent/skills/lingkar-ayah-article-sync/scripts/sync_articles.py --limit all --force-update
```

### 6. Full Archive Sync from Export File (chat.md)
Sync entire exported chat history (e.g. from Seri 133 to 298), automatically matching post dates to each article's series date:
```bash
python .agent/skills/lingkar-ayah-article-sync/scripts/sync_from_file.py --file "C:\Users\ROCHIYAT\Downloads\ARSIP ARTIKEL LAI\chat.md"
```

## Formatting Standards Applied

* **Title**: Clean article title without the "Seri XXX" prefix (matching existing site convention).
* **Series Note**: Displayed in italics at the top of the post (`<em>Seri XXX – Tanggal</em>`).
* **Headings**: Formatted as WordPress Gutenberg `<!-- wp:heading --><h2 class="wp-block-heading"><strong>A. Judul</strong></h2>`.
* **Paragraphs**: Clean Gutenberg paragraphs (`<!-- wp:paragraph --><p class="wp-block-paragraph">...</p>`).
* **Closing Quote**: Formatted as Gutenberg blockquote (`<!-- wp:quote --><blockquote class="wp-block-quote">...</blockquote>`).
* **Category**: Automatically assigned to Category ID `1` (`Artikel`).
* **Footer Removal**: Donation info and admin contact lines are stripped from the web article body.
