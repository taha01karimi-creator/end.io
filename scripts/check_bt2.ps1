Write-Host "=== PNP Devices with Bluetooth ==="
Get-PnpDevice | Where-Object { $_.FriendlyName -like '*Bluetooth*' } | Select-Object FriendlyName, Status, InstanceId | Format-Table -AutoSize
Write-Host ""
Write-Host "=== All PNP Devices (filtered) ==="
Get-PnpDevice -Class 'Bluetooth' | Select-Object FriendlyName, Status, InstanceId | Format-Table -AutoSize
Write-Host ""
Write-Host "=== Bluetooth Service ==="
Get-Service bthserv | Select-Object Name, Status, StartType
Write-Host ""
Write-Host "=== Bluetooth Adapter ==="
Get-NetAdapter | Where-Object { $_.InterfaceDescription -like '*Bluetooth*' } | Select-Object Name, Status, InterfaceDescription | Format-Table -AutoSize