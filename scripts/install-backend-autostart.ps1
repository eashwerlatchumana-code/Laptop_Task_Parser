# Adds (or removes) the Windows Startup shortcut that runs the backend at login.
#
#   powershell -ExecutionPolicy Bypass -File scripts\install-backend-autostart.ps1
#   powershell -ExecutionPolicy Bypass -File scripts\install-backend-autostart.ps1 -Remove

param([switch]$Remove)

$startupDir = [Environment]::GetFolderPath('Startup')
$shortcutPath = Join-Path $startupDir 'Laptop Task Parser backend.lnk'

if ($Remove) {
    if (Test-Path $shortcutPath) {
        Remove-Item $shortcutPath
        Write-Host "Removed $shortcutPath"
    } else {
        Write-Host "Nothing to remove: $shortcutPath does not exist."
    }
    exit
}

$scriptPath = Join-Path $PSScriptRoot 'start-backend.vbs'
if (-not (Test-Path $scriptPath)) {
    Write-Error "Cannot find $scriptPath"
    exit 1
}

$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = 'wscript.exe'
$shortcut.Arguments = '"' + $scriptPath + '"'
$shortcut.WorkingDirectory = $PSScriptRoot
$shortcut.Description = 'Starts the Laptop Task Parser FastAPI backend on port 8000'
$shortcut.Save()

Write-Host "Startup shortcut created: $shortcutPath"
