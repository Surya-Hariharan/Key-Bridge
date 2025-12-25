# =====================================================
# Setup Script - Add encrypted_files table
# =====================================================
# This script creates the encrypted_files table needed
# for the file upload/download functionality
# =====================================================

Write-Host "==================================================" -ForegroundColor Cyan
Write-Host "Key-Bridge Database Migration" -ForegroundColor Cyan
Write-Host "Adding encrypted_files table" -ForegroundColor Cyan
Write-Host "==================================================" -ForegroundColor Cyan
Write-Host ""

# Database connection parameters
$DB_NAME = "keybridge_db"
$DB_USER = "keybridge_user"
$DB_HOST = "localhost"
$DB_PORT = "5432"

Write-Host "Database: $DB_NAME" -ForegroundColor Yellow
Write-Host "User: $DB_USER" -ForegroundColor Yellow
Write-Host "Host: $DB_HOST:$DB_PORT" -ForegroundColor Yellow
Write-Host ""

# Check if psql is available
$psqlPath = Get-Command psql -ErrorAction SilentlyContinue
if (-not $psqlPath) {
    Write-Host "ERROR: psql command not found!" -ForegroundColor Red
    Write-Host "Please ensure PostgreSQL client tools are installed and in PATH" -ForegroundColor Red
    exit 1
}

Write-Host "PostgreSQL client found: $($psqlPath.Source)" -ForegroundColor Green
Write-Host ""

# Confirm before proceeding
Write-Host "This script will:" -ForegroundColor Yellow
Write-Host "  1. Create encrypted_files table" -ForegroundColor White
Write-Host "  2. Add necessary indexes" -ForegroundColor White
Write-Host "  3. Update audit_logs constraint to allow 'UNAUTHORIZED' status" -ForegroundColor White
Write-Host ""
$confirm = Read-Host "Do you want to continue? (yes/no)"

if ($confirm -ne "yes") {
    Write-Host "Migration cancelled by user" -ForegroundColor Yellow
    exit 0
}

Write-Host ""
Write-Host "Running migrations..." -ForegroundColor Cyan
Write-Host ""

# Run the encrypted_files table migration
Write-Host "1. Creating encrypted_files table..." -ForegroundColor Yellow
$sqlFile1 = Join-Path $PSScriptRoot "add_encrypted_files_table.sql"

if (-not (Test-Path $sqlFile1)) {
    Write-Host "ERROR: Migration file not found: $sqlFile1" -ForegroundColor Red
    exit 1
}

psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -f $sqlFile1

if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Failed to create encrypted_files table" -ForegroundColor Red
    exit 1
}

Write-Host "   ✓ encrypted_files table created successfully" -ForegroundColor Green
Write-Host ""

# Run the audit_logs constraint fix
Write-Host "2. Updating audit_logs constraint..." -ForegroundColor Yellow
$sqlFile2 = Join-Path $PSScriptRoot "fix_audit_constraint.sql"

if (-not (Test-Path $sqlFile2)) {
    Write-Host "WARNING: Audit constraint file not found: $sqlFile2" -ForegroundColor Yellow
    Write-Host "Skipping audit constraint update" -ForegroundColor Yellow
} else {
    psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -f $sqlFile2
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "WARNING: Failed to update audit_logs constraint" -ForegroundColor Yellow
    } else {
        Write-Host "   ✓ audit_logs constraint updated successfully" -ForegroundColor Green
    }
}

Write-Host ""
Write-Host "==================================================" -ForegroundColor Green
Write-Host "Migration completed successfully!" -ForegroundColor Green
Write-Host "==================================================" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "  1. Restart your backend server" -ForegroundColor White
Write-Host "  2. Test file upload from sender" -ForegroundColor White
Write-Host "  3. Verify files appear in session for both sender and receiver" -ForegroundColor White
Write-Host ""
