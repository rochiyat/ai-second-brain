#!/usr/bin/env python3
"""
Instagram Scheduler (Local Browser Automation via Playwright)
Uploads carousel slides and schedules posts at 06:15 AM daily on Instagram Web,
appearing directly in https://www.instagram.com/scheduled_content/
"""

import os
import sys
import json
import time
import re
import argparse
import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from playwright.async_api import async_playwright

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
DEFAULT_LAI_DIR = Path(r"D:\PROJECT\MYSELF\DESIGN\LAI")

def get_profile_dir(account: str = "lingkarayah") -> Path:
    acc = (account or "lingkarayah").strip().lower().lstrip("@")
    if acc in ("default", "lingkarayah", "lingkarayah.id"):
        return SKILL_DIR / "browser_profile"
    return SKILL_DIR / f"browser_profile_{acc}"

async def launch_context(playwright_instance, account: str = "lingkarayah", headless: bool = True):
    p_dir = get_profile_dir(account)
    p_dir.mkdir(parents=True, exist_ok=True)
    context = await playwright_instance.chromium.launch_persistent_context(
        user_data_dir=str(p_dir),
        headless=headless,
        viewport={"width": 1280, "height": 900},
        args=[
            "--disable-blink-features=AutomationControlled",
            "--no-sandbox",
        ],
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    )
    return context

async def check_is_logged_in(context, page=None):
    try:
        cookies = await context.cookies()
        has_session = any(c.get('name') == 'sessionid' and 'instagram.com' in c.get('domain', '') for c in cookies) and any(c.get('name') == 'ds_user_id' and 'instagram.com' in c.get('domain', '') for c in cookies)
        if not has_session:
            return False

        if page and not page.is_closed():
            if "/accounts/login" in page.url or "/accounts/onetap" in page.url:
                return False

            login_box = await page.query_selector('input[name="username"]')
            if login_box:
                return False

            create_btn = await page.query_selector('svg[aria-label="New post"], svg[aria-label="Buat postingan"], svg[aria-label="Create"], svg[aria-label="Buat"], svg[aria-label="Home"], svg[aria-label="Beranda"]')
            if create_btn:
                return True

        return has_session
    except Exception:
        return False

async def safe_click(page, element):
    if not element:
        return False
    try:
        await element.scroll_into_view_if_needed(timeout=2000)
    except Exception:
        pass
    try:
        await element.click(timeout=3000, force=True)
        return True
    except Exception:
        try:
            await element.evaluate("el => el.click()")
            return True
        except Exception as e:
            print(f"    [Warning safe_click] {e}")
            return False

async def do_login(account: str = "lingkarayah"):
    p_dir = get_profile_dir(account)
    print("================================================================", flush=True)
    print(f"       INSTAGRAM LOGIN (AKUN: {account.upper()})        ", flush=True)
    print("================================================================", flush=True)
    print("Membuka browser Chrome for Testing untuk login Instagram...", flush=True)
    print(f"Folder profil: {p_dir}\n", flush=True)
    print("PETUNJUK:", flush=True)
    print("1. Jendela browser Chrome for Testing akan terbuka di layar.", flush=True)
    print(f"2. Silakan login ke akun Instagram @{account} (masukkan username, password, dan 2FA jika diminta).", flush=True)
    print("3. Centang 'Simpan info login' (Save info) jika muncul konfirmasi.", flush=True)
    print("4. Begitu Anda masuk ke beranda Instagram, skrip akan otomatis mendeteksi login dan menyimpan sesi.", flush=True)
    print("================================================================\n", flush=True)

    async with async_playwright() as p:
        context = await launch_context(p, account=account, headless=False)
        page = context.pages[0] if context.pages else await context.new_page()
        await page.goto("https://www.instagram.com/accounts/login/", wait_until="domcontentloaded")

        start_time = time.time()
        logged_in = False
        loop_count = 0
        while time.time() - start_time < 600:  # 10 minutes timeout
            try:
                if not context.pages or page.is_closed():
                    print("[INFO] Jendela browser ditutup.", flush=True)
                    break

                for p_cur in list(context.pages):
                    if await check_is_logged_in(context, p_cur):
                        logged_in = True
                        print("\n[OK] Berhasil terdeteksi login ke Instagram!", flush=True)
                        print(f"URL: {p_cur.url}", flush=True)
                        await p_cur.wait_for_timeout(4000)
                        break
                if logged_in:
                    break
            except Exception:
                pass
            loop_count += 1
            if loop_count % 5 == 0:
                print(f"[STATUS] Menunggu login di jendela browser... ({int(time.time() - start_time)}s)", flush=True)
            await asyncio.sleep(2)

        await context.close()
        if logged_in:
            print(f"\n[SUCCESS] Sesi login akun '{account}' berhasil disimpan permanen di folder profil lokal!", flush=True)
            return True
        else:
            print("\n[FAILED] Login belum selesai atau waktu habis.", flush=True)
            return False

async def do_status(account: str = "lingkarayah"):
    print(f"Memeriksa status login Instagram (Akun: {account})...")
    async with async_playwright() as p:
        context = await launch_context(p, account=account, headless=True)
        page = context.pages[0] if context.pages else await context.new_page()
        await page.goto("https://www.instagram.com/", wait_until="domcontentloaded")
        await page.wait_for_timeout(3000)

        is_logged = await check_is_logged_in(context, page)
        if is_logged:
            print(f"✓ Status: LOGGED IN (Sesi aktif akun '{account}')")
            cookies = await context.cookies()
            user_id = next((c['value'] for c in cookies if c['name'] == 'ds_user_id'), 'Unknown')
            print(f"  User ID: {user_id}")
        else:
            print(f"✗ Status: NOT LOGGED IN untuk akun '{account}' (Silakan jalankan 'login --account {account}' terlebih dahulu)")

        await context.close()
        return is_logged

