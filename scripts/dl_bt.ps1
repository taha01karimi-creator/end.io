# Try downloading from Intel with proper headers
$url = "https://downloadmirror.intel.com/774186/BT-22.200.0-64UWD-Win10-Win11.exe"
$outFile = "C:\Users\taha\Downloads\intel-bt-driver.exe"

$headers = @{
    "User-Agent" = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    "Accept" = "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8"
    "Accept-Language" = "en-US,en;q=0.5"
}

try {
    Invoke-WebRequest -Uri $url -OutFile $outFile -Headers $headers -UseBasicParsing -ErrorAction Stop
    Write-Host "SUCCESS: Downloaded to $outFile"
    $fileSize = (Get-Item $outFile).Length
    Write-Host "File size: $fileSize bytes"
} catch {
    Write-Host "FAILED: $_"
    
    # Try alternative URL
    Write-Host "Trying alternative URL..."
    $altUrl = "https://downloadcenter.intel.com/download/774186"
    try {
        Invoke-WebRequest -Uri $altUrl -OutFile $outFile -Headers $headers -UseBasicParsing -ErrorAction Stop
        Write-Host "SUCCESS: Downloaded to $outFile"
    } catch {
        Write-Host "FAILED: $_"
    }
}