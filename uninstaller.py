# -*- coding: utf-8 -*-
"""
PROJECT: SCIT-BOSS ADVANCED WINDOWS SOFTWARE UNINSTALLER
DEVELOP BY: SHAWN CHOWDHURY
WWW.SOFTKEYBAZAR.COM | WWW.SCITBOSS.COM | WWW.CRACKYBAY.COM

"""

import os
import sys
import re
import time
import shutil
import ctypes
import subprocess
import threading
import datetime
import winreg
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path

APP_TITLE = "SCIT-BOSS Advanced Uninstaller"
APP_VERSION = "3.1.0"
BRAND_URLS = "WWW.SOFTKEYBAZAR.COM  |  WWW.SCITBOSS.COM  |  WWW.CRACKYBAY.COM"

# ---------------------------------------------------------------------------
# THEMES
# ---------------------------------------------------------------------------
THEMES = {
    "dark": {
        "bg": "#0a0e14", "panel": "#111820", "card": "#182230", "card2": "#1f2b3a",
        "card3": "#263445", "fg": "#e6edf3", "muted": "#7d8b99", "accent": "#00d4ff",
        "accent2": "#7c3aed", "accent3": "#06b6d4", "good": "#10b981", "warn": "#f59e0b",
        "bad": "#ef4444", "border": "#2a3644", "border2": "#3a4859", "entry": "#0d1319",
        "sel": "#00d4ff", "hover": "#1f2b3a", "shadow": "#05080c", "titlebar": "#080b10",
    },
    "light": {
        "bg": "#eef2f7", "panel": "#ffffff", "card": "#ffffff", "card2": "#f7f9fc",
        "card3": "#eef2f7", "fg": "#0f172a", "muted": "#64748b", "accent": "#0284c7",
        "accent2": "#7c3aed", "accent3": "#0891b2", "good": "#059669", "warn": "#d97706",
        "bad": "#dc2626", "border": "#d8e0ea", "border2": "#c5d0dc", "entry": "#ffffff",
        "sel": "#0284c7", "hover": "#f1f5f9", "shadow": "#cbd5e1", "titlebar": "#d8e0ea",
    },
}

# ---------------------------------------------------------------------------
# UTILITIES
# ---------------------------------------------------------------------------
def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception:
        return False

def run_hidden(cmd, timeout=120):
    try:
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        p = subprocess.run(cmd, shell=True, capture_output=True, text=True,
                           startupinfo=si, timeout=timeout)
        return p.returncode == 0, (p.stdout or "") + (p.stderr or "")
    except Exception as e:
        return False, str(e)

def human_size(n):
    try:
        n = float(n)
    except Exception:
        return "-"
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} PB"

def safe_int(v):
    try:
        return int(v)
    except Exception:
        return 0

def now_str():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def safe_file_size(p):
    try:
        return os.path.getsize(p)
    except Exception:
        return 0

def dir_size(p):
    total = 0
    try:
        for root, dirs, files in os.walk(p):
            for f in files:
                total += safe_file_size(os.path.join(root, f))
    except Exception:
        pass
    return total

def _read_val(key, name):
    try:
        v, _ = winreg.QueryValueEx(key, name)
        return v
    except Exception:
        return None

