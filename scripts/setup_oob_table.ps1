# Setup OOB Key Fragments Table
# Run this script to create the oob_key_fragments table

$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Setting up OOB Key Fragments Table" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# Load environment variables
$envFile = "config/dev.env"
if (-not (Test-Path $envFile)) {
    Write-Host "Error: Environment file not found: $envFile" -ForegroundColor Red
    exit 1
}

# Read database connection info
$dbHost = (Get-Content $envFile | Select-String "^DB_HOST=").ToString().Split("=")[1].Trim()
$dbPort = (Get-Content $envFile | Select-String "^DB_PORT=").ToString().Split("=")[1].Trim()
$dbName = (Get-Content $envFile | Select-String "^DB_NAME=").ToString().Split("=")[1].Trim()
$dbUser = (Get-Content $envFile | Select-String "^DB_USER=").ToString().Split("=")[1].Trim()
$dbPass = (Get-Content $envFile | Select-String "^DB_PASSWORD=").ToString().Split("=")[1].Trim()

Write-Host "Database: $dbName" -ForegroundColor Yellow
Write-Host "Host: ${dbHost}:${dbPort}" -ForegroundColor Yellow
Write-Host "User: $dbUser" -ForegroundColor Yellow
Write-Host ""

# Set PGPASSWORD environment variable
$env:PGPASSWORD = $dbPass

try {
    Write-Host "Creating OOB key fragments table..." -ForegroundColor Green
    
    # Execute SQL file
    $sqlFile = "sql/schema/10_create_oob_tables.sql"
    
    if (-not (Test-Path $sqlFile)) {
        Write-Host "Error: SQL file not found: $sqlFile" -ForegroundColor Red
        exit 1
    }
    
    psql -h $dbHost -p $dbPort -U $dbUser -d $dbName -f $sqlFile
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host ""
        Write-Host "========================================" -ForegroundColor Green
        Write-Host "OOB table created successfully!" -ForegroundColor Green
        Write-Host "========================================" -ForegroundColor Green
        Write-Host ""
        
        # Verify table creation
        Write-Host "Verifying table structure..." -ForegroundColor Yellow
        $query = @"
SELECT column_name, data_type, character_maximum_length, is_nullable
FROM information_schema.columns
WHERE table_name = 'oob_key_fragments'
ORDER BY ordinal_position;
"@
        
        $query | psql -h $dbHost -p $dbPort -U $dbUser -d $dbName
        
        Write-Host ""
        Write-Host "Table indexes:" -ForegroundColor Yellow
        $indexQuery = @"
SELECT indexname, indexdef
FROM pg_indexes
WHERE tablename = 'oob_key_fragments';
"@
        
        $indexQuery | psql -h $dbHost -p $dbPort -U $dbUser -d $dbName
        
    } else {
        Write-Host ""
        Write-Host "Error creating OOB table!" -ForegroundColor Red
        exit 1
    }
    
} catch {
    Write-Host ""
    Write-Host "Error: $_" -ForegroundColor Red
    exit 1
} finally {
    # Clear password
    $env:PGPASSWORD = ""
}

Write-Host ""
Write-Host "Setup complete!" -ForegroundColor Green
