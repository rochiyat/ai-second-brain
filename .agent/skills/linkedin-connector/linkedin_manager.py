#!/usr/bin/env python3
"""
LinkedIn Manager (Local Browser Automation via Playwright)
Allows logging in, checking login status, and posting updates to LinkedIn feed.
Uses local persistent Chrome browser profiles.
"""
import os
import sys
import json
import time
import argparse
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SCRIPT_DIR = Path(__file__).resolve().parent

def get_profile_dir(account: str = "rochiyat") -> Path:
    acc = (account or "rochiyat").strip().lower().lstrip("@")
    if acc in ("default", "rochiyat"):
        return SCRIPT_DIR / "browser_profile_rochiyat"
    return SCRIPT_DIR / f"browser_profile_{acc}"

async def launch_context(playwright_instance, account: str = "rochiyat", headless: bool = True):
    p_dir = get_profile_dir(account)
    p_dir.mkdir(parents=True, exist_ok=True)
    context = await playwright_instance.chromium.launch_persistent_context(
        user_data_dir=str(p_dir),
        channel="chrome",
        headless=headless,
        viewport={"width": 1280, "height": 850},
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
        has_li_at = any(c.get('name') == 'li_at' for c in cookies)
        if not has_li_at:
            return False

        if page and not page.is_closed():
            # Check for feed elements or profile nav
            nav_me = await page.query_selector('button[aria-label*="Me"], button[aria-label*="Saya"], a[href*="/in/"]')
            start_post = await page.query_selector('button:has-text("Start a post"), button:has-text("Mulai postingan"), div.share-box-feed-entry__wrapper')
            login_form = await page.query_selector('input[name="session_key"], button[data-id="sign-in-form__submit-btn"]')

            if nav_me or start_post:
                return True
            if login_form:
                return False

        return has_li_at
    except Exception:
        return False

async def do_login(account: str = "rochiyat"):
    p_dir = get_profile_dir(account)
    print("================================================================")
    print(f"        LINKEDIN LOGIN - AKUN: {account.upper()}         ")
    print("================================================================")
    print("Membuka browser Google Chrome untuk login ke LinkedIn...")
    print(f"Folder profil: {p_dir}\n")
    print("PETUNJUK:")
    print("1. Jendela browser Chrome telah terbuka di layar Anda.")
    print("2. Masukkan email dan password akun LinkedIn Anda.")
    print("3. Selesaikan verifikasi 2FA atau CAPTCHA jika diminta.")
    print("4. Begitu Anda masuk ke halaman feed/beranda LinkedIn, skrip akan otomatis mendeteksi dan menyimpan sesi.")
    print("================================================================\n")

    async with async_playwright() as p:
        context = await launch_context(p, account=account, headless=False)
        page = context.pages[0] if context.pages else await context.new_page()
        await page.goto("https://www.linkedin.com/login", wait_until="domcontentloaded")

        start_time = time.time()
        logged_in = False
        while time.time() - start_time < 600:  # 10 minutes timeout
            try:
                if not context.pages or page.is_closed():
                    print("[INFO] Jendela browser ditutup.")
                    break

                for p_cur in list(context.pages):
                    if await check_is_logged_in(context, p_cur):
                        logged_in = True
                        print("\n[OK] Berhasil terdeteksi login ke LinkedIn!")
                        print(f"URL: {p_cur.url}")
                        await p_cur.wait_for_timeout(4000)
                        break
                if logged_in:
                    break
            except Exception:
                pass
            await asyncio.sleep(2)

        await context.close()
        if logged_in:
            print(f"\n[SUCCESS] Sesi login LinkedIn akun '{account}' berhasil disimpan permanen di profil lokal!")
            return True
        else:
            print("\n[FAILED] Login belum selesai atau sesi ditutup.")
            return False

async def do_status(account: str = "rochiyat"):
    async with async_playwright() as p:
        try:
            context = await launch_context(p, account=account, headless=True)
            page = context.pages[0] if context.pages else await context.new_page()
            try:
                await page.goto("https://www.linkedin.com/feed/", wait_until="domcontentloaded", timeout=30000)
            except Exception:
                pass
            await page.wait_for_timeout(3000)

            is_auth = await check_is_logged_in(context, page)
            if is_auth:
                profile_link = await page.query_selector('a[href*="/in/"]')
                profile_href = await profile_link.get_attribute("href") if profile_link else None
                res = {
                    "status": "authenticated",
                    "account": account,
                    "logged_in": True,
                    "url": page.url,
                    "profile": profile_href
                }
            else:
                res = {
                    "status": "unauthenticated",
                    "account": account,
                    "logged_in": False,
                    "message": "Belum login atau sesi telah berakhir"
                }
            print(json.dumps(res, indent=2))
            await context.close()
            return is_auth
        except Exception as e:
            print(json.dumps({"status": "error", "account": account, "message": str(e)}, indent=2))
            return False

async def do_post(text: str, account: str = "rochiyat", headless: bool = False):
    if not text or not text.strip():
        print("[ERROR] Teks postingan kosong.", file=sys.stderr)
        return False

    print(f"Mempersiapkan publikasi postingan ke LinkedIn (Akun: {account})...")
    async with async_playwright() as p:
        context = await launch_context(p, account=account, headless=headless)
        page = context.pages[0] if context.pages else await context.new_page()
        try:
            await page.goto("https://www.linkedin.com/feed/", wait_until="domcontentloaded", timeout=30000)
            await page.wait_for_timeout(3000)

            if not await check_is_logged_in(context, page):
                print(f"[ERROR] Sesi akun '{account}' belum aktif. Jalankan 'login --account {account}' terlebih dahulu.", file=sys.stderr)
                await context.close()
                return False

            # Click "Start a post" button
            start_btn = None
            selectors = [
                'button:has-text("Start a post")',
                'button:has-text("Mulai postingan")',
                'button:has-text("Mulai buat postingan")',
                'div.share-box-feed-entry__wrapper button',
                'button.artdeco-button--tertiary.share-box-feed-entry__trigger'
            ]
            for sel in selectors:
                try:
                    el = await page.query_selector(sel)
                    if el:
                        start_btn = el
                        break
                except Exception:
                    continue

            if not start_btn:
                raise Exception("Tombol 'Start a post' tidak ditemukan di LinkedIn feed.")

            await start_btn.click()
            await page.wait_for_timeout(2000)

            # Find post editor textbox
            editor_selectors = [
                'div[role="textbox"][contenteditable="true"]',
                'div.editor-content div.ql-editor',
                'div.ql-editor',
                'div[data-placeholder*="What do you want to talk about?"]',
                'div[data-placeholder*="Apa yang ingin Anda bicarakan?"]'
            ]
            editor_box = None
            for esel in editor_selectors:
                try:
                    eel = await page.wait_for_selector(esel, timeout=3000)
                    if eel:
                        editor_box = eel
                        break
                except Exception:
                    continue

            if not editor_box:
                raise Exception("Kotak teks editor LinkedIn tidak ditemukan.")

            await editor_box.click()
            await page.wait_for_timeout(500)
            await editor_box.type(text, delay=15)
            await page.wait_for_timeout(1500)

            # Click "Post" button
            post_btn = None
            post_selectors = [
                'button.share-actions__primary-action',
                'button:has-text("Post")',
                'button:has-text("Posting")',
                'button[data-id="share-box__submit-btn"]'
            ]
            for psel in post_selectors:
                try:
                    pel = await page.query_selector(psel)
                    if pel:
                        post_btn = pel
                        break
                except Exception:
                    continue

            if not post_btn:
                raise Exception("Tombol publikasi 'Post' tidak ditemukan.")

            await post_btn.click()
            print("Menunggu konfirmasi publikasi...")
            await page.wait_for_timeout(5000)
            print("[SUCCESS] Postingan berhasil dipublikasikan ke LinkedIn!")
            await context.close()
            return True
        except Exception as e:
            print(f"[ERROR] Gagal memposting ke LinkedIn: {e}", file=sys.stderr)
            err_img = SCRIPT_DIR / "last_error.png"
            try:
                await page.screenshot(path=str(err_img))
                print(f"Screenshot error disimpan di: {err_img}")
            except Exception:
                pass
            await context.close()
            return False

def clean_cookie_for_playwright(c, default_domain):
    domain = c.get("domain") or default_domain
    if domain.startswith("https://") or domain.startswith("http://"):
        domain = domain.split("://")[1].split("/")[0]
    name = str(c.get("name", "")).strip()
    value = str(c.get("value", "")).strip()

    is_secure = True if c.get("secure") is None else bool(c["secure"])
    is_http_only = True if name in ("li_at", "liap") and c.get("httpOnly") is None else bool(c.get("httpOnly", False))
    same_site = "None" if name in ("li_at", "bcookie", "bscookie") and not c.get("sameSite") else None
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
    if "expires" in c and isinstance(c["expires"], (int, float)) and c["expires"] > 0:
        clean["expires"] = float(c["expires"])
    return clean

async def do_import_cookies(cookie_input: str, account: str = "rochiyat"):
    cookies_to_add = []
    default_domain = ".linkedin.com"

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
        if "=" in text:
            for part in text.split(";"):
                part = part.strip()
                if "=" in part:
                    k, v = part.split("=", 1)
                    cookies_to_add.append(clean_cookie_for_playwright({"name": k.strip(), "value": v.strip()}, default_domain))
        else:
            cookies_to_add.append(clean_cookie_for_playwright({
                "name": "li_at",
                "value": text,
                "httpOnly": True,
                "secure": True,
            }, default_domain))

    if not cookies_to_add:
        print("[ERROR] Tidak ada data cookie yang valid ditemukan.", file=sys.stderr)
        return False

    async with async_playwright() as pw:
        context = await launch_context(pw, account=account, headless=True)
        await context.add_cookies(cookies_to_add)
        page = context.pages[0] if context.pages else await context.new_page()
        await page.goto("https://www.linkedin.com/feed/", wait_until="domcontentloaded")
        await page.wait_for_timeout(3000)
        await context.close()

    print(f"[SUCCESS] Berhasil menyuntikkan {len(cookies_to_add)} cookie ke profil LinkedIn '{account}'!")
    print("Memverifikasi status login...")
    await do_status(account=account)
    return True

def main():
    common_parser = argparse.ArgumentParser(add_help=False)
    common_parser.add_argument("--account", default="rochiyat", help="Nama profil/akun LinkedIn (default: rochiyat)")

    parser = argparse.ArgumentParser(description="LinkedIn Manager (Playwright Browser Automation)", parents=[common_parser])
    subparsers = parser.add_subparsers(dest="command", help="Sub-commands")

    subparsers.add_parser("login", parents=[common_parser], help="Buka browser Chrome untuk login ke LinkedIn")
    subparsers.add_parser("status", parents=[common_parser], help="Cek status login profil LinkedIn")

    import_parser = subparsers.add_parser("import-cookies", parents=[common_parser], help="Impor cookie dari file JSON, string cookie, atau nilai li_at")
    import_parser.add_argument("--file", help="Path file cookies.json")
    import_parser.add_argument("--value", help="Nilai cookie (li_at token atau format k=v; k2=v2)")

    post_parser = subparsers.add_parser("post", parents=[common_parser], help="Posting update teks ke LinkedIn feed")
    post_parser.add_argument("--text", required=True, help="Teks postingan")
    post_parser.add_argument("--headless", action="store_true", help="Jalankan di background tanpa jendela browser")

    args = parser.parse_args()
    account = getattr(args, "account", "rochiyat")

    if args.command == "login":
        asyncio.run(do_login(account=account))
    elif args.command == "status":
        asyncio.run(do_status(account=account))
    elif args.command == "import-cookies":
        cookie_data = args.file or args.value
        if not cookie_data:
            print("[ERROR] Harap berikan --file <path/to/cookies.json> atau --value <cookie_string>", file=sys.stderr)
            sys.exit(1)
        asyncio.run(do_import_cookies(cookie_data, account=account))
    elif args.command == "post":
        asyncio.run(do_post(args.text, account=account, headless=args.headless))
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
