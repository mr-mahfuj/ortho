#!/bin/bash

# Quick Start Script for Ortho Backend with Ollama Integration
# This script sets everything up and starts the backend

set -e  # Exit on error

echo "╔════════════════════════════════════════════════════╗"
echo "║        ORTHO BACKEND - OLLAMA QUICK START         ║"
echo "╚════════════════════════════════════════════════════╝"
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if Ollama is running
echo "Step 1: Checking Ollama Service..."
if pgrep -f "ollama" > /dev/null; then
    echo -e "${GREEN}✓ Ollama is RUNNING${NC}"
else
    echo -e "${YELLOW}⚠️  Ollama is NOT running${NC}"
    echo "   Start it in another terminal with: ollama serve"
    echo ""
fi

# Check if model is available
echo ""
echo "Step 2: Checking Llama3.2 Model..."
MODELS=$(ollama list | grep -i "llama3.2" | grep -i "q3_K_S" || true)
if [ -n "$MODELS" ]; then
    echo -e "${GREEN}✓ llama3.2:3b-text-q3_K_S is AVAILABLE${NC}"
else
    echo -e "${YELLOW}⚠️  Model not found, attempting to pull...${NC}"
    ollama pull llama3.2:3b-text-q3_K_S
fi

# Check Python environment
echo ""
echo "Step 3: Checking Python Environment..."
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version)
    echo -e "${GREEN}✓ Python found: $PYTHON_VERSION${NC}"
else
    echo -e "${RED}✗ Python 3 not found${NC}"
    exit 1
fi

# Install/check requirements
echo ""
echo "Step 4: Checking Python Dependencies..."
cd "$(dirname "$0")/backend"

if [ -f "requirments.txt" ]; then
    echo "   Installing requirements from requirments.txt..."
    pip install -q -r requirments.txt 2>/dev/null || pip install -r requirments.txt
    echo -e "${GREEN}✓ Dependencies installed${NC}"
else
    echo -e "${RED}✗ requirments.txt not found${NC}"
    exit 1
fi

# Run tests
echo ""
echo "Step 5: Running Integration Tests..."
if python test_ollama.py > /tmp/ollama_test.log 2>&1; then
    echo -e "${GREEN}✓ All tests PASSED${NC}"
else
    echo -e "${YELLOW}⚠️  Some tests had issues (see below)${NC}"
    tail -20 /tmp/ollama_test.log
fi

# Start backend
echo ""
echo "╔════════════════════════════════════════════════════╗"
echo "║           STARTING BACKEND SERVER                 ║"
echo "╚════════════════════════════════════════════════════╝"
echo ""
echo "Server will be available at: http://localhost:8000"
echo "API Documentation at:       http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

# Start the FastAPI server
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
