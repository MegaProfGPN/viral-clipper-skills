param(
    [Parameter(Mandatory = $true)][string]$InputPath,
    [Parameter(Mandatory = $true)][string]$OutputPath,
    [int]$Crf = 24,
    [string]$MaxRate = "3500k",
    [string]$CheckScript = ""
)

$ffbin = (Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages" -Filter "ffmpeg.exe" -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1).DirectoryName
if ($ffbin) { $env:PATH = "$ffbin;" + $env:PATH }

ffmpeg -v error -y -i $InputPath `
  -c:v libx264 -preset slow -crf $Crf -maxrate $MaxRate -bufsize 7000k `
  -profile:v high -pix_fmt yuv420p `
  -x264-params colorprim=bt709:transfer=bt709:colormatrix=bt709 `
  -c:a copy -movflags +faststart $OutputPath

if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$sz = (Get-Item $OutputPath).Length
Write-Output ("COMPACT SIZE: {0:N2} MB ({1} bytes)" -f ($sz / 1MB), $sz)

if (-not $CheckScript) {
    if (Test-Path ".agents\skills\ffmpeg-skill\scripts\check.py") {
        $CheckScript = ".agents\skills\ffmpeg-skill\scripts\check.py"
    } else {
        $relCheck = Join-Path $PSScriptRoot "..\..\ffmpeg-skill\scripts\check.py"
        if (Test-Path $relCheck) { $CheckScript = (Resolve-Path $relCheck).Path }
    }
}

if ($CheckScript -and (Test-Path $CheckScript)) {
    $pyExe = if (Test-Path ".venv\Scripts\python.exe") { ".venv\Scripts\python.exe" } else { "python" }
    & $pyExe $CheckScript $OutputPath --platform reels --json-brief
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
