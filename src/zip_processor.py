"""
Archive Extractor & Filter for MD-Forge (ZIP, TAR.GZ, TGZ, TAR.BZ2, TAR.XZ, etc.).
"""

import os
import zipfile
import tarfile
import shutil

def get_clean_archive_basename(filepath):
    """Strips composite archive extensions like .tar.gz, .tar.bz2, .tgz safely."""
    filename = os.path.basename(filepath)
    for ext in [".tar.gz", ".tar.bz2", ".tar.xz", ".tgz", ".tbz2", ".txz"]:
        if filename.lower().endswith(ext):
            return filename[:-len(ext)]
    return os.path.splitext(filename)[0]

def extract_and_filter_zip(zip_path, target_extensions_checker):
    """
    Extracts an archive (.zip, .tar.gz, .tgz, .tar.bz2, etc.) into a temporary folder
    and returns extracted valid files along with a log of skipped files.
    """
    base_name = get_clean_archive_basename(zip_path)
    extract_dir = os.path.join(os.path.dirname(zip_path), f"__unpacked_{base_name}")
    os.makedirs(extract_dir, exist_ok=True)

    extracted_files = []
    skipped_files = []

    unpack_success = False
    try:
        shutil.unpack_archive(zip_path, extract_dir)
        unpack_success = True
    except Exception:
        try:
            if zip_path.lower().endswith((".tar.gz", ".tgz", ".tar.bz2", ".tbz2", ".tar.xz", ".txz", ".tar")):
                with tarfile.open(zip_path, "r:*") as tar_ref:
                    tar_ref.extractall(extract_dir)
                unpack_success = True
            else:
                with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                    zip_ref.extractall(extract_dir)
                unpack_success = True
        except Exception as e:
            print(f"[!] Error unpacking archive '{os.path.basename(zip_path)}': {e}")

    if unpack_success:
        for root, _, files in os.walk(extract_dir):
            for file in files:
                full_p = os.path.join(root, file)
                rel_p = os.path.relpath(full_p, extract_dir)

                if "__pycache__" in rel_p or ".git/" in rel_p.replace("\\", "/") or rel_p.startswith(".git"):
                    skipped_files.append((rel_p, "Git/System cache"))
                    continue

                if target_extensions_checker(full_p):
                    extracted_files.append(full_p)
                else:
                    skipped_files.append((rel_p, "Binary file"))

    return extract_dir, extracted_files, skipped_files

def cleanup_zip_temp_dir(extract_dir):
    """Removes temporary unpacking directory after processing."""
    if os.path.exists(extract_dir):
        try:
            shutil.rmtree(extract_dir)
        except Exception as e:
            print(f"[!] Could not remove temp folder '{extract_dir}': {e}")