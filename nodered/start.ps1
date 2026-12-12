# Starts Node-RED with the GridCast flow (nodered/flows.json) and dashboard.
#   .\nodered\start.ps1                       # API docker-compose (:8000), threshold 40 %
#   .\nodered\start.ps1 -ApiUrl http://127.0.0.1:8090 -ThresholdPct 5
# Editor: http://127.0.0.1:1880   Dashboard: http://127.0.0.1:1880/ui
param(
    [string]$ApiUrl = "http://localhost:8000",
    [string]$ThresholdPct = "40"
)
$root = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path "$PSScriptRoot\node_modules\node-red-dashboard")) {
    npm install --prefix $PSScriptRoot --no-fund --no-audit
}
$env:GRIDCAST_API_URL = $ApiUrl
$env:GRIDCAST_API_KEY = (Get-Content "$root\.secrets\demo_api_key.txt" -Raw).Trim()   # never written in flows.json
$env:GRIDCAST_PEAK_THRESHOLD_PCT = $ThresholdPct
node-red -u $PSScriptRoot flows.json