# ---------------------------------------------------------------------------
# INSTALLED SOFTWARE SCAN
# ---------------------------------------------------------------------------
UNINSTALL_KEYS = [
    (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
    (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
    (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
]

def scan_installed_software():
    apps = {}
    for hive, path in UNINSTALL_KEYS:
        try:
            root = winreg.OpenKey(hive, path, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY)
        except OSError:
            try:
                root = winreg.OpenKey(hive, path, 0, winreg.KEY_READ)
            except OSError:
                continue
        try:
            i = 0
            while True:
                try:
                    sub = winreg.EnumKey(root, i)
                    i += 1
                except OSError:
                    break
                try:
                    sk = winreg.OpenKey(root, sub, 0, winreg.KEY_READ)
                except OSError:
                    continue
                try:
                    name = _read_val(sk, "DisplayName")
                    if not name:
                        continue
                    if _read_val(sk, "SystemComponent") == 1:
                        continue
                    if _read_val(sk, "ParentKeyName"):
                        continue
                    key_id = f"{'HKLM' if hive==winreg.HKEY_LOCAL_MACHINE else 'HKCU'}|{path}|{sub}"
                    if key_id in apps:
                        continue
                    arch = "32-bit" if "WOW6432Node" in path else "64-bit"
                    if hive == winreg.HKEY_CURRENT_USER:
                        arch = "64-bit"
                    size = _read_val(sk, "EstimatedSize")
                    size_bytes = safe_int(size) * 1024 if size else 0
                    apps[key_id] = {
                        "id": key_id, "name": str(name),
                        "publisher": str(_read_val(sk, "Publisher") or ""),
                        "version": str(_read_val(sk, "DisplayVersion") or ""),
                        "install_date": str(_read_val(sk, "InstallDate") or ""),
                        "install_location": str(_read_val(sk, "InstallLocation") or ""),
                        "size_bytes": size_bytes,
                        "uninstall": str(_read_val(sk, "UninstallString") or ""),
                        "quiet_uninstall": str(_read_val(sk, "QuietUninstallString") or ""),
                        "arch": arch,
                        "hive": "HKLM" if hive == winreg.HKEY_LOCAL_MACHINE else "HKCU",
                        "reg_path": path + "\\" + sub,
                    }
                finally:
                    try:
                        winreg.CloseKey(sk)
                    except Exception:
                        pass
        finally:
            try:
                winreg.CloseKey(root)
            except Exception:
                pass
    return sorted(apps.values(), key=lambda x: x["name"].lower())

# ---------------------------------------------------------------------------
# SYSTEM INFO
# ---------------------------------------------------------------------------
def system_info():
    info = {}
    try:
        info["computer"] = os.environ.get("COMPUTERNAME", "?")
        info["user"] = os.environ.get("USERNAME", "?")
        info["arch"] = os.environ.get("PROCESSOR_ARCHITECTURE", "?")
        info["admin"] = "Yes" if is_admin() else "No"
        info["windows"] = "Windows"
        try:
            k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                               r"SOFTWARE\Microsoft\Windows NT\CurrentVersion")
            info["windows"] = str(_read_val(k, "ProductName") or "Windows")
            build = _read_val(k, "CurrentBuild")
            if build:
                info["windows"] += f" (Build {build})"
            winreg.CloseKey(k)
        except Exception:
            pass
    except Exception:
        pass
    return info

def disk_free():
    try:
        total, used, free = shutil.disk_usage(os.environ.get("SystemDrive", "C:") + "\\")
        return free
    except Exception:
        return 0

# ---------------------------------------------------------------------------
# STARTUP
# ---------------------------------------------------------------------------
STARTUP_KEYS = [
    (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", "HKCU Run"),
    (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Run", "HKLM Run"),
    (winreg.HKEY_LOCAL_MACHINE, r"Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Run", "HKLM Run (32)"),
]

def scan_startup():
    entries = []
    for hive, path, label in STARTUP_KEYS:
        try:
            k = winreg.OpenKey(hive, path)
        except OSError:
            continue
        try:
            i = 0
            while True:
                try:
                    name, val, _ = winreg.EnumValue(k, i)
                    i += 1
                except OSError:
                    break
                entries.append({"name": name, "cmd": str(val), "source": label})
        finally:
            try:
                winreg.CloseKey(k)
            except Exception:
                pass
    try:
        startup_dir = Path(os.environ["APPDATA"]) / r"Microsoft\Windows\Start Menu\Programs\Startup"
        if startup_dir.exists():
            for f in startup_dir.iterdir():
                entries.append({"name": f.name, "cmd": str(f), "source": "Startup Folder"})
    except Exception:
        pass
    return entries

# ---------------------------------------------------------------------------
# SERVICES
# ---------------------------------------------------------------------------
def scan_services():
    services = []
    ok, out = run_hidden('sc query type= service state= all')
    if not ok:
        return services
    for line in out.splitlines():
        m = re.match(r"SERVICE_NAME:\s*(.+)", line)
        if m:
            services.append({"name": m.group(1).strip(), "state": "", "display": "", "path": ""})
    for s in services:
        ok2, out2 = run_hidden(f'sc qc "{s["name"]}"')
        if ok2:
            for l2 in out2.splitlines():
                mm = re.match(r"DISPLAY_NAME\s*:\s*(.+)", l2)
                if mm:
                    s["display"] = mm.group(1).strip()
                mp = re.match(r"BINARY_PATH_NAME\s*:\s*(.+)", l2)
                if mp:
                    s["path"] = mp.group(1).strip()
        ok3, out3 = run_hidden(f'sc query "{s["name"]}"')
        if ok3:
            for l3 in out3.splitlines():
                mm = re.match(r"STATE\s*:\s*\d+\s+(\w+)", l3)
                if mm:
                    s["state"] = mm.group(1)
    return services

# ---------------------------------------------------------------------------
# DEEP SCAN
# ---------------------------------------------------------------------------
def deep_scan(app, settings):
    candidates = []
    name = app["name"].lower()
    tokens = re.findall(r"[a-z0-9]{3,}", name)
    tokens = [t for t in tokens if t not in {"microsoft", "windows", "update", "driver", "the", "and", "for"}]
    pub = (app.get("publisher") or "").lower()
    pub_tokens = [t for t in re.findall(r"[a-z0-9]{3,}", pub)
                  if t not in {"microsoft", "inc", "ltd", "corp", "llc", "gmbh", "co"}]
    roots = [r"C:\Program Files", r"C:\Program Files (x86)", r"C:\ProgramData"]
    user_roots = []
    for env in ("APPDATA", "LOCALAPPDATA"):
        p = os.environ.get(env)
        if p:
            user_roots.append(p)
    search_roots = list(roots)
    if settings.get("include_appdata", True):
        search_roots += user_roots
    install_loc = (app.get("install_location") or "").strip()

    def matches(text):
        t = text.lower()
        for tok in tokens:
            if len(tok) >= 3 and tok in t:
                return f"Name match: '{tok}'"
        for pt in pub_tokens:
            if len(pt) >= 4 and pt in t:
                return f"Publisher match: '{pt}'"
        return None

    for root in search_roots:
        if not os.path.isdir(root):
            continue
        try:
            for entry in os.scandir(root):
                reason = matches(entry.name)
                if reason:
                    candidates.append({
                        "path": entry.path,
                        "type": "Folder" if entry.is_dir() else "File",
                        "reason": reason,
                        "size": dir_size(entry.path) if entry.is_dir() else safe_file_size(entry.path),
                    })
        except Exception:
            continue
    if install_loc and os.path.isdir(install_loc):
        candidates.append({"path": install_loc, "type": "Folder",
                           "reason": "Registered InstallLocation", "size": dir_size(install_loc)})
    seen = set()
    out = []
    for c in candidates:
        key = os.path.normcase(c["path"])
        if key in seen:
            continue
        seen.add(key)
        out.append(c)
    return out

# ---------------------------------------------------------------------------
# REGISTRY SCAN
# ---------------------------------------------------------------------------
REG_CLEAN_ROOTS = [
    (winreg.HKEY_CURRENT_USER, r"Software"),
    (winreg.HKEY_LOCAL_MACHINE, r"Software"),
    (winreg.HKEY_LOCAL_MACHINE, r"Software\WOW6432Node"),
]

def scan_registry_leftovers(app):
    name = app["name"].lower()
    tokens = [t for t in re.findall(r"[a-z0-9]{3,}", name)
              if t not in {"microsoft", "windows", "update", "the", "and", "for"}]
    hits = []
    for hive, path in REG_CLEAN_ROOTS:
        try:
            root = winreg.OpenKey(hive, path)
        except OSError:
            continue
        try:
            i = 0
            while True:
                try:
                    sub = winreg.EnumKey(root, i)
                    i += 1
                except OSError:
                    break
                low = sub.lower()
                for tok in tokens:
                    if tok in low:
                        hits.append({
                            "hive": "HKCU" if hive == winreg.HKEY_CURRENT_USER else "HKLM",
                            "path": path + "\\" + sub,
                            "reason": f"Key name match '{tok}'",
                        })
                        break
        finally:
            try:
                winreg.CloseKey(root)
            except Exception:
                pass
    return hits

# ---------------------------------------------------------------------------
# BACKUP
# ---------------------------------------------------------------------------
BACKUP_DIR = Path(os.environ.get("LOCALAPPDATA", os.path.expanduser("~"))) / "SCITBOSS_Backups"

def ensure_backup_dir():
    try:
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass
    return BACKUP_DIR

def backup_registry_key(hive_str, path, name):
    ensure_backup_dir()
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    safe = re.sub(r"[^a-zA-Z0-9_-]", "_", name)[:30]
    out = BACKUP_DIR / f"{safe}_{ts}.reg"
    try:
        ok, o = run_hidden(f'reg export "{hive_str}\\{path}" "{out}" /y')
        return ok, str(out), o
    except Exception as e:
        return False, "", str(e)

# ---------------------------------------------------------------------------
# UNINSTALL EXEC
# ---------------------------------------------------------------------------
def execute_uninstall(app, silent=False):
    cmd = app.get("quiet_uninstall") if silent and app.get("quiet_uninstall") else app.get("uninstall")
    if not cmd:
        return False, "No uninstall command available."
    try:
        subprocess.Popen(cmd, shell=True)
        return True, "Uninstaller launched."
    except Exception as e:
        return False, str(e)

# ---------------------------------------------------------------------------
# HTML REPORT
# ---------------------------------------------------------------------------
def generate_html_report(data, out_path):
    rows = "".join(f"<tr><td>{r}</td></tr>" for r in data.get("removed_files", []))
    reg_rows = "".join(f"<tr><td>{r}</td></tr>" for r in data.get("removed_registry", []))
    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Uninstall Report</title>
<style>
body{{font-family:'Segoe UI',Arial;background:#0a0e14;color:#e6edf3;padding:40px;max-width:1100px;margin:auto}}
h1{{color:#00d4ff;border-bottom:2px solid #2a3644;padding-bottom:10px}}
h2{{color:#7c3aed;margin-top:30px}}
table{{border-collapse:collapse;width:100%;margin:14px 0;background:#182230;border-radius:8px;overflow:hidden}}
td,th{{border:1px solid #2a3644;padding:10px;text-align:left}}
th{{background:#1f2b3a;color:#00d4ff}}
.card{{background:#182230;border-radius:10px;padding:20px;margin:14px 0}}
.brand{{color:#7d8b99;font-size:12px;margin-top:40px;text-align:center;padding-top:20px;border-top:1px solid #2a3644}}
.stat{{display:inline-block;margin-right:30px}}
.stat b{{color:#00d4ff;font-size:20px}}
</style></head><body>
<h1>🔷 SCIT-BOSS Uninstall Report</h1>
<div class="card">
<div class="stat">Software<br><b>{data.get('name','')}</b></div>
<div class="stat">Publisher<br><b>{data.get('publisher','')}</b></div>
<div class="stat">Version<br><b>{data.get('version','')}</b></div>
<div class="stat">Recovered<br><b>{human_size(data.get('recovered',0))}</b></div>
</div>
<div class="card"><b>Date:</b> {data.get('date', now_str())}<br>
<b>Status:</b> {data.get('status','')}</div>
<h2>🗑 Removed Files / Folders</h2>
<table><tr><th>Path</th></tr>{rows or '<tr><td>None</td></tr>'}</table>
<h2>🗂 Removed Registry Entries</h2>
<table><tr><th>Key</th></tr>{reg_rows or '<tr><td>None</td></tr>'}</table>
<div class="brand">DEVELOP BY SHAWN CHOWDHURY<br>WWW.SOFTKEYBAZAR.COM | WWW.SCITBOSS.COM | WWW.CRACKYBAY.COM</div>
</body></html>"""
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    return out_path

# ===========================================================================
# GUI APPLICATION
# ===========================================================================
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"{APP_TITLE}  •  v{APP_VERSION}")
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        w = min(1180, int(sw * 0.9))
        h = min(720, int(sh * 0.88))
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")
        self.minsize(1000, 620)

        self.overrideredirect(True)

        self.theme_name = "dark"
        self.theme = THEMES["dark"]
        self.settings = {
            "scan_depth": 2, "include_hidden": False, "include_appdata": True,
            "registry_scan": True, "backup_before_cleanup": True,
            "confirm_before_delete": True, "restore_point": False,
            "log_retention": 30, "report_dir": str(Path.home() / "Documents"),
            "theme": "dark",
        }
        self.software = []
        self.startup_entries = []
        self.services = []
        self.uninstall_history = []
        self.current_leftovers = []
        self.current_reg_leftovers = []
        # Central state — survives page changes
        self.selected_app_id = None

        self._drag_data = {"x": 0, "y": 0}
        self._maximized = False
        self._prev_geom = ""

        self._setup_styles()
        self._build_shell()
        self.show_page("Dashboard")
        self.after(200, self._auto_scan_async)

    # ===================================================================
    # STYLES
    # ===================================================================
    def _setup_styles(self):
        t = self.theme
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("Treeview",
                        background=t["card"], foreground=t["fg"],
                        fieldbackground=t["card"], borderwidth=0, rowheight=24,
                        font=("Segoe UI", 8))
        style.configure("Treeview.Heading",
                        background=t["card3"], foreground=t["accent"],
                        font=("Segoe UI", 8, "bold"), borderwidth=0, padding=4)
        style.map("Treeview",
                  background=[("selected", t["accent"])],
                  foreground=[("selected", "#0a0e14")])
        style.map("Treeview.Heading", background=[("active", t["card2"])])
        style.configure("Vertical.TScrollbar",
                        background=t["card2"], troughcolor=t["panel"],
                        borderwidth=0, arrowcolor=t["fg"], width=12)
        style.configure("Horizontal.TScrollbar",
                        background=t["card2"], troughcolor=t["panel"],
                        borderwidth=0, arrowcolor=t["fg"])
        style.configure("TProgressbar", background=t["accent"],
                        troughcolor=t["card2"], borderwidth=0, thickness=6)
        style.configure("TCombobox", fieldbackground=t["entry"],
                        background=t["card"], foreground=t["fg"],
                        arrowcolor=t["fg"], borderwidth=0)
        style.map("TCombobox", fieldbackground=[("readonly", t["entry"])],
                  foreground=[("readonly", t["fg"])])

    # ===================================================================
    # SHELL
    # ===================================================================
    def _build_shell(self):
        t = self.theme
        self.configure(bg=t["bg"])

        # Title bar
        self.titlebar = tk.Frame(self, bg=t["titlebar"], height=34)
        self.titlebar.pack(side="top", fill="x")
        self.titlebar.pack_propagate(False)

        tb_left = tk.Frame(self.titlebar, bg=t["titlebar"])
        tb_left.pack(side="left", fill="y", padx=(10, 0))
        tk.Label(tb_left, text="🔷", bg=t["titlebar"], fg=t["accent"],
                 font=("Segoe UI", 11, "bold")).pack(side="left", pady=6)
        tk.Label(tb_left, text="SCIT-BOSS", bg=t["titlebar"], fg=t["accent"],
                 font=("Segoe UI", 9, "bold")).pack(side="left", padx=(4, 0), pady=6)
        tk.Label(tb_left, text=f"Advanced Uninstaller  •  v{APP_VERSION}",
                 bg=t["titlebar"], fg=t["muted"],
                 font=("Segoe UI", 8)).pack(side="left", padx=8, pady=6)

        tb_brand = tk.Frame(self.titlebar, bg=t["titlebar"])
        tb_brand.pack(side="right", padx=(0, 8))
        tk.Label(tb_brand, text="Developed by SHAWN CHOWDHURY",
                 bg=t["titlebar"], fg=t["accent2"],
                 font=("Segoe UI", 8, "bold")).pack(side="left", padx=8, pady=6)

        tb_ctrl = tk.Frame(self.titlebar, bg=t["titlebar"])
        tb_ctrl.pack(side="right")

        def win_btn(text, cmd, hover):
            b = tk.Label(tb_ctrl, text=text, bg=t["titlebar"], fg=t["fg"],
                         font=("Segoe UI", 10, "bold"), width=4, pady=6,
                         cursor="hand2")
            b.pack(side="left")
            b.bind("<Button-1>", lambda e: cmd())
            b.bind("<Enter>", lambda e: b.configure(bg=hover, fg="white"))
            b.bind("<Leave>", lambda e: b.configure(bg=t["titlebar"], fg=t["fg"]))
            return b

        win_btn("—", self._minimize, "#3a4859")
        win_btn("▢", self._toggle_maximize, "#3a4859")
        win_btn("✕", self._on_close, "#ef4444")

        for w in (self.titlebar, tb_left, tb_brand):
            w.bind("<ButtonPress-1>", self._start_drag)
            w.bind("<B1-Motion>", self._on_drag)
        for child in tb_left.winfo_children():
            child.bind("<ButtonPress-1>", self._start_drag)
            child.bind("<B1-Motion>", self._on_drag)
        for child in tb_brand.winfo_children():
            child.bind("<ButtonPress-1>", self._start_drag)
            child.bind("<B1-Motion>", self._on_drag)

        # Sidebar
        self.sidebar = tk.Frame(self, bg=t["panel"], width=210)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        brand = tk.Frame(self.sidebar, bg=t["panel"])
        brand.pack(fill="x", pady=(14, 6))
        tk.Label(brand, text="🔷", bg=t["panel"], fg=t["accent"],
                 font=("Segoe UI", 18)).pack()
        tk.Label(brand, text="SCIT-BOSS", bg=t["panel"], fg=t["accent"],
                 font=("Segoe UI", 12, "bold")).pack()
        tk.Label(brand, text="Advanced Uninstaller", bg=t["panel"], fg=t["muted"],
                 font=("Segoe UI", 7)).pack(pady=(0, 2))

        tk.Frame(self.sidebar, bg=t["border"], height=1).pack(fill="x", padx=14, pady=6)

        self.nav_buttons = {}
        pages = [
            ("Dashboard", "🏠", "Dashboard"),
            ("Installed Software", "📦", "Installed Software"),
            ("Deep Uninstaller", "🧨", "Deep Uninstaller"),
            ("Leftover Scanner", "🧹", "Leftover Scanner"),
            ("Registry Cleaner", "🗂", "Registry Cleaner"),
            ("Startup Manager", "🚀", "Startup Manager"),
            ("Services Manager", "⚙", "Services Manager"),
            ("Batch Uninstaller", "📚", "Batch Uninstaller"),
            ("Backup & Restore", "💾", "Backup & Restore"),
            ("System Protection", "🛡", "System Protection"),
            ("Health Analyzer", "❤", "Health Analyzer"),
            ("Reports", "📄", "Reports"),
            ("Settings", "🔧", "Settings"),
            ("About", "ℹ", "About"),
        ]
        for key, icon, label in pages:
            row = tk.Frame(self.sidebar, bg=t["panel"], cursor="hand2")
            row.pack(fill="x", padx=8, pady=0)
            icon_l = tk.Label(row, text=icon, bg=t["panel"], fg=t["muted"],
                              font=("Segoe UI", 10), width=3)
            icon_l.pack(side="left", padx=(8, 0), pady=5)
            text_l = tk.Label(row, text=label, bg=t["panel"], fg=t["fg"],
                              font=("Segoe UI", 9), anchor="w")
            text_l.pack(side="left", fill="x", expand=True, pady=5)
            for w in (row, icon_l, text_l):
                w.bind("<Button-1>", lambda e, k=key: self.show_page(k))
                w.bind("<Enter>", lambda e, r=row: self._nav_hover(r, True))
                w.bind("<Leave>", lambda e, r=row: self._nav_hover(r, False))
            self.nav_buttons[key] = (row, icon_l, text_l)

        footer = tk.Frame(self.sidebar, bg=t["panel"])
        footer.pack(side="bottom", fill="x", pady=6)
        tk.Frame(footer, bg=t["border"], height=1).pack(fill="x", padx=14, pady=(0, 4))
        tk.Label(footer, text="DEVELOP BY", bg=t["panel"], fg=t["muted"],
                 font=("Segoe UI", 6, "bold")).pack()
        tk.Label(footer, text="SCIT-BOSS", bg=t["panel"], fg=t["accent"],
                 font=("Segoe UI", 8, "bold")).pack()
        tk.Label(footer, text="softkeybazar.com", bg=t["panel"], fg=t["muted"],
                 font=("Segoe UI", 6)).pack()

        # Main area
        self.main = tk.Frame(self, bg=t["bg"])
        self.main.pack(side="left", fill="both", expand=True)

        self.topbar = tk.Frame(self.main, bg=t["bg"], height=52)
        self.topbar.pack(fill="x", padx=16, pady=(10, 0))
        self.topbar.pack_propagate(False)

        left_top = tk.Frame(self.topbar, bg=t["bg"])
        left_top.pack(side="left", fill="y")
        self.title_label = tk.Label(left_top, text="Dashboard", bg=t["bg"], fg=t["fg"],
                                     font=("Segoe UI", 16, "bold"))
        self.title_label.pack(anchor="w")
        self.subtitle_label = tk.Label(left_top, text="Welcome to SCIT-BOSS Uninstaller",
                                        bg=t["bg"], fg=t["muted"], font=("Segoe UI", 8))
        self.subtitle_label.pack(anchor="w")

        right_top = tk.Frame(self.topbar, bg=t["bg"])
        right_top.pack(side="right", fill="y")
        self.status_label = tk.Label(right_top, text="", bg=t["bg"], fg=t["muted"],
                                      font=("Segoe UI", 8))
        self.status_label.pack(side="right", padx=(8, 0))
        self.theme_btn = tk.Button(right_top, text="🌓 Theme", command=self.toggle_theme,
                                   bg=t["card"], fg=t["fg"], bd=0, padx=10, pady=5,
                                   cursor="hand2", font=("Segoe UI", 8),
                                   activebackground=t["card2"], activeforeground=t["accent"])
        self.theme_btn.pack(side="right", padx=4)
        self.admin_badge = tk.Label(right_top,
                                     text="🛡 Admin" if is_admin() else "👤 User",
                                     bg=t["good"] if is_admin() else t["warn"], fg="white",
                                     font=("Segoe UI", 7, "bold"), padx=8, pady=3)
        self.admin_badge.pack(side="right", padx=4)

        self.content = tk.Frame(self.main, bg=t["bg"])
        self.content.pack(fill="both", expand=True, padx=16, pady=(6, 10))

        self.bottombar = tk.Frame(self.main, bg=t["panel"], height=22)
        self.bottombar.pack(fill="x", side="bottom")
        self.bottombar.pack_propagate(False)
        tk.Label(self.bottombar,
                 text="DEVELOP BY SCIT-BOSS  •  SHAWN CHOWDHURY",
                 bg=t["panel"], fg=t["accent"], font=("Segoe UI", 7, "bold")
                 ).pack(side="left", padx=10, pady=3)
        tk.Label(self.bottombar,
                 text=BRAND_URLS,
                 bg=t["panel"], fg=t["muted"], font=("Segoe UI", 7)
                 ).pack(side="right", padx=10, pady=3)

    # ===================================================================
    # WINDOW CONTROLS
    # ===================================================================
    def _minimize(self):
        try:
            self.overrideredirect(False)
            self.iconify()
            self.after(100, lambda: self.overrideredirect(True))
        except Exception:
            pass

    def _toggle_maximize(self):
        try:
            if self._maximized:
                if self._prev_geom:
                    self.geometry(self._prev_geom)
                self._maximized = False
            else:
                self._prev_geom = self.geometry()
                sw = self.winfo_screenwidth()
                sh = self.winfo_screenheight()
                self.geometry(f"{sw}x{sh-40}+0+0")
                self._maximized = True
        except Exception:
            pass

    def _start_drag(self, event):
        if self._maximized:
            return
        self._drag_data["x"] = event.x_root - self.winfo_x()
        self._drag_data["y"] = event.y_root - self.winfo_y()

    def _on_drag(self, event):
        if self._maximized:
            return
        x = event.x_root - self._drag_data["x"]
        y = event.y_root - self._drag_data["y"]
        try:
            self.geometry(f"+{x}+{y}")
        except Exception:
            pass

    def _nav_hover(self, row, on):
        t = self.theme
        bg = t["card"] if on else t["panel"]
        for w in row.winfo_children():
            w.configure(bg=bg)
        row.configure(bg=bg)

    def toggle_theme(self):
        self.theme_name = "light" if self.theme_name == "dark" else "dark"
        self.theme = THEMES[self.theme_name]
        self.settings["theme"] = self.theme_name
        self._setup_styles()
        for w in self.winfo_children():
            w.destroy()
        self._build_shell()
        self.show_page(getattr(self, "current_page", "Dashboard"))

    # ===================================================================
    # PAGE ROUTER
    # ===================================================================
    def show_page(self, name):
        self.current_page = name
        t = self.theme
        subtitles = {
            "Dashboard": "System overview and quick actions",
            "Installed Software": "Browse, search and inspect installed applications",
            "Deep Uninstaller": "Analyze, back up and run the official uninstaller",
            "Leftover Scanner": "Review and remove verified leftover files",
            "Registry Cleaner": "Safely clean app-related registry entries",
            "Startup Manager": "Manage Windows startup entries",
            "Services Manager": "Inspect Windows services",
            "Batch Uninstaller": "Uninstall multiple applications sequentially",
            "Backup & Restore": "Registry & uninstall history backups",
            "System Protection": "Protected Windows locations",
            "Health Analyzer": "Detect broken paths and invalid uninstallers",
            "Reports": "Generate HTML uninstall reports",
            "Settings": "Configure scan and cleanup behavior",
            "About": "About SCIT-BOSS",
        }
        self.title_label.configure(text=name)
        self.subtitle_label.configure(text=subtitles.get(name, ""))
        for w in self.content.winfo_children():
            w.destroy()
        for k, (row, icon_l, text_l) in self.nav_buttons.items():
            if k == name:
                row.configure(bg=t["card"])
                icon_l.configure(bg=t["card"], fg=t["accent"])
                text_l.configure(bg=t["card"], fg=t["accent"])
            else:
                row.configure(bg=t["panel"])
                icon_l.configure(bg=t["panel"], fg=t["muted"])
                text_l.configure(bg=t["panel"], fg=t["fg"])
        builder = {
            "Dashboard": self.page_dashboard,
            "Installed Software": self.page_software,
            "Deep Uninstaller": self.page_deep,
            "Leftover Scanner": self.page_leftover,
            "Registry Cleaner": self.page_registry,
            "Startup Manager": self.page_startup,
            "Services Manager": self.page_services,
            "Batch Uninstaller": self.page_batch,
            "Backup & Restore": self.page_backup,
            "System Protection": self.page_protection,
            "Health Analyzer": self.page_health,
            "Reports": self.page_reports,
            "Settings": self.page_settings,
            "About": self.page_about,
        }.get(name)
        if builder:
            try:
                builder(self.content)
            except Exception as e:
                import traceback
                traceback.print_exc()
                tk.Label(self.content, text=f"Page error: {e}",
                         bg=t["bg"], fg=t["bad"]).pack()

    # ===================================================================
    # WIDGET FACTORIES
    # ===================================================================
    def card(self, parent, title=None, icon=None):
        t = self.theme
        outer = tk.Frame(parent, bg=t["border"], bd=0)
        inner = tk.Frame(outer, bg=t["card"], bd=0)
        inner.pack(fill="both", expand=True, padx=1, pady=1)
        if title:
            head = tk.Frame(inner, bg=t["card"])
            head.pack(fill="x", padx=10, pady=(8, 2))
            if icon:
                tk.Label(head, text=icon, bg=t["card"], fg=t["accent"],
                         font=("Segoe UI", 10)).pack(side="left", padx=(0, 4))
            tk.Label(head, text=title, bg=t["card"], fg=t["accent"],
                     font=("Segoe UI", 9, "bold")).pack(side="left")
        return outer, inner

    def stat_box(self, parent, icon, label, value, color):
        t = self.theme
        outer = tk.Frame(parent, bg=t["border"])
        inner = tk.Frame(outer, bg=t["card2"])
        inner.pack(fill="both", expand=True, padx=1, pady=1)
        top = tk.Frame(inner, bg=t["card2"])
        top.pack(fill="x", padx=10, pady=(8, 0))
        tk.Label(top, text=icon, bg=t["card2"], fg=color,
                 font=("Segoe UI", 12)).pack(side="left")
        tk.Label(top, text=label, bg=t["card2"], fg=t["muted"],
                 font=("Segoe UI", 7)).pack(side="left", padx=5)
        tk.Label(inner, text=str(value), bg=t["card2"], fg=color,
                 font=("Segoe UI", 13, "bold"), anchor="w").pack(fill="x", padx=10, pady=(0, 8))
        return outer

    def primary_btn(self, parent, text, cmd, color=None, icon=None):
        t = self.theme
        color = color or t["accent"]
        fg = "#0a0e14" if color in (t["accent"], t["accent3"], t["good"]) else "white"
        label = f"{icon}  {text}" if icon else text
        return tk.Button(parent, text=label, command=cmd, bg=color, fg=fg,
                         bd=0, padx=10, pady=5, cursor="hand2",
                         font=("Segoe UI", 8, "bold"),
                         activebackground=color, activeforeground=fg)

    def secondary_btn(self, parent, text, cmd, icon=None):
        t = self.theme
        label = f"{icon}  {text}" if icon else text
        return tk.Button(parent, text=label, command=cmd, bg=t["card3"], fg=t["fg"],
                         bd=0, padx=10, pady=5, cursor="hand2",
                         font=("Segoe UI", 8),
                         activebackground=t["card2"], activeforeground=t["accent"])

    def status(self, msg):
        try:
            self.status_label.configure(text=msg)
            self.update_idletasks()
        except Exception:
            pass

    def _make_tree(self, parent, cols, widths=None, height=None):
        t = self.theme
        wrapper = tk.Frame(parent, bg=t["card"])
        wrapper.pack(fill="both", expand=True, padx=8, pady=(4, 8))
        kw = {"columns": cols, "show": "headings"}
        if height:
            kw["height"] = height
        tree = ttk.Treeview(wrapper, **kw)
        for i, c in enumerate(cols):
            tree.heading(c, text=c)
            tree.column(c, width=(widths[i] if widths else 120), anchor="w",
                        stretch=(i == 0))
        vsb = ttk.Scrollbar(wrapper, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=vsb.set)
        tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        return tree

    # ===================================================================
    # AUTO SCAN
    # ===================================================================
    def _auto_scan_async(self):
        def worker():
            try:
                self.software = scan_installed_software()
                self.startup_entries = scan_startup()
            except Exception as e:
                self.after(0, lambda: self.status(f"Scan error: {e}"))
                return
            def done():
                self.status(f"Loaded {len(self.software)} entries")
                if getattr(self, "current_page", "") == "Dashboard":
                    try:
                        self.show_page("Dashboard")
                    except Exception:
                        pass
            self.after(0, done)
        threading.Thread(target=worker, daemon=True).start()

    def _get_app_by_id(self, app_id):
        return next((a for a in self.software if a["id"] == app_id), None)

    # ===================================================================
    # DASHBOARD
    # ===================================================================
    def page_dashboard(self, parent):
        t = self.theme
        info = system_info()
        total = len(self.software)
        x86 = sum(1 for a in self.software if a["arch"] == "32-bit")
        x64 = sum(1 for a in self.software if a["arch"] == "64-bit")
        lo_count = len(self.current_leftovers)
        reg_count = len(self.current_reg_leftovers)
        free = human_size(disk_free())

        stats_holder = tk.Frame(parent, bg=t["bg"])
        stats_holder.pack(fill="x")
        stats = [
            ("📦", "Total Installed", total, t["accent"]),
            ("🅱", "32-bit Apps", x86, t["warn"]),
            ("🅾", "64-bit Apps", x64, t["good"]),
            ("🚀", "Startup Entries", len(self.startup_entries), t["accent2"]),
            ("🧹", "Leftover Files", lo_count, t["accent3"]),
            ("🗂", "Registry Leftovers", reg_count, t["bad"]),
            ("💾", "Free Disk", free, t["good"]),
        ]
        for i, (icon, lbl, val, col) in enumerate(stats):
            card = self.stat_box(stats_holder, icon, lbl, val, col)
            card.grid(row=0, column=i, sticky="nsew", padx=3, pady=4)
            stats_holder.columnconfigure(i, weight=1)

        row2 = tk.Frame(parent, bg=t["bg"])
        row2.pack(fill="x", pady=(6, 0))

        sys_outer, sys_inner = self.card(row2, "System Information", "🖥")
        sys_outer.pack(side="left", fill="both", expand=True, padx=(0, 4))
        sys_items = [
            ("Windows", info.get("windows", "?")),
            ("Computer", info.get("computer", "?")),
            ("User", info.get("user", "?")),
            ("Architecture", info.get("arch", "?")),
            ("Administrator", info.get("admin", "?")),
        ]
        grid = tk.Frame(sys_inner, bg=t["card"])
        grid.pack(fill="x", padx=10, pady=(2, 8))
        for i, (k, v) in enumerate(sys_items):
            tk.Label(grid, text=k, bg=t["card"], fg=t["muted"],
                     font=("Segoe UI", 8)).grid(row=i, column=0, sticky="w", pady=2, padx=(0, 12))
            tk.Label(grid, text=v, bg=t["card"], fg=t["fg"],
                     font=("Segoe UI", 8, "bold")).grid(row=i, column=1, sticky="w", pady=2)

        qa_outer, qa_inner = self.card(row2, "Quick Actions", "⚡")
        qa_outer.pack(side="left", fill="both", expand=True, padx=(4, 0))
        for lbl, icon, pg, col in [
            ("View Installed", "📦", "Installed Software", t["accent"]),
            ("Scan Leftovers", "🧹", "Leftover Scanner", t["accent3"]),
            ("Clean Registry", "🗂", "Registry Cleaner", t["accent2"]),
            ("Generate Report", "📄", "Reports", t["good"]),
        ]:
            b = self.primary_btn(qa_inner, lbl, lambda p=pg: self.show_page(p), color=col, icon=icon)
            b.pack(fill="x", padx=10, pady=2)

        recent_outer, recent_inner = self.card(parent, "Recently Installed", "🕒")
        recent_outer.pack(fill="both", expand=True, pady=(6, 0))
        tv = self._make_tree(recent_inner, ("Name", "Publisher", "Version", "Arch"),
                             widths=(280, 200, 100, 80), height=5)
        for a in self.software[:8]:
            tv.insert("", "end", values=(a["name"], a["publisher"], a["version"], a["arch"]))

    # ===================================================================
    # INSTALLED SOFTWARE
    # ===================================================================
    def page_software(self, parent):
        t = self.theme
        bar = tk.Frame(parent, bg=t["bg"])
        bar.pack(fill="x")

        search_wrap = tk.Frame(bar, bg=t["border"])
        search_wrap.pack(side="left", fill="x", expand=True, padx=(0, 6))
        search_inner = tk.Frame(search_wrap, bg=t["entry"])
        search_inner.pack(fill="both", expand=True, padx=1, pady=1)
        tk.Label(search_inner, text="🔍", bg=t["entry"], fg=t["muted"],
                 font=("Segoe UI", 9)).pack(side="left", padx=(8, 0))
        self.search_var = tk.StringVar()
        e = tk.Entry(search_inner, textvariable=self.search_var, bg=t["entry"], fg=t["fg"],
                     insertbackground=t["fg"], bd=0, font=("Segoe UI", 9))
        e.pack(side="left", fill="x", expand=True, padx=6, pady=5)
        self.search_var.trace_add("write", lambda *a: self._refresh_software_tree())

        self.secondary_btn(bar, "Refresh", self._refresh_software, "🔄").pack(side="left", padx=2)
        self.primary_btn(bar, "Details", self._show_selected_details,
                          color=t["accent2"], icon="📋").pack(side="left", padx=2)

        filt = tk.Frame(parent, bg=t["bg"])
        filt.pack(fill="x", pady=4)
        tk.Label(filt, text="Architecture:", bg=t["bg"], fg=t["muted"],
                 font=("Segoe UI", 8)).pack(side="left", padx=(0, 4))
        self.arch_filter = tk.StringVar(value="All")
        for a in ["All", "32-bit", "64-bit"]:
            tk.Radiobutton(filt, text=a, variable=self.arch_filter, value=a,
                           bg=t["bg"], fg=t["fg"], selectcolor=t["card"],
                           activebackground=t["bg"], activeforeground=t["accent"],
                           font=("Segoe UI", 8), bd=0,
                           command=self._refresh_software_tree).pack(side="left", padx=4)

        outer, inner = self.card(parent)
        outer.pack(fill="both", expand=True)
        cols = ("Name", "Publisher", "Version", "Date", "Arch", "Size")
        self.sw_tree = self._make_tree(inner, cols, widths=(260, 180, 90, 90, 70, 90))
        for c in cols:
            self.sw_tree.heading(c, text=c, command=lambda cc=c: self._sort_software(cc))
        self.sw_tree.bind("<Double-1>", lambda e: self._show_selected_details())
        self.sw_tree.bind("<<TreeviewSelect>>", self._on_sw_select)
        self._refresh_software_tree()

    def _on_sw_select(self, event=None):
        try:
            if not hasattr(self, "sw_tree") or not self.sw_tree.winfo_exists():
                return
            sel = self.sw_tree.selection()
            if sel:
                self.selected_app_id = sel[0]
        except Exception:
            pass

    def _refresh_software(self):
        self.status("Rescanning...")
        def worker():
            try:
                self.software = scan_installed_software()
            except Exception as e:
                self.after(0, lambda: self.status(f"Error: {e}"))
                return
            def done():
                self.status(f"{len(self.software)} apps")
                if hasattr(self, "sw_tree") and self.sw_tree.winfo_exists():
                    self._refresh_software_tree()
            self.after(0, done)
        threading.Thread(target=worker, daemon=True).start()

    def _refresh_software_tree(self):
        try:
            if not hasattr(self, "sw_tree") or not self.sw_tree.winfo_exists():
                return
            q = self.search_var.get().lower()
            arch = self.arch_filter.get()
            for row in self.sw_tree.get_children():
                self.sw_tree.delete(row)
            for a in self.software:
                if q and q not in a["name"].lower() and q not in a["publisher"].lower():
                    continue
                if arch != "All" and a["arch"] != arch:
                    continue
                self.sw_tree.insert("", "end", iid=a["id"],
                                    values=(a["name"], a["publisher"], a["version"],
                                            a["install_date"], a["arch"],
                                            human_size(a["size_bytes"])))
        except Exception:
            pass

    def _sort_software(self, col):
        idx = {"Name": "name", "Publisher": "publisher", "Version": "version",
               "Date": "install_date", "Arch": "arch", "Size": "size_bytes"}[col]
        self.software.sort(key=lambda x: str(x.get(idx, "")).lower())
        self._refresh_software_tree()

    def _show_selected_details(self):
        try:
            if not hasattr(self, "sw_tree") or not self.sw_tree.winfo_exists():
                return
            sel = self.sw_tree.selection()
            if not sel:
                messagebox.showinfo("Details", "Select an application first.")
                return
            app = self._get_app_by_id(sel[0])
            if not app:
                return
            t = self.theme
            d = tk.Toplevel(self)
            d.title("Software Details")
            d.configure(bg=t["panel"])
            d.geometry("640x480")
            head = tk.Frame(d, bg=t["panel"])
            head.pack(fill="x", padx=16, pady=(14, 4))
            tk.Label(head, text="📦", bg=t["panel"], fg=t["accent"],
                     font=("Segoe UI", 16)).pack(side="left")
            tk.Label(head, text=app["name"], bg=t["panel"], fg=t["fg"],
                     font=("Segoe UI", 11, "bold")).pack(side="left", padx=8)
            body = tk.Frame(d, bg=t["card"])
            body.pack(fill="both", expand=True, padx=16, pady=8)
            fields = [
                ("Publisher", app["publisher"]), ("Version", app["version"]),
                ("Install Date", app["install_date"]),
                ("Install Location", app["install_location"] or "—"),
                ("Estimated Size", human_size(app["size_bytes"])),
                ("Architecture", app["arch"]), ("Hive", app["hive"]),
                ("Registry Path", app["reg_path"]),
                ("Uninstall Command", app["uninstall"] or "—"),
                ("Quiet Uninstall", app["quiet_uninstall"] or "—"),
            ]
            for k, v in fields:
                row = tk.Frame(body, bg=t["card"])
                row.pack(fill="x", padx=10, pady=1)
                tk.Label(row, text=k, bg=t["card"], fg=t["muted"], width=16,
                         anchor="w", font=("Segoe UI", 8)).pack(side="left")
                tk.Label(row, text=v, bg=t["card"], fg=t["fg"], anchor="w",
                         wraplength=440, justify="left",
                         font=("Consolas", 8)).pack(side="left", fill="x", expand=True)
        except Exception as e:
            messagebox.showerror("Details", str(e))

    # ===================================================================
    # DEEP UNINSTALLER
    # ===================================================================
    def page_deep(self, parent):
        t = self.theme
        top_outer, top_inner = self.card(parent, "Target Application", "🎯")
        top_outer.pack(fill="x")
        row = tk.Frame(top_inner, bg=t["card"])
        row.pack(fill="x", padx=10, pady=8)

        self.deep_combo = ttk.Combobox(row, values=[a["name"] for a in self.software])
        self.deep_combo.pack(side="left", fill="x", expand=True, padx=(0, 6), ipady=2)
        # Preselect previous
        cur = self._get_app_by_id(self.selected_app_id) if self.selected_app_id else None
        if cur:
            try:
                self.deep_combo.set(cur["name"])
            except Exception:
                pass
        self.deep_combo.bind("<<ComboboxSelected>>", self._on_deep_combo_select)

        self.primary_btn(row, "Analyze", self._deep_analyze, icon="🔍").pack(side="left", padx=2)
        self.primary_btn(row, "Uninstall", self._deep_uninstall,
                          color=t["bad"], icon="🚀").pack(side="left", padx=2)
        self.primary_btn(row, "Cleanup", self._deep_cleanup,
                          color=t["good"], icon="🧹").pack(side="left", padx=2)

        log_outer, log_inner = self.card(parent, "Operation Log", "📜")
        log_outer.pack(fill="both", expand=True, pady=(6, 0))
        self.deep_log = tk.Text(log_inner, bg=t["entry"], fg=t["fg"],
                                 insertbackground=t["fg"], bd=0,
                                 font=("Consolas", 8), wrap="word")
        self.deep_log.pack(fill="both", expand=True, padx=10, pady=(2, 8))
        self._log_deep("Ready. Select an application and click Analyze.")

    def _on_deep_combo_select(self, event=None):
        try:
            name = self.deep_combo.get()
            app = next((a for a in self.software if a["name"] == name), None)
            if app:
                self.selected_app_id = app["id"]
        except Exception:
            pass

    def _get_deep_app(self):
        """Safe accessor — works even after page changes."""
        try:
            if hasattr(self, "deep_combo") and self.deep_combo.winfo_exists():
                name = self.deep_combo.get()
                if name:
                    app = next((a for a in self.software if a["name"] == name), None)
                    if app:
                        return app
        except Exception:
            pass
        if self.selected_app_id:
            return self._get_app_by_id(self.selected_app_id)
        return None

    def _log_deep(self, msg):
        try:
            if hasattr(self, "deep_log") and self.deep_log.winfo_exists():
                self.deep_log.insert("end", f"[{now_str()}] {msg}\n")
                self.deep_log.see("end")
            else:
                self.status(msg)
        except Exception:
            pass

    def _deep_analyze(self):
        app = self._get_deep_app()
        if not app:
            messagebox.showwarning("Analyze", "Select an application.")
            return
        self._log_deep(f"Analyzing '{app['name']}'...")
        self.status("Analyzing leftovers...")
        def worker():
            try:
                lo = deep_scan(app, self.settings)
                ro = scan_registry_leftovers(app)
            except Exception as e:
                self.after(0, lambda: self._log_deep(f"Error: {e}"))
                return
            def done():
                self.current_leftovers = lo
                self.current_reg_leftovers = ro
                self._log_deep(f"File leftovers: {len(lo)}")
                self._log_deep(f"Registry leftovers: {len(ro)}")
                for l in lo[:8]:
                    self._log_deep(f"  • {l['path']}  ({l['reason']})")
                self.status(f"{len(lo)} files, {len(ro)} registry")
            self.after(0, done)
        threading.Thread(target=worker, daemon=True).start()

    def _deep_uninstall(self):
        app = self._get_deep_app()
        if not app:
            messagebox.showwarning("Uninstall", "Select an application.")
            return
        if not app.get("uninstall"):
            messagebox.showwarning("Uninstall", "No uninstall command available.")
            return
        if not messagebox.askyesno("Confirm Uninstall",
                                    f"Launch the official uninstaller for:\n\n{app['name']}?"):
            return
        if self.settings.get("backup_before_cleanup"):
            ok, path, out = backup_registry_key(app["hive"], app["reg_path"],
                                                 "backup_" + app["name"])
            self._log_deep(f"Backup: {path if ok else 'FAILED: ' + out}")
        ok, msg = execute_uninstall(app)
        self._log_deep(msg)
        self.uninstall_history.append({
            "name": app["name"], "time": now_str(),
            "command": app["uninstall"], "status": msg,
        })

    def _deep_cleanup(self):
        if not self.current_leftovers and not self.current_reg_leftovers:
            messagebox.showinfo("Cleanup", "Run Analyze first.")
            return
        self.show_page("Leftover Scanner")

    # ===================================================================
    # LEFTOVER SCANNER
    # ===================================================================
    def page_leftover(self, parent):
        t = self.theme
        bar = tk.Frame(parent, bg=t["bg"])
        bar.pack(fill="x")
        self.primary_btn(bar, "Delete", self._delete_selected_leftovers,
                          color=t["bad"], icon="🗑").pack(side="left")
        self.secondary_btn(bar, "Refresh", self._refresh_leftover_tree, "🔄").pack(side="left", padx=4)
        self.secondary_btn(bar, "Open Location", self._open_leftover_location, "📂").pack(side="left", padx=4)

        info = tk.Frame(parent, bg=t["bg"])
        info.pack(fill="x", pady=3)
        self.lo_info = tk.Label(info, text="", bg=t["bg"], fg=t["muted"],
                                 font=("Segoe UI", 8))
        self.lo_info.pack(side="left")

        outer, inner = self.card(parent)
        outer.pack(fill="both", expand=True)
        cols = ("Path", "Type", "Reason", "Size")
        self.lo_tree = self._make_tree(inner, cols, widths=(400, 80, 200, 90))
        self.lo_tree.configure(selectmode="extended")
        self._refresh_leftover_tree()

    def _refresh_leftover_tree(self):
        try:
            if not hasattr(self, "lo_tree") or not self.lo_tree.winfo_exists():
                return
            for r in self.lo_tree.get_children():
                self.lo_tree.delete(r)
            total = 0
            for l in self.current_leftovers:
                self.lo_tree.insert("", "end", iid=l["path"],
                                    values=(l["path"], l["type"], l["reason"],
                                            human_size(l["size"])))
                total += l["size"]
            if hasattr(self, "lo_info") and self.lo_info.winfo_exists():
                self.lo_info.configure(text=f"{len(self.current_leftovers)} candidates • "
                                              f"{human_size(total)} reclaimable")
        except Exception:
            pass

    def _open_leftover_location(self):
        try:
            if not hasattr(self, "lo_tree") or not self.lo_tree.winfo_exists():
                return
            sel = self.lo_tree.selection()
            if not sel:
                return
            p = sel[0]
            folder = p if os.path.isdir(p) else os.path.dirname(p)
            os.startfile(folder)
        except Exception as e:
            messagebox.showinfo("Open", str(e))

    def _delete_selected_leftovers(self):
        try:
            if not hasattr(self, "lo_tree") or not self.lo_tree.winfo_exists():
                return
            sel = self.lo_tree.selection()
            if not sel:
                messagebox.showinfo("Delete", "Select items first.")
                return
            if self.settings.get("confirm_before_delete"):
                if not messagebox.askyesno("Confirm Delete",
                                            f"Permanently delete {len(sel)} item(s)?"):
                    return
            removed = 0
            errors = []
            for path in sel:
                try:
                    if os.path.isdir(path):
                        shutil.rmtree(path)
                    else:
                        os.remove(path)
                    removed += 1
                except Exception as e:
                    errors.append(f"{path}: {e}")
            msg = f"Deleted {removed} of {len(sel)} items."
            if errors:
                msg += "\n\nErrors:\n" + "\n".join(errors[:5])
            messagebox.showinfo("Cleanup", msg)
            self.current_leftovers = [l for l in self.current_leftovers
                                       if l["path"] not in sel]
            self._refresh_leftover_tree()
        except Exception as e:
            messagebox.showerror("Delete", str(e))

    # ===================================================================
    # REGISTRY CLEANER
    # ===================================================================
    def page_registry(self, parent):
        t = self.theme
        bar = tk.Frame(parent, bg=t["bg"])
        bar.pack(fill="x")
        tk.Label(bar, text="App:", bg=t["bg"], fg=t["muted"],
                 font=("Segoe UI", 8)).pack(side="left")
        self.reg_combo = ttk.Combobox(bar, values=[a["name"] for a in self.software], width=36)
        self.reg_combo.pack(side="left", padx=4)
        cur = self._get_app_by_id(self.selected_app_id) if self.selected_app_id else None
        if cur:
            try:
                self.reg_combo.set(cur["name"])
            except Exception:
                pass
        self.reg_combo.bind("<<ComboboxSelected>>", self._on_reg_combo_select)

        self.secondary_btn(bar, "Scan", self._scan_registry_current, "🔄").pack(side="left", padx=4)
        self.secondary_btn(bar, "Backup", self._backup_selected_reg, "💾").pack(side="left", padx=4)
        self.primary_btn(bar, "Delete", self._delete_selected_reg,
                          color=t["bad"], icon="🗑").pack(side="left")

        outer, inner = self.card(parent, "Registry Leftover Candidates", "🗂")
        outer.pack(fill="both", expand=True, pady=(6, 0))
        cols = ("Hive", "Path", "Reason")
        self.reg_tree = self._make_tree(inner, cols, widths=(80, 520, 260))
        self.reg_tree.configure(selectmode="extended")
        self._refresh_reg_tree()

    def _on_reg_combo_select(self, event=None):
        try:
            name = self.reg_combo.get()
            app = next((a for a in self.software if a["name"] == name), None)
            if app:
                self.selected_app_id = app["id"]
        except Exception:
            pass

    def _refresh_reg_tree(self):
        try:
            if not hasattr(self, "reg_tree") or not self.reg_tree.winfo_exists():
                return
            for r in self.reg_tree.get_children():
                self.reg_tree.delete(r)
            for r in self.current_reg_leftovers:
                self.reg_tree.insert("", "end", values=(r["hive"], r["path"], r["reason"]))
        except Exception:
            pass

    def _get_reg_app(self):
        try:
            if hasattr(self, "reg_combo") and self.reg_combo.winfo_exists():
                name = self.reg_combo.get()
                if name:
                    app = next((a for a in self.software if a["name"] == name), None)
                    if app:
                        return app
        except Exception:
            pass
        if self.selected_app_id:
            return self._get_app_by_id(self.selected_app_id)
        return None

    def _scan_registry_current(self):
        app = self._get_reg_app()
        if not app:
            if not self.software:
                messagebox.showwarning("Scan", "No applications loaded yet. Please wait or refresh.")
                return
            app = self.software[0]
        self.status(f"Scanning registry for {app['name']}...")
        def worker():
            try:
                hits = scan_registry_leftovers(app)
            except Exception as e:
                self.after(0, lambda: self.status(f"Error: {e}"))
                return
            def done():
                self.current_reg_leftovers = hits
                self._refresh_reg_tree()
                self.status(f"{len(hits)} registry keys")
            self.after(0, done)
        threading.Thread(target=worker, daemon=True).start()

    def _backup_selected_reg(self):
        try:
            if not hasattr(self, "reg_tree") or not self.reg_tree.winfo_exists():
                return
            sel = self.reg_tree.selection()
            if not sel:
                messagebox.showinfo("Backup", "Select entries first.")
                return
            results = []
            for item in sel:
                vals = self.reg_tree.item(item, "values")
                if len(vals) < 2:
                    continue
                hive, path = vals[0], vals[1]
                ok, out, log = backup_registry_key(hive, path, path.split("\\")[-1])
                results.append(f"{'✅' if ok else '❌'} {path}\n   {out if ok else log}")
            messagebox.showinfo("Backup", "\n".join(results) if results else "No valid selections.")
        except Exception as e:
            messagebox.showerror("Backup", str(e))

    def _delete_selected_reg(self):
        try:
            if not hasattr(self, "reg_tree") or not self.reg_tree.winfo_exists():
                return
            sel = self.reg_tree.selection()
            if not sel:
                messagebox.showinfo("Delete", "Select entries first.")
                return
            if not messagebox.askyesno("Confirm",
                                        f"Delete {len(sel)} registry key(s)?\n"
                                        "Backup first is recommended."):
                return
            deleted = 0
            paths_deleted = []
            for item in sel:
                vals = self.reg_tree.item(item, "values")
                if len(vals) < 2:
                    continue
                hive_str, path = vals[0], vals[1]
                hive = winreg.HKEY_CURRENT_USER if hive_str == "HKCU" else winreg.HKEY_LOCAL_MACHINE
                try:
                    winreg.DeleteKey(hive, path)
                    deleted += 1
                    paths_deleted.append(path)
                except Exception as e:
                    self.status(f"Delete failed: {e}")
            messagebox.showinfo("Registry", f"Deleted {deleted} key(s).")
            self.current_reg_leftovers = [r for r in self.current_reg_leftovers
                                           if r["path"] not in paths_deleted]
            self._refresh_reg_tree()
        except Exception as e:
            messagebox.showerror("Delete", str(e))

    # ===================================================================
    # STARTUP MANAGER
    # ===================================================================
    def page_startup(self, parent):
        t = self.theme
        bar = tk.Frame(parent, bg=t["bg"])
        bar.pack(fill="x")
        self.secondary_btn(bar, "Refresh", self._refresh_startup, "🔄").pack(side="left")
        self.secondary_btn(bar, "Open Folder", self._open_startup_folder, "📂").pack(side="left", padx=4)

        outer, inner = self.card(parent, "Startup Entries", "🚀")
        outer.pack(fill="both", expand=True, pady=(6, 0))
        cols = ("Name", "Command", "Source")
        self.st_tree = self._make_tree(inner, cols, widths=(200, 480, 140))
        self._populate_startup_tree()

    def _refresh_startup(self):
        def worker():
            try:
                entries = scan_startup()
            except Exception as e:
                self.after(0, lambda: self.status(f"Error: {e}"))
                return
            def done():
                self.startup_entries = entries
                self._populate_startup_tree()
                self.status(f"{len(entries)} startup entries")
            self.after(0, done)
        threading.Thread(target=worker, daemon=True).start()

    def _populate_startup_tree(self):
        try:
            if not hasattr(self, "st_tree") or not self.st_tree.winfo_exists():
                return
            for r in self.st_tree.get_children():
                self.st_tree.delete(r)
            for s in self.startup_entries:
                self.st_tree.insert("", "end", values=(s["name"], s["cmd"], s["source"]))
        except Exception:
            pass

    def _open_startup_folder(self):
        try:
            os.startfile(os.path.join(os.environ["APPDATA"],
                                      r"Microsoft\Windows\Start Menu\Programs\Startup"))
        except Exception as e:
            messagebox.showinfo("Open", str(e))

    # ===================================================================
    # SERVICES MANAGER
    # ===================================================================
    def page_services(self, parent):
        t = self.theme
        bar = tk.Frame(parent, bg=t["bg"])
        bar.pack(fill="x")
        self.secondary_btn(bar, "Refresh", self._refresh_services, "🔄").pack(side="left")
        self.status_info = tk.Label(bar, text="", bg=t["bg"], fg=t["muted"],
                                     font=("Segoe UI", 8))
        self.status_info.pack(side="left", padx=8)

        outer, inner = self.card(parent, "Windows Services", "⚙")
        outer.pack(fill="both", expand=True, pady=(6, 0))
        cols = ("Service", "Display", "State", "Executable Path")
        self.svc_tree = self._make_tree(inner, cols, widths=(150, 180, 90, 400))
        self._refresh_services()

    def _refresh_services(self):
        self.status("Loading services...")
        def worker():
            try:
                services = scan_services()
            except Exception as e:
                self.after(0, lambda: self.status(f"Error: {e}"))
                return
            def done():
                self.services = services
                try:
                    if hasattr(self, "svc_tree") and self.svc_tree.winfo_exists():
                        for r in self.svc_tree.get_children():
                            self.svc_tree.delete(r)
                        for s in services:
                            self.svc_tree.insert("", "end",
                                                  values=(s["name"], s.get("display", ""),
                                                          s.get("state", ""), s.get("path", "")))
                except Exception:
                    pass
                self.status(f"{len(services)} services")
            self.after(0, done)
        threading.Thread(target=worker, daemon=True).start()

    # ===================================================================
    # BATCH UNINSTALLER
    # ===================================================================
    def page_batch(self, parent):
        t = self.theme
        outer, inner = self.card(parent, "Select Applications for Batch", "📚")
        outer.pack(fill="both", expand=True)
        cols = ("Name", "Publisher", "Version", "Arch")
        self.batch_tree = self._make_tree(inner, cols, widths=(280, 200, 100, 80))
        self.batch_tree.configure(selectmode="extended")
        for a in self.software:
            self.batch_tree.insert("", "end", iid=a["id"],
                                    values=(a["name"], a["publisher"], a["version"], a["arch"]))

        bar = tk.Frame(parent, bg=t["bg"])
        bar.pack(fill="x", pady=(6, 0))
        self.primary_btn(bar, "Start Batch", self._start_batch,
                          color=t["bad"], icon="▶").pack(side="left")
        self.batch_progress = ttk.Progressbar(bar, mode="determinate", length=350)
        self.batch_progress.pack(side="left", padx=10, fill="x", expand=True)

    def _start_batch(self):
        try:
            if not hasattr(self, "batch_tree") or not self.batch_tree.winfo_exists():
                return
            sel = self.batch_tree.selection()
            if not sel:
                messagebox.showinfo("Batch", "Select apps first.")
                return
            if not messagebox.askyesno("Batch", f"Launch uninstallers for {len(sel)} apps?"):
                return
            apps = [self._get_app_by_id(i) for i in sel]
            apps = [a for a in apps if a]
            self.batch_progress["maximum"] = len(apps)
            self.batch_progress["value"] = 0
            for i, app in enumerate(apps):
                if app.get("uninstall"):
                    if self.settings.get("backup_before_cleanup"):
                        backup_registry_key(app["hive"], app["reg_path"],
                                            "batch_" + app["name"])
                    ok, msg = execute_uninstall(app)
                    self.uninstall_history.append({
                        "name": app["name"], "time": now_str(),
                        "command": app["uninstall"], "status": msg,
                    })
                    self.status(f"Launched {app['name']}")
                    self.update_idletasks()
                    time.sleep(2)
                self.batch_progress["value"] = i + 1
                self.update_idletasks()
            messagebox.showinfo("Batch", "Batch launched.")
        except Exception as e:
            messagebox.showerror("Batch", str(e))

    # ===================================================================
    # BACKUP & RESTORE
    # ===================================================================
    def page_backup(self, parent):
        t = self.theme
        top_outer, top_inner = self.card(parent, "Backup Center", "💾")
        top_outer.pack(fill="x")
        tk.Label(top_inner, text=f"📁 {BACKUP_DIR}", bg=t["card"], fg=t["muted"],
                 font=("Consolas", 8)).pack(anchor="w", padx=10, pady=(2, 4))
        btns = tk.Frame(top_inner, bg=t["card"])
        btns.pack(fill="x", padx=10, pady=(0, 8))
        self.secondary_btn(btns, "Open Folder", self._open_backup_dir, "📂").pack(side="left")
        self.secondary_btn(btns, "Change", self._select_backup_dir, "✏").pack(side="left", padx=4)

        hist_outer, hist_inner = self.card(parent, "Uninstall History", "📜")
        hist_outer.pack(fill="both", expand=True, pady=(6, 0))
        cols = ("Time", "Software", "Command", "Status")
        self.hist_tree = self._make_tree(hist_inner, cols, widths=(140, 220, 340, 160))
        for h in self.uninstall_history:
            self.hist_tree.insert("", "end",
                                   values=(h["time"], h["name"], h["command"], h["status"]))

    def _select_backup_dir(self):
        global BACKUP_DIR
        try:
            d = filedialog.askdirectory()
            if d:
                BACKUP_DIR = Path(d)
                messagebox.showinfo("Backup", f"Backup folder:\n{BACKUP_DIR}")
                if getattr(self, "current_page", "") == "Backup & Restore":
                    self.show_page("Backup & Restore")
        except Exception as e:
            messagebox.showerror("Backup", str(e))

    def _open_backup_dir(self):
        try:
            ensure_backup_dir()
            os.startfile(str(BACKUP_DIR))
        except Exception as e:
            messagebox.showinfo("Backup", str(e))

    # ===================================================================
    # SYSTEM PROTECTION
    # ===================================================================
    def page_protection(self, parent):
        t = self.theme
        outer, inner = self.card(parent, "Windows System Protection", "🛡")
        outer.pack(fill="both", expand=True)
        items = [
            ("🚫", "C:\\Windows\\System32", "Never directly deleted"),
            ("🚫", "C:\\Windows\\SysWOW64", "Never directly deleted"),
            ("🚫", "C:\\Windows\\WinSxS", "Component store — protected"),
            ("🛡", "Windows Defender Components", "Security software — protected"),
            ("🛡", "Windows System Services", "Core services — protected"),
            ("🛡", "Protected DLL Files", "Signed system DLLs"),
            ("🔗", "Shared Runtime Libraries", "May be used by other apps"),
            ("🚗", "Windows Drivers", "Kernel-level — protected"),
            ("⚙", "MS Visual C++ Redistributables", "Shared runtime"),
            ("⚙", ".NET Components", "Framework"),
            ("⚙", "Windows Update Components", "Update system"),
        ]
        for icon, name, desc in items:
            row = tk.Frame(inner, bg=t["card"])
            row.pack(fill="x", padx=10, pady=1)
            tk.Label(row, text=icon, bg=t["card"], fg=t["warn"],
                     font=("Segoe UI", 10), width=3).pack(side="left")
            tk.Label(row, text=name, bg=t["card"], fg=t["fg"],
                     font=("Segoe UI", 8, "bold"), width=32, anchor="w").pack(side="left")
            tk.Label(row, text=desc, bg=t["card"], fg=t["muted"],
                     font=("Segoe UI", 8), anchor="w").pack(side="left")
        note = tk.Label(inner,
                        text="This application NEVER bypasses Windows Resource Protection, "
                             "TrustedInstaller, or system file protection.",
                        bg=t["card"], fg=t["warn"], font=("Segoe UI", 8, "italic"))
        note.pack(fill="x", padx=10, pady=(8, 10))

    # ===================================================================
    # HEALTH ANALYZER
    # ===================================================================
    def page_health(self, parent):
        t = self.theme
        bar = tk.Frame(parent, bg=t["bg"])
        bar.pack(fill="x")
        self.primary_btn(bar, "Run Analysis", self._run_health, icon="❤").pack(side="left")

        outer, inner = self.card(parent, "Health Report", "📊")
        outer.pack(fill="both", expand=True, pady=(6, 0))
        self.health_text = tk.Text(inner, bg=t["entry"], fg=t["fg"],
                                    insertbackground=t["fg"], bd=0,
                                    font=("Consolas", 8), wrap="word")
        self.health_text.pack(fill="both", expand=True, padx=10, pady=(2, 8))
        self.health_text.insert("end", "Click 'Run Analysis' to begin.\n")

    def _run_health(self):
        try:
            if not hasattr(self, "health_text") or not self.health_text.winfo_exists():
                return
            self.health_text.delete("1.0", "end")
            self.health_text.insert("end", f"[{now_str()}] Running health analysis...\n\n")
            issues = 0
            for a in self.software:
                if a["install_location"] and not os.path.exists(a["install_location"]):
                    self.health_text.insert("end",
                                             f"⚠  Broken path → {a['name']}\n"
                                             f"     {a['install_location']}\n\n")
                    issues += 1
                u = a["uninstall"].strip()
                if u:
                    exe = u.split(" ")[0].strip('"')
                    if "msiexec" not in u.lower() and not os.path.exists(exe):
                        self.health_text.insert("end",
                                                 f"⚠  Missing uninstaller → {a['name']}\n"
                                                 f"     {exe}\n\n")
                        issues += 1
            if issues == 0:
                self.health_text.insert("end", "✅ No issues detected.\n")
            else:
                self.health_text.insert("end", f"\n────────\nTotal: {issues} issues found.\n")
        except Exception as e:
            messagebox.showerror("Health", str(e))

    # ===================================================================
    # REPORTS
    # ===================================================================
    def page_reports(self, parent):
        t = self.theme
        bar = tk.Frame(parent, bg=t["bg"])
        bar.pack(fill="x")
        self.primary_btn(bar, "Generate HTML", self._gen_report, icon="📄").pack(side="left")
        self.secondary_btn(bar, "Open Folder",
                            lambda: self._open_folder(self.settings["report_dir"]),
                            "📂").pack(side="left", padx=4)

        outer, inner = self.card(parent, "Uninstall History", "📜")
        outer.pack(fill="both", expand=True, pady=(6, 0))
        cols = ("Time", "Software", "Status")
        self.rp_tree = self._make_tree(inner, cols, widths=(160, 280, 400))
        for h in self.uninstall_history:
            self.rp_tree.insert("", "end",
                                 values=(h["time"], h["name"], h["status"]))

    def _gen_report(self):
        try:
            sel = self.rp_tree.selection() if hasattr(self, "rp_tree") and self.rp_tree.winfo_exists() else ()
            name = "Uninstall Summary"
            if sel:
                vals = self.rp_tree.item(sel[0], "values")
                if len(vals) >= 2:
                    name = vals[1]
            out_dir = Path(self.settings["report_dir"])
            out_dir.mkdir(parents=True, exist_ok=True)
            out = out_dir / f"report_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
            data = {
                "name": name, "publisher": "—", "version": "—",
                "date": now_str(), "recovered": 0,
                "status": "Report Generated",
                "removed_files": [l["path"] for l in self.current_leftovers],
                "removed_registry": [r["path"] for r in self.current_reg_leftovers],
            }
            generate_html_report(data, out)
            messagebox.showinfo("Report", f"Generated:\n{out}")
            try:
                os.startfile(str(out))
            except Exception:
                pass
        except Exception as e:
            messagebox.showerror("Report", str(e))

    def _open_folder(self, p):
        try:
            os.makedirs(p, exist_ok=True)
            os.startfile(p)
        except Exception as e:
            messagebox.showinfo("Open", str(e))

    # ===================================================================
    # SETTINGS
    # ===================================================================
    def page_settings(self, parent):
        t = self.theme
        outer, inner = self.card(parent, "Advanced Settings", "🔧")
        outer.pack(fill="both", expand=True)

        def toggle(label, key, desc=""):
            row = tk.Frame(inner, bg=t["card"])
            row.pack(fill="x", padx=10, pady=3)
            var = tk.BooleanVar(value=self.settings.get(key, False))
            cb = tk.Checkbutton(row, text=label, variable=var, bg=t["card"],
                                 fg=t["fg"], selectcolor=t["entry"], bd=0,
                                 activebackground=t["card"], activeforeground=t["accent"],
                                 font=("Segoe UI", 9), anchor="w",
                                 command=lambda: self.settings.update({key: var.get()}))
            cb.pack(side="left")
            if desc:
                tk.Label(row, text=desc, bg=t["card"], fg=t["muted"],
                         font=("Segoe UI", 7)).pack(side="left", padx=8)

        toggle("Include Hidden Files", "include_hidden", "Hidden files in leftover scan")
        toggle("Include AppData", "include_appdata", "Scan APPDATA + LOCALAPPDATA")
        toggle("Registry Scan Enabled", "registry_scan", "Enable registry scanning")
        toggle("Backup Before Cleanup", "backup_before_cleanup", "Recommended ON")
        toggle("Confirm Before Delete", "confirm_before_delete", "Recommended ON")
        toggle("Create Restore Point", "restore_point", "Requires admin")

        sep = tk.Frame(inner, bg=t["border"], height=1)
        sep.pack(fill="x", padx=10, pady=6)

        row = tk.Frame(inner, bg=t["card"])
        row.pack(fill="x", padx=10, pady=4)
        tk.Label(row, text="Report Folder:", bg=t["card"], fg=t["fg"],
                 font=("Segoe UI", 9)).pack(side="left")
        ent = tk.Entry(row, bg=t["entry"], fg=t["fg"], insertbackground=t["fg"],
                       bd=0, width=50)
        ent.insert(0, self.settings["report_dir"])
        ent.pack(side="left", padx=6, ipady=3)

        def browse():
            d = filedialog.askdirectory()
            if d:
                ent.delete(0, "end")
                ent.insert(0, d)

        def save():
            self.settings["report_dir"] = ent.get()
            messagebox.showinfo("Settings", "Settings updated.")

        self.secondary_btn(row, "Browse", browse, "📂").pack(side="left", padx=2)
        self.primary_btn(row, "Save", save, icon="💾").pack(side="left", padx=2)

    # ===================================================================
    # ABOUT
    # ===================================================================
    def page_about(self, parent):
        t = self.theme
        outer, inner = self.card(parent)
        outer.pack(fill="both", expand=True)
        head = tk.Frame(inner, bg=t["card"])
        head.pack(fill="x", pady=(20, 6))
        tk.Label(head, text="🔷", bg=t["card"], fg=t["accent"],
                 font=("Segoe UI", 30)).pack()
        tk.Label(head, text="SCIT-BOSS Advanced Uninstaller", bg=t["card"], fg=t["fg"],
                 font=("Segoe UI", 15, "bold")).pack()
        tk.Label(head, text=f"Version {APP_VERSION}", bg=t["card"], fg=t["muted"],
                 font=("Segoe UI", 9)).pack(pady=(2, 0))

        body = tk.Frame(inner, bg=t["card"])
        body.pack(fill="x", padx=30, pady=10)
        tk.Label(body,
                 text="A professional-grade Windows software uninstaller with deep cleanup, "
                      "registry safety, backup/restore, and reporting.",
                 bg=t["card"], fg=t["fg"], font=("Segoe UI", 9),
                 wraplength=600, justify="center").pack(pady=4)

        sep = tk.Frame(body, bg=t["border"], height=1)
        sep.pack(fill="x", pady=10)

        tk.Label(body, text="DEVELOP BY", bg=t["card"], fg=t["muted"],
                 font=("Segoe UI", 8, "bold")).pack()
        tk.Label(body, text="SCIT-BOSS", bg=t["card"], fg=t["accent"],
                 font=("Segoe UI", 14, "bold")).pack(pady=(2, 6))
        tk.Label(body, text="WWW.SOFTKEYBAZAR.COM", bg=t["card"], fg=t["fg"],
                 font=("Segoe UI", 10, "bold")).pack()
        tk.Label(body, text="WWW.SCITBOSS.COM", bg=t["card"], fg=t["fg"],
                 font=("Segoe UI", 10, "bold")).pack()
        tk.Label(body, text="WWW.CRACKYBAY.COM", bg=t["card"], fg=t["fg"],
                 font=("Segoe UI", 10, "bold")).pack()

        sep2 = tk.Frame(body, bg=t["border"], height=1)
        sep2.pack(fill="x", pady=10)

        tk.Label(body, text="Run Command:", bg=t["card"], fg=t["muted"],
                 font=("Segoe UI", 8)).pack()
        tk.Label(body,
                 text="Python3 uninstaller.py",
                 bg=t["entry"], fg=t["good"], font=("Consolas", 8),
                 padx=8, pady=4).pack(pady=3)

    # ===================================================================
    # CLOSE
    # ===================================================================
    def _on_close(self):
        try:
            if messagebox.askyesno("Exit", "Close SCIT-BOSS Uninstaller?"):
                self.destroy()
        except Exception:
            self.destroy()


# ===========================================================================
if __name__ == "__main__":
    try:
        app = App()
        app.mainloop()
    except Exception:
        import traceback
        traceback.print_exc()
        try:
            messagebox.showerror("Fatal Error", traceback.format_exc()[-500:])
        except Exception:
            pass
