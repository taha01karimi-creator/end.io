# Try to trigger Windows Update driver search
Write-Host "=== Triggering Windows Update ==="
$session = New-Object -ComObject Microsoft.Update.Session
$searcher = $session.CreateUpdateSearcher()
Write-Host "Searching for updates..."
$result = $searcher.Search("IsInstalled=0 and Type='Driver'")
Write-Host "Found $($result.Updates.Count) driver updates"
foreach ($update in $result.Updates) {
    Write-Host "  - $($update.Title)"
}