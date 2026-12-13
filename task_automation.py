"""Task Automation with Python Scripts (Task 3).

Provides three practical file and web automation utilities:
1. Move all .jpg files from a source folder to a destination folder.
2. Extract all unique email addresses from a .txt file and save them.
3. Scrape the <title> of a webpage and save it to a text file.
"""

import html
import os
import re
import shutil
import urllib.error
import urllib.request

try:
    import requests
except ImportError:  # pragma: no cover - fallback when requests is not installed
    requests = None

EMAIL_PATTERN = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
TITLE_PATTERN = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
DEFAULT_WEBPAGE_URL = "https://example.com"


def _unique_destination_path(dest_dir, filename):
    """Return a non-colliding file path inside dest_dir for filename."""
    candidate = os.path.join(dest_dir, filename)
    if not os.path.exists(candidate):
        return candidate

    stem, ext = os.path.splitext(filename)
    counter = 1
    while True:
        candidate = os.path.join(dest_dir, f"{stem}_{counter}{ext}")
        if not os.path.exists(candidate):
            return candidate
        counter += 1


def move_jpg_files(source_dir, dest_dir):
    """Move all .jpg files from source_dir into dest_dir.

    Returns a list of destination file paths for moved files.
    """
    if not os.path.exists(source_dir):
        raise FileNotFoundError(f"Source directory does not exist: {source_dir}")
    if not os.path.isdir(source_dir):
        raise NotADirectoryError(f"Source path is not a directory: {source_dir}")
    if os.path.abspath(source_dir) == os.path.abspath(dest_dir):
        raise ValueError("Source and destination directories must be different.")

    os.makedirs(dest_dir, exist_ok=True)

    moved_files = []
    for entry in sorted(os.listdir(source_dir)):
        src_path = os.path.join(source_dir, entry)
        if os.path.isfile(src_path) and entry.lower().endswith(".jpg"):
            dst_path = _unique_destination_path(dest_dir, entry)
            shutil.move(src_path, dst_path)
            moved_files.append(dst_path)

    return moved_files


def extract_emails_from_text(text):
    """Extract unique email addresses from text, preserving first-seen order."""
    seen = set()
    emails = []
    for match in EMAIL_PATTERN.findall(text):
        normalized = match.lower()
        if normalized not in seen:
            seen.add(normalized)
            emails.append(match)
    return emails


def extract_emails_from_file(input_path, output_path):
    """Read input_path, extract unique emails, and save one per line to output_path."""
    if not os.path.isfile(input_path):
        raise FileNotFoundError(f"Input file does not exist: {input_path}")

    with open(input_path, "r", encoding="utf-8") as infile:
        content = infile.read()

    emails = extract_emails_from_text(content)

    parent_dir = os.path.dirname(output_path)
    if parent_dir:
        os.makedirs(parent_dir, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as outfile:
        if emails:
            outfile.write("\n".join(emails) + "\n")

    return emails


def _fetch_html(url, timeout=10):
    """Fetch HTML text from url using requests when available, or urllib fallback."""
    headers = {"User-Agent": "PythonTaskAutomation/1.0"}
    if requests is not None:
        response = requests.get(url, timeout=timeout, headers=headers)
        response.raise_for_status()
        return response.text

    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as response:
        charset = response.headers.get_content_charset() or "utf-8"
        return response.read().decode(charset, errors="replace")


def parse_webpage_title(html_text):
    """Extract and clean the <title> text from HTML markup."""
    match = TITLE_PATTERN.search(html_text)
    if not match:
        raise ValueError("No <title> tag found in the webpage.")

    cleaned = " ".join(html.unescape(match.group(1)).split())
    if not cleaned:
        raise ValueError("The <title> tag is empty.")
    return cleaned


def scrape_webpage_title(url, output_path=None, timeout=10):
    """Fetch a webpage, extract its title, and optionally save it to output_path."""
    if not url or not url.strip():
        raise ValueError("URL must not be empty.")
    normalized_url = url.strip()
    if not normalized_url.lower().startswith(("http://", "https://")):
        raise ValueError("URL must start with 'http://' or 'https://'.")

    html_text = _fetch_html(normalized_url, timeout=timeout)
    title = parse_webpage_title(html_text)

    if output_path:
        parent_dir = os.path.dirname(output_path)
        if parent_dir:
            os.makedirs(parent_dir, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as outfile:
            outfile.write(f"URL: {normalized_url}\nTitle: {title}\n")

    return title


def _handle_move_jpg():
    """Interactive handler for moving .jpg files."""
    source_dir = input("Enter source folder path: ").strip()
    dest_dir = input("Enter destination folder path: ").strip()
    if not source_dir or not dest_dir:
        print("Both source and destination paths are required.\n")
        return

    try:
        moved = move_jpg_files(source_dir, dest_dir)
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}\n")
        return

    if not moved:
        print(f"No .jpg files found in '{source_dir}'.\n")
    else:
        print(f"Moved {len(moved)} .jpg file(s) to '{dest_dir}':")
        for path in moved:
            print(f"  - {os.path.basename(path)}")
        print()


def _handle_extract_emails():
    """Interactive handler for extracting email addresses from a .txt file."""
    input_path = input("Enter input .txt file path: ").strip()
    output_path = input("Enter output file path [extracted_emails.txt]: ").strip() or "extracted_emails.txt"
    if not input_path:
        print("Input file path is required.\n")
        return

    try:
        emails = extract_emails_from_file(input_path, output_path)
    except OSError as exc:
        print(f"Error: {exc}\n")
        return

    print(f"Extracted {len(emails)} unique email(s) to '{output_path}'.\n")


def _handle_scrape_title():
    """Interactive handler for scraping a webpage title."""
    url = input(f"Enter webpage URL [{DEFAULT_WEBPAGE_URL}]: ").strip() or DEFAULT_WEBPAGE_URL
    output_path = input("Enter output file path [webpage_title.txt]: ").strip() or "webpage_title.txt"

    try:
        title = scrape_webpage_title(url, output_path=output_path)
    except Exception as exc:
        print(f"Error fetching webpage title: {exc}\n")
        return

    print(f"Page Title: {title}")
    print(f"Saved title to '{output_path}'.\n")


def run_automation_menu():
    """Run the interactive Task Automation CLI menu."""
    print("=== Task Automation Toolkit ===")

    while True:
        print("Choose an automation task:")
        print("  1. Move all .jpg files to a new folder")
        print("  2. Extract email addresses from a .txt file")
        print("  3. Scrape webpage title and save to file")
        print("  4. Exit")

        choice = input("Enter choice (1-4): ").strip()
        if choice == "1":
            _handle_move_jpg()
        elif choice == "2":
            _handle_extract_emails()
        elif choice == "3":
            _handle_scrape_title()
        elif choice == "4":
            print("Goodbye!")
            break
        else:
            print("Invalid choice. Please select 1, 2, 3, or 4.\n")


if __name__ == "__main__":
    run_automation_menu()