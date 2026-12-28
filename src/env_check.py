"""
Dependency & Environment Checker for MD-Forge.
"""

import sys
import os
import subprocess
import glob
import shutil

REQUIRED_PACKAGES = {
    "pypdf": "pypdf",
    "markitdown": "markitdown[all]",
    "openpyxl": "openpyxl",
}

def ensure_python_packages():
    """Checks for core Python libraries and installs them via pip if missing."""
    for module_name, pip_name in REQUIRED_PACKAGES.items():
        try:
            __import__(module_name)
        except ImportError:
            print(f"[Setup] Missing library '{module_name}'. Installing '{pip_name}'...")
            try:
                subprocess.check_call([sys.executable, "-m", "pip", "install", pip_name])
                print(f"[Setup] '{pip_name}' installed successfully.\n")
            except subprocess.CalledProcessError as e:
                print(f"[ERROR] Failed to install '{pip_name}'. Internet connection may be required. Details: {e}")

def ensure_audio_packages():
    """Prompts and installs optional Whisper audio libraries if requested."""
    try:
        import whisper
        return True
    except ImportError:
        print("\n[Audio Setup] Whisper library is required for local audio transcription.")
        ans = input("Would you like to auto-install 'openai-whisper' now via pip? [y/n]: ").strip().lower()
        if ans in ("y", "yes", "т", "так"):
            try:
                subprocess.check_call([sys.executable, "-m", "pip", "install", "openai-whisper"])
                print("[Audio Setup] Whisper installed successfully!\n")
                return True
            except Exception as e:
                print(f"[ERROR] Could not install Whisper: {e}")
                return False
        return False

def find_naps2_console():
    """Searches for NAPS2.Console.exe in standard system paths and PATH."""
    path_from_sys = shutil.which("NAPS2.Console.exe")
    if path_from_sys:
        return path_from_sys

    possible_paths = [
        r"C:\Program Files\NAPS2\NAPS2.Console.exe",
        r"C:\Program Files (x86)\NAPS2\NAPS2.Console.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\NAPS2\NAPS2.Console.exe"),
        os.path.expandvars(r"%APPDATA%\NAPS2\NAPS2.Console.exe"),
    ]
    for p in possible_paths:
        if os.path.isfile(p):
            return p
    return None

def get_installed_naps2_languages(naps2_exe_path=None):
    """Scans NAPS2 data folders for installed Tesseract language packs."""
    search_roots = [
        os.path.expandvars(r"%APPDATA%\NAPS2"),
        os.path.expandvars(r"%LOCALAPPDATA%\NAPS2"),
    ]
    if naps2_exe_path:
        search_roots.append(os.path.dirname(naps2_exe_path))

    langs = set()
    for root in search_roots:
        if os.path.isdir(root):
            for filepath in glob.glob(os.path.join(root, "**", "*.traineddata"), recursive=True):
                lang = os.path.splitext(os.path.basename(filepath))[0]
                if lang.lower() != "osd":
                    langs.add(lang)
    return sorted(langs)