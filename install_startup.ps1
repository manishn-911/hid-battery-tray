$repoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$script = Join-Path $repoRoot "tray_monitor.py"
$config = Join-Path $repoRoot "devices\cosmic-byte-helios.json"
$pythonw = (Get-Command pythonw.exe -ErrorAction SilentlyContinue).Source
if (-not $pythonw) { $pythonw = "C:\Users\manis\AppData\Local\Programs\Python\Python313\pythonw.exe" }
$vbs = Join-Path ([Environment]::GetFolderPath("Startup")) "HIDBatteryTray.vbs"
@"
Set WshShell = CreateObject("WScript.Shell")
WshShell.CurrentDirectory = "$repoRoot"
WshShell.Run """$pythonw"" ""$script"" --config ""$config""", 0, False
"@ | Set-Content -Path $vbs -Encoding ASCII
Write-Host "Installed startup launcher at $vbs"
