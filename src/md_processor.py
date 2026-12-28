"""
Markdown Processor, Limit Calculator, Chapter Splitter & Smart Merger for MD-Forge.
"""

import os
import re
from markitdown import MarkItDown
from config import NOTEBOOKLM_WORD_LIMIT, MAX_CHAPTER_FILES, MAX_TABLE_FILE_WORDS
from ui_helper import ask_yn

_md_converter = None

def get_converter():
    global _md_converter
    if _md_converter is None:
        _md_converter = MarkItDown()
    return _md_converter

def count_words(text):
    return len(text.split())

def count_words_in_file(md_path):
    if not os.path.exists(md_path):
        return 0
    with open(md_path, "r", encoding="utf-8", errors="replace") as f:
        return count_words(f.read())

def format_limit_status(word_count):
    pct = (word_count / NOTEBOOKLM_WORD_LIMIT) * 100
    return f"~{word_count:,} words | {pct:.1f}% of NotebookLM 500k limit".replace(",", " ")

def convert_via_markitdown(input_path, output_md_path):
    """Direct conversion of supported office docs via MarkItDown."""
    converter = get_converter()
    result = converter.convert(input_path)
    text_out = result.text_content or ""
    with open(output_md_path, "w", encoding="utf-8") as out_f:
        out_f.write(text_out)
    return count_words(text_out)

def merge_md_files(md_paths, merged_out_path, delete_sources=False, add_headers=True):
    """Combines multiple Markdown files into a single file directly (used by PDF pipeline)."""
    chunks = []
    for p in md_paths:
        if os.path.exists(p):
            with open(p, "r", encoding="utf-8", errors="replace") as f:
                content = f.read().strip()
            if add_headers:
                base = os.path.basename(p)
                chunks.append(f"# Source: `{base}`\n\n{content}")
            else:
                chunks.append(content)

    combined = "\n\n---\n\n".join(chunks)
    with open(merged_out_path, "w", encoding="utf-8") as out_f:
        out_f.write(combined)

    if delete_sources:
        for p in md_paths:
            if os.path.exists(p) and os.path.abspath(p) != os.path.abspath(merged_out_path):
                os.remove(p)

    return count_words(combined)

def smart_merge_md_files(md_paths, target_dir, delete_sources=False, add_headers=True):
    """
    Combines multiple Markdown files into single or balanced multi-part files
    if total word count exceeds NotebookLM single-source limit.
    """
    valid_paths = [p for p in md_paths if os.path.exists(p)]
    if not valid_paths:
        return []

    file_data = []
    total_words = 0

    for p in valid_paths:
        with open(p, "r", encoding="utf-8", errors="replace") as f:
            content = f.read().strip()
        base = os.path.basename(p)
        formatted_chunk = f"# Source: `{base}`\n\n{content}" if add_headers else content
        w_cnt = count_words(formatted_chunk)
        file_data.append((p, formatted_chunk, w_cnt))
        total_words += w_cnt

    if total_words > NOTEBOOKLM_WORD_LIMIT:
        print(f"\n[!] WARNING: Total merged volume ({format_limit_status(total_words)}) exceeds single-source limit.")
        if ask_yn("Split merged output into balanced multi-part files (e.g., Merged_Sources_part01.md)?", default="y"):
            grouped_parts = []
            current_chunks = []
            current_words = 0

            for path, chunk, w_cnt in file_data:
                if current_words > 0 and (current_words + w_cnt) > MAX_TABLE_FILE_WORDS and len(grouped_parts) < MAX_CHAPTER_FILES - 1:
                    grouped_parts.append("\n\n---\n\n".join(current_chunks))
                    current_chunks = [chunk]
                    current_words = w_cnt
                else:
                    current_chunks.append(chunk)
                    current_words += w_cnt

            if current_chunks:
                grouped_parts.append("\n\n---\n\n".join(current_chunks))

            created_files = []
            print(f"\n    [Smart Merge] Splitting merged data into {len(grouped_parts)} balanced file(s):")
            for idx, text in enumerate(grouped_parts, 1):
                part_path = os.path.join(target_dir, f"Merged_Sources_part{idx:02d}.md")
                with open(part_path, "w", encoding="utf-8") as out_f:
                    out_f.write(text)
                created_files.append(part_path)
                pw = count_words(text)
                print(f"      * Merged_Sources_part{idx:02d}.md ({format_limit_status(pw)})")

            if delete_sources:
                for p in valid_paths:
                    if os.path.abspath(p) not in [os.path.abspath(cp) for cp in created_files]:
                        if os.path.exists(p):
                            os.remove(p)

            return created_files

    merged_path = os.path.join(target_dir, "Merged_Sources.md")
    combined = "\n\n---\n\n".join([item[1] for item in file_data])
    with open(merged_path, "w", encoding="utf-8") as out_f:
        out_f.write(combined)

    if delete_sources:
        for p in valid_paths:
            if os.path.exists(p) and os.path.abspath(p) != os.path.abspath(merged_path):
                os.remove(p)

    return [merged_path]

