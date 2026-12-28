# MD-Forge 🚀
**Smart Drag-and-Drop Document, E-book, Scan, Table & Code Converter for NotebookLM and AI Workflows**

MD-Forge is a lightweight, modular Windows document pipeline engineered to transform large books, scanned PDFs, massive spreadsheets, e-books, source code, archives, and audio recordings into clean, structured **Markdown (`.md`)** files optimized for **Google NotebookLM**, **Claude**, **ChatGPT**, and local LLM workflows.

---

## 📋 Table of Contents
- [Why MD-Forge?](#-why-md-forge)
- [Key Features](#-key-features)
- [Supported Formats](#-supported-formats)
- [Prerequisites](#-prerequisites)
- [Installation](#-installation)
- [How to Use](#-how-to-use)
- [Modular Architecture (v1.1)](#-modular-architecture-v11)
- [Configuration & Customization](#-configuration--customization)
- [Troubleshooting & FAQ](#-troubleshooting--faq)
- [License & Author](#-license--author)

---

## 💡 Why MD-Forge?
AI document engines like Google NotebookLM deliver significantly higher accuracy and processing speeds when consuming structured Markdown rather than raw binary documents, scanned PDFs, complex spreadsheets, or audio files:

* **Bypass Spreadsheet & Table Truncation:** Large `.xlsx` and `.csv` files are often truncated at 100,000 tokens in standard web interfaces. MD-Forge uses **Smart Table Chunking** to split huge spreadsheets into 1,000-row chunks while **duplicating column header rows** across every slice so AI never loses context.
* **Eliminate OCR Timeouts & Memory Overloads:** Processing massive scanned books directly in browser tools can trigger timeouts and memory crashes. MD-Forge auto-detects text layers, splits heavy scans into safe page chunks (`CHUNK_SIZE = 30`), and processes OCR locally via **NAPS2 (Tesseract)**.
* **Prevent Notebook Source Limit Saturation:** Google NotebookLM caps notebooks at 50 total sources. MD-Forge automatically caps chapter splitting at 20 logical files per document and processes `.zip` archives into clean, structured Markdown bundles.
* **Offline Audio Speech-to-Text:** Transcribe voice notes, lectures, and meeting recordings (`.mp3`, `.wav`, `.m4a`) offline using local **Whisper** models without requiring cloud API keys or paid subscriptions.
* **Instant Source Code & Script Ingestion:** Ingesting multi-file source code projects into LLMs becomes effortless by automatically wrapping code files in syntax-highlighted Markdown code blocks with clean file headers.

---

## ✨ Key Features (v1.1)

| Feature | Description |
| :--- | :--- |
| 🔍 **Smart PDF Layer Detection** | Automatically checks whether a PDF contains an embedded text layer (via `pypdf`) to extract text directly and bypass slow OCR. |
| ⚡ **Adaptive OCR Chunking** | Splits large scanned PDFs into safe chunks (`CHUNK_SIZE = 30` pages, keeping slices under ~8 MB) to prevent CPU overheating and memory crashes. |
| 🔀 **NAPS2 (Tesseract) OCR Integration** | Invokes local `NAPS2.Console.exe` for accurate multi-language OCR (`pol`, `eng`, `ukr`, `pol+ukr`, etc.) with automatic language pack detection. |
| 📊 **Smart Table Chunking** | Splits massive `.csv` and `.xlsx` files into 1,000-row chunks with **duplicated header rows** in every slice to preserve column context. |
| 📦 **ZIP Archive Auto-Unpacking** | Automatically extracts `.zip` archives into temporary folders, filters supported document/code formats, and processes them seamlessly. |
| 🎙️ **Local Audio Transcription** | Interactive on-demand setup for **Whisper** & **FFmpeg** to transcribe audio (`.mp3`, `.wav`, `.m4a`) locally without API keys. |
| 📊 **NotebookLM Limit Tracker** | Calculates exact word counts and displays percentage usage against NotebookLM's 500,000-word single-source limit. |
| 📑 **Automated Chapter Splitting** | Detects heading patterns (`Chapter`, `Rozdział`, `Розділ`, `Глава`, `#`, etc.) and splits large books into up to 20 logical files. |
| 💻 **Source Code Formatting** | Wraps script files (`.py`, `.js`, `.sql`, `.bat`, `.ps1`, `.json`, etc.) into Markdown code blocks with explicit language syntax tags. |
| 🔀 **Markdown Merge & Split** | Drop multiple `.md` files to combine them into a single source, or drop a single large `.md` file to partition it by chapters. |
| 🖱️ **Zero-Config Drag & Drop** | Simply drag files onto `Convert_to_MD.bat` or use the interactive Windows File Explorer dialog. |

---

## 📋 Supported Formats

| Category | File Extensions | Conversion Strategy |
| :--- | :--- | :--- |
| **PDF Documents** | `.pdf` | Digital text layer extraction via `pypdf` or adaptive chunked OCR via `NAPS2.Console.exe`. |
| **Data & Tables** | `.csv`, `.tsv`, `.xlsx`, `.xls` | Smart Table Chunking with duplicated column headers to prevent AI truncation. |
| **ZIP Archives** | `.zip` | Automatic extraction, extension filtering, and batch processing. |
| **Audio (Speech-to-Text)** | `.mp3`, `.wav`, `.m4a`, `.flac`, `.ogg`, `.wma` | Offline Speech-to-Text transcription via local `openai-whisper` engine. |
| **E-books & Office** | `.epub`, `.docx`, `.pptx`, `.html` | Direct structured conversion to Markdown via `MarkItDown`. |
| **Markdown** | `.md` | Merge multiple Markdown files or auto-split a single file by chapter headers. |
| **Source Code & Scripts** | `.py`, `.bat`, `.cmd`, `.ps1`, `.sh`, `.js`, `.ts`, `.jsx`, `.tsx`, `.json`, `.sql`, `.css`, `.html`, `.xml`, `.yaml`, `.yml`, `.ini`, `.toml`, `.c`, `.cpp`, `.cs`, `.java`, `.go`, `.rs`, `.php`, `.rb` | Automatic code block wrapping with language syntax highlighting tags and file header comments. |

---

## 🛠️ Prerequisites

1. **Windows 10 / 11** (64-bit).
2. **Python 3.8 or newer** (Make sure **Add python.exe to PATH** is checked during installation).
3. **NAPS2 (Not Another PDF Scanner 2)** (Required only for OCR on scanned PDFs).
4. **FFmpeg** *(Optional, required only for local audio transcription)*.

---

## 🚀 How to Use

### Method 1: Drag & Drop (Fastest)
Drag one or multiple files/folders directly onto **`Convert_to_MD.bat`** in Windows Explorer.

### Method 2: Interactive GUI Menu
Double-click **`Convert_to_MD.bat`** without dragging any files to open the native Windows file selection dialog.

### Method 3: Direct Script Execution
```cmd
python src\main.py "path\to\document.pdf"
```

---

## 🧩 Modular Architecture (v1.1)

MD-Forge follows a clean, modular design where each script is concise (~80–120 lines of code) and handles a single core responsibility:

```text
md-forge/
├── Convert_to_MD.bat       # Primary Windows batch launcher with Python PATH check
├── LICENSE                  # MIT Open Source License
├── README.md                # Project documentation and usage guide
├── requirements.txt         # Core dependencies (pypdf, markitdown[all], openpyxl)
└── src/
    ├── config.py            # Central limits (500k words), constants & format mappings
    ├── env_check.py         # Dependency verifier & optional Whisper installer
    ├── code_processor.py    # Syntax-highlighted code block wrapper
    ├── table_processor.py   # CSV/XLSX smart chunker with header duplication
    ├── zip_processor.py     # ZIP archive extractor and format filter
    ├── ocr_engine.py        # PDF text layer checker & NAPS2 OCR chunk manager
    ├── pdf_pipeline.py      # High-level PDF direct extraction & OCR workflow
    ├── md_processor.py      # MarkItDown converter, word counter & chapter splitter
    ├── ui_helper.py         # Interactive CLI menus & Tkinter file selection dialog
    └── main.py              # Pipeline entry point & input router
```

---

## ⚙️ Configuration & Customization

All core limits and format mappings are centralized in **`src/config.py`**:

* **NotebookLM Word Limit Threshold**: `NOTEBOOKLM_WORD_LIMIT = 500000`
* **Maximum Split Chapter Files**: `MAX_CHAPTER_FILES = 20`
* **Default OCR Language**: `DEFAULT_OCR_LANG = "pol"` (Change to `"eng"`, `"ukr"`, etc.)
* **Adaptive OCR Page Chunk Size**: `CHUNK_SIZE = 30`
* **Max Rows per Table Chunk**: `MAX_ROWS_PER_TABLE_CHUNK = 1000` (`src/table_processor.py`)

---

## ❓ Troubleshooting & FAQ

<details>
<summary><b>Q: NAPS2.Console.exe is not found during OCR.</b></summary>
Install NAPS2 from <a href="https://www.naps2.com/">naps2.com</a>. Ensure Tesseract language components are selected during installation.
</details>

<details>
<summary><b>Q: How do I enable local audio transcription?</b></summary>
When you drop an audio file (e.g. <code>.mp3</code>, <code>.wav</code>), MD-Forge will prompt you to automatically install <code>openai-whisper</code> via pip. Ensure FFmpeg is installed on your system.
</details>

---

## 📄 License & Author

Distributed under the **MIT License**. Copyright (c) 2026 **m-zavex**
