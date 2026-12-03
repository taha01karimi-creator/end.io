Write-Host "=== All PNP Devices ==="
Get-PnpDevice | Select-Object FriendlyName, Status, Class, InstanceId | Format-Table -AutoSize -Wrap
Write-Host ""
Write-Host "=== Network Adapters ==="
Get-NetAdapter | Select-Object Name, Status, InterfaceDescription | Format-Table -AutoSize
Write-Host ""
Write-Host "=== USB Devices ==="
Get-PnpDevice | Where-Object { $_.InstanceId -like 'USB*' } | Select-Object FriendlyName, Status | Format-Table -AutoSize