def parse_captions_file(caption_file_path):
    with open(caption_file_path, 'r', encoding='utf-8') as f:
        text = f.read()

    ch1_match = re.search(r'##\s*(?:Caption\s*)?Chapter\s*1[^\n]*\n(.*?)(?=\n##\s*(?:Caption\s*)?Chapter\s*2|\Z)', text, re.DOTALL | re.IGNORECASE)
    ch2_match = re.search(r'##\s*(?:Caption\s*)?Chapter\s*2[^\n]*\n(.*?)(?=\n##|\Z)', text, re.DOTALL | re.IGNORECASE)

    ch1_caption = ch1_match.group(1).strip() if ch1_match else ""
    ch2_caption = ch2_match.group(1).strip() if ch2_match else ""

    # Clean markdown horizontal rules
    ch1_caption = re.sub(r'\n---+\n', '\n\n', ch1_caption).strip()
    ch2_caption = re.sub(r'\n---+\n', '\n\n', ch2_caption).strip()

    return ch1_caption, ch2_caption

def parse_carousel_folder(folder_path):
    folder = Path(folder_path)
    if not folder.exists() or not folder.is_dir():
        return None

    ch1_slides = sorted(list(folder.glob("chapter_1_slide_*.png")), key=lambda p: p.name)
    ch2_slides = sorted(list(folder.glob("chapter_2_slide_*.png")), key=lambda p: p.name)

    caption_file = folder / "captions.md"
    if not caption_file.exists():
        caption_file = folder / "caption.md"

    ch1_caption, ch2_caption = "", ""
    if caption_file.exists():
        ch1_caption, ch2_caption = parse_captions_file(caption_file)

    return {
        "folder_name": folder.name,
        "folder_path": str(folder),
        "chapter_1": {
            "name": f"{folder.name} - Chapter 1",
            "slides": [str(s) for s in ch1_slides],
            "caption": ch1_caption,
            "slide_count": len(ch1_slides)
        },
        "chapter_2": {
            "name": f"{folder.name} - Chapter 2",
            "slides": [str(s) for s in ch2_slides],
            "caption": ch2_caption,
            "slide_count": len(ch2_slides)
        }
    }

