#!/usr/bin/env python3
"""
Threads Manager (Option B - Local Browser Automation via Playwright)
Allows logging in, checking login status, and posting single posts or multi-part threads to threads.net.
Strictly follows No Em-Dash rule.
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

def get_profile_dir(account: str = "lingkarayah") -> Path:
    acc = (account or "lingkarayah").strip().lower().lstrip("@")
    if acc in ("default", "lingkarayah", "lingkarayah.id"):
        return SCRIPT_DIR / "browser_profile"
    return SCRIPT_DIR / f"browser_profile_{acc}"

async def launch_context(playwright_instance, account: str = "lingkarayah", headless: bool = True):
    p_dir = get_profile_dir(account)
    p_dir.mkdir(parents=True, exist_ok=True)
    context = await playwright_instance.chromium.launch_persistent_context(
        user_data_dir=str(p_dir),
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
        has_session = any(c.get('name') in ('sessionid', 'ds_user_id') for c in cookies)
        if not has_session:
            return False

        if page and not page.is_closed():
            # Check for navigation bar or create button that only appears when logged in
            create_btn = await page.query_selector('svg[aria-label="Create"], [aria-label="Create"], [aria-label="New thread"]')
            activity_btn = await page.query_selector('[aria-label="Activity"], a[href="/activity"]')
            login_btn = await page.query_selector('a[href*="/login"]')
            if create_btn or activity_btn:
                return True
            if login_btn:
                return False

        return has_session
    except Exception:
        return False

async def do_login(account: str = "lingkarayah"):
    p_dir = get_profile_dir(account)
    print(f"Membuka browser Google Chrome untuk login Threads (Akun: {account})...")
    print("Folder profil:", p_dir)
    async with async_playwright() as p:
        context = await launch_context(p, account=account, headless=False)
        page = context.pages[0] if context.pages else await context.new_page()
        await page.goto("https://www.threads.net/login", wait_until="domcontentloaded")
        print("\n" + "=" * 60)
        print("PETUNJUK LOGIN:")
        print("1. Jendela browser Chrome telah terbuka di layar Anda.")
        print(f"2. Silakan login ke akun Threads Anda ({account}).")
        print("3. Jendela browser akan tetap terbuka sampai Anda selesai login.")
        print("4. Begitu Anda berhasil login, skrip akan otomatis mendeteksi dan menyimpan sesi.")
        print("=" * 60 + "\n")

        start_time = time.time()
        logged_in = False
        while time.time() - start_time < 600: # 10 minutes timeout
            try:
                if not context.pages:
                    print("[INFO] Jendela browser ditutup oleh pengguna.")
                    break

                for p_cur in list(context.pages):
                    if await check_is_logged_in(context, p_cur):
                        logged_in = True
                        print("\n[OK] Berhasil terdeteksi login ke Threads!")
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
            print(f"[SUCCESS] Sesi login akun '{account}' tersimpan permanen di folder profil lokal!")
            return True
        else:
            print("[INFO] Sesi browser ditutup.")
            return False

async def do_status(account: str = "lingkarayah"):
    async with async_playwright() as p:
        try:
            context = await launch_context(p, account=account, headless=True)
            page = context.pages[0] if context.pages else await context.new_page()
            await page.goto("https://www.threads.net/", wait_until="domcontentloaded", timeout=30000)
            await page.wait_for_timeout(4000)

            is_auth = await check_is_logged_in(context, page)
            if is_auth:
                profile_link = await page.query_selector('a[href^="/@"]')
                profile_href = await profile_link.get_attribute("href") if profile_link else None
                res = {"status": "authenticated", "account": account, "logged_in": True, "url": page.url, "username": profile_href}
            else:
                res = {"status": "unauthenticated", "account": account, "logged_in": False, "message": "Belum login atau sesi telah berakhir"}
            print(json.dumps(res, indent=2))
            await context.close()
        except Exception as e:
            print(json.dumps({"status": "error", "account": account, "message": str(e)}, indent=2))

async def do_post_thread(posts, account: str = "lingkarayah", headless: bool = False):
    if not posts:
        print("[ERROR] Tidak ada konten postingan yang diberikan.", file=sys.stderr)
        return False

    print(f"Mempersiapkan publikasi thread akun '{account}' ({len(posts)} bagian)...")
    async with async_playwright() as p:
        context = await launch_context(p, account=account, headless=headless)
        page = context.pages[0] if context.pages else await context.new_page()
        try:
            await page.goto("https://www.threads.net/", wait_until="domcontentloaded", timeout=30000)
            await page.wait_for_timeout(3000)

            if not await check_is_logged_in(context, page):
                print("[ERROR] Sesi login belum aktif. Silakan jalankan login terlebih dahulu.", file=sys.stderr)
                await context.close()
                return False

            # Click compose button
            compose_btn = None
            selectors = [
                'svg[aria-label="Create"]',
                '[aria-label="Create"]',
                'div:has-text("Start a thread...")',
                '[aria-label="New thread"]',
                'div[role="button"]:has-text("Start a thread")',
            ]
            for sel in selectors:
                try:
                    el = await page.wait_for_selector(sel, timeout=3000)
                    if el:
                        compose_btn = el
                        break
                except Exception:
                    continue

            if not compose_btn:
                print("[INFO] Mencoba membuka compose dialog via keyboard shortcut 'c'...")
                await page.keyboard.press("c")
                await page.wait_for_timeout(1500)
            else:
                await compose_btn.click()
                await page.wait_for_timeout(1500)

            # Type each post in the thread
            for i, post_text in enumerate(posts):
                print(f"Mengetik bagian {i+1}/{len(posts)}...")
                textboxes = await page.query_selector_all('[contenteditable="true"], [role="textbox"]')
                if not textboxes:
                    raise Exception("Kotak input teks Threads tidak ditemukan.")

                target_box = textboxes[-1]
                await target_box.click()
                await page.wait_for_timeout(500)

                await target_box.type(post_text, delay=15)
                await page.wait_for_timeout(1000)

                if i < len(posts) - 1:
                    add_btn = None
                    add_selectors = [
                        '[aria-label="Add to thread"]',
                        'div:has-text("Add to thread")',
                        'span:has-text("Add to thread")',
                    ]
                    for asel in add_selectors:
                        try:
                            ael = await page.query_selector(asel)
                            if ael:
                                add_btn = ael
                                break
                        except Exception:
                            continue
                    if add_btn:
                        await add_btn.click()
                        await page.wait_for_timeout(1000)
                    else:
                        print(f"[WARN] Tombol 'Add to thread' tidak ditemukan untuk bagian {i+2}.")

            print("Mencari tombol 'Post'...")
            post_btn = None
            post_selectors = [
                'div[role="button"]:has-text("Post")',
                'button:has-text("Post")',
                '[aria-label="Post"]',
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
                raise Exception("Tombol 'Post' tidak ditemukan.")

            await post_btn.click()
            print("Menunggu konfirmasi publikasi...")
            await page.wait_for_timeout(6000)
            print("[SUCCESS] Utas thread berhasil dipublikasikan ke Threads!")
            await context.close()
            return True
        except Exception as e:
            print(f"[ERROR] Gagal memposting: {e}", file=sys.stderr)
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
    if "expires" in c and isinstance(c["expires"], (int, float)) and c["expires"] > 0:
        clean["expires"] = float(c["expires"])
    return clean

async def do_import_cookies(cookie_input: str, account: str = "lingkarayah"):
    cookies_to_add = []
    default_domain = ".threads.net"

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
        for part in text.split(";"):
            part = part.strip()
            if "=" in part:
                k, v = part.split("=", 1)
                # add for threads.net
                cookies_to_add.append(clean_cookie_for_playwright({"name": k.strip(), "value": v.strip()}, ".threads.net"))
                # add for threads.com
                cookies_to_add.append(clean_cookie_for_playwright({"name": k.strip(), "value": v.strip()}, ".threads.com"))
                # also add for instagram.com
                cookies_to_add.append(clean_cookie_for_playwright({"name": k.strip(), "value": v.strip()}, ".instagram.com"))

    if not cookies_to_add:
        print("[ERROR] Tidak ada data cookie yang valid ditemukan.", file=sys.stderr)
        return False

    async with async_playwright() as pw:
        context = await launch_context(pw, account=account, headless=True)
        await context.add_cookies(cookies_to_add)
        page = context.pages[0] if context.pages else await context.new_page()
        await page.goto("https://www.threads.net/", wait_until="domcontentloaded")
        await page.wait_for_timeout(3000)
        await context.close()

    print(f"[SUCCESS] Berhasil menyuntikkan {len(cookies_to_add)} cookie ke profil Threads '{account}'!")
    print("Memverifikasi status login...")
    await do_status(account=account)
    return True

def main():
    common_parser = argparse.ArgumentParser(add_help=False)
    common_parser.add_argument("--account", default="lingkarayah", help="Nama profil/akun Threads (misal: lingkarayah, rochiyat)")

    parser = argparse.ArgumentParser(description="Threads Manager (Option B - Local Browser Automation)", parents=[common_parser])
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("login", parents=[common_parser], help="Buka browser untuk login ke Threads")
    subparsers.add_parser("status", parents=[common_parser], help="Cek status login profil Threads")

    import_parser = subparsers.add_parser("import-cookies", parents=[common_parser], help="Impor cookie dari file JSON atau format k=v; k2=v2")
    import_parser.add_argument("--file", help="Path file cookies.json")
    import_parser.add_argument("--value", help="String cookies (misal: sessionid=...; ds_user_id=...)")

    post_parser = subparsers.add_parser("post", parents=[common_parser], help="Posting pesan tunggal ke Threads")
    post_parser.add_argument("--text", required=True, help="Isi teks postingan")
    post_parser.add_argument("--headless", action="store_true", help="Jalankan di background")

    thread_parser = subparsers.add_parser("post-thread", parents=[common_parser], help="Posting utas (multi-part thread)")
    thread_parser.add_argument("--file", help="File JSON berisi array string postingan")
    thread_parser.add_argument("--parts", nargs="+", help="Daftar teks postingan dipisahkan spasi")
    thread_parser.add_argument("--headless", action="store_true", help="Jalankan di background")

    args = parser.parse_args()

    account = getattr(args, "account", "lingkarayah")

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
        asyncio.run(do_post_thread([args.text], account=account, headless=args.headless))
    elif args.command == "post-thread":
        posts = []
        if args.file:
            with open(args.file, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    posts = data
                elif isinstance(data, dict) and "posts" in data:
                    posts = data["posts"]
        elif args.parts:
            posts = args.parts
        else:
            print("[ERROR] Berikan --file atau --parts", file=sys.stderr)
            sys.exit(1)
        asyncio.run(do_post_thread(posts, account=account, headless=args.headless))
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
