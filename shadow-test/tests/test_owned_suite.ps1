. "$PSScriptRoot/../scripts/Invoke-OwnedSuite.ps1"
$ErrorActionPreference = 'Stop'
$fixture = @{
    RunId='probe'
    Ledger=@{'container:fixture'='probe'; 'volume:fixture'='probe'}
    Ready={0}
    Suite={Invoke-NativeStatus -Command python -Arguments @('-B', '-c', 'raise SystemExit(0)')}
    Cleanup={0}
    VerifyAbsent={$true}
    TimeoutSeconds=1
}
function Assert-Outcome($Name, $Code) {
    $result = Invoke-OwnedSuite @fixture
    if ($result.Status -ne $Name -or $result.ExitCode -ne $Code) { throw "Unexpected result $result" }
    Write-Output "$Name exit $Code"
}
Assert-Outcome PASS 0
$fixture.Suite = {Invoke-NativeStatus -Command python -Arguments @('-B', '-c', 'raise SystemExit(7)')}
Assert-Outcome FAIL_TESTS 7
$fixture.Cleanup = {1}
Assert-Outcome FAIL_TESTS 7
$fixture.Suite = {0}
Assert-Outcome FAIL_CLEANUP 1
$fixture.Cleanup = {0}
$fixture.VerifyAbsent = {$false}
Assert-Outcome FAIL_CLEANUP 1
$fixture.Ready = {1}
Assert-Outcome BLOCKED_READINESS 1
$fixture.Ledger = @{'volume:foreign'='other'}
Assert-Outcome CLEANUP_NOT_VERIFIED 1
