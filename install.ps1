# claude-statusline installer for Windows
# Run: powershell -ExecutionPolicy Bypass -File install.ps1

$ErrorActionPreference = "Stop"

$claudeDir = Join-Path $env:USERPROFILE ".claude"
$scriptDst = Join-Path $claudeDir "statusline-command.py"
$settingsPath = Join-Path $claudeDir "settings.json"
$scriptSrc = Join-Path $PSScriptRoot "statusline-command.py"

# Ensure ~/.claude exists
if (-not (Test-Path $claudeDir)) {
    New-Item -ItemType Directory -Path $claudeDir -Force | Out-Null
    Write-Host "Created $claudeDir"
}

# Copy script
Copy-Item $scriptSrc $scriptDst -Force
Write-Host "Copied statusline-command.py -> $scriptDst"

# Build the statusLine config entry
$slConfig = @{
    type = "command"
    command = "python $scriptDst"
}

# Read or create settings.json
$settings = @{}
if (Test-Path $settingsPath) {
    try {
        $raw = Get-Content $settingsPath -Raw -Encoding utf8
        $settings = $raw | ConvertFrom-Json -AsHashtable
    } catch {
        Write-Host "Warning: could not parse settings.json, will create a new one"
    }
}

# Merge statusLine key (does not touch other keys like env, permissions, etc.)
$settings["statusLine"] = $slConfig

# Write back
$settings | ConvertTo-Json -Depth 10 | Set-Content $settingsPath -Encoding utf8
Write-Host "Updated $settingsPath with statusLine config"

Write-Host ""
Write-Host "Done! Restart Claude Code to see the status bar." -ForegroundColor Green
