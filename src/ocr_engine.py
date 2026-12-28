"""
Low-level PDF Text Extraction & NAPS2 OCR Engine for MD-Forge.
"""

import os
import subprocess
import pypdf
from config import CHUNK_SIZE

def has_text_layer(pdf_path, pages_to_check=10, min_chars=150):
    """Checks if PDF already contains an embedded readable text layer."""
    try:
        reader = pypdf.PdfReader(pdf_path)
        check_count = min(len(reader.pages), pages_to_check)
        extracted_chars = 0
        for i in range(check_count):
            txt = reader.pages[i].extract_text() or ""
            extracted_chars += len(txt.strip())
            if extracted_chars >= min_chars:
                return True
        return False
    except Exception:
        return False

def build_page_chunks(start_page, end_page, chunk_size=CHUNK_SIZE):
    """Splits a 1-based page range into smaller chunks."""
    chunks = []
    curr = start_page
    while curr <= end_page:
        chunk_end = min(curr + chunk_size - 1, end_page)
        chunks.append((curr, chunk_end))
        curr = chunk_end + 1
    return chunks

def extract_pdf_slice(reader, start_page, end_page, out_path):
    """Saves a specific page range into a separate PDF slice."""
    writer = pypdf.PdfWriter()
    for i in range(start_page - 1, end_page):
        writer.add_page(reader.pages[i])
    with open(out_path, "wb") as f:
        writer.write(f)

def run_naps2_ocr(naps2_exe, input_pdf, output_pdf, lang="pol"):
    """Runs NAPS2 console OCR on a single PDF slice."""
    cmd = [
        naps2_exe,
        "-i", input_pdf,
        "-n", "0",
        "-o", output_pdf,
        "--enableocr",
        "--ocrlang", lang
    ]
    subprocess.run(cmd, check=False)
    return os.path.exists(output_pdf)

def merge_pdfs(pdf_paths, merged_out_path):
    """Merges multiple PDF files into one and deletes source chunks."""
    merger = pypdf.PdfWriter()
    added = 0
    for p in pdf_paths:
        if os.path.exists(p):
            merger.append(p)
            added += 1
    if added > 0:
        with open(merged_out_path, "wb") as out_f:
            merger.write(out_f)
    merger.close()
    for p in pdf_paths:
        if os.path.exists(p):
            os.remove(p)
    return added > 0

def extract_text_directly_from_pdf(pdf_path, output_md_path):
    """Direct text extraction bypassing MarkItDown byte limits."""
    reader = pypdf.PdfReader(pdf_path)
    pages_text = []
    for idx, page in enumerate(reader.pages, 1):
        txt = (page.extract_text() or "").strip()
        if txt:
            pages_text.append(f"<!-- Page {idx} -->\n{txt}")
    full_text = "\n\n".join(pages_text)
    with open(output_md_path, "w", encoding="utf-8") as f:
        f.write(full_text)
    return len(full_text.split())