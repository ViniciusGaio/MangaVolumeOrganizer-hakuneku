#!/usr/bin/env python3
# Organize-Manga-Volumes.py
# Interactive Python script to organize manga chapters into volumes.
# Python port of Organize-Manga-Volumes.ps1 (same rules, steps and logic).

import math
import os
import re
import shutil
import stat
import sys

# ---------------------------------------------------------------------------
# Regular expressions (mirror the ones used by the PowerShell script)
# ---------------------------------------------------------------------------
CHAPTER_NUMBER_RE = re.compile(r"\d+(?:\.\d+)?")
CONTAINS_DIGIT_RE = re.compile(r"\d")
IMAGE_EXTENSION_RE = re.compile(r"^\.(png|jpe?g|webp|gif)$", re.IGNORECASE)
YES_RE = re.compile(r"[Yy]")
DRIVE_ROOT_RE = re.compile(r"[A-Za-z]:")

# ---------------------------------------------------------------------------
# Console colors (equivalent to Write-Host -ForegroundColor)
# PowerShell colors: Cyan, White, Green, Yellow, DarkGray, Gray, Blue,
# DarkYellow and Red (error stream).
# ---------------------------------------------------------------------------
ANSI_RESET = "\033[0m"
ANSI_COLORS = {
    "cyan": "\033[36m",
    "white": "\033[97m",
    "green": "\033[32m",
    "yellow": "\033[93m",
    "darkgray": "\033[90m",
    "gray": "\033[37m",
    "blue": "\033[34m",
    "darkyellow": "\033[33m",
    "red": "\033[91m",
}


def _enable_ansi_on_windows():
    """Enable Virtual Terminal Processing so ANSI colors work in conhost."""
    if os.name != "nt":
        return True
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        for handle_id in (-11, -12):  # STD_OUTPUT_HANDLE, STD_ERROR_HANDLE
            handle = kernel32.GetStdHandle(handle_id)
            mode = ctypes.c_uint32()
            if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
                kernel32.SetConsoleMode(handle, mode.value | 0x0004)
        return True
    except Exception:
        return False


USE_COLOR = bool(getattr(sys.stdout, "isatty", lambda: False)()) and _enable_ansi_on_windows()


def say(text=""):
    """Write-Host without a specific color."""
    print(text, flush=True)


def print_color(text="", color=None):
    """Write-Host -ForegroundColor."""
    if USE_COLOR and color:
        print(f"{ANSI_COLORS[color]}{text}{ANSI_RESET}", flush=True)
    else:
        print(text, flush=True)


def write_error(message):
    """Write-Error (red, on the error stream)."""
    line = f"Write-Error: {message}"
    if USE_COLOR:
        print(f"{ANSI_COLORS['red']}{line}{ANSI_RESET}", file=sys.stderr, flush=True)
    else:
        print(line, file=sys.stderr, flush=True)


def write_warning(message):
    """Write-Warning (yellow, 'WARNING: ' prefix)."""
    print_color(f"WARNING: {message}", "yellow")


def fail(message, exit_code=1):
    """Write-Error followed by exit, like the PowerShell script does."""
    write_error(message)
    raise SystemExit(exit_code)


def read_input(prompt):
    """Read-Host: prints the prompt plus ': ' and returns the raw string."""
    try:
        return input(f"{prompt}: ")
    except EOFError:
        say()
        raise SystemExit(1)
    except KeyboardInterrupt:
        say()
        raise SystemExit(130)


class RestartProcess(Exception):
    """Signals that the whole process must start over (the do/while 'continue')."""


def request_restart():
    print_color("Resetting... Starting over.", "cyan")
    raise RestartProcess()


# ---------------------------------------------------------------------------
# PowerShell value conversion helpers
# ---------------------------------------------------------------------------
def ps_to_double(text):
    """Mimic PowerShell's [double] cast of a string (invariant culture)."""
    if text.strip() == "":
        return 0.0
    # PowerShell/.NET ignore ',' (thousands separator) when parsing doubles.
    return float(text.replace(",", ""))


