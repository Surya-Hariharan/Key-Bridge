param([switch]$Bootstrap)

$root = Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')
$runner = Join-Path $root 'scripts\migrate_database.py'
$arguments = @($runner)
if ($Bootstrap) { $arguments += '--bootstrap' }
Push-Location -LiteralPath $root
try {
    & python @arguments
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
