[CmdletBinding(DefaultParameterSetName = 'Validate')]
param(
    [Parameter(Mandatory, Position = 0)][string]$InputPath,
    [Parameter(Mandatory, Position = 1)][string]$OutputPath,
    [ValidateRange(0, 51)][int]$Crf = 24,
    [string]$MaxRate = "3500k",
    [Parameter(ParameterSetName = 'Validate')][string]$CheckScript,
    [Parameter(ParameterSetName = 'Unchecked')][switch]$SkipCheck,
    [ValidateSet('bt709', 'smpte170m', 'bt470bg')][string]$UntaggedColor = 'bt709'
)

$ErrorActionPreference = 'Stop'
if ($SkipCheck) {
    Write-Warning 'UNCHECKED: Reels verification skipped by -SkipCheck.'
} else {
    if (-not $CheckScript) {
        $CheckScript = Join-Path $PSScriptRoot '..\..\ffmpeg-skill\scripts\check.py'
        if (-not (Test-Path -LiteralPath $CheckScript -PathType Leaf)) {
            $CheckScript = '.agents\skills\ffmpeg-skill\scripts\check.py'
        }
    }
    if (-not (Test-Path -LiteralPath $CheckScript -PathType Leaf)) {
        throw "Reels validator missing: $CheckScript. Install ffmpeg-skill, pass -CheckScript, or explicitly use -SkipCheck."
    }
    $pyExe = if (Test-Path -LiteralPath '.venv\Scripts\python.exe' -PathType Leaf) {
        '.venv\Scripts\python.exe'
    } elseif ($env:CLIPPER_PYTHON) {
        $env:CLIPPER_PYTHON
    } else {
        'python'
    }
    Get-Command $pyExe -ErrorAction Stop | Out-Null
}

if ($env:LOCALAPPDATA -and -not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) {
    $ffbin = (Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages" -Filter ffmpeg.exe -Recurse -ErrorAction SilentlyContinue |
        Select-Object -First 1).DirectoryName
    if ($ffbin) { $env:PATH = "$ffbin;" + $env:PATH }
}

$probe = & ffprobe -v error -select_streams v:0 -show_entries stream=color_space,color_transfer,color_primaries -of json $InputPath
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
$video = ($probe | ConvertFrom-Json).streams | Select-Object -First 1
if ($null -eq $video) { throw 'Input has no video stream.' }
if ($video.color_transfer -in @('smpte2084', 'arib-std-b67')) {
    throw 'HDR input needs tone mapping to SDR before Reels compression.'
}

# Preserve known input tags. Only supply defaults for missing properties.
$known = @(@($video.color_space, $video.color_transfer, $video.color_primaries) |
    Where-Object { $_ -and $_ -notin @('unknown', 'unspecified') } | Select-Object -Unique)
if (-not $PSBoundParameters.ContainsKey('UntaggedColor') -and $known.Count -eq 1 -and
    $known[0] -in @('bt709', 'smpte170m', 'bt470bg')) {
    $UntaggedColor = $known[0]
}
$filter = 'colorspace=all=bt709:range=tv:format=yuv420p'
$fields = @{ color_space = 'ispace'; color_transfer = 'itrc'; color_primaries = 'iprimaries' }
foreach ($key in $fields.Keys) {
    if (-not $video.$key -or $video.$key -in @('unknown', 'unspecified')) {
        Write-Warning "Missing $key. Assuming $UntaggedColor for this field (-UntaggedColor)."
        $filter += ':' + $fields[$key] + '=' + $UntaggedColor
    }
}

$encode = @(
    '-v', 'error', '-y', '-i', $InputPath, '-map', '0:v:0', '-map', '0:a:0?',
    '-vf', $filter, '-c:v', 'libx264', '-preset', 'slow', '-crf', $Crf,
    '-maxrate', $MaxRate, '-bufsize', '7000k', '-profile:v', 'high', '-pix_fmt', 'yuv420p',
    '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
    '-c:a', 'copy', '-movflags', '+faststart', $OutputPath
)
& ffmpeg @encode
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$sz = (Get-Item -LiteralPath $OutputPath).Length
Write-Output ("COMPACT SIZE: {0:N2} MB ({1} bytes)" -f ($sz / 1MB), $sz)
if (-not $SkipCheck) {
    & $pyExe $CheckScript $OutputPath --platform reels --json-brief
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
