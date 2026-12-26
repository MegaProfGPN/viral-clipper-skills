# Run from the destination workspace, or provide -Workspace explicitly.
[CmdletBinding(DefaultParameterSetName = 'Local')]
param(
    [string]$Workspace = (Get-Location).Path,
    [Parameter(ParameterSetName = 'Local')]
    [string]$SourceSkills = '',
    [Parameter(Mandatory, ParameterSetName = 'Git')]
    [ValidatePattern('^[0-9a-fA-F]{40}$')][string]$Revision,
    [switch]$UpdateCore
)
$ErrorActionPreference = 'Stop'

function Test-IgnoredSkillEntry([string]$Name) {
    $lower = $Name.ToLowerInvariant()
    $ignoreDirs = @('.git', '__pycache__', '.venv', 'venv', 'node_modules', '.pytest_cache', '.mypy_cache', '.ruff_cache')
    $ignoreFiles = @('.ds_store', 'thumbs.db')
    $ignoreExts = @('.pyc', '.pyo', '.pyd', '.log', '.tmp', '.bak', '.swp', '.swo')
    $envTemplates = @('.env.example', '.env.sample', '.env.template')
    if ($lower -in $ignoreDirs -or $lower -in $ignoreFiles) { return $true }
    if ($lower.StartsWith('.sync-') -or $lower.StartsWith('.candidate-') -or $lower.StartsWith('.broll-') -or $lower.StartsWith('.subs-')) { return $true }
    if (($lower -eq '.env' -or $lower.StartsWith('.env.')) -and ($lower -notin $envTemplates)) { return $true }
    $ext = [IO.Path]::GetExtension($lower)
    if ($ext -and $ext -in $ignoreExts) { return $true }
    return $false
}

function Copy-CleanSkillTree([string]$SourceDir, [string]$DestDir) {
    New-Item -ItemType Directory -Path $DestDir -Force | Out-Null
    foreach ($item in Get-ChildItem -LiteralPath $SourceDir -Force) {
        if (Test-IgnoredSkillEntry $item.Name) { continue }
        $childDest = Join-Path $DestDir $item.Name
        if ($item.PSIsContainer) {
            Copy-CleanSkillTree -SourceDir $item.FullName -DestDir $childDest
        } else {
            Copy-Item -LiteralPath $item.FullName -Destination $childDest -Force -ErrorAction Stop
        }
    }
}

function Install-ClipperBundle([string]$Source) {
    $sourceRoot = (Get-Item -LiteralPath $Source).FullName
    $target = Join-Path (Resolve-Path -LiteralPath $Workspace).ProviderPath '.agents/skills'
    $sourceTool = Join-Path (Split-Path $sourceRoot -Parent) 'tools/sync_skills.py'
    $tool = Join-Path (Split-Path $target -Parent) 'tools/sync_skills.py'
    if (-not (Test-Path -LiteralPath $sourceTool -PathType Leaf)) {
        throw 'Missing tools/sync_skills.py next to skills/. Use the complete bundle.'
    }
    $required = @('clipper/SKILL.md', 'viral-video-clipper-suite/SKILL.md',
                  'viral-video-clipper-suite/scripts/render.mjs', 'ffmpeg-skill/scripts/check.py')
    foreach ($file in $required) {
        if (-not (Test-Path -LiteralPath (Join-Path $sourceRoot $file) -PathType Leaf)) {
            throw "Incomplete source bundle. Missing $file"
        }
    }
    $skills = @(Get-ChildItem -LiteralPath $sourceRoot -Directory | Where-Object {
        Test-Path -LiteralPath (Join-Path $_.FullName 'SKILL.md') -PathType Leaf
    })
    New-Item -ItemType Directory -Force -Path $target | Out-Null
    $backup = Join-Path (Split-Path $target -Parent) ('clipper-backups/' + [guid]::NewGuid().ToString('N'))
    $installed = 0
    foreach ($skill in $skills) {
        $destination = Join-Path $target $skill.Name
        if (Test-Path -LiteralPath $destination) {
            if ((Resolve-Path -LiteralPath $destination).ProviderPath -eq $skill.FullName) { continue }
            if (-not $UpdateCore -or $skill.Name -notin @('clipper','viral-video-clipper-suite')) {
                Write-Verbose "Preserving $destination"
                continue
            }
            New-Item -ItemType Directory -Path $backup -Force | Out-Null
            Copy-Item -LiteralPath $destination -Destination $backup -Recurse -Force
            Write-Output "Backup: $backup/$($skill.Name)"
        }
        Copy-CleanSkillTree -SourceDir $skill.FullName -DestDir $destination
        $installed++
    }
    foreach ($file in $required) {
        if (-not (Test-Path -LiteralPath (Join-Path $target $file) -PathType Leaf)) {
            throw "Installation incomplete. Check $file in $target"
        }
    }
    if (-not (Test-Path -LiteralPath $tool -PathType Leaf)) {
        New-Item -ItemType Directory -Path (Split-Path $tool -Parent) -Force | Out-Null
        Copy-Item -LiteralPath $sourceTool -Destination $tool
    } elseif ($UpdateCore -and (Get-FileHash -LiteralPath $tool).Hash -ne (Get-FileHash -LiteralPath $sourceTool).Hash) {
        New-Item -ItemType Directory -Path $backup -Force | Out-Null
        Copy-Item -LiteralPath $tool -Destination $backup
        Write-Output "Backup: $backup/sync_skills.py"
        Copy-Item -LiteralPath $sourceTool -Destination $tool -Force
    }
    Write-Output "Installed $installed of $($skills.Count) skills in $target"
}

if ($PSCmdlet.ParameterSetName -eq 'Local') {
    if (-not $SourceSkills) {
        $scriptDir = if ($PSScriptRoot) { $PSScriptRoot } else { Split-Path -Parent $MyInvocation.MyCommand.Path }
        $SourceSkills = Join-Path $scriptDir '..\..'
    }
    Install-ClipperBundle $SourceSkills
    return
}

# Create exclusively. Never reuse or clean a path supplied by the user.
$tempRoot = [IO.Path]::GetFullPath([IO.Path]::GetTempPath())
$name = 'clipper-' + [Guid]::NewGuid().ToString('N')
$checkout = New-Item -ItemType Directory -Path (Join-Path $tempRoot $name) -ErrorAction Stop
try {
    & git -C $checkout.FullName init --quiet
    if ($LASTEXITCODE -ne 0) { throw 'git init failed' }
    & git -C $checkout.FullName fetch --quiet --depth 1 https://github.com/MegaProfGPN/viral-clipper-skills.git $Revision
    if ($LASTEXITCODE -ne 0) { throw 'Cannot fetch the requested commit' }
    & git -C $checkout.FullName checkout --quiet --detach $Revision
    if ($LASTEXITCODE -ne 0) { throw 'Cannot check out the requested commit' }
    Install-ClipperBundle (Join-Path $checkout.FullName 'skills')
} finally {
    $actual = Get-Item -LiteralPath $checkout.FullName -Force -ErrorAction SilentlyContinue
    if ($actual -and
        ([IO.Path]::GetFullPath($actual.FullName) -eq [IO.Path]::GetFullPath((Join-Path $tempRoot $name))) -and
        -not ($actual.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        Remove-Item -LiteralPath $actual.FullName -Recurse -Force
    }
}
