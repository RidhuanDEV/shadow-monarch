# Installs all Shadow Army skills (auto-discovered */SKILL.md) across Antigravity, Gemini CLI,
# Claude Code, and Codex, and syncs GLOBAL.md between markers in CLAUDE.md, AGENTS.md, and GEMINI.md.
#
# The sync is ADDITIVE. It never deletes anything and never overwrites a file it cannot restore:
#   * a skill or file that is missing at the destination is added;
#   * a file that differs is updated only when the checkout copy is newer, and the previous copy is first
#     saved under <profile>\.skill-sync-backups\<timestamp>\;
#   * a file that is newer than the checkout copy (you edited it) is kept as it is;
#   * files that exist only at the destination are left alone;
#   * a destination that is a junction or symlink is never written through.
#
# Run with: powershell -ExecutionPolicy Bypass -File .\install.ps1 [-DryRun]
#   SHADOW_PROFILE_ROOT=<absolute dir>  place every target under that dedicated directory (for rehearsals/tests)
param(
    [switch]$DryRun
)
$ErrorActionPreference = 'Stop'

$Source    = Join-Path $PSScriptRoot 'shadow-monarch'
$Begin     = '<!-- BEGIN shadow-monarch -->'
$End       = '<!-- END shadow-monarch -->'
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)

if (-not (Test-Path (Join-Path $Source 'SKILL.md'))) {
    throw "SKILL.md not found in $Source. Run this script from the repo root."
}

