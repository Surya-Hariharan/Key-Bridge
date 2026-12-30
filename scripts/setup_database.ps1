param([switch]$Bootstrap)

& (Join-Path $PSScriptRoot 'setup-database.ps1') -Bootstrap:$Bootstrap
exit $LASTEXITCODE
