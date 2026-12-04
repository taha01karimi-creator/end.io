# Try to download Intel Bluetooth driver from Intel's CDN
$driverUrl = "https://downloadcenter.intel.com/download/30346/Intel-Wireless-Bluetooth-Driver-for-Windows-10"
$downloadPath = "C:\Users\taha\Downloads\intel-bt-driver.exe"

Write-Host "Attempting to download Intel Bluetooth driver..."
try {
    Invoke-WebRequest -Uri $driverUrl -OutFile $downloadPath -UseBasicParsing -ErrorAction Stop
    Write-Host "Downloaded to $downloadPath"
} catch {
    Write-Host "Download failed: $_"
    Write-Host "Trying alternative method..."
}