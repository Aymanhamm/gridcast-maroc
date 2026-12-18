param([string]$Deck, [string]$OutDir)
New-Item -ItemType Directory -Force $OutDir | Out-Null
Get-ChildItem $OutDir -Filter *.png | Remove-Item
$app = New-Object -ComObject PowerPoint.Application
$had = $app.Presentations.Count   # do not quit a PowerPoint the user already has open
try {
    $p = $app.Presentations.Open($Deck, $true, $false, $false)   # read-only, no window
    $i = 0
    foreach ($s in $p.Slides) { $i++; $s.Export((Join-Path $OutDir ("slide-{0:D2}.png" -f $i)), "PNG", 1600, 900) }
    $p.Close()
    "exported $i slides"
} finally { if ($had -eq 0) { $app.Quit() } }