def ps_to_int(text):
    """Mimic PowerShell's [int] cast of a string.

    PowerShell converts the string to double first and then rounds using
    .NET's banker's rounding (round half to even), e.g. [int]"2.5" = 2.
    """
    value = ps_to_double(text)
    rounded = round(value)
    if not (-2147483648 <= rounded <= 2147483647):
        raise ValueError("value out of Int32 range")
    return int(rounded)


def fmt_num(value):
    """Format numbers the way PowerShell displays int/double values."""
    if isinstance(value, float):
        if value.is_integer():
            return str(int(value))
        return repr(value)
    return str(value)


def chapter_number(folder_name):
    """First number found in a folder name (supports decimals like 129.5)."""
    match = CHAPTER_NUMBER_RE.search(folder_name)
    if not match:
        return None
    return float(match.group(0))


def chapter_sort_key(folder_path):
    number = chapter_number(os.path.basename(folder_path))
    return number if number is not None else 0.0


def image_sort_key(base_name):
    """Sort key used by the original script: all digits of the base name."""
    digits = re.sub(r"[^\d]", "", base_name)
    if digits == "":
        return 0
    try:
        return int(digits)
    except ValueError:
        return 0


# ---------------------------------------------------------------------------
# Help screens (identical to the PowerShell script)
# ---------------------------------------------------------------------------
def show_help(include_reset_cap_note=True):
    say()
    print_color("=== Manga Volume Organizer - Commands ===", "cyan")
    say()
    say("Volume Config: Enter number of volumes, or range (e.g., 3 or 4 8)")
    say("Volume Range: For range input, you'll be asked for starting chapter")
    say()
    say("/reset          - Restart the entire process")
    say("/help          - Show this help message")
    if include_reset_cap_note:
        say("/reset-cap     - Go back to previous volume (during volume configuration only)")
    else:
        say("/reset-cap     - Go back to previous volume")
    say()
    say("Delete: Y = Move (delete originals), N = Copy (keep originals)")
    say("Confirm: Y = Start processing, N = Cancel")
    say()


# ---------------------------------------------------------------------------
# Step 9. Function to copy/move images from chapter to volume
# ---------------------------------------------------------------------------
def process_chapter_images(chapter_folder, volume_folder, start_image_number, move_mode):
    chapter_name = os.path.basename(chapter_folder)

    # Collect all files inside the chapter folder (images)
    files = []
    try:
        with os.scandir(chapter_folder) as entries:
            for entry in entries:
                try:
                    if not entry.is_file():
                        continue
                except OSError:
                    continue
                base_name, extension = os.path.splitext(entry.name)
                if IMAGE_EXTENSION_RE.match(extension):
                    files.append((entry.path, base_name, extension))
    except OSError:
        files = []

    # Sort by the digits found in the file base name
    files.sort(key=lambda item: image_sort_key(item[1]))

    if not files:
        write_warning(f"No image files found in folder {chapter_name}. Skipping.")
        return start_image_number

    counter = start_image_number
    for source, _base_name, extension in files:
        new_name = f"{counter:03d}{extension}"
        destination = os.path.join(volume_folder, new_name)
        if os.path.exists(destination):
            write_warning(f"File already exists at destination: {new_name}. Skipping.")
            counter += 1
            continue

        try:
            if move_mode:
                shutil.move(source, destination)
            else:
                shutil.copy2(source, destination)
        except OSError as exc:
            action = "move" if move_mode else "copy"
            fail(f"Cannot {action} file '{source}' to '{destination}': {exc}")
        counter += 1

    print_color(
        f"   -> Processed {len(files)} image(s) from {chapter_name} "
        f"(images {start_image_number} to {counter - 1})",
        "blue",
    )
    return counter