function Test-DriveRoot([string]$Path) {
    $Full = [System.IO.Path]::GetFullPath($Path)
    return ($Full.TrimEnd('\', '/') -eq [System.IO.Path]::GetPathRoot($Full).TrimEnd('\', '/'))
}

if ($env:SHADOW_PROFILE_ROOT) {
    $ProfileDir = Get-Item -LiteralPath $env:SHADOW_PROFILE_ROOT -Force
    if (-not [System.IO.Path]::IsPathRooted($env:SHADOW_PROFILE_ROOT) -or -not $ProfileDir.PSIsContainer -or
        ($ProfileDir.Attributes -band [System.IO.FileAttributes]::ReparsePoint)) {
        throw 'SHADOW_PROFILE_ROOT must be an existing absolute directory.'
    }
    $BaseDir   = $ProfileDir.FullName
    $ClaudeDir = Join-Path $BaseDir '.claude'
    $CodexDir  = Join-Path $BaseDir '.codex'
} else {
    $BaseDir   = $HOME
    $ClaudeDir = if ($env:CLAUDE_CONFIG_DIR) { $env:CLAUDE_CONFIG_DIR } else { Join-Path $BaseDir '.claude' }
    $CodexDir  = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $BaseDir '.codex' }
}
if ([string]::IsNullOrWhiteSpace($BaseDir) -or (Test-DriveRoot $BaseDir)) {
    throw "Refusing to install into a drive root or an empty location ($BaseDir). Use a dedicated profile directory."
}
$GeminiDir = Join-Path $BaseDir '.gemini'
$ClaudeMd  = Join-Path $ClaudeDir 'CLAUDE.md'

$SkillFolders = @(
    Get-ChildItem -LiteralPath $PSScriptRoot -Directory | Where-Object {
        Test-Path -LiteralPath (Join-Path $_.FullName 'SKILL.md') -PathType Leaf
    } | Sort-Object Name | ForEach-Object { $_.Name }
)

if ($SkillFolders.Count -eq 0) {
    throw "No skill directories containing SKILL.md found under $PSScriptRoot."
}

$TargetRoots = @(
    (Join-Path $GeminiDir 'config\skills'),
    (Join-Path $GeminiDir 'skills'),
    (Join-Path $ClaudeDir 'skills'),
    (Join-Path $BaseDir '.agents\skills'),
    (Join-Path $CodexDir 'skills')
)
foreach ($Root in $TargetRoots) {
    if (-not [System.IO.Path]::IsPathRooted($Root) -or (Test-DriveRoot $Root)) {
        throw "Refusing to use this as a skill root: $Root"
    }
}

$Stamp      = Get-Date -Format 'yyyyMMddHHmmss'
$BackupBase = Join-Path (Join-Path $BaseDir '.skill-sync-backups') $Stamp
$Counts     = @{ Added = 0; Updated = 0; Same = 0; Kept = 0; Linked = 0 }

function Test-IsLink([string]$Path) {
    $Item = Get-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue
    return ($null -ne $Item -and ($Item.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0)
}

# True when the folder or any existing directory between it and the file's parent is a junction or symlink.
function Test-PathHasLink([string]$Folder, [string]$RelativeDir) {
    if (Test-IsLink $Folder) { return $true }
    $Current = $Folder
    foreach ($Part in ($RelativeDir -split '[\\/]')) {
        if ([string]::IsNullOrEmpty($Part) -or $Part -eq '.') { continue }
        $Current = Join-Path $Current $Part
        if (Test-IsLink $Current) { return $true }
    }
    return $false
}

# Not Get-FileHash: when PowerShell 7 starts Windows PowerShell 5.1, the inherited PSModulePath can hide that cmdlet.
function Get-Sha256([string]$Path) {
    $Algorithm = [System.Security.Cryptography.SHA256]::Create()
    $Stream = [System.IO.File]::OpenRead($Path)
    try {
        return [System.BitConverter]::ToString($Algorithm.ComputeHash($Stream)).Replace('-', '')
    } finally {
        $Stream.Dispose()
        $Algorithm.Dispose()
    }
}

function Test-SameContent([System.IO.FileInfo]$A, [System.IO.FileInfo]$B) {
    if ($A.Length -ne $B.Length) { return $false }
    return ((Get-Sha256 $A.FullName) -eq (Get-Sha256 $B.FullName))
}

function Merge-File([System.IO.FileInfo]$SrcFile, [string]$DstPath, [string]$Label, [string]$BackupDir) {
    $Dst = Get-Item -LiteralPath $DstPath -Force -ErrorAction SilentlyContinue
    if ($null -eq $Dst) {
        $Counts.Added++
        if ($DryRun) { return }
        $Parent = Split-Path -Parent $DstPath
        if (-not (Test-Path -LiteralPath $Parent)) { New-Item -ItemType Directory -Force -Path $Parent | Out-Null }
        [System.IO.File]::Copy($SrcFile.FullName, $DstPath, $false)   # $false: never overwrite
        return
    }
    if (($Dst.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) { $Counts.Linked++; return }
    if (Test-SameContent $SrcFile $Dst) { $Counts.Same++; return }
    if ($SrcFile.LastWriteTimeUtc -gt $Dst.LastWriteTimeUtc) {
        $Counts.Updated++
        if ($DryRun) { Write-Host "  would update  $Label (previous copy would be backed up)"; return }
        $BackupPath = Join-Path $BackupDir $Label
        $BackupParent = Split-Path -Parent $BackupPath
        if (-not (Test-Path -LiteralPath $BackupParent)) { New-Item -ItemType Directory -Force -Path $BackupParent | Out-Null }
        [System.IO.File]::Copy($Dst.FullName, $BackupPath, $false)
        if (-not (Test-Path -LiteralPath $BackupPath -PathType Leaf)) { throw "Backup of $($Dst.FullName) failed; not overwriting." }
        [System.IO.File]::Copy($SrcFile.FullName, $Dst.FullName, $true)   # only after the backup exists
        return
    }
    # Destination is as new as the checkout copy or newer, and differs: you edited it. Keep it.
    $Counts.Kept++
    Write-Host "  kept          $Label (installed copy is newer or edited)"
}

function Merge-Skill([string]$Name, [string]$Root) {
    if ([string]::IsNullOrWhiteSpace($Name) -or $Name -match '[\\/]' -or $Name -eq '.' -or $Name -eq '..') {
        throw "Unsafe skill folder name: $Name"
    }
    $SrcPath = Join-Path $PSScriptRoot $Name
    $DstPath = Join-Path $Root $Name
    $BackupDir = Join-Path $BackupBase ((Split-Path -Leaf (Split-Path -Parent $Root)) + '-' + (Split-Path -Leaf $Root) + '\' + $Name)
    if (Test-IsLink $DstPath) {
        $Counts.Linked++
        Write-Host "  linked        $Name (a live link already points here; left untouched)"
        return
    }
    $SrcFull = (Get-Item -LiteralPath $SrcPath).FullName.TrimEnd('\') + '\'
    $Files = @(Get-ChildItem -LiteralPath $SrcPath -Recurse -File -Force | Where-Object { $_.FullName -notmatch '\\__pycache__\\' })
    foreach ($File in $Files) {
        $Relative = $File.FullName.Substring($SrcFull.Length)
        if ((Test-Path -LiteralPath $DstPath) -and (Test-PathHasLink $DstPath (Split-Path -Parent $Relative))) {
            $Counts.Linked++
            continue
        }
        Merge-File $File (Join-Path $DstPath $Relative) "$Name\$Relative" $BackupDir
    }
}

foreach ($Root in $TargetRoots) {
    if (-not $DryRun) { New-Item -ItemType Directory -Force -Path $Root | Out-Null }
    Write-Host "Syncing Shadow Army skills to: $Root"
    foreach ($Folder in $SkillFolders) {
        Merge-Skill $Folder $Root
    }
}
Write-Host "Skill files: $($Counts.Added) added, $($Counts.Updated) updated, $($Counts.Same) unchanged, $($Counts.Kept) kept (yours/newer), $($Counts.Linked) left alone (links)."
if ($Counts.Updated -gt 0 -and -not $DryRun) {
    Write-Host "Previous copies of updated files are saved under: $BackupBase"
}

$global = [System.IO.File]::ReadAllText((Join-Path $Source 'GLOBAL.md'), $Utf8NoBom).TrimEnd()
$block  = "$Begin`n$global`n$End"

$GlobalInstructionFiles = @(
    $ClaudeMd,
    (Join-Path $CodexDir 'AGENTS.md'),
    (Join-Path $GeminiDir 'GEMINI.md')
)

foreach ($InstructionFile in $GlobalInstructionFiles) {
    $pattern = [regex]::Escape($Begin) + '[\s\S]*?' + [regex]::Escape($End)
    if ($DryRun) {
        if (Test-Path -LiteralPath $InstructionFile) {
            $current = [System.IO.File]::ReadAllText($InstructionFile, $Utf8NoBom)
            if ($current -match $pattern) { Write-Host "Would update shadow-monarch block in $InstructionFile" }
            else { Write-Host "Would append shadow-monarch block to $InstructionFile" }
        } else {
            Write-Host "Would create $InstructionFile"
        }
        continue
    }
    $ParentDir = Split-Path -Parent $InstructionFile
    if (-not (Test-Path $ParentDir)) {
        New-Item -ItemType Directory -Force -Path $ParentDir | Out-Null
    }
    if (Test-Path $InstructionFile) {
        $current = [System.IO.File]::ReadAllText($InstructionFile, $Utf8NoBom)
        $hasBlock = $current -match $pattern
        if ($hasBlock) {
            $updated = [regex]::Replace($current, $pattern, [System.Text.RegularExpressions.MatchEvaluator]{ param($m) $block })
        } else {
            $updated = $current.TrimEnd() + "`n`n" + $block + "`n"
        }
        if ($updated -ceq $current) {
            Write-Host "shadow-monarch block already current in $InstructionFile"
            continue
        }
        $stamp = Get-Date -Format 'yyyyMMddHHmmss'
        Copy-Item $InstructionFile "$InstructionFile.bak.$stamp"
        [System.IO.File]::WriteAllText($InstructionFile, $updated, $Utf8NoBom)
        if ($hasBlock) {
            Write-Host "Updated shadow-monarch block in $InstructionFile (backup saved; text outside the markers is untouched)"
        } else {
            Write-Host "Appended shadow-monarch block to $InstructionFile (backup saved)"
        }
    } else {
        [System.IO.File]::WriteAllText($InstructionFile, $block + "`n", $Utf8NoBom)
        Write-Host "Created $InstructionFile"
    }
}

$McpDir = Join-Path $PSScriptRoot 'mcp-servers'
if (Test-Path $McpDir) {
    $McpServers = @(Get-ChildItem -LiteralPath $McpDir -Directory -Filter 'shadow-*-mcp' | Where-Object { Test-Path (Join-Path $_.FullName 'index.mjs') })
    Write-Host "Verified $($McpServers.Count) local Shadow MCP servers under ${McpDir}: $(($McpServers.Name) -join ', ')"
}

if ($DryRun) {
    Write-Host "Dry run: nothing was changed. $($SkillFolders.Count) Shadow Army skills would be synced."
} else {
    Write-Host "Done. All $($SkillFolders.Count) Shadow Army skills and global instruction files (CLAUDE.md, AGENTS.md, GEMINI.md) are synced (additive; nothing was deleted) across Antigravity, Gemini CLI, Claude Code, and Codex."
}