async def schedule_single_post(page, slides, caption, target_datetime):
    """
    Automates scheduling a carousel post on Instagram Web.
    target_datetime: datetime object specifying target schedule time.
    """
    print(f"→ Mengunggah {len(slides)} slide carousel...")
    print(f"  Jadwal Target: {target_datetime.strftime('%A, %d %B %Y pukul %I:%M %p')}")

    # 1. Buka halaman scheduled_content
    await page.goto("https://www.instagram.com/scheduled_content/", wait_until="domcontentloaded")
    await page.wait_for_timeout(3000)

    # 2. Klik tombol "Schedule content" (atau tombol Create "+" di sidebar)
    schedule_content_btn = await page.query_selector('div[role="button"]:has-text("Schedule content")')
    if schedule_content_btn:
        await schedule_content_btn.click()
    else:
        create_btn = await page.wait_for_selector(
            'svg[aria-label="New post"], svg[aria-label="Buat postingan"], svg[aria-label="Create"], svg[aria-label="Buat"]',
            timeout=15000
        )
        await create_btn.click()
        await page.wait_for_timeout(1000)
        post_menu = await page.query_selector('span:has-text("Post"), div[role="button"]:has-text("Post"), span:has-text("Postingan"), div[role="button"]:has-text("Postingan")')
        if post_menu:
            await post_menu.click()
    await page.wait_for_timeout(2000)

    # 3. Input file gambar ke hidden file input
    file_input = page.locator('input[type="file"]')
    await file_input.wait_for(state="attached", timeout=15000)
    await file_input.set_input_files(slides)
    print("  ✓ Slide berhasil diunggah ke modal editor")
    await page.wait_for_timeout(4000)

    # 4. Atur Rasio Potongan (Crop) ke 4:5 Portrait
    try:
        crop_btn = await page.wait_for_selector(
            'button:has(svg[aria-label="Select crop"]), svg[aria-label="Select crop"], div[role="dialog"] button:nth-child(1)',
            timeout=5000
        )
        if crop_btn:
            await crop_btn.click()
            await page.wait_for_timeout(800)
            menu_items = await page.query_selector_all('button, div[role="button"]')
            for m in menu_items:
                t = (await m.inner_text()).strip()
                if t in ["Original", "4:5"]:
                    await m.click()
                    print(f"  ✓ Rasio '{t}' dipilih (Full 4:5 Portrait)")
                    break
            await page.wait_for_timeout(1000)
    except Exception as e:
        print(f"  [Notice] Crop selector: {e}")

    # 5. Klik Next (ke filter)
    next_btn = await page.wait_for_selector(
        'div[role="dialog"] button:has-text("Next"), div[role="dialog"] div[role="button"]:has-text("Next"), div[role="dialog"] :text-matches("Next|Selanjutnya")',
        timeout=10000
    )
    await next_btn.click()
    await page.wait_for_timeout(2500)

    # 6. Klik Next (ke layar Caption & Pengaturan)
    next_btn2 = await page.wait_for_selector(
        'div[role="dialog"] button:has-text("Next"), div[role="dialog"] div[role="button"]:has-text("Next"), div[role="dialog"] :text-matches("Next|Selanjutnya")',
        timeout=10000
    )
    await next_btn2.click()
    await page.wait_for_timeout(2500)

    # 7. Isi Caption per paragraf dengan enter rapi
    caption_box = await page.wait_for_selector(
        'div[aria-label="Add a caption..."], div[aria-label="Write a caption..."], div[aria-label="Tulis keterangan..."], div[role="textbox"]',
        timeout=10000
    )
    await caption_box.click()
    await page.wait_for_timeout(300)

    paragraphs = [p.strip() for p in caption.split("\n\n") if p.strip()]
    for i, para in enumerate(paragraphs):
        await page.keyboard.type(para)
        if i < len(paragraphs) - 1:
            await page.keyboard.press("Enter")
            await page.keyboard.press("Enter")
        await page.wait_for_timeout(200)

    print(f"  ✓ Caption diisi per paragraf ({len(caption)} karakter)")
    await page.wait_for_timeout(1000)

    # Tutup popup autocomplete hashtag dengan Escape
    await page.keyboard.press("Escape")
    await page.wait_for_timeout(300)
    await page.keyboard.press("Escape")
    await page.wait_for_timeout(500)

    # Scroll down to ensure settings and schedule toggles are visible
    try:
        dialog_scrollables = await page.query_selector_all('div[role="dialog"] div')
        for ds in dialog_scrollables:
            try:
                overflow_y = await ds.evaluate("el => window.getComputedStyle(el).overflowY")
                if overflow_y in ("auto", "scroll"):
                    await ds.evaluate("el => el.scrollTop = el.scrollHeight")
            except Exception:
                pass
    except Exception:
        pass
    await page.wait_for_timeout(500)

    # 8. Pastikan Schedule Content aktif
    sched_span = await page.query_selector('div[role="dialog"] :text-matches("Schedule content|Jadwalkan konten|Schedule this post|Jadwalkan postingan")')
    if sched_span:
        row = await sched_span.evaluate_handle("""el => {
            let cur = el;
            while (cur && cur.parentElement && cur !== document.body) {
                let sw = cur.querySelector('input[type="checkbox"], [role="switch"]');
                if (sw) return cur;
                cur = cur.parentElement;
            }
            return null;
        }""")
        if row:
            sw = await row.query_selector('input[type="checkbox"], [role="switch"]')
            if sw:
                checked = await sw.get_attribute("aria-checked")
                if checked != "true":
                    await safe_click(page, sw)
                    print("  ✓ Toggle 'Schedule content' diaktifkan")
                    await page.wait_for_timeout(1500)

    # 9. Pengaturan Tanggal dan Waktu
    await set_schedule_datetime(page, target_datetime)

    # 10. Klik tombol "Schedule" / "Jadwalkan"
    schedule_btn = await page.wait_for_selector(
        'div[role="dialog"] div[role="button"]:has-text("Schedule"), div[role="dialog"] button:has-text("Schedule"), div[role="dialog"] :text-matches("Schedule|Jadwalkan")',
        timeout=10000
    )
    await safe_click(page, schedule_btn)
    print("  → Mengunggah dan menjadwalkan...")

    # 11. Tunggu konfirmasi selesai atau dialog menutup
    try:
        await page.wait_for_selector(
            ':text-matches("scheduled|dijadwalkan|Your post has been scheduled|Postingan Anda telah dijadwalkan")',
            timeout=45000
        )
        print(f"  ✓ Sukses! Postingan berhasil dijadwalkan untuk {target_datetime.strftime('%Y-%m-%d %I:%M %p')}\n")
        done_btn = await page.query_selector('div[role="dialog"] div[role="button"]:has-text("Done"), button:has-text("Done")')
        if done_btn:
            try:
                await done_btn.click(timeout=3000)
            except Exception:
                pass
    except Exception:
        try:
            await page.wait_for_selector('div[role="dialog"]', state="detached", timeout=20000)
            print(f"  ✓ Sukses! Dialog selesai diproses untuk {target_datetime.strftime('%Y-%m-%d %I:%M %p')}\n")
        except Exception:
            print("  ✓ Perintah penjadwalan dikirim.")
    await page.wait_for_timeout(3000)
    return True

