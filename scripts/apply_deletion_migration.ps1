# Apply Session Deletion Enhancements Migration
# This script applies the database schema for bulk session deletion with audit trails

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Session Deletion Enhancements Migration" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Database connection parameters from prod.env
$envFile = ".\config\prod.env"

if (-not (Test-Path $envFile)) {
    Write-Host "Error: config/prod.env not found!" -ForegroundColor Red
    Write-Host "Please ensure you're in the project root directory." -ForegroundColor Yellow
    exit 1
}

# Read environment variables
Get-Content $envFile | ForEach-Object {
    if ($_ -match '^\s*([^#][^=]+?)\s*=\s*(.+?)\s*$') {
        $name = $matches[1]
        $value = $matches[2] -replace '^["'']|["'']$'
        Set-Variable -Name $name -Value $value -Scope Script
    }
}

# Construct connection string
$DB_HOST = if ($env:DB_HOST) { $env:DB_HOST } else { "localhost" }
$DB_PORT = if ($env:DB_PORT) { $env:DB_PORT } else { "5432" }
$DB_NAME = if ($env:DB_NAME) { $env:DB_NAME } else { "key_bridge_db" }
$DB_USER = if ($env:DB_USER) { $env:DB_USER } else { "postgres" }

Write-Host "Database Connection Info:" -ForegroundColor Yellow
Write-Host "  Host: $DB_HOST" -ForegroundColor Gray
Write-Host "  Port: $DB_PORT" -ForegroundColor Gray
Write-Host "  Database: $DB_NAME" -ForegroundColor Gray
Write-Host "  User: $DB_USER" -ForegroundColor Gray
Write-Host ""

# Set password environment variable for psql
if ($env:DB_PASSWORD) {
    $env:PGPASSWORD = $env:DB_PASSWORD
}

$migrationFile = ".\sql\schema\12_apply_deletion_enhancements.sql"

if (-not (Test-Path $migrationFile)) {
    Write-Host "Error: Migration file not found!" -ForegroundColor Red
    Write-Host "Expected: $migrationFile" -ForegroundColor Yellow
    exit 1
}

Write-Host "Migration file found: $migrationFile" -ForegroundColor Green
Write-Host ""

# Confirm before running
Write-Host "This will apply the following changes to your database:" -ForegroundColor Yellow
Write-Host "  - Create deleted_sessions_archive table" -ForegroundColor Gray
Write-Host "  - Create user_session_summary materialized view" -ForegroundColor Gray
Write-Host "  - Create triggers for session archiving" -ForegroundColor Gray
Write-Host "  - Create bulk_delete_sessions() stored procedure" -ForegroundColor Gray
Write-Host "  - Create performance indexes" -ForegroundColor Gray
Write-Host ""

$confirmation = Read-Host "Do you want to continue? (yes/no)"

if ($confirmation -ne "yes") {
    Write-Host "Migration cancelled." -ForegroundColor Yellow
    exit 0
}

Write-Host ""
Write-Host "Running migration..." -ForegroundColor Cyan

# Run migration using psql
try {
    $psqlCmd = "psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -f `"$migrationFile`""
    
    Write-Host "Executing: $psqlCmd" -ForegroundColor Gray
    Write-Host ""
    
    Invoke-Expression $psqlCmd
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host ""
        Write-Host "========================================" -ForegroundColor Green
        Write-Host "Migration completed successfully!" -ForegroundColor Green
        Write-Host "========================================" -ForegroundColor Green
        Write-Host ""
        Write-Host "You can now:" -ForegroundColor Yellow
        Write-Host "  1. Test single session deletion from the UI" -ForegroundColor Gray
        Write-Host "  2. Test bulk session deletion (select multiple sessions)" -ForegroundColor Gray
        Write-Host "  3. Query deleted_sessions_archive to see archived data" -ForegroundColor Gray
        Write-Host "  4. Query user_session_summary for user statistics" -ForegroundColor Gray
        Write-Host ""
    } else {
        Write-Host ""
        Write-Host "Migration failed with exit code $LASTEXITCODE" -ForegroundColor Red
        exit 1
    }
} catch {
    Write-Host ""
    Write-Host "Error running migration: $_" -ForegroundColor Red
    exit 1
} finally {
    # Clear password
    $env:PGPASSWORD = $null
}

Write-Host "Done!" -ForegroundColor Cyan
