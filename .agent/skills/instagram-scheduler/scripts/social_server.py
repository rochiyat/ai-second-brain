#!/usr/bin/env python3
"""
Social Publisher & Monitor Server for Instagram & Threads
Runs on http://localhost:5050
Provides a web-based control panel to monitor login sessions, sync cookies,
preview content, and execute posts to Instagram and Threads.
"""

import os
import sys
import json
import time
import asyncio
import subprocess
import threading
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent.parent
IG_SCRIPT = BASE_DIR / ".agent" / "skills" / "instagram-scheduler" / "scripts" / "instagram_scheduler.py"
THREADS_SCRIPT = BASE_DIR / ".agent" / "skills" / "threads-connector" / "threads_manager.py"
PYTHON_EXE = sys.executable

IMAGE_PATH = Path(r"C:\Users\ROCHIYAT\.gemini\antigravity\brain\612d586c-3c84-494e-b5b5-ba5986b382e6\ai_context_engine_ig_1789805766623.jpg")
CAPTION_PATH = Path(r"C:\Users\ROCHIYAT\.gemini\antigravity\brain\612d586c-3c84-494e-b5b5-ba5986b382e6\scratch\ig_caption.txt")
THREADS_JSON = Path(r"C:\Users\ROCHIYAT\.gemini\antigravity\brain\612d586c-3c84-494e-b5b5-ba5986b382e6\scratch\threads_posts.json")

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

logs_buffer = []
logs_lock = threading.Lock()

def add_log(msg: str):
    timestamp = time.strftime("%H:%M:%S")
    formatted = f"[{timestamp}] {msg}"
    try:
        print(formatted)
    except Exception:
        pass
    with logs_lock:
        logs_buffer.append(formatted)
        if len(logs_buffer) > 200:
            logs_buffer.pop(0)

# Global status cache
status_cache = {
    "instagram": {"logged_in": False, "user_id": None, "checked_at": 0},
    "threads": {"logged_in": False, "user_id": None, "checked_at": 0},
    "active_account": "rochiyat"
}

def check_account_status(account="rochiyat"):
    # Check Instagram
    try:
        cmd = [str(PYTHON_EXE), str(IG_SCRIPT), "status", "--account", account]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        is_ig = "✓ Status: LOGGED IN" in res.stdout
        uid = None
        for line in res.stdout.splitlines():
            if "User ID:" in line:
                uid = line.split("User ID:")[-1].strip()
        status_cache["instagram"] = {"logged_in": is_ig, "user_id": uid, "checked_at": time.time()}
    except Exception as e:
        status_cache["instagram"] = {"logged_in": False, "error": str(e), "checked_at": time.time()}

    # Check Threads
    try:
        cmd = [str(PYTHON_EXE), str(THREADS_SCRIPT), "status", "--account", account]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        try:
            data = json.loads(res.stdout)
            is_th = data.get("logged_in", False)
            uid_th = data.get("user_id")
        except Exception:
            is_th = "authenticated" in res.stdout
            uid_th = None
        status_cache["threads"] = {"logged_in": is_th, "user_id": uid_th, "checked_at": time.time()}
    except Exception as e:
        status_cache["threads"] = {"logged_in": False, "error": str(e), "checked_at": time.time()}

class SocialMonitorHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # Suppress standard logging to keep console clean
        pass

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/" or path == "/index.html":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML_TEMPLATE.encode("utf-8"))
            return

        elif path == "/api/status":
            account = parse_qs(parsed.query).get("account", ["rochiyat"])[0]
            # Refresh if older than 10 seconds
            if time.time() - status_cache["instagram"].get("checked_at", 0) > 10:
                threading.Thread(target=check_account_status, args=(account,)).start()

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(status_cache).encode("utf-8"))
            return

        elif path == "/api/check-now":
            account = parse_qs(parsed.query).get("account", ["rochiyat"])[0]
            check_account_status(account)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(status_cache).encode("utf-8"))
            return

        elif path == "/api/logs":
            with logs_lock:
                logs_copy = list(logs_buffer)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"logs": logs_copy}).encode("utf-8"))
            return

        elif path == "/api/image":
            if IMAGE_PATH.exists():
                self.send_response(200)
                self.send_header("Content-Type", "image/jpeg")
                self.end_headers()
                with open(IMAGE_PATH, "rb") as f:
                    self.wfile.write(f.read())
                return
            else:
                self.send_error(404, "Image not found")
                return

        elif path == "/api/content":
            cap = ""
            if CAPTION_PATH.exists():
                cap = CAPTION_PATH.read_text(encoding="utf-8")
            threads = []
            if THREADS_JSON.exists():
                try:
                    threads = json.loads(THREADS_JSON.read_text(encoding="utf-8"))
                except Exception:
                    pass
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"caption": cap, "threads": threads}).encode("utf-8"))
            return

        self.send_error(404, "Not Found")

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        content_len = int(self.headers.get("Content-Length", 0))
        post_body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"
        try:
            payload = json.loads(post_body)
        except Exception:
            payload = {}

        account = payload.get("account", "rochiyat")

        if path == "/api/sync" or path == "/api/save-session":
            sessionid = payload.get("sessionid", "").strip()
            ds_user_id = payload.get("ds_user_id", "").strip()
            raw_cookies = payload.get("cookies", "").strip()

            cookie_val = ""
            if sessionid:
                cookie_val += f"sessionid={sessionid}; "
            if ds_user_id:
                cookie_val += f"ds_user_id={ds_user_id}; "
            if raw_cookies:
                cookie_val += raw_cookies

            if not cookie_val:
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "message": "Cookie/SessionID kosong"}).encode("utf-8"))
                return

            add_log(f"Menyimpan cookie untuk akun @{account}...")
            # Import to Instagram
            cmd_ig = [str(PYTHON_EXE), str(IG_SCRIPT), "import-cookies", "--account", account, "--value", cookie_val]
            res_ig = subprocess.run(cmd_ig, capture_output=True, text=True)
            add_log(f"IG import output: {res_ig.stdout.strip() or res_ig.stderr.strip()}")

            # Import to Threads
            cmd_th = [str(PYTHON_EXE), str(THREADS_SCRIPT), "import-cookies", "--account", account, "--value", cookie_val]
            res_th = subprocess.run(cmd_th, capture_output=True, text=True)
            add_log(f"Threads import output: {res_th.stdout.strip() or res_th.stderr.strip()}")

            # Re-check status
            check_account_status(account)

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({
                "success": True,
                "message": "Cookie berhasil diimpor!",
                "status": status_cache
            }).encode("utf-8"))
            return

        elif path == "/api/open-chrome":
            add_log(f"Membuka Chrome interaktif untuk login akun @{account}...")
            def run_login():
                cmd = [str(PYTHON_EXE), str(IG_SCRIPT), "login", "--account", account]
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                for line in iter(proc.stdout.readline, ""):
                    if line:
                        add_log(f"[Chrome Login] {line.strip()}")
                proc.stdout.close()
                proc.wait()
                add_log(f"Selesai proses login Chrome untuk @{account}.")
                check_account_status(account)

            threading.Thread(target=run_login, daemon=True).start()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"success": True, "message": "Jendela Chrome sedang dibuka..."}).encode("utf-8"))
            return

        elif path == "/api/publish/instagram":
            add_log(f"Memulai posting ke Instagram @{account}...")
            def run_post_ig():
                cmd = [
                    str(PYTHON_EXE), str(IG_SCRIPT), "post",
                    "--account", account,
                    "--image", str(IMAGE_PATH),
                    "--caption-file", str(CAPTION_PATH)
                ]
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                for line in iter(proc.stdout.readline, ""):
                    if line:
                        add_log(f"[IG Post] {line.strip()}")
                proc.stdout.close()
                proc.wait()
                if proc.returncode == 0:
                    add_log(f"✓ Berhasil posting ke Instagram feed @{account}!")
                else:
                    add_log(f"✗ Gagal posting ke Instagram feed @{account} (exit {proc.returncode}).")

            threading.Thread(target=run_post_ig, daemon=True).start()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"success": True, "message": "Proses posting Instagram dimulai!"}).encode("utf-8"))
            return

        elif path == "/api/publish/threads":
            add_log(f"Memulai posting ke Threads @{account}...")
            def run_post_th():
                cmd = [
                    str(PYTHON_EXE), str(THREADS_SCRIPT), "post-thread",
                    "--account", account,
                    "--file", str(THREADS_JSON)
                ]
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                for line in iter(proc.stdout.readline, ""):
                    if line:
                        add_log(f"[Threads Post] {line.strip()}")
                proc.stdout.close()
                proc.wait()
                if proc.returncode == 0:
                    add_log(f"✓ Berhasil posting utas (4 parts) ke Threads @{account}!")
                else:
                    add_log(f"✗ Gagal posting ke Threads @{account} (exit {proc.returncode}).")

            threading.Thread(target=run_post_th, daemon=True).start()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"success": True, "message": "Proses posting Threads dimulai!"}).encode("utf-8"))
            return

        elif path == "/api/publish/all":
            add_log(f"Memulai publikasi paralel ke Instagram & Threads @{account}...")
            def run_all():
                # Instagram
                cmd_ig = [
                    str(PYTHON_EXE), str(IG_SCRIPT), "post",
                    "--account", account,
                    "--image", str(IMAGE_PATH),
                    "--caption-file", str(CAPTION_PATH)
                ]
                p_ig = subprocess.Popen(cmd_ig, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                for line in iter(p_ig.stdout.readline, ""):
                    if line:
                        add_log(f"[IG] {line.strip()}")
                p_ig.stdout.close()
                p_ig.wait()

                # Threads
                cmd_th = [
                    str(PYTHON_EXE), str(THREADS_SCRIPT), "post-thread",
                    "--account", account,
                    "--file", str(THREADS_JSON)
                ]
                p_th = subprocess.Popen(cmd_th, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                for line in iter(p_th.stdout.readline, ""):
                    if line:
                        add_log(f"[Threads] {line.strip()}")
                p_th.stdout.close()
                p_th.wait()
                add_log("✓ Selesai publikasi ke seluruh channel!")

            threading.Thread(target=run_all, daemon=True).start()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"success": True, "message": "Proses publikasi gabungan dimulai!"}).encode("utf-8"))
            return

        self.send_error(404, "Not Found")

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Social Publishing Hub & Monitor — @rochiyat</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <style>
    body { background-color: #0f172a; color: #f8fafc; font-family: system-ui, -apple-system, sans-serif; }
    .glass { background: rgba(30, 41, 59, 0.7); backdrop-filter: blur(12px); border: 1px solid rgba(255, 255, 255, 0.1); }
    pre { font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }
  </style>
</head>
<body class="p-4 md:p-8">
  <div class="max-w-6xl mx-auto space-y-6">

    <!-- Header -->
    <header class="flex flex-col md:flex-row md:items-center justify-between gap-4 glass p-6 rounded-2xl">
      <div>
        <div class="flex items-center gap-3">
          <span class="text-2xl">⚡</span>
          <h1 class="text-2xl font-bold tracking-tight">Social Publishing & Monitor Hub</h1>
        </div>
        <p class="text-slate-400 text-sm mt-1">Monitoring status sesi & publikasi konten harian AI Second Brain</p>
      </div>
      <div class="flex items-center gap-3">
        <span class="text-xs px-3 py-1.5 rounded-full bg-slate-800 border border-slate-700 font-mono text-slate-300">
          Akun Target: <strong class="text-emerald-400">@rochiyat</strong>
        </span>
        <button onclick="checkStatusNow()" class="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 rounded-xl text-sm font-medium transition flex items-center gap-2">
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"/></svg>
          Refresh Status
        </button>
      </div>
    </header>

    <!-- Status Cards -->
    <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
      <!-- IG Status -->
      <div class="glass p-6 rounded-2xl space-y-3 relative overflow-hidden">
        <div class="flex items-center justify-between">
          <span class="text-sm font-semibold uppercase tracking-wider text-slate-400">Instagram</span>
          <span id="ig-badge" class="px-2.5 py-1 rounded-full text-xs font-semibold bg-amber-500/10 text-amber-400 border border-amber-500/20">Checking...</span>
        </div>
        <div class="text-xl font-bold" id="ig-account">@rochiyat</div>
        <p class="text-xs text-slate-400" id="ig-details">User ID: Memeriksa...</p>
      </div>

      <!-- Threads Status -->
      <div class="glass p-6 rounded-2xl space-y-3 relative overflow-hidden">
        <div class="flex items-center justify-between">
          <span class="text-sm font-semibold uppercase tracking-wider text-slate-400">Threads</span>
          <span id="th-badge" class="px-2.5 py-1 rounded-full text-xs font-semibold bg-amber-500/10 text-amber-400 border border-amber-500/20">Checking...</span>
        </div>
        <div class="text-xl font-bold" id="th-account">@rochiyat</div>
        <p class="text-xs text-slate-400" id="th-details">User ID: Memeriksa...</p>
      </div>

      <!-- Quick Actions -->
      <div class="glass p-6 rounded-2xl space-y-3">
        <span class="text-sm font-semibold uppercase tracking-wider text-slate-400">Pusat Eksekusi</span>
        <div class="grid grid-cols-1 gap-2 pt-1">
          <button onclick="publishAll()" class="w-full py-2.5 bg-emerald-600 hover:bg-emerald-500 rounded-xl font-bold text-sm transition shadow-lg shadow-emerald-900/30">
            🚀 Posting ke Instagram & Threads
          </button>
        </div>
      </div>
    </div>

    <!-- Main Content: Preview & Connection Tools -->
    <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">
      <!-- Left Column: Content Preview (7 cols) -->
      <div class="lg:col-span-7 space-y-6">
        <div class="glass p-6 rounded-2xl space-y-4">
          <h2 class="text-lg font-bold flex items-center gap-2">
            <span>🖼️</span> Preview Konten Siap Terbit
          </h2>
          
          <!-- Image -->
          <div class="rounded-xl overflow-hidden border border-slate-700 bg-slate-900 max-w-sm mx-auto">
            <img src="/api/image" alt="AI Context Engine Visual" class="w-full object-cover">
          </div>

          <!-- IG Caption Preview -->
          <div class="space-y-2">
            <label class="text-xs font-semibold uppercase tracking-wider text-slate-400">Caption Instagram</label>
            <div id="caption-box" class="p-3 bg-slate-950/60 rounded-xl text-xs text-slate-300 max-h-48 overflow-y-auto whitespace-pre-wrap leading-relaxed border border-slate-800"></div>
          </div>

          <!-- Threads Preview -->
          <div class="space-y-2">
            <label class="text-xs font-semibold uppercase tracking-wider text-slate-400">Utas Threads (4 Bagian)</label>
            <div id="threads-box" class="space-y-2"></div>
          </div>
        </div>
      </div>

      <!-- Right Column: Authentication & Monitor Tools (5 cols) -->
      <div class="lg:col-span-5 space-y-6">
        
        <!-- Connection Bridge -->
        <div class="glass p-6 rounded-2xl space-y-4">
          <h2 class="text-lg font-bold flex items-center gap-2">
            <span>🔗</span> Sinkronisasi Sesi Browser
          </h2>
          <p class="text-xs text-slate-400 leading-relaxed">
            Jika Anda sudah login di Chrome browser biasa Anda, pilih salah satu opsi di bawah untuk menyambungkan sesi ke Second Brain:
          </p>

          <!-- Option 1: Quick Paste Session ID -->
          <div class="p-4 rounded-xl bg-slate-900/60 border border-slate-800 space-y-3">
            <div class="text-xs font-semibold text-indigo-400">Opsi A: Masukkan Session ID / Cookies</div>
            <div class="space-y-2">
              <input id="inp-sessionid" type="text" placeholder="sessionid (misal: 631385293%3A...)" class="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-indigo-500">
              <input id="inp-userid" type="text" placeholder="ds_user_id (misal: 631385293)" value="631385293" class="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-indigo-500">
              <button onclick="submitSession()" class="w-full py-2 bg-indigo-600 hover:bg-indigo-500 rounded-lg text-xs font-semibold transition">
                Simpan & Verifikasi Sesi
              </button>
            </div>
          </div>

          <!-- Option 2: Launch Dedicated Interactive Chrome -->
          <div class="p-4 rounded-xl bg-slate-900/60 border border-slate-800 space-y-3">
            <div class="text-xs font-semibold text-emerald-400">Opsi B: Buka Jendela Chrome Monitoring</div>
            <p class="text-[11px] text-slate-400">Membuka jendela Chrome terhubung langsung ke profil sistem untuk login satu kali.</p>
            <button onclick="openChromeLogin()" class="w-full py-2 bg-slate-800 hover:bg-slate-700 border border-slate-700 rounded-lg text-xs font-semibold transition flex items-center justify-center gap-2">
              <svg class="w-4 h-4 text-emerald-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14"/></svg>
              Buka Chrome Otomatis
            </button>
          </div>

          <!-- Option 3: Bookmarklet -->
          <div class="p-4 rounded-xl bg-slate-900/60 border border-slate-800 space-y-2">
            <div class="text-xs font-semibold text-amber-400">Opsi C: 1-Click Sync Bookmarklet</div>
            <p class="text-[11px] text-slate-400">Buka tab Instagram Anda, lalu copy & paste kode ini di Console DevTools (F12) untuk sync instan:</p>
            <div class="relative">
              <input readonly value="fetch('http://localhost:5050/api/sync',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({cookies:document.cookie})}).then(r=>r.json()).then(d=>alert(d.message));" class="w-full bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1.5 text-[10px] font-mono text-amber-300 select-all">
            </div>
          </div>
        </div>

        <!-- Live Terminal Log -->
        <div class="glass p-6 rounded-2xl space-y-3">
          <div class="flex items-center justify-between">
            <h2 class="text-sm font-bold uppercase tracking-wider text-slate-400 flex items-center gap-2">
              <span>📟</span> Live Server Log
            </h2>
            <span class="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></span>
          </div>
          <div id="log-box" class="h-44 p-3 bg-slate-950/80 rounded-xl text-[11px] text-slate-400 overflow-y-auto space-y-1 font-mono border border-slate-800">
            <div>[System] Server monitoring aktif pada port 5050...</div>
          </div>
        </div>

      </div>
    </div>

  </div>

  <script>
    async function fetchStatus() {
      try {
        const res = await fetch('/api/status?account=rochiyat');
        const data = await res.json();
        updateBadges(data);
      } catch (e) {
        console.error(e);
      }
    }

    async function checkStatusNow() {
      try {
        const res = await fetch('/api/check-now?account=rochiyat');
        const data = await res.json();
        updateBadges(data);
      } catch (e) {
        alert('Gagal refresh status: ' + e);
      }
    }

    function updateBadges(data) {
      const ig = data.instagram || {};
      const th = data.threads || {};

      const igBadge = document.getElementById('ig-badge');
      const igDetails = document.getElementById('ig-details');
      if (ig.logged_in) {
        igBadge.className = 'px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20';
        igBadge.innerText = 'Aktif (Logged In)';
        igDetails.innerText = 'User ID: ' + (ig.user_id || 'Terdeteksi');
      } else {
        igBadge.className = 'px-2.5 py-1 rounded-full text-xs font-semibold bg-rose-500/10 text-rose-400 border border-rose-500/20';
        igBadge.innerText = 'Belum Login';
        igDetails.innerText = 'Sesi belum tersimpan di profil lokal';
      }

      const thBadge = document.getElementById('th-badge');
      const thDetails = document.getElementById('th-details');
      if (th.logged_in) {
        thBadge.className = 'px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20';
        thBadge.innerText = 'Aktif (Logged In)';
        thDetails.innerText = 'User ID: ' + (th.user_id || 'Terdeteksi');
      } else {
        thBadge.className = 'px-2.5 py-1 rounded-full text-xs font-semibold bg-rose-500/10 text-rose-400 border border-rose-500/20';
        thBadge.innerText = 'Belum Login';
        thDetails.innerText = 'Sesi belum tersimpan di profil lokal';
      }
    }

    async function submitSession() {
      const s = document.getElementById('inp-sessionid').value.trim();
      const u = document.getElementById('inp-userid').value.trim();
      if (!s) {
        alert('Masukkan sessionid terlebih dahulu!');
        return;
      }
      try {
        const res = await fetch('/api/save-session', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({sessionid: s, ds_user_id: u, account: 'rochiyat'})
        });
        const d = await res.json();
        alert(d.message);
        checkStatusNow();
      } catch (e) {
        alert('Error: ' + e);
      }
    }

    async function openChromeLogin() {
      try {
        const res = await fetch('/api/open-chrome', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({account: 'rochiyat'})
        });
        const d = await res.json();
        alert(d.message);
      } catch (e) {
        alert('Error: ' + e);
      }
    }

    async function publishAll() {
      if (!confirm('Publikasikan konten ini sekarang ke Instagram dan Threads @rochiyat?')) return;
      try {
        const res = await fetch('/api/publish/all', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({account: 'rochiyat'})
        });
        const d = await res.json();
        alert(d.message);
      } catch (e) {
        alert('Error: ' + e);
      }
    }

    async function loadContent() {
      try {
        const res = await fetch('/api/content');
        const data = await res.json();
        document.getElementById('caption-box').innerText = data.caption || '';
        const thBox = document.getElementById('threads-box');
        thBox.innerHTML = '';
        (data.threads || []).forEach((t, idx) => {
          const div = document.createElement('div');
          div.className = 'p-3 bg-slate-950/60 rounded-xl text-xs text-slate-300 border border-slate-800';
          div.innerHTML = `<span class="text-indigo-400 font-bold block mb-1">Slide ${idx+1}/4</span>` + t;
          thBox.appendChild(div);
        });
      } catch (e) {
        console.error(e);
      }
    }

    async function pollLogs() {
      try {
        const res = await fetch('/api/logs');
        const data = await res.json();
        const box = document.getElementById('log-box');
        box.innerHTML = (data.logs || []).map(l => `<div>${l}</div>`).join('');
        box.scrollTop = box.scrollHeight;
      } catch (e) {}
    }

    fetchStatus();
    loadContent();
    setInterval(fetchStatus, 5000);
    setInterval(pollLogs, 1500);
  </script>
</body>
</html>
"""

def run_server(port=5050):
    server = ThreadingHTTPServer(("0.0.0.0", port), SocialMonitorHandler)
    add_log(f"Social Monitor Server aktif di http://localhost:{port}")
    add_log("Mengecek status awal akun @rochiyat...")
    threading.Thread(target=check_account_status, args=("rochiyat",)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5050
    run_server(port)