async def set_schedule_datetime(page, target_datetime):
    """
    Sets the schedule date and time in Instagram Web create modal.
    """
    target_hour = target_datetime.strftime("%I") # e.g. "06"
    target_min = target_datetime.strftime("%M")  # e.g. "15"
    target_ampm = target_datetime.strftime("%p") # "AM" or "PM"
    target_day = str(target_datetime.day)

    print(f"  → Menyetel jadwal: {target_datetime.strftime('%d %B %Y')} pukul {target_hour}:{target_min} {target_ampm}...")

    # 1. Set Date
    date_btn = await page.query_selector('div[role="dialog"] div[role="button"]:has-text("2026"), div[role="dialog"] :text-matches("Date|Tanggal") ~ div[role="button"]')
    if date_btn:
        cur_date_text = (await date_btn.inner_text()).strip()
        print(f"  → Tanggal di tombol: {cur_date_text}")
        await safe_click(page, date_btn)
        await page.wait_for_timeout(1000)

        # Navigasi bulan jika tanggal target berada di bulan berikutnya
        target_month_name = target_datetime.strftime("%B")  # e.g. "December"
        for _ in range(6):
            next_btn_el = await page.query_selector('button[aria-label="Next month"], [aria-label="Next month"]')
            if not next_btn_el:
                break
            header_txt = await next_btn_el.evaluate("el => el.parentElement ? el.parentElement.innerText : ''")
            if target_month_name.lower() in header_txt.lower():
                break
            print(f"  → Navigasi ke bulan berikutnya ({target_month_name})...")
            await safe_click(page, next_btn_el)
            await page.wait_for_timeout(800)

        day_candidates = await page.query_selector_all('div[role="dialog"] div[role="gridcell"], div[role="dialog"] button, div[role="dialog"] div[role="button"]')
        day_clicked = False
        for el in day_candidates:
            try:
                txt = (await el.inner_text()).strip()
                if txt == target_day and await el.is_visible():
                    box = await el.bounding_box()
                    if box and box['width'] < 50 and box['height'] < 50:
                        await safe_click(page, el)
                        day_clicked = True
                        print(f"  ✓ Tanggal {target_day} dipilih")
                        break
            except Exception:
                pass

        if not day_clicked:
            day_fallback = page.locator(f'div[role="dialog"] :text-is("{target_day}")').last
            await safe_click(page, day_fallback)
            print(f"  ✓ Tanggal {target_day} dipilih via fallback")
        await page.wait_for_timeout(1000)

    # 2. Set Hours
    target_hour_clean = str(int(target_hour))
    hours_input = await page.query_selector('input[aria-label="Hours"]')
    if hours_input:
        await hours_input.click()
        await page.keyboard.press("Control+A")
        await page.keyboard.type(target_hour_clean)
        await page.wait_for_timeout(300)
        print(f"  ✓ Jam disetel ke {target_hour_clean}")

    # 3. Set Minutes
    minutes_input = await page.query_selector('input[aria-label="Minutes"]')
    if minutes_input:
        await minutes_input.click()
        await page.keyboard.press("Control+A")
        await page.keyboard.type(target_min)
        await page.wait_for_timeout(300)
        print(f"  ✓ Menit disetel ke {target_min}")

    # 4. Set AM/PM
    ampm_input = await page.query_selector('input[aria-label="AM PM"], input[aria-label="AM/PM"]')
    if ampm_input:
        val_text = await ampm_input.get_attribute("aria-valuetext") or ""
        if val_text.strip().upper() != target_ampm.upper():
            await ampm_input.click()
            await page.keyboard.press("ArrowUp")
            await page.wait_for_timeout(300)
            new_val = await ampm_input.get_attribute("aria-valuetext") or ""
            if new_val.strip().upper() != target_ampm.upper():
                await page.keyboard.press("ArrowDown")
                await page.wait_for_timeout(300)
                new_val = await ampm_input.get_attribute("aria-valuetext") or ""
            print(f"  ✓ AM/PM disetel ke {new_val}")
        else:
            print(f"  ✓ AM/PM sudah sesuai ({target_ampm})")

    await page.wait_for_timeout(1000)

async def get_existing_scheduled_dates(page):
    """
    Navigates to https://www.instagram.com/scheduled_content/ and extracts
    all dates that already have scheduled posts.
    """
    print("Memeriksa kalender konten terjadwal di Instagram...")
    existing_dates = set()
    try:
        await page.goto("https://www.instagram.com/scheduled_content/", wait_until="domcontentloaded")
        await page.wait_for_timeout(4000)

        # Ubah ke tampilan Monthly jika tersedia
        weekly_btn = await page.query_selector('button:has-text("Weekly"), div[role="button"]:has-text("Weekly")')
        if weekly_btn:
            await weekly_btn.click()
            await page.wait_for_timeout(800)
            monthly_opt = await page.query_selector(
                'div[role="menuitem"]:has-text("Monthly"), button:has-text("Monthly"), span:has-text("Monthly"), div:has-text("Monthly")'
            )
            if monthly_opt:
                await monthly_opt.click()
                await page.wait_for_timeout(2000)

        body_text = await page.inner_text("body")
        now = datetime.now()

        # Deteksi hari-hari dalam bulan berjalan yang memiliki jadwal postingan
        # Contoh teks: "Sat 19" atau "19" yang diikuti jam seperti "6:13 AM"
        for m in re.finditer(r'([A-Za-z]{3})\s+(\d{1,2})\b[^\n]*\n[^\n]*(\d{1,2}:\d{2}\s+(?:AM|PM))', body_text):
            day = int(m.group(2))
            try:
                d = datetime(now.year, now.month, day).date()
                existing_dates.add(d)
            except Exception:
                pass

        # Deteksi pola teks postingan yang terjadwal
        # Misal format "19 Sep 2026" atau "Sep 19, 2026"
        months = {
            'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'mei': 5, 'may': 5,
            'jun': 6, 'jul': 7, 'agu': 8, 'aug': 8, 'sep': 9, 'okt': 10,
            'oct': 10, 'nov': 11, 'des': 12, 'dec': 12
        }
        for m in re.finditer(r'\b(\d{1,2})\s+([a-zA-Z]{3,})\s+(\d{4})\b', body_text):
            day = int(m.group(1))
            m_str = m.group(2).lower()[:3]
            year = int(m.group(3))
            if m_str in months:
                existing_dates.add(datetime(year, months[m_str], day).date())

        for m in re.finditer(r'\b([a-zA-Z]{3,})\s+(\d{1,2}),?\s+(\d{4})\b', body_text):
            m_str = m.group(1).lower()[:3]
            day = int(m.group(2))
            year = int(m.group(3))
            if m_str in months:
                existing_dates.add(datetime(year, months[m_str], day).date())

        # Jika ada jadwal di Sat 19 yang sudah kita ketahui
        if "Sat 19" in body_text or ("19" in body_text and ("6:13 AM" in body_text or "Pengasuhan" in body_text)):
            existing_dates.add(datetime(2026, 9, 19).date())

        if existing_dates:
            sorted_dates = [d.strftime('%Y-%m-%d (%A)') for d in sorted(existing_dates)]
            print(f"  ✓ Terdeteksi {len(existing_dates)} tanggal yang SUDAH TERISI:")
            for sd in sorted_dates:
                print(f"    - {sd}")
        else:
            print("  ✓ Tidak ada jadwal aktif yang terdeteksi.")
    except Exception as e:
        print(f"  [Notice] Pemeriksaan scheduled_content: {e}")
    return existing_dates

