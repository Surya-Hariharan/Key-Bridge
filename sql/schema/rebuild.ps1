# ================================================
# KeyBridge Database Rebuild Script (PowerShell)
# ================================================
# Rebuilds the KeyBridge PostgreSQL database
# ================================================

param(
    [string]$PostgresUser = "postgres",
    [string]$PostgresPassword = "",
    [string]$PostgresHost = "localhost",
    [int]$PostgresPort = 5432
)

Write-Host "================================================" -ForegroundColor Cyan
Write-Host "KeyBridge Database Rebuild" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# Set PostgreSQL password if provided
if ($PostgresPassword) {
    $env:PGPASSWORD = $PostgresPassword
}

# Get script directory
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

# PostgreSQL executable path (try common locations)
$PsqlPaths = @(
    "C:\Program Files\PostgreSQL\15\bin\psql.exe",
    "C:\Program Files\PostgreSQL\14\bin\psql.exe",
    "C:\Program Files\PostgreSQL\13\bin\psql.exe",
    "C:\Program Files\PostgreSQL\12\bin\psql.exe",
    "psql"  # Try PATH
)

$Psql = $null
foreach ($Path in $PsqlPaths) {
    if (Test-Path $Path -ErrorAction SilentlyContinue) {
        $Psql = $Path
        break
    }
    if ($Path -eq "psql") {
        try {
            $null = Get-Command psql -ErrorAction Stop
            $Psql = "psql"
            break
        } catch {}
    }
}

if (-not $Psql) {
    Write-Host "ERROR: PostgreSQL psql executable not found!" -ForegroundColor Red
    Write-Host "Please install PostgreSQL or specify the correct path." -ForegroundColor Red
    exit 1
}

Write-Host "Using psql: $Psql" -ForegroundColor Green
Write-Host ""

# Confirm rebuild
Write-Host "WARNING: This will DROP and RECREATE the 'keybridge' database!" -ForegroundColor Yellow
Write-Host "All existing data will be PERMANENTLY DELETED!" -ForegroundColor Yellow
Write-Host ""
$Confirm = Read-Host "Are you sure you want to continue? (yes/no)"

if ($Confirm -ne "yes") {
    Write-Host "Rebuild cancelled." -ForegroundColor Yellow
    exit 0
}

Write-Host ""
Write-Host "Starting database rebuild..." -ForegroundColor Cyan
Write-Host ""

# SQL files in execution order
$SqlFiles = @(
    "01_initialize_database.sql",
    "02_create_core_tables.sql",
    "03_create_session_tables.sql",
    "04_create_audit_tables.sql",
    "05_create_indexes.sql",
    "06_create_functions.sql",
    "07_create_triggers.sql",
    "08_create_views.sql",
    "09_insert_seed_data.sql"
)

$TotalFiles = $SqlFiles.Count
$CurrentFile = 0
$SuccessCount = 0
$FailCount = 0

foreach ($SqlFile in $SqlFiles) {
    $CurrentFile++
    $FilePath = Join-Path $ScriptDir $SqlFile
    
    if (-not (Test-Path $FilePath)) {
        Write-Host "[$CurrentFile/$TotalFiles] ERROR: File not found: $SqlFile" -ForegroundColor Red
        $FailCount++
        continue
    }
    
    Write-Host "[$CurrentFile/$TotalFiles] Executing: $SqlFile" -ForegroundColor Cyan
    
    # Execute SQL file
    $DbName = if ($CurrentFile -eq 1) { "postgres" } else { "keybridge" }
    
    try {
        $Result = & $Psql -U $PostgresUser -h $PostgresHost -p $PostgresPort -d $DbName -f $FilePath 2>&1
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host "  [OK] Success" -ForegroundColor Green
            $SuccessCount++
        } else {
            Write-Host "  [ERROR] Failed (Exit code: $LASTEXITCODE)" -ForegroundColor Red
            Write-Host "  Error: $Result" -ForegroundColor Red
            $FailCount++
        }
    } catch {
        Write-Host "  [ERROR] Failed: $($_.Exception.Message)" -ForegroundColor Red
        $FailCount++
    }
    
    Write-Host ""
}

# Summary
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "Rebuild Summary" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "Total files: $TotalFiles" -ForegroundColor White
Write-Host "Successful: $SuccessCount" -ForegroundColor Green
Write-Host "Failed: $FailCount" -ForegroundColor $(if ($FailCount -gt 0) { "Red" } else { "Green" })
Write-Host "================================================" -ForegroundColor Cyan

if ($FailCount -eq 0) {
    Write-Host ""
    Write-Host "Database rebuild completed successfully!" -ForegroundColor Green
    Write-Host ""
    Write-Host "Next steps:" -ForegroundColor Cyan
    Write-Host "  1. Update application config (backend/app/config/settings.py)" -ForegroundColor White
    Write-Host "  2. Change default admin password via application" -ForegroundColor White
    Write-Host "  3. Test database connection: psql -U $PostgresUser -d keybridge" -ForegroundColor White
    Write-Host ""
    
    # Optional: Show database info
    $ShowInfo = Read-Host "Show database information? (yes/no)"
    if ($ShowInfo -eq "yes") {
        Write-Host ""
        Write-Host "Database Information:" -ForegroundColor Cyan
        & $Psql -U $PostgresUser -h $PostgresHost -p $PostgresPort -d keybridge -c "\dt"
        Write-Host ""
        & $Psql -U $PostgresUser -h $PostgresHost -p $PostgresPort -d keybridge -c "SELECT tablename, n_live_tup AS rows FROM pg_stat_user_tables ORDER BY tablename;"
    }
    
    exit 0
} else {
    Write-Host ""
    Write-Host "Database rebuild completed with errors!" -ForegroundColor Red
    Write-Host "Please check the error messages above." -ForegroundColor Red
    Write-Host ""
    exit 1
}
