# Check if there's a Bluetooth device that's disabled or not started
Write-Host "=== Devices with problems ==="
pnputil /enum-devices /problem 2>&1 | Select-String "Bluetooth|Intel|8265" -Context 0,3

Write-Host ""
Write-Host "=== All Bluetooth-class devices ==="
pnputil /enum-devices /class Bluetooth 2>&1 | Select-Object -First 20

Write-Host ""
Write-Host "=== Devices with Bluetooth in name ==="
pnputil /enum-devices 2>&1 | Select-String "Bluetooth" -Context 0,2