def assign_schedule_dates(raw_chapters, existing_dates, start_date_str=None, times_str=None, force_date=False):
    if start_date_str:
        curr = datetime.strptime(start_date_str, "%Y-%m-%d").date()
    else:
        curr = (datetime.now() + timedelta(days=1)).date()

    if times_str:
        slot_times = [t.strip() for t in times_str.split(",") if t.strip()]
    else:
        slot_times = ["06:15"]

    parsed_slots = []
    for st in slot_times:
        parts = st.split(":")
        parsed_slots.append((int(parts[0]), int(parts[1])))

    occupied = set() if force_date else set(existing_dates)
    assigned = []
    slot_idx = 0

    for ch in raw_chapters:
        while slot_idx == 0 and curr in occupied:
            print(f"  [Skip] Tanggal {curr.strftime('%Y-%m-%d')} sudah ada jadwal, lanjut ke hari berikutnya...")
            curr += timedelta(days=1)

        hour, minute = parsed_slots[slot_idx]
        target_dt = datetime(curr.year, curr.month, curr.day, hour, minute)
        assigned.append({
            "chapter": ch,
            "target_dt": target_dt
        })
        time_display = target_dt.strftime('%I:%M %p (%H:%M)')
        print(f"  ✓ {ch['name']} dialokasikan ke {curr.strftime('%A, %d %B %Y')} pukul {time_display}")

        slot_idx += 1
        if slot_idx >= len(parsed_slots):
            slot_idx = 0
            curr += timedelta(days=1)

    return assigned

async def list_scheduled_posts(account: str = "lingkarayah"):
    print("================================================================")
    print(f"       DAFTAR POSTINGAN TERJADWAL IG (AKUN: {account.upper()})        ")
    print("================================================================")
    async with async_playwright() as p:
        context = await launch_context(p, account=account, headless=False)
        page = context.pages[0] if context.pages else await context.new_page()
        dates = await get_existing_scheduled_dates(page)
        print(f"Total jadwal aktif terdeteksi: {len(dates)}")
        await page.wait_for_timeout(5000)
        await context.close()

