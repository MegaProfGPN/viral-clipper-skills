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
    $pyExe = if ($env:CLIPPER_PYTHON) {
        $env:CLIPPER_PYTHON
    } elseif (Test-Path -LiteralPath '.venv\Scripts\python.exe' -PathType Leaf) {
        '.venv\Scripts\python.exe'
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

$probe = & ffprobe -v error -select_streams V:0 `
    -show_entries stream=width,height,color_space,color_transfer,color_primaries:stream_side_data=side_data_type,dv_profile `
    -of json $InputPath
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
$video = ($probe -join "`n" | ConvertFrom-Json).streams | Select-Object -First 1
if ($null -eq $video) { throw 'Input has no video stream.' }
$hasDovi = @($video.side_data_list | Where-Object {
    $null -ne $_.dv_profile -or ([string]$_.side_data_type) -match 'DOVI'
}).Count -gt 0
# A BT.2020 matrix alone does not establish HDR or the input transfer.
# Never guess BT.709 for the missing fields, even when -SkipCheck is set.
if ($video.color_space -match '^bt2020' -and
    (-not $video.color_primaries -or $video.color_primaries -in @('unknown','unspecified') -or
     -not $video.color_transfer -or $video.color_transfer -in @('unknown','unspecified'))) {
    throw 'Incomplete BT.2020 metadata. Verify primaries and transfer, then supply a normalized SDR source.'
}
if ($hasDovi -or $video.color_transfer -in @('smpte2084', 'arib-std-b67', 'bt2020-10', 'bt2020-12') -or
    $video.color_primaries -eq 'bt2020' -or $video.color_space -match '^bt2020') {
    throw 'HDR/BT.2020 input needs tone mapping to SDR before Reels compression.'
}

# Preserve known input tags. Only supply defaults for missing properties.
$known = @(@($video.color_space, $video.color_transfer, $video.color_primaries) |
    Where-Object { $_ -and $_ -notin @('unknown', 'unspecified') } | Select-Object -Unique)
if (-not $PSBoundParameters.ContainsKey('UntaggedColor') -and $known.Count -eq 1 -and
    $known[0] -in @('bt709', 'smpte170m', 'bt470bg')) {
    $UntaggedColor = $known[0]
}
$filter = 'colorspace=all=bt709:range=tv:format=yuv420p'
$fields = [ordered]@{ color_space = 'ispace'; color_transfer = 'itrc'; color_primaries = 'iprimaries' }
foreach ($key in $fields.Keys) {
    if (-not $video.$key -or $video.$key -in @('unknown', 'unspecified')) {
        Write-Warning "Missing $key. Assuming $UntaggedColor for this field (-UntaggedColor)."
        $filter += ':' + $fields[$key] + '=' + $UntaggedColor
    }
}
if (([int]$video.width % 2) -ne 0 -or ([int]$video.height % 2) -ne 0) {
    $filter = "pad=ceil(iw/2)*2:ceil(ih/2)*2,$filter"
}

$encode = @(
    '-v', 'error', '-y', '-i', $InputPath, '-map', '0:V:0', '-map', '0:a:0?',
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
