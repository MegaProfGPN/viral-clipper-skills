# Run from the destination workspace, or provide -Workspace explicitly.
[CmdletBinding(DefaultParameterSetName = 'Local')]
param(
    [string]$Workspace = (Get-Location).Path,
    [Parameter(ParameterSetName = 'Local')]
    [string]$SourceSkills = '',
    [Parameter(Mandatory, ParameterSetName = 'Git')]
    [ValidatePattern('^[0-9a-fA-F]{40}$')][string]$Revision,
    [switch]$UpdateCore,
    [switch]$Repair,
    [switch]$Yes,
    [ValidateSet('all', 'core', 'podcast', 'gaming', 'reaction', 'motion-graphics', 'animation-principles', 'generative-media', 'growth-youtube')]
    [string]$Pack = 'all',
    [string]$RepoUrl = 'https://github.com/MegaProfGPN/viral-clipper-skills.git'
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

function Get-MissingSkillFiles([string]$SourceDir, [string]$DestDir, [string]$Prefix = '') {
    $missing = New-Object System.Collections.Generic.List[string]
    foreach ($item in Get-ChildItem -LiteralPath $SourceDir -Force) {
        if (Test-IgnoredSkillEntry $item.Name) { continue }
        $rel = if ($Prefix) { "$Prefix/$($item.Name)" } else { $item.Name }
        $childDest = Join-Path $DestDir $item.Name
        if ($item.PSIsContainer) {
            foreach ($sub in (Get-MissingSkillFiles -SourceDir $item.FullName -DestDir $childDest -Prefix $rel)) {
                [void]$missing.Add($sub)
            }
        } elseif (-not (Test-Path -LiteralPath $childDest -PathType Leaf)) {
            [void]$missing.Add($rel)
        }
    }
    return $missing.ToArray()
}

function Repair-SkillTree([string]$SourceDir, [string]$DestDir) {
    $restored = 0
    New-Item -ItemType Directory -Path $DestDir -Force | Out-Null
    foreach ($item in Get-ChildItem -LiteralPath $SourceDir -Force) {
        if (Test-IgnoredSkillEntry $item.Name) { continue }
        $childDest = Join-Path $DestDir $item.Name
        if ($item.PSIsContainer) {
            $restored += Repair-SkillTree -SourceDir $item.FullName -DestDir $childDest
        } elseif (-not (Test-Path -LiteralPath $childDest -PathType Leaf)) {
            Copy-Item -LiteralPath $item.FullName -Destination $childDest -ErrorAction Stop
            $restored++
        }
    }
    return $restored
}

function Resolve-WorkspacePython([string]$WorkspaceRoot) {
    if ($env:CLIPPER_PYTHON) {
        return @{ Exe = $env:CLIPPER_PYTHON; PrefixArgs = @() }
    }
    $venvPy = Join-Path $WorkspaceRoot '.venv\Scripts\python.exe'
    if (Test-Path -LiteralPath $venvPy -PathType Leaf) {
        return @{ Exe = $venvPy; PrefixArgs = @() }
    }
    $pyCmd = Get-Command python -ErrorAction SilentlyContinue
    if ($pyCmd) {
        return @{ Exe = $pyCmd.Source; PrefixArgs = @() }
    }
    $pyLauncher = Get-Command py -ErrorAction SilentlyContinue
    if ($pyLauncher) {
        return @{ Exe = $pyLauncher.Source; PrefixArgs = @('-3') }
    }
    return $null
}

function Invoke-WorkspaceSync([string]$WorkspaceRoot, [string]$ToolPath) {
    $manualHint = "Run manually from '$WorkspaceRoot':`n  python .agents/tools/sync_skills.py`n  python .agents/tools/sync_skills.py --check"
    $pyInfo = Resolve-WorkspacePython -WorkspaceRoot $WorkspaceRoot
    if (-not $pyInfo) {
        Write-Warning "Python interpreter not found; skipped automatic workspace index sync. $manualHint"
        return
    }
    Push-Location -LiteralPath $WorkspaceRoot
    $prevEAP = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        $syncOut = & $pyInfo.Exe @($pyInfo.PrefixArgs + @($ToolPath)) 2>&1
        $syncRc = $LASTEXITCODE
        if ($syncRc -ne 0) {
            $detail = ($syncOut | Out-String).Trim()
            Write-Warning "Automatic workspace index regeneration failed (exit $syncRc): $detail`n$manualHint"
            return
        }
        $checkOut = & $pyInfo.Exe @($pyInfo.PrefixArgs + @($ToolPath, '--check')) 2>&1
        $checkRc = $LASTEXITCODE
        if ($checkRc -ne 0) {
            $detail = ($checkOut | Out-String).Trim()
            Write-Warning "Automatic workspace index check failed (exit $checkRc): $detail`n$manualHint"
            return
        }
        Write-Output (($checkOut | Out-String).Trim())
    } catch {
        Write-Warning "Automatic workspace index sync failed: $($_.Exception.Message)`n$manualHint"
    } finally {
        $ErrorActionPreference = $prevEAP
        $global:LASTEXITCODE = 0
        Pop-Location
    }
}

