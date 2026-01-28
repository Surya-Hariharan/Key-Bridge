# ================================================
# KeyBridge Database Setup Script
# ================================================
# Runs all SQL files in chronological order
# ================================================

param(
    [string]$PostgresUser = "postgres",
    [string]$PostgresPassword = "",
    [string]$PostgresHost = "localhost",
    [int]$PostgresPort = 5432
)

Write-Host "================================================" -ForegroundColor Cyan
Write-Host "KeyBridge Database Setup" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# Set PostgreSQL password if provided
if ($PostgresPassword) {
    $env:PGPASSWORD = $PostgresPassword
} else {
    Write-Host "No password provided. You will be prompted for password." -ForegroundColor Yellow
    Write-Host ""
}

# Get script directory
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

# PostgreSQL executable path (try common locations)
$PsqlPaths = @(
    "C:\Program Files\PostgreSQL\18\bin\psql.exe",
    "C:\Program Files\PostgreSQL\17\bin\psql.exe",
    "C:\Program Files\PostgreSQL\16\bin\psql.exe",
    "C:\Program Files\PostgreSQL\15\bin\psql.exe",
    "C:\Program Files\PostgreSQL\14\bin\psql.exe",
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

# SQL files in execution order
$SqlFiles = @(
    @{File="01_initialize_database.sql"; Database="postgres"; Description="Initialize database and extensions"},
    @{File="02_create_core_tables.sql"; Database="keybridge"; Description="Create core tables (users, OTP, tokens)"},
    @{File="03_create_session_tables.sql"; Database="keybridge"; Description="Create session and file tables"},
    @{File="04_create_audit_tables.sql"; Database="keybridge"; Description="Create audit tables"},
    @{File="05_create_indexes.sql"; Database="keybridge"; Description="Create performance indexes"},
    @{File="06_create_functions.sql"; Database="keybridge"; Description="Create database functions"},
    @{File="07_create_triggers.sql"; Database="keybridge"; Description="Create triggers"},
    @{File="08_create_views.sql"; Database="keybridge"; Description="Create views"},
    @{File="09_insert_seed_data.sql"; Database="keybridge"; Description="Insert seed data (admin user)"},
    @{File="10_create_oob_tables.sql"; Database="keybridge"; Description="Create OOB key fragment tables"},
    @{File="11_acid_compliance.sql"; Database="keybridge"; Description="Apply ACID compliance enhancements"},
    @{File="12_create_fingerprint_tables.sql"; Database="keybridge"; Description="Create fingerprint verification tables (MITM detection)"}
)

$TotalFiles = $SqlFiles.Count
$CurrentFile = 0
$SuccessCount = 0
$FailCount = 0
$Errors = @()

Write-Host "Starting database setup..." -ForegroundColor Cyan
Write-Host ""

foreach ($SqlFileInfo in $SqlFiles) {
    $CurrentFile++
    $SqlFile = $SqlFileInfo.File
    $DbName = $SqlFileInfo.Database
    $Description = $SqlFileInfo.Description
    $FilePath = Join-Path $ScriptDir $SqlFile
    
    if (-not (Test-Path $FilePath)) {
        Write-Host "[$CurrentFile/$TotalFiles] ERROR: File not found: $SqlFile" -ForegroundColor Red
        $FailCount++
        $Errors += "File not found: $SqlFile"
        continue
    }
    
    Write-Host "[$CurrentFile/$TotalFiles] $Description" -ForegroundColor Cyan
    Write-Host "  File: $SqlFile" -ForegroundColor Gray
    Write-Host "  Database: $DbName" -ForegroundColor Gray
    
    try {
        $Result = & $Psql -U $PostgresUser -h $PostgresHost -p $PostgresPort -d $DbName -f $FilePath 2>&1
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host "  [OK] Success" -ForegroundColor Green
            $SuccessCount++
        } else {
            Write-Host "  [ERROR] Failed (Exit code: $LASTEXITCODE)" -ForegroundColor Red
            $FailCount++
            $Errors += "$SqlFile failed with exit code $LASTEXITCODE"
            
            # Show error details
            $ErrorLines = $Result | Where-Object { $_ -match "ERROR" }
            if ($ErrorLines) {
                Write-Host "  Errors:" -ForegroundColor Red
                foreach ($ErrorLine in $ErrorLines) {
                    Write-Host "    $ErrorLine" -ForegroundColor Red
                }
            }
        }
    } catch {
        Write-Host "  [ERROR] Failed: $($_.Exception.Message)" -ForegroundColor Red
        $FailCount++
        $Errors += "$SqlFile failed: $($_.Exception.Message)"
    }
    
    Write-Host ""
}

# Summary
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "Setup Summary" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "Total files: $TotalFiles" -ForegroundColor White
Write-Host "Successful: $SuccessCount" -ForegroundColor Green
Write-Host "Failed: $FailCount" -ForegroundColor $(if ($FailCount -gt 0) { "Red" } else { "Green" })
Write-Host "================================================" -ForegroundColor Cyan

if ($FailCount -eq 0) {
    Write-Host ""
    Write-Host "Database setup completed successfully!" -ForegroundColor Green
    Write-Host ""
    Write-Host "Default Credentials:" -ForegroundColor Cyan
    Write-Host "  Admin Email: admin@keybridge.local" -ForegroundColor White
    Write-Host "  Admin Password: Admin@KeyBridge2025" -ForegroundColor White
    Write-Host ""
    Write-Host "  Test Email: testuser@gmail.com" -ForegroundColor White
    Write-Host "  Test Password: TestUser@2025" -ForegroundColor White
    Write-Host ""
    Write-Host "WARNING: Change these passwords immediately!" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Next steps:" -ForegroundColor Cyan
    Write-Host "  1. Start the Flask backend: flask --app app.main run --host=0.0.0.0 --port=5000" -ForegroundColor White
    Write-Host "  2. Test backend health: http://localhost:5000/health" -ForegroundColor White
    Write-Host ""
    exit 0
} else {
    Write-Host ""
    Write-Host "Database setup completed with errors!" -ForegroundColor Red
    Write-Host ""
    Write-Host "Errors encountered:" -ForegroundColor Red
    foreach ($Error in $Errors) {
        Write-Host "  - $Error" -ForegroundColor Red
    }
    Write-Host ""
    exit 1
}
