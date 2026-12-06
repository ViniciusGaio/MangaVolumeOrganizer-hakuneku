# Manga Volume Organizer

<<<<<<< HEAD
A simple Python script to organize manga chapters into volume folders.
=======
A simple PowerShell script to organize manga chapters into volume folders. Created for use in conjunction with Hakuneku ([url](https://github.com/manga-download/hakuneko)) 
>>>>>>> d757dbd8a3df0cce4da2e0c0335a09dacbaf3b87

## How It Works

This script takes chapters downloaded by Hakuneku and reorganizes them into volume folders with all images together.

### Input Structure (Before)
```
Manga Directory/
├─ Chapter 1/
│  ├─ 001.png
│  ├─ 002.png
│  └─ ...
├─ Chapter 2/
│  ├─ 001.png
│  └─ ...
├─ Chapter 129.5/    # Supports decimal chapters (e.g., special chapters)
│  └─ ...
└─ ...
```

### Output Structure (After)
```
Manga Directory/
├─ Volume 1/
│  ├─ 001.png      # From Chapter 1 and Chapter 2
│  ├─ 002.png
│  └─ ...          # Images are sequentially numbered within each volume
├─ Volume 2/
│  ├─ 001.png      # Starts again from 001 for each volume
│  ├─ 002.png
│  └─ ...
└─ Volume 3/
   ├─ 001.png
   └─ ...
```

## Files

| File | Description |
|------|-------------|
| `Organize-Manga-Volumes.py` | Main script (Python 3, no external dependencies) |
| `run.bat` | Windows launcher that finds Python 3 and runs the script |
| `Organize-Manga-Volumes.ps1` | Original PowerShell version (kept for reference) |

## How to Use

1. **Run the script** using one of these options:
   - Double-click `run.bat` (Windows), or
   - Run it from a terminal:
     ```powershell
     python Organize-Manga-Volumes.py
     ```
   The `.bat` automatically looks for `py`, `python` or `python3` and keeps the
   window open if the script stops with an error.

2. **Follow the prompts:**
   - Enter the root folder path of your manga
   - Enter the total number of volumes, or a volume range (e.g., `4 8`)
     - When a range is used, you are asked for the starting chapter of the first volume
   - For each volume, enter **only the end chapter number**:
     - Volume 1: Enter "10" (covers chapters 1-10)
     - Volume 2: Enter "20" (covers chapters 11-20, automatically calculated)
     - Volume 3: Enter "30" (covers chapters 21-30, automatically calculated)

3. **Review the summary table:**
   - The script displays a table showing all configured volume ranges

4. **Choose copy or move:**
   - **Y (Yes)**: Move images - only processed chapters are deleted (unprocessed chapters remain)
   - **N (No)**: Copy images - originals are kept (safer option)

5. **Confirm and start:**
   - Review the process mode and confirm to start

## Features

- Interactive prompts for easy use
- Automatic detection of chapter folders
- Supports both "Chapter X" and "Capitulo X" folder names
- Supports **decimal chapter numbers** (e.g., 129.5) for special chapters
- **Trim whitespace** from all inputs automatically
- **Auto-caps** end chapter to available chapters if you enter a number that's too high
    - Example: If you request chapter 50 but only chapters 1-35 exist, it automatically adjusts to 35
- Skips empty volumes if you have more volumes than chapters
- **Sequential image numbering** within each volume (not within each chapter)
- **Copy or Move** mode - choose whether to keep originals or delete them
    - In Move mode, only the chapter folders that were actually processed are removed
- Handles common image formats (PNG, JPG, JPEG, WEBP, GIF)
- No external dependencies required (pure Python 3 standard library)
- Colored console output (PowerShell `Write-Host` colors reproduced with ANSI codes)

> **Note:** chapter detection matches any directory whose name contains a number.
> A previously created `Volume 1` folder also contains a number, so avoid running
> the script again on a folder that is already organized.

## Keyboard Commands

### During any input prompt:
- **`/reset`** - Restart the entire process from the beginning

### During volume configuration (root, volume count, starting chapter and volume end prompts):
- **`/help`** - Show the available commands and their descriptions

### During each volume's end chapter prompt:
- **`/reset-cap`** - Go back to the previous volume to reconfigure it (stay in the same session)
  - Useful if you made a mistake in a previous volume
  - **Note:** Cannot go back before the first volume in your range. If you entered "4 8" as volumes, the minimum is Volume 4.

### During the delete and confirmation prompts:
- **`/reset`** - Restart the entire process from the beginning

## Example Workflow

```
Enter the root folder path of your manga (e.g., C:\Users\User\Documents\Manga Directory): C:\Manga\Kaiju No 8
Root folder set to: C:\Manga\Kaiju No 8
Enter number of volumes, or volume range (e.g., 3 or 2 7): 3
Working with volumes 1 to 3
Found 35 chapter folder(s).

Volume 1 - Enter the END chapter number (Cap 1 - Cap ?): 8
   Chapter range: Cap 1 to Cap 8

Volume 2 - Enter the END chapter number (Cap 9 - Cap ?): 24
   Chapter range: Cap 9 to Cap 24

Volume 3 - Enter the END chapter number (Cap 25 - Cap ?): 50
   Note: Requested end chapter 50 exceeds available chapters. Capping to 35.
   Chapter range: Cap 25 to Cap 35

=== Configuration Summary ===

Volume     Start Chapter   End Chapter
------     -------------   ---------
1          1               8
2          9               24
3          25              35

Total chapters available: 35

Delete old chapter folders after organization? (Y/N): N

=== Confirm Process ===
Mode: COPY images (original folders will be kept)
Start processing? (Y/N): y
Processing Volume 1 (chapters 1 to 8)
  Processing Chapter 1...
   -> Processed 35 image(s) from Chapter 1 (images 1 to 35)
  Processing Chapter 2...
   -> Processed 26 image(s) from Chapter 2 (images 36 to 61)
  ...

Old chapter folders kept. Original structure preserved.

=== Organization Complete ===
Volume folders created/updated in: C:\Manga\Kaiju No 8
Each 'Volume X' folder now contains all images directly (no subchapter folders).

Press Enter to exit...:
```

### Volume Range Example

```
Enter the root folder path of your manga (e.g., C:\Users\User\Documents\Manga Directory): C:\Manga\Kaiju No 8
Root folder set to: C:\Manga\Kaiju No 8
Enter number of volumes, or volume range (e.g., 3 or 2 7): 4 9
Working with volumes 4 to 9
Enter the starting chapter number for Volume 4: 32
Found 162 chapter folder(s).

Volume 4 - Enter the END chapter number (Cap 32 - Cap ?): 41
   Chapter range: Cap 32 to Cap 41

Volume 5 - Enter the END chapter number (Cap 42 - Cap ?): 58
   Chapter range: Cap 42 to Cap 58

...
```

### Special Commands

You can type these commands at the prompts where they are available:

#### `/reset`
- Restarts the entire process from the beginning
- Available at all input prompts

#### `/help`
- Shows the available commands
- Available at the root folder, volume count, starting chapter and volume end prompts
- The same help is also displayed automatically when the script starts

#### `/reset-cap` (only during each volume's end chapter prompt)
- Go back to the previous volume to reconfigure it (stay in the same session)
- Useful if you made a mistake in a previous volume
- Cannot go back before the first volume of your range

## Requirements

- Python 3.6 or newer
- Windows (the `.bat` launcher and console colors are Windows-oriented; the
  script itself only uses the Python standard library)
- No additional modules or dependencies needed

## How to Contribute

1. Fork this repository
2. Make your changes
3. Submit a pull request

## License

This project is provided as-is for personal use. Feel free to modify and share.
