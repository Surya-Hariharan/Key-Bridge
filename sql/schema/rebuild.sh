#!/bin/bash
# ================================================
# KeyBridge Database Rebuild Script (Bash)
# ================================================
# Rebuilds the KeyBridge PostgreSQL database
# ================================================

set -e  # Exit on error

# Configuration
POSTGRES_USER="${POSTGRES_USER:-postgres}"
POSTGRES_HOST="${POSTGRES_HOST:-localhost}"
POSTGRES_PORT="${POSTGRES_PORT:-5432}"
POSTGRES_PASSWORD="${POSTGRES_PASSWORD:-}"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

echo -e "${CYAN}================================================${NC}"
echo -e "${CYAN}KeyBridge Database Rebuild${NC}"
echo -e "${CYAN}================================================${NC}"
echo ""

# Set password if provided
if [ -n "$POSTGRES_PASSWORD" ]; then
    export PGPASSWORD="$POSTGRES_PASSWORD"
fi

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Check if psql is available
if ! command -v psql &> /dev/null; then
    echo -e "${RED}ERROR: PostgreSQL psql command not found!${NC}"
    echo -e "${RED}Please install PostgreSQL client tools.${NC}"
    exit 1
fi

echo -e "${GREEN}Using psql: $(which psql)${NC}"
echo ""

# Confirm rebuild
echo -e "${YELLOW}WARNING: This will DROP and RECREATE the 'keybridge' database!${NC}"
echo -e "${YELLOW}All existing data will be PERMANENTLY DELETED!${NC}"
echo ""
read -p "Are you sure you want to continue? (yes/no): " CONFIRM

if [ "$CONFIRM" != "yes" ]; then
    echo -e "${YELLOW}Rebuild cancelled.${NC}"
    exit 0
fi

echo ""
echo -e "${CYAN}Starting database rebuild...${NC}"
echo ""

# SQL files in execution order
SQL_FILES=(
    "00_init_database.sql"
    "01_users.sql"
    "02_sessions.sql"
    "03_files.sql"
    "04_transactions.sql"
    "05_security_logs.sql"
    "06_functions.sql"
    "07_triggers.sql"
    "08_views.sql"
    "09_seed_data.sql"
)

TOTAL_FILES=${#SQL_FILES[@]}
CURRENT_FILE=0
SUCCESS_COUNT=0
FAIL_COUNT=0

for SQL_FILE in "${SQL_FILES[@]}"; do
    ((CURRENT_FILE++))
    FILE_PATH="$SCRIPT_DIR/$SQL_FILE"
    
    if [ ! -f "$FILE_PATH" ]; then
        echo -e "${RED}[$CURRENT_FILE/$TOTAL_FILES] ERROR: File not found: $SQL_FILE${NC}"
        ((FAIL_COUNT++))
        continue
    fi
    
    echo -e "${CYAN}[$CURRENT_FILE/$TOTAL_FILES] Executing: $SQL_FILE${NC}"
    
    # Execute SQL file
    if [ $CURRENT_FILE -eq 1 ]; then
        DB_NAME="postgres"
    else
        DB_NAME="keybridge"
    fi
    
    if psql -U "$POSTGRES_USER" -h "$POSTGRES_HOST" -p "$POSTGRES_PORT" -d "$DB_NAME" -f "$FILE_PATH" > /dev/null 2>&1; then
        echo -e "  ${GREEN}✓ Success${NC}"
        ((SUCCESS_COUNT++))
    else
        echo -e "  ${RED}✗ Failed${NC}"
        ((FAIL_COUNT++))
    fi
    
    echo ""
done

# Summary
echo -e "${CYAN}================================================${NC}"
echo -e "${CYAN}Rebuild Summary${NC}"
echo -e "${CYAN}================================================${NC}"
echo -e "Total files: $TOTAL_FILES"
echo -e "${GREEN}Successful: $SUCCESS_COUNT${NC}"
if [ $FAIL_COUNT -gt 0 ]; then
    echo -e "${RED}Failed: $FAIL_COUNT${NC}"
else
    echo -e "${GREEN}Failed: $FAIL_COUNT${NC}"
fi
echo -e "${CYAN}================================================${NC}"

if [ $FAIL_COUNT -eq 0 ]; then
    echo ""
    echo -e "${GREEN}Database rebuild completed successfully!${NC}"
    echo ""
    echo -e "${CYAN}Next steps:${NC}"
    echo "  1. Update application config (backend/app/config/settings.py)"
    echo "  2. Change default admin password via application"
    echo "  3. Test database connection: psql -U $POSTGRES_USER -d keybridge"
    echo ""
    
    # Optional: Show database info
    read -p "Show database information? (yes/no): " SHOW_INFO
    if [ "$SHOW_INFO" = "yes" ]; then
        echo ""
        echo -e "${CYAN}Database Information:${NC}"
        psql -U "$POSTGRES_USER" -h "$POSTGRES_HOST" -p "$POSTGRES_PORT" -d keybridge -c "\dt"
        echo ""
        psql -U "$POSTGRES_USER" -h "$POSTGRES_HOST" -p "$POSTGRES_PORT" -d keybridge -c "SELECT tablename, n_live_tup AS rows FROM pg_stat_user_tables ORDER BY tablename;"
    fi
    
    exit 0
else
    echo ""
    echo -e "${RED}Database rebuild completed with errors!${NC}"
    echo -e "${RED}Please check the error messages above.${NC}"
    echo ""
    exit 1
fi