function Remove-ExclusiveTempDir([string]$DirPath, [string]$ExpectedFullPath) {
    $actual = Get-Item -LiteralPath $DirPath -Force -ErrorAction SilentlyContinue
    if ($actual -and
        ([IO.Path]::GetFullPath($actual.FullName) -eq [IO.Path]::GetFullPath($ExpectedFullPath)) -and
        -not ($actual.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        Remove-Item -LiteralPath $actual.FullName -Recurse -Force
    }
}

function Install-ClipperBundle([string]$Source) {
    $sourceRoot = (Get-Item -LiteralPath $Source).FullName
    $workspaceRoot = (Resolve-Path -LiteralPath $Workspace).ProviderPath
    $target = Join-Path $workspaceRoot '.agents/skills'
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
    $bundleRoot = Split-Path $sourceRoot -Parent
    $catalog = Join-Path $bundleRoot 'external-skills.json'
    $external = @()
    if (Test-Path -LiteralPath $catalog -PathType Leaf) {
        $entries = (Get-Content -LiteralPath $catalog -Encoding UTF8 -Raw | ConvertFrom-Json).skills
        if ($entries -isnot [PSCustomObject]) { throw "Invalid external catalog: $catalog" }
        $external = @($entries.PSObject.Properties.Name)
    }
    $skills = @(Get-ChildItem -LiteralPath $sourceRoot -Directory | Where-Object {
        if ($_.Name -in $external) { return $false }
        Test-Path -LiteralPath (Join-Path $_.FullName 'SKILL.md') -PathType Leaf
    })
    if ($Pack -ne 'all') {
        $packsManifestPath = Join-Path (Split-Path $sourceRoot -Parent) 'packs/packs.json'
        if (-not (Test-Path -LiteralPath $packsManifestPath -PathType Leaf)) {
            throw "Pack manifest not found at $packsManifestPath. Use -Pack all or the complete bundle."
        }
        $packsManifest = Get-Content -LiteralPath $packsManifestPath -Encoding UTF8 -Raw | ConvertFrom-Json
        $packInfo = $packsManifest.packs.$Pack
        if (-not $packInfo) {
            throw "Unknown pack '$Pack' in packs/packs.json."
        }
        $allowedNames = @($packInfo.install_skills)
        $available = @($skills | ForEach-Object { $_.Name })
        $missingNames = @($allowedNames | Where-Object { $_ -notin $available })
        if ($missingNames.Count -or -not $allowedNames.Count) {
            throw "Incomplete source for pack '$Pack'. Missing or excluded: $($missingNames -join ', ')"
        }
        $skills = @($skills | Where-Object { $_.Name -in $allowedNames })
        Write-Output "Pack filter '$Pack': installing $($skills.Count) skill(s) (includes core launcher/suite/ffmpeg-skill + companions)."
    }
    New-Item -ItemType Directory -Force -Path $target | Out-Null
    $backup = Join-Path (Split-Path $target -Parent) ('clipper-backups/' + [guid]::NewGuid().ToString('N'))
    $installed = 0
    $repairedSkills = 0
    $repairedFiles = 0
    $incomplete = New-Object System.Collections.Generic.List[object]

    foreach ($skill in $skills) {
        $destination = Join-Path $target $skill.Name
        if (Test-Path -LiteralPath $destination) {
            if ((Resolve-Path -LiteralPath $destination).ProviderPath -eq $skill.FullName) { continue }
            if (-not $UpdateCore -or $skill.Name -notin @('clipper','viral-video-clipper-suite')) {
                $missing = @(Get-MissingSkillFiles -SourceDir $skill.FullName -DestDir $destination)
                if ($missing.Count -gt 0) {
                    if ($Repair) {
                        $restoredCount = Repair-SkillTree -SourceDir $skill.FullName -DestDir $destination
                        if ($restoredCount -gt 0) {
                            $repairedSkills++
                            $repairedFiles += $restoredCount
                            Write-Output "Repaired $($skill.Name): restored $restoredCount missing file(s)"
                        }
                    } else {
                        [void]$incomplete.Add([PSCustomObject]@{ Name = $skill.Name; Missing = $missing })
                    }
                } else {
                    Write-Verbose "Preserving $destination"
                }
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
            throw "Installation incomplete. Check $file in $target (re-run with -Repair to restore missing files)"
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
    if ($repairedSkills -gt 0) {
        Write-Output "Repaired $repairedSkills skill(s) ($repairedFiles missing file(s) restored) in $target"
    }
    if ($incomplete.Count -gt 0) {
        foreach ($entry in $incomplete) {
            $preview = ($entry.Missing | Select-Object -First 5) -join ', '
            if ($entry.Missing.Count -gt 5) { $preview += ', ...' }
            Write-Output "Incomplete installation: skill '$($entry.Name)' is missing $($entry.Missing.Count) file(s) ($preview). Re-run with -Repair to restore missing files without overwriting local edits or .env."
        }
    }
    Invoke-WorkspaceSync -WorkspaceRoot $workspaceRoot -ToolPath $tool
}

if ($PSCmdlet.ParameterSetName -eq 'Local') {
    $explicitSource = [bool]$SourceSkills
    if (-not $explicitSource) {
        $scriptDir = if ($PSScriptRoot) { $PSScriptRoot } else { Split-Path -Parent $MyInvocation.MyCommand.Path }
        $SourceSkills = Join-Path $scriptDir '..\..'
    }
    $resolvedSource = if (Test-Path -LiteralPath $SourceSkills -PathType Container) { (Get-Item -LiteralPath $SourceSkills).FullName } else { '' }
    $localTool = if ($resolvedSource) { Join-Path (Split-Path $resolvedSource -Parent) 'tools/sync_skills.py' } else { '' }
    $localMaster = if ($resolvedSource) { Join-Path $resolvedSource 'viral-video-clipper-suite/SKILL.md' } else { '' }
    if (-not $explicitSource -and (-not $localTool -or -not (Test-Path -LiteralPath $localTool -PathType Leaf) -or -not (Test-Path -LiteralPath $localMaster -PathType Leaf))) {
        Write-Output "Complete bundle not found next to install.ps1 (standalone /clipper launcher detected)."
        if (-not $Yes) {
            $reply = Read-Host "Clone branch 'main' from $RepoUrl into a temporary folder and install into '$Workspace'? [y/N]"
            if ($reply -notmatch '^(y|yes)$') {
                throw 'Installation aborted by user.'
            }
        }
        $tempRoot = [IO.Path]::GetFullPath([IO.Path]::GetTempPath())
        $name = 'clipper-main-' + [Guid]::NewGuid().ToString('N')
        $expectedPath = Join-Path $tempRoot $name
        $checkout = New-Item -ItemType Directory -Path $expectedPath -ErrorAction Stop
        try {
            & git clone --quiet --depth 1 --branch main --single-branch $RepoUrl $checkout.FullName
            if ($LASTEXITCODE -ne 0) { throw "Cannot clone branch 'main' from $RepoUrl" }
            $clonedSha = (& git -C $checkout.FullName rev-parse HEAD).Trim()
            if ($LASTEXITCODE -ne 0 -or -not $clonedSha) { throw 'Cannot determine cloned commit SHA' }
            Write-Output "Cloned main SHA: $clonedSha"
            $cloneInstaller = Join-Path $checkout.FullName 'skills/clipper/scripts/install.ps1'
            if (-not (Test-Path -LiteralPath $cloneInstaller -PathType Leaf)) {
                throw 'Cloned repository is missing skills/clipper/scripts/install.ps1'
            }
            $forwardArgs = @{ Workspace = $Workspace }
            if ($UpdateCore) { $forwardArgs['UpdateCore'] = $true }
            if ($Repair) { $forwardArgs['Repair'] = $true }
            if ($Pack -ne 'all') { $forwardArgs['Pack'] = $Pack }
            $global:LASTEXITCODE = 0
            & $cloneInstaller @forwardArgs
            if (-not $?) {
                $childCode = if ($LASTEXITCODE -ne 0) { $LASTEXITCODE } else { 1 }
                throw "Bundle installer exited with code $childCode"
            }
        } finally {
            Remove-ExclusiveTempDir -DirPath $checkout.FullName -ExpectedFullPath $expectedPath
        }
        return
    }
    Install-ClipperBundle $SourceSkills
    return
}

# Create exclusively. Never reuse or clean a path supplied by the user.
$tempRoot = [IO.Path]::GetFullPath([IO.Path]::GetTempPath())
$name = 'clipper-' + [Guid]::NewGuid().ToString('N')
$expectedPath = Join-Path $tempRoot $name
$checkout = New-Item -ItemType Directory -Path $expectedPath -ErrorAction Stop
try {
    & git -C $checkout.FullName init --quiet
    if ($LASTEXITCODE -ne 0) { throw 'git init failed' }
    & git -C $checkout.FullName fetch --quiet --depth 1 $RepoUrl $Revision
    if ($LASTEXITCODE -ne 0) { throw 'Cannot fetch the requested commit' }
    & git -C $checkout.FullName checkout --quiet --detach $Revision
    if ($LASTEXITCODE -ne 0) { throw 'Cannot check out the requested commit' }
    Install-ClipperBundle (Join-Path $checkout.FullName 'skills')
} finally {
    Remove-ExclusiveTempDir -DirPath $checkout.FullName -ExpectedFullPath $expectedPath
}
