# Repair Intel Bluetooth installation using msiexec
$msi = "C:\Windows\Installer\2cb23d0.msi"
$logFile = "C:\Users\taha\Downloads\bt-repair.log"
Write-Host "Running repair on Intel Bluetooth MSI..."
$proc = Start-Process -FilePath "msiexec.exe" -ArgumentList "/fa", $msi, "/quiet", "/norestart", "/l*v", $logFile -PassThru -Wait
Write-Host "Exit code: $($proc.ExitCode)"