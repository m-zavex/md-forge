"""
Smart Table (CSV/XLSX) Processor & Chunking Engine for MD-Forge.
Prevents MarkItDown & NotebookLM timeouts on massive datasets by chunking tables
with duplicated header rows, sanitized Markdown cells, and automatic file
splitting for datasets exceeding NotebookLM single-source limits.
"""

import os
import csv
import re
import openpyxl
from config import MAX_CHAPTER_FILES, MAX_TABLE_FILE_WORDS

MAX_ROWS_PER_TABLE_CHUNK = 1000

def clean_cell(val):
    """Sanitizes cell value to prevent Markdown table formatting corruption."""
    if val is None:
        return ""
    return str(val).replace("\r\n", " ").replace("\n", " ").replace("\r", "").replace("|", "/")

def process_csv(filepath, delimiter=","):
    """Reads a CSV/TSV file and builds Markdown chunks with repeated header rows."""
    try:
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            raw_rows = list(csv.reader(f, delimiter=delimiter))
    except Exception:
        with open(filepath, "r", encoding="utf-16", errors="replace") as f:
            raw_rows = list(csv.reader(f, delimiter=delimiter))

    if not raw_rows:
        return ""

    rows = [[clean_cell(cell) for cell in row] for row in raw_rows]
    header = rows[0]
    data_rows = rows[1:]

    if not data_rows:
        header_str = " | ".join(header)
        return f"| {header_str} |\n| " + " | ".join(["---"] * len(header)) + " |\n"

    header_md = "| " + " | ".join(header) + " |\n| " + " | ".join(["---"] * len(header)) + " |"
    total_data = len(data_rows)

    if total_data <= MAX_ROWS_PER_TABLE_CHUNK:
        lines = [header_md] + ["| " + " | ".join(row) + " |" for row in data_rows]
        return "\n".join(lines)

    chunk_mds = []
    for i in range(0, total_data, MAX_ROWS_PER_TABLE_CHUNK):
        sub_rows = data_rows[i:i + MAX_ROWS_PER_TABLE_CHUNK]
        part_num = (i // MAX_ROWS_PER_TABLE_CHUNK) + 1
        lines = [
            f"### Table Part {part_num} (Rows {i + 1}-{i + len(sub_rows)})\n",
            header_md
        ] + ["| " + " | ".join(row) + " |" for row in sub_rows]
        chunk_mds.append("\n".join(lines))

    return "\n\n---\n\n".join(chunk_mds)

def process_xlsx(filepath):
    """Processes multi-sheet XLSX workbooks into structured Markdown with sheet headers."""
    try:
        wb = openpyxl.load_workbook(filepath, read_only=True, data_only=True)
    except Exception as e:
        return f"Error reading Excel workbook: {e}"

    sheet_mds = []
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        raw_rows = []
        for r in ws.iter_rows(values_only=True):
            if any(cell is not None for cell in r):
                raw_rows.append([clean_cell(cell) for cell in r])

        if not raw_rows:
            continue

        header = raw_rows[0]
        data_rows = raw_rows[1:]
        header_md = "| " + " | ".join(header) + " |\n| " + " | ".join(["---"] * len(header)) + " |"
        lines = [f"## Sheet: `{sheet_name}`\n"]

        if len(data_rows) <= MAX_ROWS_PER_TABLE_CHUNK:
            lines.append(header_md)
            lines.extend(["| " + " | ".join(row) + " |" for row in data_rows])
        else:
            for i in range(0, len(data_rows), MAX_ROWS_PER_TABLE_CHUNK):
                sub = data_rows[i:i + MAX_ROWS_PER_TABLE_CHUNK]
                part_num = (i // MAX_ROWS_PER_TABLE_CHUNK) + 1
                lines.append(f"### Part {part_num}\n" + header_md)
                lines.extend(["| " + " | ".join(row) + " |" for row in sub])
                lines.append("\n---\n")

        sheet_mds.append("\n".join(lines))

    wb.close()
    return "\n\n---\n\n".join(sheet_mds) if sheet_mds else "Empty Excel file."

def split_table_md_text(md_text, out_dir, base_name, max_words=MAX_TABLE_FILE_WORDS, max_files=MAX_CHAPTER_FILES):
    """Splits large table Markdown content into multiple files if it exceeds max_words."""
    words = len(md_text.split())

    if words <= max_words:
        out_path = os.path.join(out_dir, f"{base_name}.md")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(md_text)
        return [out_path], words

    pattern = re.compile(r"^(?:###\s+Table\s+Part\s+\d+|###\s+Part\s+\d+|##\s+Sheet:)", re.MULTILINE)
    matches = list(pattern.finditer(md_text))

    if not matches:
        out_path = os.path.join(out_dir, f"{base_name}.md")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(md_text)
        return [out_path], words

    chunks = []
    for i, m in enumerate(matches):
        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(md_text)
        chunks.append(md_text[start:end].strip())

    grouped_files = []
    current_chunks = []
    current_words = 0

    for chunk in chunks:
        c_words = len(chunk.split())
        if current_words > 0 and (current_words + c_words) > max_words and len(grouped_files) < max_files - 1:
            grouped_files.append("\n\n---\n\n".join(current_chunks))
            current_chunks = [chunk]
            current_words = c_words
        else:
            current_chunks.append(chunk)
            current_words += c_words

    if current_chunks:
        grouped_files.append("\n\n---\n\n".join(current_chunks))

    created_paths = []
    print(f"\n    [Table Auto-Splitter] Huge dataset (~{words:,} words) exceeds single-file threshold.")
    print(f"    Splitting into {len(grouped_files)} balanced file(s):")
    for idx, content in enumerate(grouped_files, 1):
        fname = f"{base_name}_part{idx:02d}.md"
        fpath = os.path.join(out_dir, fname)
        with open(fpath, "w", encoding="utf-8") as f:
            f.write(content)
        created_paths.append(fpath)
        w_cnt = len(content.split())
        pct = (w_cnt / 500000) * 100
        print(f"      * {fname} (~{w_cnt:,} words | {pct:.1f}% of NotebookLM 500k limit)")

    return created_paths, words

def convert_table_to_markdown(input_path, output_md_path):
    """Main entry point for CSV/XLSX conversion with smart chunking and auto-splitting."""
    ext = os.path.splitext(input_path)[1].lower()
    if ext in (".csv", ".tsv"):
        sep = "\t" if ext == ".tsv" else ","
        md_text = process_csv(input_path, delimiter=sep)
    elif ext in (".xlsx", ".xls"):
        md_text = process_xlsx(input_path)
    else:
        md_text = ""

    out_dir = os.path.dirname(output_md_path)
    base_name = os.path.splitext(os.path.basename(input_path))[0]

    created_files, words = split_table_md_text(md_text, out_dir, base_name)
    return created_files, words