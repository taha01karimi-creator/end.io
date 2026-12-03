# Search Windows Update for Intel Bluetooth driver for 8265
$session = New-Object -ComObject Microsoft.Update.Session
$searcher = $session.CreateUpdateSearcher()

Write-Host "Searching for Intel Bluetooth driver updates..."
try {
    # Search for all driver updates
    $result = $searcher.Search("IsInstalled=0 and Type='Driver'")
    Write-Host "Found $($result.Updates.Count) driver updates"
    
    foreach ($update in $result.Updates) {
        Write-Host "  - $($update.Title) [$($update.Identity.UpdateID)]"
        if ($update.Title -like "*Bluetooth*" -and $update.Title -like "*Intel*") {
            Write-Host "    ** MATCH: Intel Bluetooth driver found! **"
        }
    }
    
    if ($result.Updates.Count -eq 0) {
        Write-Host "No driver updates available from Windows Update"
    }
} catch {
    Write-Host "Error: $_"
}