def _remove_readonly(func, path, _exc_info):
    """Make read-only files writable before retrying (Remove-Item -Force)."""
    os.chmod(path, stat.S_IWRITE)
    func(path)


# ---------------------------------------------------------------------------
# Main interactive routine (the body of the PowerShell do/while loop)
# ---------------------------------------------------------------------------
def run_organizer():
    # -------------------------------------------------------
    # 1. Ask for the manga root folder path
    # -------------------------------------------------------
    print_color("=== Manga Volume Organizer ===", "cyan")

    # Show commands help info at startup
    say()
    print_color("=== Available Commands ===", "cyan")
    say()
    print_color("Commands available during volume configuration:", "white")
    say("  /help    - Show this help message")
    say("  /reset   - Restart the entire process")
    say("  /reset-cap - Go back to previous volume")
    say()

    root_folder = read_input(
        "Enter the root folder path of your manga "
        "(e.g., C:\\Users\\User\\Documents\\Manga Directory)"
    )
    root_folder = root_folder.strip()  # Trim whitespace

    if root_folder.lower() == "/reset":
        request_restart()

    if root_folder.lower() == "/help":
        show_help()
        raise RestartProcess()

    if not os.path.exists(root_folder):
        fail(f"The specified folder does not exist: {root_folder}")

    # Normalize the path
    root_folder = os.path.abspath(root_folder)
    root_folder = root_folder.rstrip("\\")
    if DRIVE_ROOT_RE.fullmatch(root_folder):
        root_folder += "\\"

    print_color(f"Root folder set to: {root_folder}", "green")

    # -------------------------------------------------------
    # 2. Ask for volume range
    #   Single number: total volumes (e.g., 3 = volumes 1 to 3)
    #   Two numbers: volume range (e.g., 4 8 = volumes 4 to 8)
    # -------------------------------------------------------
    volumes_input = read_input("Enter number of volumes, or volume range (e.g., 3 or 2 7)")
    volumes_input = volumes_input.strip()

    if volumes_input.lower() == "/reset":
        request_restart()

    if volumes_input.lower() == "/help":
        show_help()
        raise RestartProcess()

    # Parse the input - could be single number or range
    parts = re.split(r"\s+", volumes_input)
    if len(parts) == 1:
        # Single number: total volumes starting from 1
        first_volume = 1
        try:
            total_volumes = ps_to_int(parts[0])
        except (ValueError, OverflowError):
            fail("Invalid format. Enter a valid number.")
    elif len(parts) == 2:
        # Two numbers: volume range
        try:
            first_volume = ps_to_int(parts[0])
            total_volumes = ps_to_int(parts[1])
        except (ValueError, OverflowError):
            fail("Invalid format. Enter valid numbers (e.g., 4 8)")
        if first_volume > total_volumes:
            fail("First volume must be less than or equal to last volume.")
    else:
        fail(
            "Invalid format. Enter one number e.g., 18 or two numbers "
            "separated by space (e.g., 4 8)"
        )

    print_color(f"Working with volumes {fmt_num(first_volume)} to {fmt_num(total_volumes)}", "green")

    # Set starting chapter - only ask if using a volume range (firstVolume > 1)
    first_start_chapter = 1
    if first_volume == 1:
        # Default starting chapter for first volume
        first_start_chapter = 1
    else:
        # Ask for starting chapter when using volume range
        start_chapter_input = read_input(
            f"Enter the starting chapter number for Volume {fmt_num(first_volume)}"
        )
        start_chapter_input = start_chapter_input.strip()

        if start_chapter_input.lower() == "/reset":
            request_restart()

        if start_chapter_input.lower() == "/help":
            show_help()
            raise RestartProcess()

        if start_chapter_input != "":
            try:
                first_start_chapter = ps_to_double(start_chapter_input)
                if first_start_chapter < 1:
                    fail("Starting chapter must be at least 1.")
            except (ValueError, OverflowError):
                fail("Invalid format. Enter a valid chapter number (e.g., 5 or 129.5).")

    # -------------------------------------------------------
    # 3. Collect all chapter folders in the root
    #    Expected folder names: "Chapter 1", "Capitulo 1", etc.
    #    Supports decimal chapters like "Chapter 129.5"
    # -------------------------------------------------------
    chapter_folders = []
    try:
        with os.scandir(root_folder) as entries:
            for entry in entries:
                try:
                    if entry.is_dir() and CONTAINS_DIGIT_RE.search(entry.name):
                        chapter_folders.append(os.path.join(root_folder, entry.name))
                except OSError:
                    continue
    except OSError:
        chapter_folders = []

    chapter_folders.sort(key=chapter_sort_key)

    if len(chapter_folders) == 0:
        write_warning(
            "No chapter folders found in root. Check folder names "
            "(e.g., 'Chapter 1' or 'Capitulo 1')."
        )
        raise SystemExit(0)

    print_color(f"Found {len(chapter_folders)} chapter folder(s).", "yellow")

    # -------------------------------------------------------
    # 3b. Get the actual last chapter number available
    # -------------------------------------------------------
    last_chapter_num = 0.0
    if len(chapter_folders) > 0:
        last_match = CHAPTER_NUMBER_RE.search(os.path.basename(chapter_folders[-1]))
        if last_match:
            last_chapter_num = float(last_match.group(0))

    # -------------------------------------------------------
    # 4. Collect end chapter number for each volume
    #    The script automatically calculates the start based on previous volume
    #    Supports /reset-cap to go back to previous volume
    # -------------------------------------------------------
    volume_ranges = {}
    prev_end_chapter = 0.0
    current_vol = first_volume

    while current_vol <= total_volumes:
        # Calculate start chapter for this volume BEFORE the prompt
        if current_vol == first_volume:
            start_chapter = first_start_chapter
        else:
            start_chapter = int(math.ceil(prev_end_chapter)) + 1

        # Check if we've already processed all chapters
        if start_chapter > last_chapter_num and last_chapter_num > 0:
            print_color(
                f"All chapters have been assigned. Skipping volume {fmt_num(current_vol)}.",
                "yellow",
            )
            volume_ranges[current_vol] = None  # Mark as skipped
            current_vol += 1
            continue

        while True:
            # Calculate expected end for display
            expected_end_display = f"Cap {fmt_num(start_chapter)} - Cap ?"

            end_input = read_input(
                f"Volume {fmt_num(current_vol)} - Enter the END chapter number "
                f"({expected_end_display})"
            )
            end_input = end_input.strip()

            # Handle special commands
            if end_input.lower() == "/reset":
                request_restart()

            if end_input.lower() == "/help":
                show_help(include_reset_cap_note=False)
                continue

            if end_input.lower() == "/reset-cap":
                if current_vol <= first_volume:
                    print_color("Already at first volume. Cannot go back further.", "yellow")
                    continue

                print_color("Going back to previous volume...", "yellow")
                remove_vol = current_vol - 1
                if remove_vol in volume_ranges:
                    removed_range = volume_ranges[remove_vol]
                    if removed_range is not None:
                        # Get the prevEndChapter from the volume before the one being removed
                        prev_vol = remove_vol - 1
                        if prev_vol in volume_ranges:
                            prev_range = volume_ranges[prev_vol]
                            if prev_range is not None:
                                prev_end_chapter = prev_range[1]
                        else:
                            # No previous volume - use start of removed volume - 1
                            prev_end_chapter = removed_range[0] - 1
                    del volume_ranges[remove_vol]
                current_vol = remove_vol
                # Recalculate startChapter for the new current volume
                if current_vol == first_volume:
                    start_chapter = first_start_chapter
                else:
                    start_chapter = int(math.ceil(prev_end_chapter)) + 1
                # Recalculate expectedEndDisplay with the new startChapter
                expected_end_display = f"Cap {fmt_num(start_chapter)} - Cap ?"
                continue  # Continue to re-prompt current volume

            valid = False
            try:
                end_ch = ps_to_double(end_input)
                if current_vol == first_volume and first_volume == 1:
                    if end_ch >= 1:
                        valid = True
                    else:
                        write_error("End chapter must be at least 1 for the first volume.")
                elif current_vol == first_volume:
                    if end_ch >= first_start_chapter:
                        valid = True
                    else:
                        write_error(
                            f"End chapter must be at least {fmt_num(first_start_chapter)} "
                            "for the first volume in range."
                        )
                else:
                    if end_ch > prev_end_chapter:
                        valid = True
                    else:
                        write_error(
                            f"End chapter must be greater than {fmt_num(prev_end_chapter)} "
                            "(end of previous volume)."
                        )
            except (ValueError, OverflowError):
                write_error("Invalid format. Enter a valid chapter number (e.g., 10 or 129.5).")

            if valid:
                # Cap the end chapter to the actual last chapter available
                if end_ch > last_chapter_num and last_chapter_num > 0:
                    print_color(
                        f"   Note: Requested end chapter {fmt_num(end_ch)} exceeds available "
                        f"chapters. Capping to {fmt_num(last_chapter_num)}.",
                        "yellow",
                    )
                    end_ch = last_chapter_num
                # Validate range is not empty (start <= end)
                if start_chapter > end_ch:
                    print_color(
                        f"   Skipping volume {fmt_num(current_vol)} - no chapters in this range.",
                        "yellow",
                    )
                    volume_ranges[current_vol] = None  # Mark as skipped
                    prev_end_chapter = end_ch  # Update to maintain continuity
                else:
                    volume_ranges[current_vol] = (start_chapter, end_ch)
                    print_color(
                        f"   Chapter range: Cap {fmt_num(start_chapter)} to Cap {fmt_num(end_ch)}",
                        "cyan",
                    )
                    # Update prevEndChapter BEFORE incrementing currentVol
                    prev_end_chapter = end_ch
                current_vol += 1
                break

    # -------------------------------------------------------
    # 5. Show summary table
    # -------------------------------------------------------
    say()
    print_color("=== Configuration Summary ===", "cyan")
    say()
    print_color(
        f"{'Volume':<10} {'Start Chapter':<15} {'End Chapter':<15}",
        "white",
    )
    print_color(
        f"{'------':<10} {'-------------':<15} {'---------':<15}",
        "darkgray",
    )

    for vol in sorted(volume_ranges):
        volume_range = volume_ranges[vol]
        if volume_range is not None:
            print_color(
                f"{fmt_num(vol):<10} {fmt_num(volume_range[0]):<15} "
                f"{fmt_num(volume_range[1]):<15}",
                "green",
            )
        else:
            print_color(f"{fmt_num(vol):<10} {'Skipped':<15} {'Skipped':<15}", "darkgray")

    say()
    print_color(f"Total chapters available: {fmt_num(last_chapter_num)}", "yellow")
    say()

    # -------------------------------------------------------
    # 6. Ask whether to move or copy images
    # -------------------------------------------------------
    delete_mode = read_input("Delete old chapter folders after organization? (Y/N)")
    delete_mode = delete_mode.strip()

    if delete_mode.lower() == "/reset":
        request_restart()

    should_move = YES_RE.fullmatch(delete_mode) is not None

    # -------------------------------------------------------
    # 7. Final confirmation
    # -------------------------------------------------------
    say()
    print_color("=== Confirm Process ===", "cyan")
    if should_move:
        print_color("Mode: MOVE images (original folders will be deleted)", "yellow")
    else:
        print_color("Mode: COPY images (original folders will be kept)", "green")

    confirm_process = read_input("Start processing? (Y/N)")
    confirm_process = confirm_process.strip()

    if confirm_process.lower() == "/reset":
        request_restart()

    if YES_RE.fullmatch(confirm_process) is None:
        print_color("Process cancelled. Starting over...", "yellow")
        raise RestartProcess()

    # -------------------------------------------------------
    # 8. Create all volume folders upfront
    # -------------------------------------------------------
    for vol, volume_range in volume_ranges.items():
        if volume_range is not None:
            volume_dir = os.path.join(root_folder, f"Volume {vol}")
            if not os.path.exists(volume_dir):
                try:
                    os.makedirs(volume_dir)
                except OSError as exc:
                    fail(f"Cannot create directory '{volume_dir}': {exc}")

    # -------------------------------------------------------
    # 9./10. Process each volume and its chapters
    #    Supports decimal chapter numbers (e.g., 129, 129.5, 130)
    # -------------------------------------------------------
    for vol, volume_range in volume_ranges.items():
        # Skip invalid/null ranges
        if volume_range is None:
            continue

        start_chapter = volume_range[0]
        end_chapter = volume_range[1]

        volume_dir = os.path.join(root_folder, f"Volume {vol}")
        print_color(
            f"Processing Volume {fmt_num(vol)} "
            f"(chapters {fmt_num(start_chapter)} to {fmt_num(end_chapter)})",
            "cyan",
        )

        # Global counter for image numbering within this volume
        image_counter = 1

        # Process all chapters in this volume range
        for cap in chapter_folders:
            # Extract chapter number from folder name (supports decimals like 129.5)
            chapter_num = chapter_number(os.path.basename(cap))
            if chapter_num is None:
                continue

            # Check if this chapter belongs to the current volume
            if start_chapter <= chapter_num <= end_chapter:
                print_color(f"  Processing {os.path.basename(cap)}...", "gray")
                image_counter = process_chapter_images(
                    cap, volume_dir, image_counter, should_move
                )

    # -------------------------------------------------------
    # 11. (Optional) Delete old chapter folders after moving
    #    Only delete chapters that were actually processed
    # -------------------------------------------------------
    if should_move:
        # Collect all processed chapter folders
        processed_chapters = []
        seen_chapters = set()
        for vol, volume_range in volume_ranges.items():
            if volume_range is not None:
                start_chapter = volume_range[0]
                end_chapter = volume_range[1]
                for cap in chapter_folders:
                    chapter_num = chapter_number(os.path.basename(cap))
                    if chapter_num is not None:
                        if start_chapter <= chapter_num <= end_chapter:
                            if cap not in seen_chapters:
                                seen_chapters.add(cap)
                                processed_chapters.append(cap)

        for cap in processed_chapters:
            try:
                shutil.rmtree(cap, onerror=_remove_readonly)
            except OSError as exc:
                fail(f"Cannot remove item '{cap}': {exc}")
            print_color(f"Deleted old folder: {os.path.basename(cap)}", "darkyellow")
        print_color("All processed chapter folders have been removed.", "green")
    else:
        print_color("Old chapter folders kept. Original structure preserved.", "green")

    # -------------------------------------------------------
    # 12. Finish
    # -------------------------------------------------------
    say()
    print_color("=== Organization Complete ===", "cyan")
    print_color(f"Volume folders created/updated in: {root_folder}", "green")
    print_color(
        "Each 'Volume X' folder now contains all images directly "
        "(no subchapter folders).",
        "yellow",
    )

    # -------------------------------------------------------
    # 13. Pause to prevent window from closing
    # -------------------------------------------------------
    read_input("\nPress Enter to exit...")


def main():
    # This while loop is the PowerShell do { ... } while ($true)
    while True:
        try:
            run_organizer()
            return 0
        except RestartProcess:
            continue


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except KeyboardInterrupt:
        say()
        sys.exit(130)
    except Exception as exc:  # unexpected error: report it instead of a raw traceback
        write_error(str(exc))
        sys.exit(1)
