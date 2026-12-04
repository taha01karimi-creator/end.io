# Try to access Intel DSA web interface
$ports = @(5000, 8080, 9000, 49152, 49153, 49154, 49155, 50000, 8000, 8443, 8888, 9090)
foreach ($port in $ports) {
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:$port" -UseBasicParsing -ErrorAction Stop -TimeoutSec 2
        Write-Host "DSA web interface found at localhost:$port - Status: $($response.StatusCode)"
        Write-Host $response.Content.Substring(0, [Math]::Min(500, $response.Content.Length))
    } catch {
        # Not available
    }
}

# Also try 127.0.0.1
foreach ($port in $ports) {
    try {
        $response = Invoke-WebRequest -Uri "http://127.0.0.1:$port" -UseBasicParsing -ErrorAction Stop -TimeoutSec 2
        Write-Host "DSA web interface found at 127.0.0.1:$port - Status: $($response.StatusCode)"
    } catch {
        # Not available
    }
}

Write-Host ""
Write-Host "Done checking ports"