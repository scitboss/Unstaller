<div align="center">

<img src="https://img.shields.io/badge/🔷-SCIT--BOSS-00d4ff?style=for-the-badge" alt="SCIT-BOSS">

# 🔷 SCIT-BOSS Advanced Uninstaller

### Professional Windows Software Uninstaller with Deep Cleanup Engine

**A fully functional, single-file Windows uninstaller that actually works.**

[![Version](https://img.shields.io/badge/version-3.1.0-00d4ff?style=for-the-badge)](https://github.com/)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D6?style=for-the-badge&logo=windows&logoColor=white)](https://www.microsoft.com/windows)
[![Python](https://img.shields.io/badge/python-3.8%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![License](https://img.shields.io/badge/license-MIT-10b981?style=for-the-badge)](LICENSE)
[![Size](https://img.shields.io/badge/size-single--file-7c3aed?style=for-the-badge)](uninstaller.py)
[![Dependencies](https://img.shields.io/badge/deps-zero-ef4444?style=for-the-badge)](uninstaller.py)

[Features](#-features) • [Screenshots](#-screenshots) • [Quick Start](#-quick-start) • [Run Commands](#-run-commands) • [Build EXE](#-build-exe) • [Usage](#-usage) • [FAQ](#-faq)

</div>

---

## 📑 Table of Contents

- [What is SCIT-BOSS?](#-what-is-scit-boss)
- [Features](#-features)
- [Screenshots](#-screenshots)
- [System Requirements](#-system-requirements)
- [Quick Start](#-quick-start)
- [All Run Commands](#-all-run-commands)
- [Build EXE](#-build-exe)
- [Usage Guide](#-usage-guide)
- [Safety Guarantees](#-safety-guarantees)
- [Tech Stack](#-tech-stack)
- [Project Structure](#-project-structure)
- [FAQ](#-faq)
- [Contributing](#-contributing)
- [Disclaimer](#-disclaimer)
- [License](#-license)
- [Developer](#-developer)

---

## 🎯 What is SCIT-BOSS?

**SCIT-BOSS Advanced Uninstaller** is a professional-grade Windows desktop application that completely removes software from your PC — including the **leftover files**, **registry entries**, and **orphaned data** that standard uninstallers leave behind.

Built with **pure Python** and **Tkinter**, it's a **single-file application** with **zero external dependencies** that runs on **Windows 10 / 11** without any installation.

> ⚡ **One file. One command. Zero dependencies.**

---

## ✨ Features

### 🏠 Dashboard
Real-time system overview — total installed apps, 32/64-bit split, startup entries, leftover counts, free disk space, and full system information (Windows version, computer name, user, architecture, admin status).

### 📦 Installed Software Scanner
Reads from **HKLM**, **HKCU**, and **WOW6432Node** uninstall registry keys. Search, filter by architecture (32/64-bit), sort by name/size/publisher, view detailed metadata for each app.

### 🧨 Deep Uninstaller
Analyzes an application, **backs up registry entries**, runs the **official uninstaller**, then rescans for leftovers. Never force-deletes when the official uninstaller fails.

### 🧹 Leftover Scanner
Searches `Program Files`, `Program Files (x86)`, `ProgramData`, `AppData`, `LocalAppData` for related folders — with **reason tracking** for every match. Manual approval before deletion.

### 🗂 Registry Cleaner
Scans `HKCU\Software`, `HKLM\Software`, `WOW6432Node` for app-related keys. **Backup with `reg export`** before deletion. Explicit confirmation required.

### 🚀 Startup Manager
Detects startup apps from **Run registry keys** (HKCU/HKLM) and **Startup folder**. Shows command paths and source.

### ⚙ Services Manager
Enumerates Windows services via `sc query`. Shows service name, display name, state, and executable path.

### 📚 Batch Uninstaller
Select multiple apps with Ctrl+click, uninstall sequentially, with progress bar and per-app logging.

### 💾 Backup & Restore
Registry backup to `%LOCALAPPDATA%\SCITBOSS_Backups`. Uninstall history tracking with timestamps.

### 🛡 System Protection
**NEVER** touches System32, SysWOW64, WinSxS, Defender, drivers, or shared runtime libraries. **No bypassing WRP / TrustedInstaller.**

### ❤ Health Analyzer
Detects broken install paths, missing uninstallers, and orphaned entries with severity levels.

### 📄 Reports
Generates styled **HTML reports** with branding, statistics, and tables — auto-opens in browser.

### 🔧 Settings
Scan depth, AppData inclusion, backup before cleanup, restore points, custom report folder.

### 🌓 Dark / Light Theme
Full theme switching — no restart needed.

### 🪟 Custom Title Bar
Modern title bar with **minimize / maximize / close** buttons and full drag support.

---

## 🖼 Screenshots

> The app uses a modern dark UI with a custom title bar, sidebar navigation, and card-based dashboard layout.

```
Install Command
git clone https://github.com/scitboss/Unstaller.git
cd Unstaller
python3 Unstaller.py
Or 
python uninstaller.py
```
