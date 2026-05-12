#!/bin/bash
# AWE Engine v2 - Local Development Setup Script
# Run this from the project root to set up everything locally

set -e

echo "======================================"
echo "AWE Engine v2 - Local Setup"
echo "======================================"

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Check prerequisites
echo -e "${BLUE}Checking prerequisites...${NC}"

if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 not found. Please install Python 3.11+"
    exit 1
fi

if ! command -v node &> /dev/null; then
    echo "❌ Node.js not found. Please install Node.js 18+"
    exit 1
fi

if ! command -v psql &> /dev/null; then
    echo "⚠️  PostgreSQL client not found. Backend will need DATABASE_URL set."
fi

echo -e "${GREEN}✓ Prerequisites OK${NC}"

# Setup Backend
echo -e "\n${BLUE}Setting up Python backend...${NC}"

cd backend

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate 2>/dev/null || . venv/Scripts/activate

# Install dependencies
echo "Installing Python dependencies..."
pip install -q -r requirements.txt

# Create .env file if it doesn't exist
if [ ! -f ".env" ]; then
    echo "Creating .env file..."
    cp .env.example .env
    echo "⚠️  Edit .env with your DATABASE_URL and optional GEMINI_API_KEY"
fi

echo -e "${GREEN}✓ Backend setup OK${NC}"

# Setup Frontend
echo -e "\n${BLUE}Setting up React frontend...${NC}"

cd ..

# Install Node dependencies
echo "Installing Node dependencies..."
if [ -f "pnpm-lock.yaml" ]; then
    pnpm install -q
elif [ -f "yarn.lock" ]; then
    yarn install -q
else
    npm install -q
fi

# Create .env.local if it doesn't exist
if [ ! -f ".env.local" ]; then
    echo "Creating .env.local..."
    cp .env.local.example .env.local
fi

echo -e "${GREEN}✓ Frontend setup OK${NC}"

echo ""
echo "======================================"
echo "Setup Complete!"
echo "======================================"
echo ""
echo "Next steps:"
echo ""
echo "1. Configure PostgreSQL (if using local instance):"
echo "   - Create database: createdb awe_engine"
echo "   - Update backend/.env with connection string"
echo ""
echo "2. (Optional) Set Gemini API key:"
echo "   - Get key from: https://makersuite.google.com/app/apikey"
echo "   - Add to backend/.env: GEMINI_API_KEY=..."
echo ""
echo "3. Start the backend (Terminal 1):"
echo "   cd backend && source venv/bin/activate && python main.py"
echo ""
echo "4. Start the frontend (Terminal 2):"
echo "   npm run dev"
echo ""
echo "5. Open dashboard:"
echo "   http://localhost:3000"
echo ""
echo "6. API docs:"
echo "   http://localhost:8000/docs"
echo ""
