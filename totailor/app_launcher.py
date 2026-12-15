"""Standalone desktop app launcher for ToTailor Studio."""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import httpx
import uvicorn
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

from totailor.config import PROJECT_ROOT, WEB_STATIC_DIR


def ensure_app_icon() -> Path:
    """Generate a crisp multi-size ToTailor .ico icon if missing."""
    ico_path = WEB_STATIC_DIR / "totailor.ico"
    if ico_path.exists():
        return ico_path

    size = 256
    img = Image.new("RGBA", (size, size), (17, 17, 17, 255))
    draw = ImageDraw.Draw(img)

    draw.polygon([(125, 0), (256, 0), (256, 256), (72, 256)], fill=(124, 8, 8, 255))
    draw.polygon([(165, 0), (256, 0), (256, 256), (112, 256)], fill=(227, 27, 35, 255))
    draw.polygon([(205, 0), (222, 0), (169, 256), (152, 256)], fill=(255, 255, 255, 255))

    draw.rectangle([(34, 48), (138, 76)], fill=(255, 255, 255, 255))
    draw.rectangle([(72, 48), (100, 208)], fill=(255, 255, 255, 255))
    draw.rectangle([(0, 240), (256, 256)], fill=(227, 27, 35, 255))

    ico_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(ico_path, format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (32, 32), (16, 16)])
    return ico_path


def _ensure_valid_stdio(log_dir: Path) -> None:
    """Redirect None stdout/stderr under pythonw.exe so uvicorn/Click never crash on .isatty()."""
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "studio.log"
    if sys.stdout is None or sys.stderr is None:
        handle = open(log_file, "a", encoding="utf-8", buffering=1)
        if sys.stdout is None:
            sys.stdout = handle
        if sys.stderr is None:
            sys.stderr = handle


def _find_free_port(host: str = "127.0.0.1") -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((host, 0))
        return int(s.getsockname()[1])


def _get_chromium_executable() -> str:
    with sync_playwright() as p:
        return p.chromium.executable_path


def _show_windows_error(message: str) -> None:
    if os.name == "nt":
        try:
            import ctypes

            ctypes.windll.user32.MessageBoxW(0, message, "ToTailor Studio Launch Error", 0x10)
        except Exception:
            pass


def launch_desktop_app(host: str = "127.0.0.1", port: int | None = None) -> int:
    """Boot ToTailor Studio server and open a standalone Chromium --app window."""
    profile_root = PROJECT_ROOT / ".totailor_app_profile"
    _ensure_valid_stdio(profile_root)

    try:
        ensure_app_icon()
        target_port = port or _find_free_port(host)
        url = f"http://{host}:{target_port}"

        config = uvicorn.Config(
            "totailor.web.app:app",
            host=host,
            port=target_port,
            log_level="warning",
            log_config=None,
            access_log=False,
        )
        server = uvicorn.Server(config)
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()

        ready = False
        for _ in range(80):
            try:
                r = httpx.get(f"{url}/api/meta", timeout=1.0)
                if r.status_code == 200:
                    ready = True
                    break
            except Exception:
                time.sleep(0.15)

        if not ready:
            raise RuntimeError("Local ToTailor server did not respond in time.")

        chromium_exe = _get_chromium_executable()
        session_dir = Path(tempfile.mkdtemp(prefix="totailor_session_"))

        cmd = [
            chromium_exe,
            f"--app={url}",
            "--new-window",
            "--window-size=1480,940",
            "--window-position=60,30",
            f"--user-data-dir={session_dir}",
            "--no-first-run",
            "--no-default-browser-check",
        ]
        proc = subprocess.Popen(cmd)
        try:
            proc.wait()
        finally:
            server.should_exit = True
            thread.join(timeout=3.0)
            shutil.rmtree(session_dir, ignore_errors=True)
        return 0
    except Exception as exc:
        err_msg = f"Failed to start ToTailor Studio:\n{exc}"
        print(err_msg, file=sys.stderr)
        _show_windows_error(err_msg)
        return 1


def create_windows_desktop_shortcut() -> Path:
    """Create a Desktop shortcut (.lnk) launching ToTailor Studio without a terminal window."""
    if os.name != "nt":
        raise RuntimeError("Windows shortcut creation is only supported on Windows.")

    ico_path = ensure_app_icon()
    pythonw = Path(sys.executable).parent / "pythonw.exe"
    target_exe = str(pythonw if pythonw.exists() else Path(sys.executable))
    args = "-m totailor app"
    workdir = str(PROJECT_ROOT)

    ps_script = f"""
$desktop = [Environment]::GetFolderPath('Desktop')
$shortcutPath = Join-Path $desktop "ToTailor Studio.lnk"
$WshShell = New-Object -comObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut($shortcutPath)
$Shortcut.TargetPath = "{target_exe}"
$Shortcut.Arguments = "{args}"
$Shortcut.WorkingDirectory = "{workdir}"
$Shortcut.IconLocation = "{ico_path},0"
$Shortcut.Description = "ToTailor Studio - Automated Tailored 1-Page CV Generator"
$Shortcut.Save()
Write-Output $shortcutPath
"""
    res = subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps_script],
        check=True,
        capture_output=True,
        text=True,
    )
    return Path(res.stdout.strip())
