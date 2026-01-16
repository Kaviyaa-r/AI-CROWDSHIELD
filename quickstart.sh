#!/bin/bash
# Quick start script for CrowdShield - Local development

set -e

echo "🛡️ CrowdShield - Quick Start"
echo "=============================="

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3.11+ not found. Please install Python."
    exit 1
fi

PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
echo "✅ Python $PYTHON_VERSION found"

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate venv
if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "win32" ]]; then
    source venv/Scripts/activate
else
    source venv/bin/activate
fi
echo "✅ Virtual environment activated"

# Install dependencies
echo "📦 Installing dependencies..."
pip install -r requirements.txt -q

# Show startup instructions
echo ""
echo "✅ Setup complete!"
echo ""
echo "Start both services in separate terminals:"
echo ""
echo "Terminal 1 (FastAPI Backend):"
echo "  cd crowd_shield"
echo "  source venv/bin/activate  # or venv\\Scripts\\activate on Windows"
echo "  python -m uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload"
echo ""
echo "Terminal 2 (Streamlit Frontend):"
echo "  cd crowd_shield"
echo "  source venv/bin/activate"
echo "  streamlit run app.py"
echo ""
echo "Default Login: admin / admin123"
echo ""