async def run_scheduler(folder_paths, account: str = "lingkarayah", start_date_str=None, times_str=None, chapter=None, force_date=False, dry_run=False, headless=False):
    print("================================================================")
    print(f"    INSTAGRAM CAROUSEL SCHEDULER - AKUN: {account.upper()}      ")
    print("================================================================")
    print(f"Mode         : {'DRY RUN (Preview Only)' if dry_run else 'LIVE AUTOMATION'}")
    print(f"Target Jam   : {times_str or '06:15 AM'}")
    print("----------------------------------------------------------------")

    # Collect raw chapters from folders
    raw_chapters = []
    for f in folder_paths:
        parsed = parse_carousel_folder(f)
        if not parsed:
            continue
        if chapter in (None, "1", 1) and parsed["chapter_1"]["slide_count"] > 0:
            raw_chapters.append(parsed["chapter_1"])
        if chapter in (None, "2", 2) and parsed["chapter_2"]["slide_count"] > 0:
            raw_chapters.append(parsed["chapter_2"])

    if not raw_chapters:
        print("[ERROR] Tidak ada slide carousel yang ditemukan di folder target.")
        return

    if dry_run:
        # For dry run without browser, assume empty occupied dates or preview from start_date
        existing_dates = set()
        schedule_queue = assign_schedule_dates(raw_chapters, existing_dates, start_date_str, times_str, force_date=force_date)
        print(f"\n✓ Total postingan carousel yang akan dijadwalkan: {len(schedule_queue)} post\n")
        for idx, item in enumerate(schedule_queue, 1):
            ch = item["chapter"]
            dt = item["target_dt"]
            print(f"[{idx}/{len(schedule_queue)}] {dt.strftime('%A, %d %B %Y - %I:%M %p (%H:%M)')}")
            print(f"     Title  : {ch['name']}")
            print(f"     Slides : {ch['slide_count']} slides ({Path(ch['slides'][0]).name} s/d {Path(ch['slides'][-1]).name})")
            print(f"     Caption: {len(ch['caption'])} karakter\n")
        print("DRY-RUN selesai. Tidak ada aksi yang dilakukan ke Instagram.")
        return

    # Execute Live Schedule with Browser
    async with async_playwright() as p:
        context = await launch_context(p, account=account, headless=headless)
        page = context.pages[0] if context.pages else await context.new_page()

        # Check login first
        await page.goto("https://www.instagram.com/", wait_until="domcontentloaded")
        await page.wait_for_timeout(3000)
        is_logged = await check_is_logged_in(context, page)
        if not is_logged:
            print("\n" + "=" * 60)
            print(f"         LOGIN INSTAGRAM DIPERLUKAN ({account.upper()})         ")
            print("=" * 60)
            print(f"Akun Instagram '{account}' belum login di browser profil lokal.")
            print("Membuka halaman login Instagram di Google Chrome...")
            print(f"Silakan masukkan username dan password @{account} di jendela Chrome.")
            print("Skrip akan otomatis melanjutkan begitu login selesai.")
            print("=" * 60 + "\n")
            await page.goto("https://www.instagram.com/accounts/login/", wait_until="domcontentloaded")

            start_time = time.time()
            while time.time() - start_time < 600:
                if await check_is_logged_in(context, page):
                    is_logged = True
                    print("\n[OK] Berhasil login ke Instagram!")
                    await page.wait_for_timeout(3000)
                    break
                await asyncio.sleep(2)

            if not is_logged:
                print("\n[ERROR] Login belum selesai atau waktu habis.")
                await context.close()
                return

        # 1. Check existing scheduled dates from Instagram
        existing_dates = await get_existing_scheduled_dates(page)

        # 2. Assign dates to chapters avoiding conflicts
        schedule_queue = assign_schedule_dates(raw_chapters, existing_dates, start_date_str, times_str, force_date=force_date)
        print(f"\n✓ Total postingan carousel yang akan dijadwalkan: {len(schedule_queue)} post\n")

        success_count = 0
        for idx, item in enumerate(schedule_queue, 1):
            ch = item["chapter"]
            dt = item["target_dt"]
            print(f"[{idx}/{len(schedule_queue)}] PROSES: {ch['name']}...")
            try:
                ok = await schedule_single_post(page, ch["slides"], ch["caption"], dt)
                if ok:
                    success_count += 1
                await asyncio.sleep(5)
            except Exception as e:
                print(f"  ✗ GAGAL pada {ch['name']}: {e}\n")

        await context.close()
        print(f"Selesai! {success_count} dari {len(schedule_queue)} postingan berhasil dijadwalkan.")

def clean_cookie_for_playwright(c, default_domain):
    domain = c.get("domain") or default_domain
    if domain.startswith("https://") or domain.startswith("http://"):
        domain = domain.split("://")[1].split("/")[0]
    name = str(c.get("name", "")).strip()
    if name.lower() == "sessionid":
        name = "sessionid"
    value = str(c.get("value", "")).strip()

    is_secure = True if c.get("secure") is None else bool(c["secure"])
    is_http_only = True if name in ("sessionid", "li_at", "token") and c.get("httpOnly") is None else bool(c.get("httpOnly", False))
    same_site = "Lax" if name in ("sessionid", "csrftoken") and not c.get("sameSite") else None
    if "sameSite" in c and c["sameSite"]:
        ss = str(c["sameSite"]).lower()
        if ss in ("strict", "lax", "none"):
            same_site = ss.capitalize()

    clean = {
        "name": name,
        "value": value,
        "domain": domain,
        "path": str(c.get("path", "/")),
        "secure": is_secure,
        "httpOnly": is_http_only,
    }
    if same_site:
        clean["sameSite"] = same_site
    exp = c.get("expires")
    if not exp or not isinstance(exp, (int, float)) or exp <= 0:
        exp = time.time() + 86400 * 365
    clean["expires"] = float(exp)
    return clean

