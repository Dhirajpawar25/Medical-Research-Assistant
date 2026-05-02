#!/usr/bin/env bash
# Quick start script for Medical Research Assistant
# Usage: ./quickstart.sh

set -e

echo "🏥 Medical Research Assistant - Quick Start"
echo "==========================================="
echo ""

# Check prerequisites
echo "📋 Checking prerequisites..."
command -v python3 >/dev/null 2>&1 || { echo "❌ Python 3 not found"; exit 1; }
command -v node >/dev/null 2>&1 || { echo "❌ Node.js not found"; exit 1; }
command -v ollama >/dev/null 2>&1 || { echo "⚠️  Ollama not found. Install from https://ollama.ai/"; }

echo "✅ Prerequisites OK"
echo ""

# Backend setup
echo "⚙️  Setting up backend..."
cd backend

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "  Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
echo "  Installing dependencies..."
pip install --upgrade pip > /dev/null
pip install -r requirements.txt > /dev/null

# Configure .env if not exists
if [ ! -f ".env" ]; then
    echo "  Creating .env file..."
    cat > .env << EOF
OLLAMA_MODEL=llama2
OLLAMA_BASE_URL=http://localhost:11434
NCBI_EMAIL=your@email.com
LANGSMITH_API_KEY=
MONGODB_URL=mongodb://localhost:27017
DEBUG=False
EOF
    echo "  ⚠️  Edit .env with your email address"
fi

echo "✅ Backend ready"
echo ""

# Frontend setup
cd ../frontend
echo "⚙️  Setting up frontend..."

if [ ! -d "node_modules" ]; then
    echo "  Installing Node dependencies..."
    npm install > /dev/null 2>&1
fi

echo "✅ Frontend ready"
echo ""

# Instructions
echo "🚀 Ready to start!"
echo ""
echo "In separate terminals, run:"
echo ""
echo "Terminal 1 - Start Ollama:"
echo "  ollama serve"
echo ""
echo "Terminal 2 - Start Backend:"
echo "  cd backend"
echo "  source venv/bin/activate"
echo "  python main.py"
echo ""
echo "Terminal 3 - Start Frontend:"
echo "  cd frontend"
echo "  npm run dev"
echo ""
echo "Then open: http://localhost:5173"
echo ""
echo "📚 See SETUP_GUIDE.md for detailed instructions"
