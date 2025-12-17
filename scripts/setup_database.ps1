# Key-Bridge Database Setup Script
# Run this script to set up the PostgreSQL database and execute all schema files

Write-Host "=== Key-Bridge Database Setup ===" -ForegroundColor Cyan
Write-Host ""

# Set PostgreSQL binary path
$env:PATH += ";C:\Program Files\PostgreSQL\18\bin"

# Database configuration
$DB_NAME = "keybridge"
$DB_USER = "keybridge_user"
$DB_PASSWORD = "keybridge_pass"
$POSTGRES_USER = "postgres"

Write-Host "Step 1: Creating PostgreSQL database and user..." -ForegroundColor Yellow
Write-Host "You will be prompted for the PostgreSQL 'postgres' user password."
Write-Host ""

# Create database and user
$createDbSql = @"
-- Create user if not exists
DO `$`$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_user WHERE usename = '$DB_USER') THEN
        CREATE USER $DB_USER WITH PASSWORD '$DB_PASSWORD';
    END IF;
END
`$`$;

-- Create database if not exists
SELECT 'CREATE DATABASE $DB_NAME OWNER $DB_USER'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = '$DB_NAME')\gexec

-- Grant privileges
GRANT ALL PRIVILEGES ON DATABASE $DB_NAME TO $DB_USER;
"@

# Save to temporary file
$tempSqlFile = "setup_temp.sql"
$createDbSql | Out-File -FilePath $tempSqlFile -Encoding UTF8

# Execute database creation
Write-Host "Executing database creation..." -ForegroundColor Green
psql -U $POSTGRES_USER -d postgres -f $tempSqlFile

if ($LASTEXITCODE -ne 0) {
    Write-Host "Error: Failed to create database. Please check your PostgreSQL installation." -ForegroundColor Red
    Remove-Item $tempSqlFile -ErrorAction SilentlyContinue
    exit 1
}

Remove-Item $tempSqlFile -ErrorAction SilentlyContinue

Write-Host ""
Write-Host "Step 2: Executing SQL schema files..." -ForegroundColor Yellow

# List of SQL files to execute in order
$sqlFiles = @(
    "sql\001_create_schema.sql",
    "sql\002_seed_admin.sql",
    "sql\003_sessions_schema.sql",
    "sql\004_crypto_enforcement.sql",
    "sql\005_file_encryption.sql"
)

foreach ($sqlFile in $sqlFiles) {
    if (Test-Path $sqlFile) {
        Write-Host "  Executing: $sqlFile" -ForegroundColor Green
        psql -U $DB_USER -d $DB_NAME -f $sqlFile
        
        if ($LASTEXITCODE -ne 0) {
            Write-Host "  Error executing $sqlFile" -ForegroundColor Red
            exit 1
        }
    } else {
        Write-Host "  Warning: $sqlFile not found" -ForegroundColor Yellow
    }
}

Write-Host ""
Write-Host "Step 3: Verifying database setup..." -ForegroundColor Yellow

$verifyQuery = @"
SELECT 
    schemaname, tablename
FROM pg_tables 
WHERE schemaname = 'public'
ORDER BY tablename;
"@

$verifyFile = "verify_temp.sql"
$verifyQuery | Out-File -FilePath $verifyFile -Encoding UTF8

Write-Host "Tables created:" -ForegroundColor Green
psql -U $DB_USER -d $DB_NAME -f $verifyFile

Remove-Item $verifyFile -ErrorAction SilentlyContinue

Write-Host ""
Write-Host "=== Database Setup Complete ===" -ForegroundColor Cyan
Write-Host ""
Write-Host "Database Configuration:" -ForegroundColor Yellow
Write-Host "  Database: $DB_NAME"
Write-Host "  User: $DB_USER"
Write-Host "  Password: $DB_PASSWORD"
Write-Host "  Connection String: postgresql://${DB_USER}:${DB_PASSWORD}@localhost:5432/${DB_NAME}"
Write-Host ""
Write-Host "Next Steps:" -ForegroundColor Yellow
Write-Host "  1. Update config/dev.env with the connection string above"
Write-Host "  2. Generate master key by running: python scripts/generate_master_key.py"
Write-Host "  3. Start the application: python backend/app/main.py"
Write-Host ""
