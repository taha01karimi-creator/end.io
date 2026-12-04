# Check hidden Bluetooth devices
$env:DEVMGR_SHOW_NONPRESENT_DEVICES = 1
Write-Host "=== Hidden Bluetooth Devices ==="
Get-PnpDevice | Where-Object { $_.FriendlyName -like '*Bluetooth*' -or $_.Class -eq 'Bluetooth' } | Select-Object FriendlyName, Status, Class, InstanceId | Format-Table -AutoSize

Write-Host ""
Write-Host "=== Intel Wireless Devices ==="
Get-PnpDevice | Where-Object { $_.FriendlyName -like '*Intel*Wireless*' -or $_.FriendlyName -like '*Intel*8265*' } | Select-Object FriendlyName, Status, Class, InstanceId | Format-Table -AutoSize

Write-Host ""
Write-Host "=== Checking for Bluetooth in BIOS/UEFI (registry) ==="
Get-ItemProperty -Path 'HKLM:\SYSTEM\CurrentControlSet\Services\BTHPORT\Parameters' -ErrorAction SilentlyContinue | Format-List

Write-Host ""
Write-Host "=== Bluetooth Driver Files ==="
Get-ChildItem -Path 'C:\Windows\System32\drivers' -Filter '*bth*' -ErrorAction SilentlyContinue | Select-Object Name, Length, LastWriteTime | Format-Table -AutoSize

Write-Host ""
Write-Host "=== Intel Bluetooth Driver ==="
Get-ChildItem -Path 'C:\Windows\System32\drivers' -Filter '*ibt*' -ErrorAction SilentlyContinue | Select-Object Name, Length, LastWriteTime | Format-Table -AutoSize