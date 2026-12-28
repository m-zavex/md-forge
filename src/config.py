"""
Global Configuration and Format Mappings for MD-Forge.
"""

# NotebookLM & Platform Limits
NOTEBOOKLM_WORD_LIMIT = 500000
MAX_CHAPTER_FILES = 20
MAX_TABLE_FILE_WORDS = 400000

# PDF & OCR Defaults
DEFAULT_OCR_LANG = "pol"
CHUNK_SIZE = 30
SAFE_PDF_MB_PER_CHUNK = 8.0

# Supported Archive Extensions (ZIP, TAR.GZ, TGZ, TAR.BZ2, TAR.XZ, etc.)
ARCHIVE_EXTENSIONS = {".zip", ".tar", ".tar.gz", ".tgz", ".tar.bz2", ".tbz2", ".tar.xz", ".txz"}

# Code & Script extensions to Markdown code block tags
CODE_EXTENSIONS = {
    ".txt": "text",
    ".py": "python",
    ".bat": "bat",
    ".cmd": "bat",
    ".ps1": "powershell",
    ".sh": "bash",
    ".bash": "bash",
    ".zsh": "bash",
    ".js": "javascript",
    ".ts": "typescript",
    ".jsx": "javascript",
    ".tsx": "typescript",
    ".json": "json",
    ".sql": "sql",
    ".css": "css",
    ".html": "html",
    ".xml": "xml",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".ini": "ini",
    ".toml": "toml",
    ".c": "c",
    ".h": "c",
    ".cpp": "cpp",
    ".hpp": "cpp",
    ".cs": "csharp",
    ".java": "java",
    ".go": "go",
    ".rs": "rust",
    ".php": "php",
    ".rb": "ruby",
    ".vala": "vala",
    ".swift": "swift",
    ".kt": "kotlin",
    ".kts": "kotlin",
    ".dart": "dart",
    ".lua": "lua",
    ".r": "r",
    ".m": "objectivec",
    ".mm": "objectivec",
    ".scala": "scala",
    ".groovy": "groovy",
    ".nim": "nim",
    ".zig": "zig",
    ".cmake": "cmake",
}

TABLE_EXTENSIONS = {".csv": ",", ".tsv": "\t", ".xlsx": None, ".xls": None}
AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".flac", ".ogg", ".wma"}
DOC_EXTENSIONS = {".epub", ".docx", ".pptx", ".html", ".htm"}