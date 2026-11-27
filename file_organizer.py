"""
Task 3: Task Automation - File Organizer
-----------------------------------------
Automates a repetitive task: sorting a messy folder.
- Moves files into folders by extension (so all .jpg files go to "Images")
- Detects duplicate files (same content) and moves them to "Duplicates"
- Handles errors safely (missing folder, permissions, name clashes)
- Writes an activity report (organizer_report.txt)
- Has a dry-run mode so you can preview before anything moves

Uses: os, shutil, hashlib, datetime
"""

import hashlib
import os
import shutil
from datetime import datetime

CATEGORIES = {
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"},
    "Documents": {".pdf", ".doc", ".docx", ".txt", ".ppt", ".pptx", ".xls", ".xlsx", ".csv"},
    "Videos": {".mp4", ".mkv", ".avi", ".mov"},
    "Audio": {".mp3", ".wav", ".aac", ".flac"},
    "Archives": {".zip", ".rar", ".7z", ".tar", ".gz"},
    "Code": {".py", ".js", ".html", ".css", ".java", ".c", ".cpp"},
}
DUPLICATES_FOLDER = "Duplicates"
REPORT_NAME = "organizer_report.txt"


def get_category(filename):
    """Return the category folder name for a file based on its extension."""
    ext = os.path.splitext(filename)[1].lower()
    for category, extensions in CATEGORIES.items():
        if ext in extensions:
            return category
    return "Others"


def file_hash(path):
    """Return a SHA-256 hash of the file's content (used to find duplicates)."""
    sha = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha.update(chunk)
    return sha.hexdigest()


def unique_path(folder, filename):
    """If filename already exists in folder, add _1, _2... so nothing is overwritten."""
    base, ext = os.path.splitext(filename)
    candidate = os.path.join(folder, filename)
    counter = 1
    while os.path.exists(candidate):
        candidate = os.path.join(folder, f"{base}_{counter}{ext}")
        counter += 1
    return candidate


def organize(folder, dry_run=True):
    """Organize the files directly inside `folder`. Returns a results dictionary."""
    results = {"moved": [], "duplicates": [], "errors": [], "counts": {}}
    seen_hashes = {}  # content hash -> first file name with that content

    files = sorted(
        f for f in os.listdir(folder)
        if os.path.isfile(os.path.join(folder, f)) and f != REPORT_NAME
    )

    for name in files:
        source = os.path.join(folder, name)
        try:
            digest = file_hash(source)

            if digest in seen_hashes:
                target_folder_name = DUPLICATES_FOLDER
                results["duplicates"].append((name, seen_hashes[digest]))
            else:
                seen_hashes[digest] = name
                target_folder_name = get_category(name)

            target_folder = os.path.join(folder, target_folder_name)
            destination = unique_path(target_folder, name)

            if not dry_run:
                os.makedirs(target_folder, exist_ok=True)
                shutil.move(source, destination)

            results["moved"].append((name, target_folder_name))
            results["counts"][target_folder_name] = results["counts"].get(target_folder_name, 0) + 1

        except PermissionError:
            results["errors"].append((name, "Permission denied"))
        except OSError as e:
            results["errors"].append((name, str(e)))

    return results


def build_report(folder, results, dry_run):
    mode = "DRY RUN (nothing was moved)" if dry_run else "LIVE RUN"
    lines = [
        "FILE ORGANIZER REPORT",
        f"Date   : {datetime.now():%Y-%m-%d %H:%M:%S}",
        f"Folder : {folder}",
        f"Mode   : {mode}",
        "=" * 50,
        f"Files processed : {len(results['moved'])}",
        f"Duplicates found: {len(results['duplicates'])}",
        f"Errors          : {len(results['errors'])}",
        "",
        "Files per folder:",
    ]
    for category, count in sorted(results["counts"].items()):
        lines.append(f"  {category:<12} {count}")

    lines += ["", "Moves:"]
    for name, category in results["moved"]:
        lines.append(f"  {name}  ->  {category}/")

    if results["duplicates"]:
        lines += ["", "Duplicates (copy -> original):"]
        for dup, original in results["duplicates"]:
            lines.append(f"  {dup}  ==  {original}")

    if results["errors"]:
        lines += ["", "Errors:"]
        for name, reason in results["errors"]:
            lines.append(f"  {name}: {reason}")

    return "\n".join(lines)


def main():
    print("=== File Organizer ===\n")
    folder = input("Enter the folder path to organize: ").strip().strip('"')

    if not os.path.isdir(folder):
        print("That folder does not exist. Please check the path and try again.")
        return

    # Step 1: always preview first
    preview = organize(folder, dry_run=True)
    if not preview["moved"] and not preview["errors"]:
        print("No files to organize in that folder.")
        return

    print("\nPreview of what will happen:")
    print(build_report(folder, preview, dry_run=True))

    answer = input("\nMove the files now? (yes / no): ").strip().lower()
    if answer != "yes":
        print("Cancelled. No files were moved.")
        return

    # Step 2: do it for real and save the report
    results = organize(folder, dry_run=False)
    report = build_report(folder, results, dry_run=False)

    try:
        with open(os.path.join(folder, REPORT_NAME), "w", encoding="utf-8") as f:
            f.write(report)
        print(f"\nDone! Report saved to {os.path.join(folder, REPORT_NAME)}")
    except OSError as e:
        print(f"\nDone, but the report could not be saved: {e}")

    print(f"Moved {len(results['moved'])} file(s), "
          f"{len(results['duplicates'])} duplicate(s), {len(results['errors'])} error(s).")


if __name__ == "__main__":
    main()
