"""
High-level PDF Pipeline Manager for MD-Forge.
Includes page range selection, direct extraction, NAPS2 OCR, and chunk aggregation.
"""

import os
import pypdf
from config import DEFAULT_OCR_LANG, CHUNK_SIZE, SAFE_PDF_MB_PER_CHUNK
from env_check import find_naps2_console, get_installed_naps2_languages
from ocr_engine import (
    has_text_layer, build_page_chunks, extract_pdf_slice,
    run_naps2_ocr, extract_text_directly_from_pdf
)
from md_processor import (
    count_words_in_file, format_limit_status, convert_via_markitdown,
    merge_md_files, split_md_by_chapters
)
from ui_helper import ask_yn, ask_choice

def parse_page_ranges(range_str, total_pages):
    """Parses user input string like '1-10;15-20' or '5' into range tuples."""
    if not range_str.strip():
        return [(1, total_pages)]
    ranges = []
    parts = range_str.replace(",", ";").split(";")
    for part in parts:
        part = part.strip()
        if "-" in part:
            sub = part.split("-")
            try:
                s, e = int(sub[0]), int(sub[1])
                s = max(1, min(s, total_pages))
                e = max(s, min(e, total_pages))
                ranges.append((s, e))
            except ValueError:
                continue
        elif part.isdigit():
            p = int(part)
            if 1 <= p <= total_pages:
                ranges.append((p, p))
    return ranges if ranges else [(1, total_pages)]

def select_ocr_language(naps2_exe):
    installed = get_installed_naps2_languages(naps2_exe)
    if installed:
        print(f"[i] Installed NAPS2 OCR languages: [{', '.join(installed)}]")
    else:
        print("[!] No Tesseract language packs detected.")
    chosen = input(f"Press Enter for '{DEFAULT_OCR_LANG}', or type code (e.g. ukr, eng): ").strip().lower() or DEFAULT_OCR_LANG
    return chosen

def finalize_pdf_chunks(pdf_path, chunk_md_paths, intermediate_pdfs):
    """Aggregates chunked Markdown files back into a single source or chapter files."""
    if not chunk_md_paths:
        return

    base_name = os.path.splitext(os.path.basename(pdf_path))[0]
    out_dir = os.path.dirname(pdf_path)
    merged_md_path = os.path.join(out_dir, f"{base_name}.md")

    if len(chunk_md_paths) == 1:
        merged_words = count_words_in_file(chunk_md_paths[0])
    else:
        print(f"\n[Post-Processing] Generated {len(chunk_md_paths)} chunk files for '{base_name}'.")
        if ask_yn(f"Merge all chunks into single '{base_name}.md'?", default="y"):
            merged_words = merge_md_files(chunk_md_paths, merged_md_path, delete_sources=True, add_headers=False)
            print(f"    Merged into: {merged_md_path} ({format_limit_status(merged_words)})")
        else:
            merged_words = sum(count_words_in_file(p) for p in chunk_md_paths)

    if merged_words > 30000 and ask_yn("Split document into logical chapters by headings?", default="y"):
        target_md = merged_md_path if os.path.exists(merged_md_path) else chunk_md_paths[0]
        with open(target_md, "r", encoding="utf-8", errors="replace") as f:
            split_md_by_chapters(f.read(), out_dir, base_name)

    if intermediate_pdfs and ask_yn("Clean up temporary intermediate OCR PDF slices?", default="y"):
        for tmp_pdf in intermediate_pdfs:
            if os.path.exists(tmp_pdf):
                os.remove(tmp_pdf)

def handle_pdf_files(pdf_files):
    print(f"\n[PDF Pipeline] Processing {len(pdf_files)} PDF file(s).")
    digital_pdfs = [f for f in pdf_files if has_text_layer(f)]
    scan_pdfs = [f for f in pdf_files if f not in digital_pdfs]

    if digital_pdfs:
        print(f"\n[i] Detected digital text layer in {len(digital_pdfs)} PDF(s).")
        if ask_yn("Extract text directly bypassing slow OCR?"):
            for df in digital_pdfs:
                base = os.path.splitext(os.path.basename(df))[0]
                out_dir = os.path.dirname(df)
                out_md = os.path.join(out_dir, f"{base}.md")
                words = extract_text_directly_from_pdf(df, out_md)
                print(f"    Created: {out_md} ({format_limit_status(words)})")
                if words > 30000 and ask_yn("    Split into chapters by headings?"):
                    with open(out_md, "r", encoding="utf-8", errors="replace") as mf:
                        split_md_by_chapters(mf.read(), out_dir, base)
        else:
            scan_pdfs.extend(digital_pdfs)

    if not scan_pdfs:
        return

    naps2_exe = find_naps2_console()
    if not naps2_exe:
        print("\n[ERROR] NAPS2.Console.exe NOT found. Download from https://naps2.com for OCR.")
        return

    ocr_lang = select_ocr_language(naps2_exe)

    for f in scan_pdfs:
        d = os.path.dirname(f)
        n = os.path.splitext(os.path.basename(f))[0]
        reader = pypdf.PdfReader(f)
        total = len(reader.pages)

        print(f"\n--- Processing: '{n}.pdf' ({total} pages) ---")
        range_in = input(f"Enter page range for '{n}.pdf' (e.g. '1-20;25-50', or Press Enter for ALL {total} pages): ").strip()
        selected_ranges = parse_page_ranges(range_in, total)

        mb_per_page = (os.path.getsize(f) / (1024 * 1024)) / max(1, total)
        chunk_size = max(5, min(CHUNK_SIZE, int(SAFE_PDF_MB_PER_CHUNK / mb_per_page))) if mb_per_page > 0 else CHUNK_SIZE

        chunk_md_paths = []
        intermediate_pdfs = []

        for r_start, r_end in selected_ranges:
            chunks = build_page_chunks(r_start, r_end, chunk_size)
            for cs, ce in chunks:
                tmp_pdf = os.path.join(d, f"{n}_{cs}-{ce}_tmp.pdf")
                extract_pdf_slice(reader, cs, ce, tmp_pdf)
                ocr_pdf = os.path.join(d, f"{n}_{cs}-{ce}_ocr.pdf")
                
                print(f"  [OCR] Processing pages {cs}-{ce}...")
                if run_naps2_ocr(naps2_exe, tmp_pdf, ocr_pdf, ocr_lang):
                    intermediate_pdfs.append(ocr_pdf)
                    out_md = os.path.join(d, f"{n}_{cs}-{ce}.md")
                    words = convert_via_markitdown(ocr_pdf, out_md)
                    chunk_md_paths.append(out_md)
                    print(f"    -> Created: {out_md} ({format_limit_status(words)})")

                if os.path.exists(tmp_pdf):
                    os.remove(tmp_pdf)

        finalize_pdf_chunks(f, chunk_md_paths, intermediate_pdfs)
