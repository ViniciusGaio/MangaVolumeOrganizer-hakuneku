# Manga Volume Organizer

A simple PowerShell script to organize manga chapters into volume folders. Created for use in conjunction with Hakuneku ([url](https://github.com/manga-download/hakuneko)) 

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

## How to Use

1. **Run the script:**
   ```powershell
   .\Organize-Manga-Volumes.ps1
   ```

2. **Follow the prompts:**
   - Enter the root folder path of your manga
   - Enter the total number of volumes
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
   - Choose to copy/move and delete or keep original folders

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
- Handles common image formats (PNG, JPG, JPEG, WEBP, GIF)
- No external dependencies required (pure PowerShell)

## Keyboard Commands

### During any input prompt:
- **`/help`** - Show available commands and their descriptions
- **`/reset`** - Restart the entire process from the beginning

### During volume configuration:
- **`/reset-cap`** - Go back to the previous volume to reconfigure it (stay in the same session)
  - Useful if you made a mistake in a previous volume
  - **Note:** Cannot go back before the first volume in your range. If you entered "4 8" as volumes, the minimum is Volume 4.

### During confirmation prompts:
- **`/reset`** - Restart the entire process from the beginning

## Example Workflow

```
Enter the root folder path of your manga (e.g., C:\Users\User\Documents\Manga Directory): C:\Manga\Kaiju No 8
Enter number of volumes, or volume range e.g., 3 or 4 8: 3

Volume 1 - Enter the END chapter number (Cap 1 - Cap ?) 8
   Chapter range: Cap 1 to Cap 8

Volume 2 - Enter the END chapter number (Cap 9 - Cap ?) 24
   Chapter range: Cap 9 to Cap 24

Volume 3 - Enter the END chapter number (Cap 25 - Cap ?) 50
   Note: Requested end chapter 50 exceeds available chapters. Capping to 35.
   Chapter range: Cap 25 to Cap 35

=== Configuration Summary ===
Volume      Start Chapter    End Chapter
------      -------------    ---------
1           1                8
2           9                24
3           25               35

Total chapters available: 35

Delete old chapter folders after organization? (Y/N): N
Mode: COPY images (original folders will be kept)

Start processing? (Y/N): y
Processing Volume 1 (chapters 1 to 8)
  Processing Chapter 1...
   -> Processed 35 image(s) from Chapter 1 (images 001 to 035)
  Processing Chapter 2...
   -> Processed 26 image(s) from Chapter 2 (images 036 to 061)
  ...

Old chapter folders kept. Original structure preserved.

=== Organization Complete ===
```

### Volume Range Example

```
Enter the root folder path of your manga: C:\Manga\Kaiju No 8
Enter number of volumes, or volume range e.g., 3 or 4 8: 4 9
Working with volumes 4 to 9
Enter the starting chapter number for Volume 4: 32
Found 162 chapter folder(s).

Volume 4 - Enter the END chapter number (Cap 32 - Cap ?) 41
   Chapter range: Cap 32 to Cap 41

Volume 5 - Enter the END chapter number (Cap 42 - Cap ?) 58
   Chapter range: Cap 42 to Cap 58

...
```

### Special Commands

You can type these commands at any input prompt:

#### `/reset`
- Restarts the entire process from the beginning

#### `/reset-cap` (only during volume configuration)
- Go back to the previous volume to reconfigure it (stay in the same session)
- Useful if you made a mistake in a previous volume

### During confirmation prompts:
- **`/reset`** - Restart the entire process from the beginning

## Requirements

- Windows PowerShell 5.1 or PowerShell Core 7+
- No additional modules or dependencies needed

## How to Contribute

1. Fork this repository
2. Make your changes
3. Submit a pull request

## License

This project is provided as-is for personal use. Feel free to modify and share.
