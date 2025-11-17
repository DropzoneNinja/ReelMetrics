#!/bin/bash
################################################################################
# Media Stats Monitor - Start Script
#
# Simple script to start the Media Stats Monitor server
################################################################################

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

echo -e "${GREEN}Starting Media Stats Monitor...${NC}"
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo -e "${RED}ERROR: Virtual environment not found${NC}"
    echo "Please run the installation script first:"
    echo "  curl -fsSL https://raw.githubusercontent.com/DropzoneNinja/ReelMetrics/main/install.sh | bash"
    exit 1
fi

# Activate virtual environment
source venv/bin/activate

# Check if database exists
if [ ! -f "data/metrics.db" ]; then
    echo -e "${YELLOW}Database not found. Initializing...${NC}"
    mkdir -p data
    python3 -m backend.src.models.database init data/metrics.db
    echo -e "${GREEN}✓ Database initialized${NC}"
    echo ""
fi

# Check if config exists
if [ ! -f "deployment/config/config.yaml" ]; then
    echo -e "${RED}ERROR: Configuration file not found${NC}"
    echo "Please create deployment/config/config.yaml"
    exit 1
fi

# Start the server
echo -e "${GREEN}Starting server on http://0.0.0.0:8080${NC}"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

python3 -m backend.src.server
