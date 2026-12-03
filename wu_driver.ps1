# Use Windows Update Agent to search for Bluetooth driver updates
$session = New-Object -ComObject Microsoft.Update.Session
$searcher = $session.CreateUpdateSearcher()

Write-Host "Searching for Bluetooth driver updates..."
try {
    $result = $searcher.Search("IsInstalled=0")
    Write-Host "Found $($result.Updates.Count) total updates"
    
    $btUpdates = @()
    foreach ($update in $result.Updates) {
        if ($update.Title -like "*Bluetooth*" -or $update.Title -like "*Intel*" -or $update.Title -like "*Wireless*") {
            $btUpdates += $update
            Write-Host "  Found: $($update.Title)"
        }
    }
    
    if ($btUpdates.Count -eq 0) {
        Write-Host "No Bluetooth-related updates found"
        Write-Host "All available updates:"
        foreach ($update in $result.Updates) {
            Write-Host "  - $($update.Title)"
        }
    }
} catch {
    Write-Host "Error: $_"
}