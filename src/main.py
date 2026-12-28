"""
MD-Forge v1.1.6 - Main Entry Point.
Smart Drag-and-Drop Document, E-book, Scan, Table, Code, Repo & Multi-Archive Converter for NotebookLM.
"""

import sys
import os
import shutil
from config import CODE_EXTENSIONS, TABLE_EXTENSIONS, AUDIO_EXTENSIONS, DOC_EXTENSIONS, ARCHIVE_EXTENSIONS
from env_check import ensure_python_packages, ensure_audio_packages
from code_processor import is_code_file, convert_code_to_markdown, is_binary_file
from table_processor import convert_table_to_markdown
from zip_processor import extract_and_filter_zip, cleanup_zip_temp_dir
from pdf_pipeline import handle_pdf_files
from md_processor import (
    convert_via_markitdown, merge_md_files, smart_merge_md_files,
    count_words_in_file, format_limit_status, split_md_by_chapters
)
from ui_helper import ask_yn, open_file_dialog

def is_supported_file(filepath):
    ext = os.path.splitext(filepath)[1].lower()
    lower_path = filepath.lower()
    if any(lower_path.endswith(a_ext) for a_ext in ARCHIVE_EXTENSIONS):
        return True
    if ext in TABLE_EXTENSIONS or ext in AUDIO_EXTENSIONS or ext in DOC_EXTENSIONS or ext in {".pdf", ".md"}:
        return True
    return is_code_file(filepath)

def gather_input_files():
    """Gathers dropped files from sys.argv or opens file picker dialog."""
    if len(sys.argv) > 1:
        raw_paths = sys.argv[1:]
        files = []
        for p in raw_paths:
            if os.path.isfile(p):
                files.append(p)
            elif os.path.isdir(p):
                for root, _, f_list in os.walk(p):
                    for f in f_list:
                        files.append(os.path.join(root, f))
        return files
    
    print("=" * 60)
    print("   MD-Forge v1.1: Document, Code & Repo Converter for NotebookLM")
    print("=" * 60)
    print("No files dropped. Opening file selection dialog...")
    return open_file_dialog()