def split_md_by_chapters(full_text, out_dir, base_name):
    """Splits Markdown text into logical chapter files based on headings."""
    chapter_pattern = re.compile(
        r"^(?:#{1,2}\s+.+|(?:ROZDZIAŁ|Rozdział|CZĘŚĆ|Część|ROZDZ\.|CHAPTER|Chapter|PART|Part|ГЛАВА|Глава|РОЗДІЛ|Розділ|ЧАСТИНА|Частина)\s+[0-9IVXLCDMivxlcdm]+.*)$",
        re.MULTILINE | re.IGNORECASE
    )
    matches = list(chapter_pattern.finditer(full_text))

    if len(matches) < 2:
        print("    [!] No clear chapter headings found. Saving as a single file.")
        fallback_path = os.path.join(out_dir, f"{base_name}.md")
        with open(fallback_path, "w", encoding="utf-8") as f:
            f.write(full_text)
        return [fallback_path]

    raw_sections = []
    if matches[0].start() > 100:
        raw_sections.append(("00_Intro_and_TOC", full_text[:matches[0].start()].strip()))

    for i, m in enumerate(matches):
        start_pos = m.start()
        end_pos = matches[i + 1].start() if i + 1 < len(matches) else len(full_text)
        title_line = m.group(0).lstrip("#").strip()
        safe_title = re.sub(r'[\\/*?:"<>|]', "", title_line)[:45].strip().replace(" ", "_")
        raw_sections.append((safe_title or f"Chapter_{i+1}", full_text[start_pos:end_pos].strip()))

    final_sections = raw_sections
    if len(raw_sections) > MAX_CHAPTER_FILES:
        total_w = count_words(full_text)
        target_w = max(3000, total_w // MAX_CHAPTER_FILES)
        final_sections = []
        curr_title, curr_buf, curr_words = raw_sections[0][0], [], 0
        for title, body in raw_sections:
            w = count_words(body)
            if curr_words > 0 and (curr_words + w) > target_w and len(final_sections) < MAX_CHAPTER_FILES - 1:
                final_sections.append((curr_title, "\n\n".join(curr_buf)))
                curr_title, curr_buf, curr_words = title, [body], w
            else:
                curr_buf.append(body)
                curr_words += w
        if curr_buf:
            final_sections.append((curr_title, "\n\n".join(curr_buf)))

    chapters_dir = os.path.join(out_dir, f"{base_name}_chapters")
    os.makedirs(chapters_dir, exist_ok=True)
    created = []
    print(f"    Split into {len(final_sections)} logical files inside '{base_name}_chapters':")
    for idx, (title, body) in enumerate(final_sections, 1):
        fname = f"{idx:02d}_{title}.md"
        fpath = os.path.join(chapters_dir, fname)
        with open(fpath, "w", encoding="utf-8") as f:
            f.write(body)
        created.append(fpath)
        print(f"      * {fname} ({format_limit_status(count_words(body))})")
    return created