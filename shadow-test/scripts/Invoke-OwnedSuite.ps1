function Invoke-NativeStatus {
    param([Parameter(Mandatory)][string]$Command, [string[]]$Arguments)
    $program = Get-Command $Command -CommandType Application -ErrorAction Stop | Select-Object -First 1
    & $program.Source @Arguments | Out-Host
    $code = $LASTEXITCODE
    if ($null -eq $code) { throw 'Missing native exit code' }
    return $code
}

function Invoke-OwnedSuite {
    param(
        [Parameter(Mandatory)][string]$RunId,
        [Parameter(Mandatory)][hashtable]$Ledger,
        [Parameter(Mandatory)][scriptblock]$Ready,
        [Parameter(Mandatory)][scriptblock]$Suite,
        [Parameter(Mandatory)][scriptblock]$Cleanup,
        [Parameter(Mandatory)][scriptblock]$VerifyAbsent,
        [ValidateRange(1, 300)][int]$TimeoutSeconds = 30
    )
    $ErrorActionPreference = 'Stop'
    $PSNativeCommandUseErrorActionPreference = $false
    $outcome = 'BLOCKED_READINESS'
    $suiteExit = $null
    $resources = @()
    $owned = $Ledger.Count -gt 0 -and -not [string]::IsNullOrWhiteSpace($RunId)
    foreach ($id in $Ledger.Keys) {
        if ([string]::IsNullOrWhiteSpace($id) -or $Ledger[$id] -cne $RunId) { $owned = $false }
    }
    if (-not $owned) {
        return [pscustomobject]@{Status='CLEANUP_NOT_VERIFIED'; ExitCode=1; Resources=@(); RunId=$RunId}
    }
    $timer = [Diagnostics.Stopwatch]::StartNew()
    try {
        while ($timer.Elapsed.TotalSeconds -lt $TimeoutSeconds) {
            $readyExit = & $Ready
            if ($readyExit -is [int] -and $readyExit -eq 0 -and $timer.Elapsed.TotalSeconds -lt $TimeoutSeconds) {
                $outcome = 'FAIL_TESTS'
                $suiteExit = & $Suite
                if ($suiteExit -is [int] -and $suiteExit -eq 0) { $outcome = 'PASS' }
                break
            }
            Start-Sleep -Milliseconds 100
        }
    } catch {
        $suiteExit = $null
    } finally {
        foreach ($id in $Ledger.Keys) {
            $status = 'FAIL_CLEANUP'
            try {
                $cleanupExit = & $Cleanup $id $RunId
                $absent = & $VerifyAbsent $id $RunId
                if ($cleanupExit -is [int] -and $cleanupExit -eq 0 -and $absent -is [bool] -and $absent) {
                    $status = 'PASS'
                }
            } catch { $status = 'FAIL_CLEANUP' }
            $resources += [pscustomobject]@{Id=$id; Status=$status}
            if ($status -ne 'PASS' -and $outcome -eq 'PASS') { $outcome = 'FAIL_CLEANUP' }
        }
    }
    $code = if ($outcome -eq 'PASS') { 0 } elseif ($suiteExit -is [int] -and $suiteExit -ne 0) { $suiteExit } else { 1 }
    [pscustomobject]@{Status=$outcome; ExitCode=$code; SuiteExit=$suiteExit; Resources=$resources; RunId=$RunId}
}
