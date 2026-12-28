"""
UI Dialog & Terminal Interaction Helper for MD-Forge.
"""

import sys
import os

def ask_yn(prompt, default="y"):
    """Prompts the user for a Yes/No question in the terminal."""
    choices = " [Y/n]: " if default.lower() == "y" else " [y/N]: "
    try:
        ans = input(prompt + choices).strip().lower()
    except (KeyboardInterrupt, EOFError):
        print("\nOperation cancelled by user.")
        sys.exit(0)
        
    if not ans:
        return default.lower() == "y"
    return ans in ("y", "yes", "т", "так")

def ask_choice(prompt, options):
    """Displays a numbered choice menu to the user."""
    print(f"\n{prompt}")
    for idx, opt in enumerate(options, 1):
        print(f"  {idx}. {opt}")
    
    while True:
        try:
            val = input(f"Select option (1-{len(options)}): ").strip()
            if val.isdigit() and 1 <= int(val) <= len(options):
                return int(val)
        except (KeyboardInterrupt, EOFError):
            sys.exit(0)
        print("Invalid selection. Try again.")

def open_file_dialog():
    """Opens native Windows file picker dialog if available."""
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        files = filedialog.askopenfilenames(
            title="MD-Forge: Select files to convert",
            filetypes=[
                ("All Supported Files", "*.pdf;*.docx;*.pptx;*.epub;*.csv;*.xlsx;*.zip;*.mp3;*.wav;*.py;*.bat;*.json;*.txt"),
                ("All Files", "*.*")
            ]
        )
        return list(files)
    except Exception:
        print("[!] Native file picker GUI unavailable. Using CLI input mode.")
        return []