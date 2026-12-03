Write-Host "=== Intel 8265 Details ==="
Get-PnpDevice | Where-Object { $_.FriendlyName -like '*8265*' } | Select-Object FriendlyName, Status, InstanceId, Class | Format-List
Write-Host ""
Write-Host "=== Bluetooth in Registry ==="
Get-ItemProperty -Path 'HKLM:\SYSTEM\CurrentControlSet\Services\BTHPORT\Parameters\Keys' -ErrorAction SilentlyContinue | Format-List
Write-Host ""
Write-Host "=== Bluetooth USB Devices ==="
Get-PnpDevice | Where-Object { $_.InstanceId -like '*VID_8087*' -or $_.InstanceId -like '*VID_0A5C*' -or $_.InstanceId -like '*VID_0BDB*' } | Select-Object FriendlyName, Status, InstanceId | Format-Table -AutoSize
Write-Host ""
Write-Host "=== Bluetooth Services ==="
Get-Service | Where-Object { $_.Name -like '*bth*' -or $_.Name -like '*bluetooth*' } | Select-Object Name, Status, StartType | Format-Table -AutoSize
Write-Host ""
Write-Host "=== Bluetooth in Device Manager (hidden) ==="
$env:DEVMGR_SHOW_NONPRESENT_DEVICES = 1
Get-PnpDevice | Where-Object { $_.Class -eq 'Bluetooth' -or $_.FriendlyName -like '*Bluetooth*' } | Select-Object FriendlyName, Status, Class | Format-Table -AutoSize