"""
Source Code, Configuration & Script Converter for MD-Forge.
Includes smart binary vs. text content detection for non-standard code files.
"""

import os
from config import CODE_EXTENSIONS

KNOWN_TEXT_FILENAMES = {
    "makefile", "dockerfile", "license", "readme", "cmakelists.txt",
    "gitignore", "gitmodules", "dockerignore", "procfile", "gemfile", "vagrantfile",
    "cargo.toml", "cargo.lock", "package.json", "tsconfig.json"
}

def is_binary_file(filepath, sample_size=4096):
    """Checks if a file is binary by inspecting its byte content for null characters."""
    try:
        with open(filepath, "rb") as f:
            chunk = f.read(sample_size)
            if b"\x00" in chunk:
                return True
            return False
    except Exception:
        return True

def is_code_file(filepath):
    """Checks if a file is source code, script, or readable text file."""
    ext = os.path.splitext(filepath)[1].lower()
    base_name = os.path.basename(filepath).lower()

    if ext in CODE_EXTENSIONS or base_name in KNOWN_TEXT_FILENAMES:
        return True

    # Fallback for code files with missing/uncommon extensions (.rs, .h, .vala, etc.)
    if not ext or len(ext) <= 6:
        return not is_binary_file(filepath)

    return False

def convert_code_to_markdown(input_path, output_md_path):
    """Wraps source code or scripts in syntax-highlighted Markdown code blocks."""
    ext = os.path.splitext(input_path)[1].lower()
    filename = os.path.basename(input_path)
    lang_tag = CODE_EXTENSIONS.get(ext, "text")

    try:
        with open(input_path, "r", encoding="utf-8", errors="replace") as f:
            code_content = f.read()
    except Exception as e:
        code_content = f"// Error reading file: {e}"

    formatted = f"# File: `{filename}`\n\n```{lang_tag}\n{code_content.rstrip()}\n```\n"
    
    with open(output_md_path, "w", encoding="utf-8") as out_f:
        out_f.write(formatted)
        
    words = len(formatted.split())
    return words