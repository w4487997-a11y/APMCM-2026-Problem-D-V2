#requires -Version 5.1
[CmdletBinding()]
param(
    [string]$RepoRoot = (Join-Path $PSScriptRoot '..\..\..'),
    [string]$PythonExe = 'python'
)

$ErrorActionPreference = 'Stop'
if (Test-Path Variable:PSNativeCommandUseErrorActionPreference) {
    $PSNativeCommandUseErrorActionPreference = $false
}
$expectedHead = 'a08a295b9b969f60039b3869b0cf8fd7bd913180'
$expectedPython = '3.10.11'
$windows = [Environment]::OSVersion.Platform -eq [PlatformID]::Win32NT
$system = [Environment]::OSVersion.Platform.ToString()
if ($windows) { $system = 'Windows' }
$observed = [ordered]@{
    system = $system
    platform = [Environment]::OSVersion.VersionString
    python = $null
    git = $null
    head = $null
}

try {
    $root = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($RepoRoot)
    $output = [IO.Path]::GetFullPath((Join-Path ([IO.Path]::GetTempPath()) ('v22-windows-replay-' + [Guid]::NewGuid().ToString('N'))))
    $separators = [char[]]@([IO.Path]::DirectorySeparatorChar, [IO.Path]::AltDirectorySeparatorChar)
    $rootPrefix = $root.TrimEnd($separators) + [IO.Path]::DirectorySeparatorChar
    if ($output.Equals($root, [StringComparison]::OrdinalIgnoreCase) -or
        $output.StartsWith($rootPrefix, [StringComparison]::OrdinalIgnoreCase)) {
        throw 'The report directory must be outside the repository. Check TEMP.'
    }
} catch {
    Write-Host "BLOCKED: $($_.Exception.Message)"
    exit 2
}

$jsonPath = Join-Path $output 'windows_replay_result.json'
$markdownPath = Join-Path $output 'windows_replay_report.md'

function Write-BlockedReports([string]$Reason) {
    $null = [IO.Directory]::CreateDirectory($output)
    $utf8 = [Text.UTF8Encoding]::new($false)
    $report = [ordered]@{
        status = 'BLOCKED'
        expected_head = $expectedHead
        reason = $Reason
        environment = $observed
        verified_assets = @()
        tables = @()
    }
    if (-not (Test-Path -LiteralPath $jsonPath)) {
        [IO.File]::WriteAllText($jsonPath, ($report | ConvertTo-Json -Depth 6) + [Environment]::NewLine, $utf8)
    }
    if (-not (Test-Path -LiteralPath $markdownPath)) {
        $lines = @(
            '# V2.2 Windows prediction replay'
            ''
            '**BLOCKED**'
            ''
            $Reason
            ''
            "- Expected HEAD: $expectedHead"
            "- Observed HEAD: $($observed.head)"
            "- System: $($observed.platform)"
            "- Python: $($observed.python)"
            "- Git: $($observed.git)"
            ''
        )
        [IO.File]::WriteAllLines($markdownPath, [string[]]$lines, $utf8)
    }
}

try {
    if (-not $windows) { throw 'Windows is required.' }
    $gitExe = (Get-Command git -CommandType Application | Select-Object -First 1).Source
    $observed.git = (& $gitExe --version | Out-String).Trim()
    if ($LASTEXITCODE -ne 0) { throw 'git --version failed.' }
    $observed.head = (& $gitExe --no-optional-locks -C $root rev-parse HEAD | Out-String).Trim()
    if ($LASTEXITCODE -ne 0) { throw "Cannot read Git HEAD at $root." }
    if ($observed.head -cne $expectedHead) {
        throw "Wrong HEAD: $($observed.head); expected $expectedHead."
    }

    $python = (Get-Command $PythonExe -CommandType Application | Select-Object -First 1).Source
    $observed.python = (& $python -B -c 'import platform; print(platform.python_version())' | Out-String).Trim()
    if ($LASTEXITCODE -ne 0) { throw 'Could not identify the Python interpreter.' }
    if ($observed.python -cne $expectedPython) {
        throw "Python $expectedPython required; found $($observed.python)."
    }

    # The verifier checks the archived package versions and the frozen asset hashes before inference.
    $verifier = Join-Path $PSScriptRoot 'verify_frozen_predictions.py'
    & $python -B $verifier --repo-root $root --output-dir $output
    $code = $LASTEXITCODE
    if ($code -notin @(0, 1, 2) -or -not (Test-Path -LiteralPath $jsonPath) -or
        -not (Test-Path -LiteralPath $markdownPath)) {
        throw "Python verifier did not finish with both reports (exit $code)."
    }
} catch {
    $reason = $_.Exception.Message
    Write-Host "BLOCKED: $reason"
    $code = 2
    try {
        Write-BlockedReports $reason
    } catch {
        Write-Host "Could not save the BLOCKED reports: $($_.Exception.Message)"
    }
}

$statuses = @('PASS', 'FAIL', 'BLOCKED')
Write-Host "Final status: $($statuses[$code])"
if (Test-Path -LiteralPath $jsonPath) { Write-Host "JSON: $jsonPath" }
if (Test-Path -LiteralPath $markdownPath) { Write-Host "Markdown: $markdownPath" }
exit $code
