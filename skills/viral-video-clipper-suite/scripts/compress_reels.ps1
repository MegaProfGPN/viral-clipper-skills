param(
    [Parameter(Mandatory = $true)][string]$InputPath,
    [Parameter(Mandatory = $true)][string]$OutputPath,
    [int]$Crf = 24,
    [string]$MaxRate = "3500k"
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

if (Test-Path ".agents\skills\ffmpeg-skill\scripts\check.py") {
    python .agents\skills\ffmpeg-skill\scripts\check.py $OutputPath --platform reels --json-brief
}
