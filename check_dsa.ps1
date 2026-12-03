# Check if Intel DSA is installed
Write-Host "=== Intel Driver & Support Assistant ==="
Get-ItemProperty -Path "HKLM:\SOFTWARE\Intel\DSA" -ErrorAction SilentlyContinue | Format-List
Get-ItemProperty -Path "HKLM:\SOFTWARE\WOW6432Node\Intel\DSA" -ErrorAction SilentlyContinue | Format-List

# Check for Intel DSA executable
$dsaPaths = @(
    "C:\Program Files (x86)\Intel\Driver and Support Assistant\DSAService.exe",
    "C:\Program Files\Intel\Driver and Support Assistant\DSAService.exe",
    "C:\Program Files (x86)\Intel\Driver and Support Assistant\DSA.exe"
)
foreach ($path in $dsaPaths) {
    if (Test-Path $path) {
        Write-Host "Found: $path"
    }
}

# Check for Dell SupportAssist
Write-Host ""
Write-Host "=== Dell SupportAssist ==="
$saPaths = @(
    "C:\Program Files\Dell\SupportAssist\bin\SupportAssist.exe",
    "C:\Program Files (x86)\Dell\SupportAssist\bin\SupportAssist.exe"
)
foreach ($path in $saPaths) {
    if (Test-Path $path) {
        Write-Host "Found: $path"
    }
}

# Check for Intel PROSet
Write-Host ""
Write-Host "=== Intel PROSet ==="
Get-ItemProperty -Path "HKLM:\SOFTWARE\Intel\WiFi" -ErrorAction SilentlyContinue | Format-List