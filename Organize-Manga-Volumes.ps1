#!/usr/bin/env pwsh
# Organize-Manga-Volumes.ps1
# Interactive PowerShell script to organize manga chapters into volumes.
# Author: User
# Date: $(Get-Date -Format "yyyy-MM-dd")

do {
    # -------------------------------------------------------
    # 1. Ask for the manga root folder path
    # -------------------------------------------------------
    Write-Host "=== Manga Volume Organizer ===" -ForegroundColor Cyan
    
    # Show commands help info at startup
    Write-Host ""
    Write-Host "=== Available Commands ===" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Commands available during volume configuration:" -ForegroundColor White
    Write-Host "  /help    - Show this help message"
    Write-Host "  /reset   - Restart the entire process"
    Write-Host "  /reset-cap - Go back to previous volume"
    Write-Host ""
    
    $rootFolder = Read-Host "Enter the root folder path of your manga (e.g., C:\Users\User\Documents\Manga Directory)"
    $rootFolder = $rootFolder.Trim()  # Trim whitespace
    
    if ($rootFolder -eq '/reset') {
        Write-Host "Resetting... Starting over." -ForegroundColor Cyan
        continue
    }
    
    if ($rootFolder -eq '/help') {
        Write-Host ""
        Write-Host "=== Manga Volume Organizer - Commands ===" -ForegroundColor Cyan
        Write-Host ""
        Write-Host "Volume Config: Enter number of volumes, or range (e.g., 3 or 4 8)"
        Write-Host "Volume Range: For range input, you'll be asked for starting chapter"
        Write-Host ""
        Write-Host "/reset          - Restart the entire process"
        Write-Host "/help          - Show this help message"
        Write-Host "/reset-cap     - Go back to previous volume (during volume configuration only)"
        Write-Host ""
        Write-Host "Delete: Y = Move (delete originals), N = Copy (keep originals)"
        Write-Host "Confirm: Y = Start processing, N = Cancel"
        Write-Host ""
        continue
    }
    
    if (-not (Test-Path $rootFolder)) {
        Write-Error "The specified folder does not exist: $rootFolder"
        exit 1
    }
    
    # Normalize the path
    $rootFolder = Resolve-Path $rootFolder -ErrorAction Stop | Select-Object -ExpandProperty Path
    $rootFolder = $rootFolder.TrimEnd('\')
    
    Write-Host "Root folder set to: $rootFolder" -ForegroundColor Green
    
    # -------------------------------------------------------
    # 2. Ask for volume range
    #   Single number: total volumes (e.g., 3 = volumes 1 to 3)
    #   Two numbers: volume range (e.g., 4 8 = volumes 4 to 8)
    # -------------------------------------------------------
    $volumesInput = Read-Host "Enter number of volumes, or volume range (e.g., 3 or 2 7)"
    $volumesInput = $volumesInput.Trim()
    
    if ($volumesInput -eq '/reset') {
        Write-Host "Resetting... Starting over." -ForegroundColor Cyan
        continue
    }
    
    if ($volumesInput -eq '/help') {
        Write-Host ""
        Write-Host "=== Manga Volume Organizer - Commands ===" -ForegroundColor Cyan
        Write-Host ""
        Write-Host "Volume Config: Enter number of volumes, or range (e.g., 3 or 4 8)"
        Write-Host "Volume Range: For range input, you'll be asked for starting chapter"
        Write-Host ""
        Write-Host "/reset          - Restart the entire process"
        Write-Host "/help          - Show this help message"
        Write-Host "/reset-cap     - Go back to previous volume (during volume configuration only)"
        Write-Host ""
        Write-Host "Delete: Y = Move (delete originals), N = Copy (keep originals)"
        Write-Host "Confirm: Y = Start processing, N = Cancel"
        Write-Host ""
        continue
    }
    
    # Parse the input - could be single number or range
    $parts = $volumesInput -split '\s+'
    if ($parts.Count -eq 1) {
        # Single number: total volumes starting from 1
        $firstVolume = 1
        try {
            $totalVolumes = [int]$parts[0]
        } catch {
            Write-Error "Invalid format. Enter a valid number."
            exit 1
        }
    } elseif ($parts.Count -eq 2) {
        # Two numbers: volume range
        try {
            $firstVolume = [int]$parts[0]
            $totalVolumes = [int]$parts[1]
        } catch {
            Write-Error "Invalid format. Enter valid numbers (e.g., 4 8)"
            exit 1
        }
        if ($firstVolume -gt $totalVolumes) {
            Write-Error "First volume must be less than or equal to last volume."
            exit 1
        }
    } else {
        Write-Error "Invalid format. Enter one number e.g., 18 or two numbers separated by space (e.g., 4 8)"
        exit 1
    }
    
    Write-Host "Working with volumes $firstVolume to $totalVolumes" -ForegroundColor Green
    
    # Set starting chapter - only ask if using a volume range (firstVolume > 1)
    $firstStartChapter = 1
    if ($firstVolume -eq 1) {
        # Default starting chapter for first volume
        $firstStartChapter = 1
    } else {
        # Ask for starting chapter when using volume range
        $startChapterInput = Read-Host "Enter the starting chapter number for Volume $firstVolume"
        $startChapterInput = $startChapterInput.Trim()
        
        if ($startChapterInput -eq '/reset') {
            Write-Host "Resetting... Starting over." -ForegroundColor Cyan
            continue
        }
        
        if ($startChapterInput -eq '/help') {
            Write-Host ""
            Write-Host "=== Manga Volume Organizer - Commands ===" -ForegroundColor Cyan
            Write-Host ""
            Write-Host "Volume Config: Enter number of volumes, or range (e.g., 3 or 4 8)"
            Write-Host "Volume Range: For range input, you'll be asked for starting chapter"
            Write-Host ""
            Write-Host "/reset          - Restart the entire process"
            Write-Host "/help          - Show this help message"
            Write-Host "/reset-cap     - Go back to previous volume (during volume configuration only)"
            Write-Host ""
            Write-Host "Delete: Y = Move (delete originals), N = Copy (keep originals)"
            Write-Host "Confirm: Y = Start processing, N = Cancel"
            Write-Host ""
            continue
        }

        if ($startChapterInput -ne '') {
            try {
                $firstStartChapter = [double]$startChapterInput
                if ($firstStartChapter -lt 1) {
                    Write-Error "Starting chapter must be at least 1."
                    exit 1
                }
            } catch {
                Write-Error "Invalid format. Enter a valid chapter number (e.g., 5 or 129.5)."
                exit 1
            }
        }
    }

    # -------------------------------------------------------
    # 3. Collect all chapter folders in the root
    #    Expected folder names: "Chapter 1", "Capitulo 1", etc.
    #    Supports decimal chapters like "Chapter 129.5"
    # -------------------------------------------------------
    $chapterFolders = Get-ChildItem -Path $rootFolder -Directory -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -match '\d' } |
        Sort-Object { 
            $match = [regex]::Match($_.Name, '\d+(?:\.\d+)?')
            if ($match.Success) { [double]$match.Value } else { 0 }
        }

    if ($chapterFolders.Count -eq 0) {
        Write-Warning "No chapter folders found in root. Check folder names (e.g., 'Chapter 1' or 'Capitulo 1')."
        exit 0
    }

    Write-Host "Found $($chapterFolders.Count) chapter folder(s)." -ForegroundColor Yellow

    # -------------------------------------------------------
    # 3b. Get the actual last chapter number available
    # -------------------------------------------------------
    $lastChapterNum = 0
    if ($chapterFolders.Count -gt 0) {
        $lastMatch = [regex]::Match($chapterFolders[-1].Name, '\d+(?:\.\d+)?')
        if ($lastMatch.Success) {
            $lastChapterNum = [double]$lastMatch.Value
        }
    }

    # -------------------------------------------------------
    # 4. Collect end chapter number for each volume
    #    The script automatically calculates the start based on previous volume
    #    Supports /reset-cap to go back to previous volume
    # -------------------------------------------------------
    $volumeRanges = @{}
    $prevEndChapter = 0
    $currentVol = $firstVolume
    
    while ($currentVol -le $totalVolumes) {
        # Calculate start chapter for this volume BEFORE the prompt
        $startChapter = if ($currentVol -eq $firstVolume) { $firstStartChapter } else { [int][Math]::Ceiling($prevEndChapter) + 1 }
        
        # Check if we've already processed all chapters
        if ($startChapter -gt $lastChapterNum -and $lastChapterNum -gt 0) {
            Write-Host "All chapters have been assigned. Skipping volume $($currentVol)." -ForegroundColor Yellow
            $volumeRanges[$currentVol] = $null  # Mark as skipped
            $currentVol++
            continue
        }
        
        while ($true) {
            # Calculate expected end for display
            $expectedEndDisplay = "Cap $startChapter - Cap ?"
            
            $endInput = Read-Host "Volume $currentVol - Enter the END chapter number ($expectedEndDisplay)"
            $endInput = $endInput.Trim()
            
            # Handle special commands
            if ($endInput -eq '/reset') {
                Write-Host "Resetting... Starting over." -ForegroundColor Cyan
                $inputError = $true
                break
            }
            
            if ($endInput -eq '/help') {
                Write-Host ""
                Write-Host "=== Manga Volume Organizer - Commands ===" -ForegroundColor Cyan
                Write-Host ""
                Write-Host "Volume Config: Enter number of volumes, or range (e.g., 3 or 4 8)"
                Write-Host "Volume Range: For range input, you'll be asked for starting chapter"
                Write-Host ""
                Write-Host "/reset          - Restart the entire process"
                Write-Host "/help          - Show this help message"
                Write-Host "/reset-cap     - Go back to previous volume"
                Write-Host ""
                Write-Host "Delete: Y = Move (delete originals), N = Copy (keep originals)"
                Write-Host "Confirm: Y = Start processing, N = Cancel"
                Write-Host ""
                continue
            }
            
            if ($endInput -eq '/reset-cap' -and $currentVol -le $firstVolume) {
                Write-Host "Already at first volume. Cannot go back further." -ForegroundColor Yellow
                continue
            }
            
            if ($endInput -eq '/reset-cap') {
                Write-Host "Going back to previous volume..." -ForegroundColor Yellow
                $removeVol = $currentVol - 1
                if ($volumeRanges.ContainsKey($removeVol)) {
                    $removedRange = $volumeRanges[$removeVol]
                    if ($null -ne $removedRange) {
                        # Get the prevEndChapter from the volume before the one being removed
                        # This tells us what the start of the current volume should have been
                        $prevVol = $removeVol - 1
                        if ($volumeRanges.ContainsKey($prevVol)) {
                            $prevRange = $volumeRanges[$prevVol]
                            if ($null -ne $prevRange) {
                                $prevEndChapter = $prevRange[1]
                            }
                        } else {
                            # No previous volume (shouldn't happen since we're > firstVolume)
                            # Use start of removed volume - 1
                            $prevEndChapter = $removedRange[0] - 1
                        }
                    }
                    $volumeRanges.Remove($removeVol)
                }
                $currentVol = $removeVol
                # Recalculate startChapter for the new current volume BEFORE the prompt
                $startChapter = if ($currentVol -eq $firstVolume) { $firstStartChapter } else { [int][Math]::Ceiling($prevEndChapter) + 1 }
                # Recalculate expectedEndDisplay with the new startChapter
                $expectedEndDisplay = "Cap $startChapter - Cap ?"
                break  # Exit inner while to re-prompt current volume
            }
            
            $valid = $false
            try {
                $endCh = [double]$endInput
                if ($currentVol -eq $firstVolume -and $firstVolume -eq 1) {
                    if ($endCh -ge 1) {
                        $valid = $true
                    } else {
                        Write-Error "End chapter must be at least 1 for the first volume."
                    }
                } elseif ($currentVol -eq $firstVolume) {
                    if ($endCh -ge $firstStartChapter) {
                        $valid = $true
                    } else {
                        Write-Error "End chapter must be at least $firstStartChapter for the first volume in range."
                    }
                } else {
                    if ($endCh -gt $prevEndChapter) {
                        $valid = $true
                    } else {
                        Write-Error "End chapter must be greater than $($prevEndChapter) (end of previous volume)."
                    }
                }
            } catch {
                Write-Error "Invalid format. Enter a valid chapter number (e.g., 10 or 129.5)."
            }
            
            if ($endInput -eq '/reset-cap' -or $endInput -eq '/reset') { break }
            
            if ($valid) {
                # Cap the end chapter to the actual last chapter available
                if ($endCh -gt $lastChapterNum -and $lastChapterNum -gt 0) {
                    Write-Host "   Note: Requested end chapter $endCh exceeds available chapters. Capping to $lastChapterNum." -ForegroundColor Yellow
                    $endCh = $lastChapterNum
                }
                # Validate range is not empty (start <= end)
                if ($startChapter -gt $endCh) {
                    Write-Host "   Skipping volume $currentVol - no chapters in this range." -ForegroundColor Yellow
                    $volumeRanges[$currentVol] = $null  # Mark as skipped
                    $prevEndChapter = $endCh  # Update to maintain continuity
                } else {
                    $volumeRanges[$currentVol] = @($startChapter, $endCh)
                    Write-Host "   Chapter range: Cap $startChapter to Cap $endCh" -ForegroundColor Cyan
                    # Update prevEndChapter BEFORE incrementing currentVol
                    $prevEndChapter = $endCh
                }
                $currentVol++
                break
            }
        }
        
        if ($endInput -eq '/reset') { break }
        
        if ($endInput -eq '/reset-cap') { continue }
    }
    
    if ($endInput -eq '/reset') { continue }
    
    # -------------------------------------------------------
    # 5. Show summary table
    # -------------------------------------------------------
    Write-Host ""
    Write-Host "=== Configuration Summary ===" -ForegroundColor Cyan
    Write-Host ""
    Write-Host ("{0,-10} {1,-15} {2,-15}" -f "Volume", "Start Chapter", "End Chapter") -ForegroundColor White
    Write-Host ("{0,-10} {1,-15} {2,-15}" -f "------", "-------------", "---------") -ForegroundColor DarkGray
    
    foreach ($vol in ($volumeRanges.Keys | Sort-Object)) {
        $range = $volumeRanges[$vol]
        if ($null -ne $range) {
            Write-Host ("{0,-10} {1,-15} {2,-15}" -f $vol, $range[0], $range[1]) -ForegroundColor Green
        } else {
            Write-Host ("{0,-10} {1,-15} {2,-15}" -f $vol, "Skipped", "Skipped") -ForegroundColor DarkGray
        }
    }
    
    Write-Host ""
    Write-Host "Total chapters available: $lastChapterNum" -ForegroundColor Yellow
    Write-Host ""

    # -------------------------------------------------------
    # 6. Ask whether to move or copy images
    # -------------------------------------------------------
    $deleteMode = Read-Host "Delete old chapter folders after organization? (Y/N)"
    $deleteMode = $deleteMode.Trim()
    
    if ($deleteMode -eq '/reset') {
        Write-Host "Resetting... Starting over." -ForegroundColor Cyan
        continue
    }
    
    $shouldMove = $null -ne $deleteMode -and $deleteMode -match '^[Yy]$'

    # -------------------------------------------------------
    # 7. Final confirmation
    # -------------------------------------------------------
    Write-Host ""
    Write-Host "=== Confirm Process ===" -ForegroundColor Cyan
    if ($shouldMove) {
        Write-Host "Mode: MOVE images (original folders will be deleted)" -ForegroundColor Yellow
    } else {
        Write-Host "Mode: COPY images (original folders will be kept)" -ForegroundColor Green
    }
    
    $confirmProcess = Read-Host "Start processing? (Y/N)"
    $confirmProcess = $confirmProcess.Trim()
    
    if ($confirmProcess -eq '/reset') {
        Write-Host "Resetting... Starting over." -ForegroundColor Cyan
        continue
    }
    
    if (-not ($confirmProcess -match '^[Yy]$')) {
        Write-Host "Process cancelled. Starting over..." -ForegroundColor Yellow
        continue
    }

    # -------------------------------------------------------
    # 8. Create all volume folders upfront
    # -------------------------------------------------------
    foreach ($vol in $volumeRanges.Keys) {
        $range = $volumeRanges[$vol]
        if ($null -ne $range) {
            $volumeDir = Join-Path -Path $rootFolder -ChildPath "Volume $vol"
            if (-not (Test-Path $volumeDir)) {
                New-Item -ItemType Directory -Path $volumeDir -ErrorAction Stop | Out-Null
            }
        }
    }

    # -------------------------------------------------------
    # 9. Function to copy/move images from chapter to volume
    # -------------------------------------------------------
    function Process-ChapterImages {
        param(
            [string]$chapterFolder,
            [string]$volumeFolder,
            [int]$startImageNumber,
            [bool]$moveMode
        )
        
        # Collect all files inside the chapter folder (images)
        $files = Get-ChildItem -Path $chapterFolder -File -ErrorAction SilentlyContinue |
            Where-Object { $_.Extension -match '^\.(png|jpe?g|webp|gif)$' } |
            Sort-Object { [int]($_.BaseName -replace '[^\d]', '') }

        if ($files.Count -eq 0) {
            Write-Warning "No image files found in folder $($chapterFolder.Name). Skipping."
            return $startImageNumber
        }

        $counter = $startImageNumber
        foreach ($file in $files) {
            $newName = "{0:D3}{1}" -f $counter, $file.Extension
            $destination = Join-Path -Path $volumeFolder -ChildPath $newName
            if (Test-Path $destination) {
                Write-Warning "File already exists at destination: $newName. Skipping."
                $counter++
                continue
            }
            
            if ($moveMode) {
                Move-Item -Path $file.FullName -Destination $destination -ErrorAction Stop
            } else {
                Copy-Item -Path $file.FullName -Destination $destination -ErrorAction Stop
            }
            $counter++
        }

        Write-Host "   -> Processed $($files.Count) image(s) from $($chapterFolder.Name) (images $startImageNumber to $($counter - 1))" -ForegroundColor Blue
        return $counter
    }

    # -------------------------------------------------------
    # 10. Process each volume and its chapters
    #    Supports decimal chapter numbers (e.g., 129, 129.5, 130)
    # -------------------------------------------------------
    foreach ($vol in $volumeRanges.Keys) {
        $range = $volumeRanges[$vol]
        
        # Skip invalid/null ranges
        if ($null -eq $range) {
            continue
        }
        
        $startChapter = $range[0]
        $endChapter = $range[1]
        
        $volumeDir = Join-Path -Path $rootFolder -ChildPath "Volume $vol"
        Write-Host "Processing Volume $vol (chapters $startChapter to $endChapter)" -ForegroundColor Cyan
        
        # Global counter for image numbering within this volume
        $imageCounter = 1
        
        # Process all chapters in this volume range
        foreach ($cap in $chapterFolders) {
            # Extract chapter number from folder name (supports decimals like 129.5)
            $match = [regex]::Match($cap.Name, '\d+(?:\.\d+)?')
            if (-not $match.Success) {
                continue
            }
            $chapterNum = [double]$match.Value
            
            # Check if this chapter belongs to the current volume
            if ($chapterNum -ge $startChapter -and $chapterNum -le $endChapter) {
                Write-Host "  Processing $($cap.Name)..." -ForegroundColor Gray
                $imageCounter = Process-ChapterImages -chapterFolder $cap.FullName -volumeFolder $volumeDir -startImageNumber $imageCounter -moveMode $shouldMove
            }
        }
    }

    # -------------------------------------------------------
    # 11. (Optional) Delete old chapter folders after moving
    #    Only delete chapters that were actually processed
    # -------------------------------------------------------
    if ($shouldMove) {
        # Collect all processed chapter folders
        $processedChapters = @()
        foreach ($vol in $volumeRanges.Keys) {
            $range = $volumeRanges[$vol]
            if ($null -ne $range) {
                $startChapter = $range[0]
                $endChapter = $range[1]
                foreach ($cap in $chapterFolders) {
                    $match = [regex]::Match($cap.Name, '\d+(?:\.\d+)?')
                    if ($match.Success) {
                        $chapterNum = [double]$match.Value
                        if ($chapterNum -ge $startChapter -and $chapterNum -le $endChapter) {
                            $processedChapters += $cap
                        }
                    }
                }
            }
        }
        
        foreach ($cap in $processedChapters | Get-Unique) {
            Remove-Item -Path $cap.FullName -Recurse -Force -ErrorAction Stop
            Write-Host "Deleted old folder: $($cap.Name)" -ForegroundColor DarkYellow
        }
        Write-Host "All processed chapter folders have been removed." -ForegroundColor Green
    } else {
        Write-Host "Old chapter folders kept. Original structure preserved." -ForegroundColor Green
    }

    # -------------------------------------------------------
    # 12. Finish
    # -------------------------------------------------------
    Write-Host ""
    Write-Host "=== Organization Complete ===" -ForegroundColor Cyan
    Write-Host "Volume folders created/updated in: $rootFolder" -ForegroundColor Green
    Write-Host "Each 'Volume X' folder now contains all images directly (no subchapter folders)." -ForegroundColor Yellow

    # -------------------------------------------------------
    # 13. Pause to prevent window from closing
    # -------------------------------------------------------
    Read-Host "`nPress Enter to exit..."
    
    # Exit the loop when done
    break
    
} while ($true)