def process_file_pipeline(file_paths):
    """Routes files to appropriate specialized converters based on extension and content."""
    archive_files = [f for f in file_paths if any(f.lower().endswith(ext) for ext in ARCHIVE_EXTENSIONS)]
    expanded_files = [f for f in file_paths if not any(f.lower().endswith(ext) for ext in ARCHIVE_EXTENSIONS)]
    zip_temp_dirs = []
    global_skipped = []

    # 1. Expand Archives (ZIP, TAR.GZ, TGZ, TAR.BZ2, TAR.XZ) if present
    for z in archive_files:
        print(f"\n[ARCHIVE] Unpacking: {os.path.basename(z)}...")
        extract_dir, extracted, skipped = extract_and_filter_zip(z, is_supported_file)
        expanded_files.extend(extracted)
        zip_temp_dirs.append((z, extract_dir))
        global_skipped.extend(skipped)
        print(f"          * Extracted {len(extracted)} valid file(s). Skipped {len(skipped)} file(s).")

    # 2. Separate PDF files for PDF pipeline
    pdf_files = [f for f in expanded_files if f.lower().endswith(".pdf")]
    other_files = [f for f in expanded_files if not f.lower().endswith(".pdf")]

    created_mds = []

    # 3. Handle PDF files
    if pdf_files:
        handle_pdf_files(pdf_files)
        for pdf in pdf_files:
            base = os.path.splitext(os.path.basename(pdf))[0]
            md_candidate = os.path.join(os.path.dirname(pdf), f"{base}.md")
            if os.path.exists(md_candidate):
                created_mds.append(md_candidate)

    # 4. Handle Code, Tables, Office Docs, Audio, Markdown
    audio_setup_checked = False
    has_audio_libs = False

    for f in other_files:
        ext = os.path.splitext(f)[1].lower()
        out_md = os.path.splitext(f)[0] + ".md"
        base_name = os.path.basename(f)

        if ext == ".md":
            created_mds.append(f)
            words = count_words_in_file(f)
            print(f"[Markdown] Found existing Markdown `{base_name}` ({format_limit_status(words)})")
            if len(other_files) == 1 and words > 30000:
                if ask_yn(f"Split `{base_name}` into chapters by headings?"):
                    with open(f, "r", encoding="utf-8", errors="replace") as mf:
                        split_md_by_chapters(mf.read(), os.path.dirname(f), os.path.splitext(base_name)[0])

        elif is_code_file(f):
            print(f"[Code/Text] Wrapping `{base_name}`...")
            words = convert_code_to_markdown(f, out_md)
            created_mds.append(out_md)
            print(f"       -> Created: {out_md} ({format_limit_status(words)})")

        elif ext in TABLE_EXTENSIONS:
            print(f"[Table] Processing `{base_name}` with smart chunking...")
            created_files, words = convert_table_to_markdown(f, out_md)
            created_mds.extend(created_files)
            if len(created_files) == 1:
                print(f"       -> Created: {created_files[0]} ({format_limit_status(words)})")
            else:
                print(f"       -> Auto-split huge table into {len(created_files)} files (~{words:,} words total)")

        elif ext in DOC_EXTENSIONS:
            print(f"[Office Doc] Converting `{base_name}` via MarkItDown...")
            words = convert_via_markitdown(f, out_md)
            created_mds.append(out_md)
            print(f"       -> Created: {out_md} ({format_limit_status(words)})")

        elif ext in AUDIO_EXTENSIONS:
            if not audio_setup_checked:
                has_audio_libs = ensure_audio_packages()
                audio_setup_checked = True

            if has_audio_libs:
                print(f"[Audio] Transcribing `{base_name}` locally...")
                words = convert_via_markitdown(f, out_md)
                created_mds.append(out_md)
                print(f"       -> Created: {out_md} ({format_limit_status(words)})")
            else:
                global_skipped.append((base_name, "Skipped audio (Whisper setup declined)"))
        else:
            if is_binary_file(f):
                global_skipped.append((base_name, "Binary file"))
            else:
                global_skipped.append((base_name, "Unsupported format"))

    # 5. Clean Archive temp directories and update created_mds paths to main archive folder
    for zip_path, extract_dir in zip_temp_dirs:
        main_dir = os.path.dirname(zip_path)
        if os.path.exists(extract_dir):
            abs_extract = os.path.abspath(extract_dir)
            updated_mds = []
            for path in created_mds:
                abs_path = os.path.abspath(path)
                if abs_path.startswith(abs_extract):
                    fname = os.path.basename(path)
                    dst_path = os.path.join(main_dir, fname)
                    if os.path.exists(path):
                        shutil.move(path, dst_path)
                    if dst_path not in updated_mds:
                        updated_mds.append(dst_path)
                else:
                    if path not in updated_mds:
                        updated_mds.append(path)
            created_mds = updated_mds
            cleanup_zip_temp_dir(extract_dir)
            print(f"[ARCHIVE] Moved output Markdown files to '{main_dir}' and cleaned up temp folder.")

    # 6. Display Skipped Files Summary
    if global_skipped:
        print(f"\n" + "=" * 60)
        print(f"   [Skipped Files Summary] {len(global_skipped)} file(s) were skipped:")
        print("=" * 60)
        for fname, reason in global_skipped[:15]:
            print(f"  * {fname} -> ({reason})")
        if len(global_skipped) > 15:
            print(f"  ... and {len(global_skipped) - 15} more file(s).")

    # 7. Global Merge Option with Smart Limit Checking
    if len(created_mds) > 1:
        print(f"\n[Merge Option] Converted/found {len(created_mds)} Markdown file(s).")
        if ask_yn("Merge all Markdown outputs into a single file/package?", default="n"):
            first_dir = os.path.dirname(created_mds[0])
            delete_sources = ask_yn("Delete individual Markdown files after merging?", default="y")
            result_files = smart_merge_md_files(created_mds, first_dir, delete_sources=delete_sources)
            if len(result_files) == 1:
                w_total = count_words_in_file(result_files[0])
                print(f"\n[SUCCESS] Created: {result_files[0]}")
                print(f"          Total Volume: {format_limit_status(w_total)}")
            else:
                print(f"\n[SUCCESS] Created {len(result_files)} merged part files.")

def main():
    ensure_python_packages()
    files = gather_input_files()
    if not files:
        print("\nNo valid files selected for processing. Exiting.")
        return
    
    process_file_pipeline(files)
    print("\n[Complete] MD-Forge pipeline finished. Press Enter to exit.")
    input()

if __name__ == "__main__":
    main()