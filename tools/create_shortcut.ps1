# Makes a "Local Translator" shortcut with the app icon, normally on the Desktop.
#
# Windows cannot give a .bat file its own icon. A shortcut can have one, so this
# shortcut starts the .bat file.
#
# Double-click "Create desktop shortcut.bat", or run:
#   powershell -NoProfile -ExecutionPolicy Bypass -File tools\create_shortcut.ps1
# Run it again after moving this folder. Works in Windows PowerShell 5.1.

param(
    # GetFolderPath finds the real Desktop, also when OneDrive has moved it
    [string]$ShortcutFolder = [Environment]::GetFolderPath('Desktop')
)

$ErrorActionPreference = 'Stop'

$ProjectFolder = Split-Path -Parent $PSScriptRoot
$StartFile = Join-Path $ProjectFolder 'Start Local Translator.bat'
$IconFile = Join-Path $ProjectFolder 'assets\app.ico'
$ShortcutPath = Join-Path $ShortcutFolder 'Local Translator.lnk'

foreach ($neededFile in $StartFile, $IconFile) {
    if (-not (Test-Path -LiteralPath $neededFile)) {
        throw "$neededFile is missing. Get the project from GitHub again, then try again."
    }
}

$windowsShell = New-Object -ComObject WScript.Shell
$shortcut = $windowsShell.CreateShortcut($ShortcutPath)
$shortcut.TargetPath = $StartFile
$shortcut.WorkingDirectory = $ProjectFolder
# ",0" means the first picture in the icon file
$shortcut.IconLocation = $IconFile + ',0'
$shortcut.Description = 'Translate text, without internet'
$shortcut.Save()

Write-Host "Shortcut created: $ShortcutPath"
