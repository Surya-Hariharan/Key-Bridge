# Automated Archive Cleanup Script
# Schedule this with Windows Task Scheduler to run daily
# Removes archived sessions older than 90 days

param(
    [int]$RetentionDays = 90,
    [string]$DbHost = "localhost",
    [string]$DbPort = "5432",
    [string]$DbName = "keybridge",
    [string]$DbUser = "postgres"
)

$ErrorActionPreference = "Stop"

# Log file
$logDir = "C:\Users\Asus\OneDrive\Desktop\Key-Bridge\logs"
if (-not (Test-Path $logDir)) {
    New-Item -ItemType Directory -Path $logDir -Force | Out-Null
}

$logFile = Join-Path $logDir "archive_cleanup_$(Get-Date -Format 'yyyyMMdd').log"

function Write-Log {
    param($Message)
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $logMessage = "[$timestamp] $Message"
    Add-Content -Path $logFile -Value $logMessage
    Write-Host $logMessage
}

Write-Log "========================================="
Write-Log "Archive Cleanup Job Started"
Write-Log "Retention Days: $RetentionDays"
Write-Log "========================================="

# Set password from environment variable or config
# Using the actual postgres password
$env:PGPASSWORD = "Surya2006pgs"
Write-Log "Database password set"

if (-not $env:PGPASSWORD) {
    Write-Log "ERROR: Database password not set in PGPASSWORD environment variable"
    exit 1
}

try {
    # Test database connection
    Write-Log "Testing database connection..."
    $testQuery = "SELECT 1;"
    $result = psql -h $DbHost -p $DbPort -U $DbUser -d $DbName -t -c $testQuery 2>&1
    
    if ($LASTEXITCODE -ne 0) {
        Write-Log "ERROR: Database connection failed"
        Write-Log $result
        exit 1
    }
    
    Write-Log "Database connection successful"
    
    # Check archive size before cleanup
    Write-Log "Checking archive size before cleanup..."
    $sizeQuery = "SELECT COUNT(*) as count, pg_size_pretty(pg_total_relation_size('deleted_sessions_archive')) as size FROM deleted_sessions_archive;"
    $beforeSize = psql -h $DbHost -p $DbPort -U $DbUser -d $DbName -t -c $sizeQuery 2>&1
    Write-Log "Before cleanup: $beforeSize"
    
    # Count records to be deleted
    $countQuery = "SELECT COUNT(*) FROM deleted_sessions_archive WHERE deleted_at < CURRENT_TIMESTAMP - INTERVAL '$RetentionDays days';"
    $toDeleteResult = psql -h $DbHost -p $DbPort -U $DbUser -d $DbName -t -c $countQuery 2>&1
    $toDelete = $toDeleteResult.Trim()
    Write-Log "Records older than $RetentionDays days: $toDelete"
    
    # Parse the count as integer
    $toDeleteInt = 0
    try {
        $toDeleteInt = [int]$toDelete
    } catch {
        Write-Log "Could not parse count, assuming 0"
    }
    
    if ($toDeleteInt -gt 0) {
        # Run cleanup
        Write-Log "Running cleanup procedure..."
        $cleanupQuery = "SELECT cleanup_old_archived_sessions($RetentionDays);"
        $deletedCount = psql -h $DbHost -p $DbPort -U $DbUser -d $DbName -t -c $cleanupQuery 2>&1
        
        if ($LASTEXITCODE -eq 0) {
            Write-Log "Cleanup completed successfully"
            Write-Log "Deleted records: $deletedCount"
        } else {
            Write-Log "ERROR: Cleanup failed"
            Write-Log $deletedCount
            exit 1
        }
    } else {
        Write-Log "No records to clean up"
    }
    
    # Check archive size after cleanup
    Write-Log "Checking archive size after cleanup..."
    $afterSize = psql -h $DbHost -p $DbPort -U $DbUser -d $DbName -t -c $sizeQuery 2>&1
    Write-Log "After cleanup: $afterSize"
    
    Write-Log "========================================="
    Write-Log "Archive Cleanup Job Completed Successfully"
    Write-Log "========================================="
    
    exit 0
    
} catch {
    Write-Log "ERROR: Unexpected error occurred"
    Write-Log $_.Exception.Message
    exit 1
} finally {
    # Clear password
    $env:PGPASSWORD = $null
}