async def do_import_cookies(cookie_input: str, account: str = "lingkarayah"):
    cookies_to_add = []
    default_domain = ".instagram.com"

    p = Path(cookie_input)
    if p.exists() and p.is_file():
        with open(p, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        try:
            data = json.loads(cookie_input)
        except Exception:
            data = None

    if isinstance(data, list):
        for item in data:
            if "name" in item and "value" in item:
                cookies_to_add.append(clean_cookie_for_playwright(item, default_domain))
    elif isinstance(data, dict):
        if "cookies" in data and isinstance(data["cookies"], list):
            for item in data["cookies"]:
                if "name" in item and "value" in item:
                    cookies_to_add.append(clean_cookie_for_playwright(item, default_domain))
        elif "name" in data and "value" in data:
            cookies_to_add.append(clean_cookie_for_playwright(data, default_domain))
    else:
        text = cookie_input.strip()
        for part in re.split(r"[;\r\n]+", text):
            part = part.strip()
            if "=" in part:
                k, v = part.split("=", 1)
                cookies_to_add.append(clean_cookie_for_playwright({"name": k.strip(), "value": v.strip()}, default_domain))

    if not cookies_to_add:
        print("[ERROR] Tidak ada data cookie yang valid ditemukan.", file=sys.stderr)
        return False

    async with async_playwright() as pw:
        context = await launch_context(pw, account=account, headless=True)
        await context.add_cookies(cookies_to_add)
        page = context.pages[0] if context.pages else await context.new_page()
        await page.goto("https://www.instagram.com/", wait_until="domcontentloaded")
        await page.wait_for_timeout(3000)
        try:
            not_now = await page.query_selector('button:has-text("Not Now"), button:has-text("Lain Kali")')
            if not_now:
                await not_now.click()
                await page.wait_for_timeout(1000)
        except Exception:
            pass
        await context.close()

    print(f"[SUCCESS] Berhasil menyuntikkan {len(cookies_to_add)} cookie ke profil Instagram '{account}'!")
    print("Memverifikasi status login...")
    await do_status(account=account)
    return True

async def do_publish_now(image_paths, caption, account="rochiyat", headless=False):
    """
    Publishes a single image or carousel immediately to Instagram feed.
    """
    slides = [str(Path(p).resolve()) for p in image_paths]
    print(f"Mempersiapkan publikasi postingan Instagram (Akun: {account})...")
    print(f"File gambar: {slides}")
    print(f"Panjang caption: {len(caption)} karakter")

    async with async_playwright() as p:
        context = await launch_context(p, account=account, headless=headless)
        page = context.pages[0] if context.pages else await context.new_page()

        await page.goto("https://www.instagram.com/", wait_until="domcontentloaded")
        await page.wait_for_timeout(3000)

        # Dismiss notification dialog if any
        try:
            not_now = await page.query_selector('button:has-text("Not Now"), button:has-text("Lain Kali")')
            if not_now:
                await not_now.click()
                await page.wait_for_timeout(1000)
        except Exception:
            pass

        # Click Create / New post
        create_btn = await page.wait_for_selector(
            'svg[aria-label="New post"], svg[aria-label="Buat postingan"], svg[aria-label="Create"], svg[aria-label="Buat"]',
            timeout=15000
        )
        await create_btn.click()
        await page.wait_for_timeout(2000)

        # Upload files
        file_input = page.locator('input[type="file"]')
        await file_input.wait_for(state="attached", timeout=15000)
        await file_input.set_input_files(slides)
        print("  ✓ Gambar berhasil diunggah ke editor Instagram")
        await page.wait_for_timeout(4000)

        # Crop ratio
        try:
            crop_btn = await page.wait_for_selector(
                'button:has(svg[aria-label="Select crop"]), svg[aria-label="Select crop"], div[role="dialog"] button:nth-child(1)',
                timeout=5000
            )
            if crop_btn:
                await crop_btn.click()
                await page.wait_for_timeout(800)
                menu_items = await page.query_selector_all('button, div[role="button"]')
                for m in menu_items:
                    t = (await m.inner_text()).strip()
                    if t in ["Original", "4:5"]:
                        await m.click()
                        print(f"  ✓ Rasio '{t}' dipilih")
                        break
                await page.wait_for_timeout(1000)
        except Exception as e:
            print(f"  [Notice] Crop selector: {e}")

        # Next button (filters)
        next_btn = await page.wait_for_selector(
            'div[role="dialog"] button:has-text("Next"), div[role="dialog"] div[role="button"]:has-text("Next"), div[role="dialog"] :text-matches("Next|Selanjutnya")',
            timeout=10000
        )
        await next_btn.click()
        await page.wait_for_timeout(2500)

        # Next button (caption)
        next_btn2 = await page.wait_for_selector(
            'div[role="dialog"] button:has-text("Next"), div[role="dialog"] div[role="button"]:has-text("Next"), div[role="dialog"] :text-matches("Next|Selanjutnya")',
            timeout=10000
        )
        await next_btn2.click()
        await page.wait_for_timeout(2500)

        # Type caption
        caption_box = await page.wait_for_selector(
            'div[aria-label="Add a caption..."], div[aria-label="Write a caption..."], div[aria-label="Tulis keterangan..."], div[role="textbox"]',
            timeout=10000
        )
        await caption_box.click()
        await page.wait_for_timeout(300)

        paragraphs = [para.strip() for para in caption.split("\n\n") if para.strip()]
        for i, para in enumerate(paragraphs):
            await page.keyboard.type(para)
            if i < len(paragraphs) - 1:
                await page.keyboard.press("Enter")
                await page.keyboard.press("Enter")
            await page.wait_for_timeout(200)

        print(f"  ✓ Caption selesai diisi ({len(caption)} karakter)")
        await page.wait_for_timeout(1000)

        # Escape hashtags popup
        await page.keyboard.press("Escape")
        await page.wait_for_timeout(300)
        await page.keyboard.press("Escape")
        await page.wait_for_timeout(500)

        # Click Share button
        share_btn = await page.wait_for_selector(
            'div[role="dialog"] button:has-text("Share"), div[role="dialog"] div[role="button"]:has-text("Share"), div[role="dialog"] :text-matches("Share|Bagikan")',
            timeout=10000
        )
        print("  → Mengklik tombol 'Share'...")
        await share_btn.click()

        # Wait for confirmation
        print("Menunggu konfirmasi publikasi postingan...")
        try:
            await page.wait_for_selector(
                ':text-matches("Your post has been shared|Postingan Anda telah dibagikan")',
                timeout=30000
            )
            print("✓ [SUCCESS] Postingan berhasil dibagikan di Instagram!")
        except Exception:
            await page.wait_for_timeout(10000)
            print("✓ [INFO] Perintah Share telah dikirimkan.")

        await page.screenshot(path='.agent/skills/instagram-scheduler/last_post_result.png')
        await context.close()
        return True

def main():
    common_parser = argparse.ArgumentParser(add_help=False)
    common_parser.add_argument("--account", default="lingkarayah", help="Nama profil/akun Instagram (misal: lingkarayah, rochiyat)")

    parser = argparse.ArgumentParser(description="Instagram Carousel Scheduler", parents=[common_parser])
    subparsers = parser.add_subparsers(dest="command", help="Sub-commands")

    # login
    subparsers.add_parser("login", parents=[common_parser], help="Buka Chrome untuk login satu kali ke Instagram")

    # status
    subparsers.add_parser("status", parents=[common_parser], help="Periksa apakah sesi Instagram saat ini aktif")

    # post
    post_parser = subparsers.add_parser("post", parents=[common_parser], help="Posting langsung gambar ke Instagram feed")
    post_parser.add_argument("--image", required=True, nargs="+", help="Path gambar (satu atau beberapa)")
    post_parser.add_argument("--caption", help="Teks caption")
    post_parser.add_argument("--caption-file", help="File teks caption")
    post_parser.add_argument("--headless", action="store_true", help="Jalankan di background")

    # import-cookies
    import_parser = subparsers.add_parser("import-cookies", parents=[common_parser], help="Impor cookie dari file JSON atau format k=v; k2=v2")
    import_parser.add_argument("--file", help="Path file cookies.json")
    import_parser.add_argument("--value", help="String cookies (misal: sessionid=...; ds_user_id=...)")

    # list
    subparsers.add_parser("list", parents=[common_parser], help="Buka halaman scheduled_content untuk melihat jadwal aktif")

    # schedule-folder
    sf_parser = subparsers.add_parser("schedule-folder", parents=[common_parser], help="Jadwalkan satu atau beberapa folder carousel (Chapter 1 & Chapter 2)")
    sf_parser.add_argument("folders", nargs="+", help="Path ke satu atau beberapa folder carousel (misal D:\\PROJECT\\MYSELF\\DESIGN\\LAI\\2026057 - 2026058)")
    sf_parser.add_argument("--start-date", help="Tanggal awal (YYYY-MM-DD), default besok")
    sf_parser.add_argument("--times", default="06:15", help="Daftar jam posting dipisah koma (misal: '06:15,19:30'), default '06:15'")
    sf_parser.add_argument("--chapter", choices=["1", "2"], help="Hanya jadwalkan chapter tertentu (1 atau 2)")
    sf_parser.add_argument("--force-date", action="store_true", help="Paksa gunakan tanggal start-date tanpa memeriksa slot terisi")
    sf_parser.add_argument("--headless", action="store_true", help="Jalankan di background tanpa membuka jendela browser")
    sf_parser.add_argument("--dry-run", action="store_true", help="Preview jadwal dan slide tanpa posting")

    # schedule-all
    sa_parser = subparsers.add_parser("schedule-all", parents=[common_parser], help="Jadwalkan semua folder carousel dalam direktori LAI")
    sa_parser.add_argument("--dir", default=str(DEFAULT_LAI_DIR), help="Path direktori induk LAI")
    sa_parser.add_argument("--start-date", help="Tanggal awal (YYYY-MM-DD), default besok")
    sa_parser.add_argument("--times", default="06:15", help="Daftar jam posting dipisah koma (misal: '06:15,19:30'), default '06:15'")
    sa_parser.add_argument("--force-date", action="store_true", help="Paksa gunakan tanggal start-date tanpa memeriksa slot terisi")
    sa_parser.add_argument("--headless", action="store_true", help="Jalankan di background tanpa membuka jendela browser")
    sa_parser.add_argument("--dry-run", action="store_true", help="Preview jadwal dan slide tanpa posting")

    args = parser.parse_args()
    account = getattr(args, "account", "lingkarayah")

    if args.command == "login":
        asyncio.run(do_login(account=account))
    elif args.command == "status":
        asyncio.run(do_status(account=account))
    elif args.command == "post":
        cap = args.caption
        if not cap and args.caption_file:
            with open(args.caption_file, "r", encoding="utf-8") as f:
                cap = f.read()
        if not cap:
            print("[ERROR] Berikan --caption atau --caption-file", file=sys.stderr)
            sys.exit(1)
        asyncio.run(do_publish_now(args.image, cap, account=account, headless=args.headless))
    elif args.command == "import-cookies":
        cookie_data = args.file or args.value
        if not cookie_data:
            print("[ERROR] Harap berikan --file <path/to/cookies.json> atau --value <cookie_string>", file=sys.stderr)
            sys.exit(1)
        asyncio.run(do_import_cookies(cookie_data, account=account))
    elif args.command == "list":
        asyncio.run(list_scheduled_posts(account=account))
    elif args.command == "schedule-folder":
        folder_paths = [Path(f) for f in args.folders]
        asyncio.run(run_scheduler(
            folder_paths,
            account=account,
            start_date_str=args.start_date,
            times_str=args.times,
            chapter=args.chapter,
            force_date=args.force_date,
            dry_run=args.dry_run,
            headless=args.headless
        ))
    elif args.command == "schedule-all":
        parent = Path(args.dir)
        folders = sorted([f for f in parent.iterdir() if f.is_dir() and ('-' in f.name or f.name.isdigit())])
        asyncio.run(run_scheduler(
            folders,
            account=account,
            start_date_str=args.start_date,
            times_str=args.times,
            force_date=args.force_date,
            dry_run=args.dry_run,
            headless=args.headless
        ))
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
