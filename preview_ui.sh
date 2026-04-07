#!/bin/bash

# Quick UI Preview Script
# This runs just the Streamlit UI without the backend services

echo "🎨 Starting Streamlit UI Preview..."
echo ""
echo "⚠️  Note: Without backend services running, you won't see live data."
echo "    This is just to preview the UI layout and features."
echo ""

# Check if we're in the right directory
if [ ! -f "src/ui/app.py" ]; then
    echo "❌ Error: Must run from management-system directory"
    echo "Current directory: $(pwd)"
    exit 1
fi

# Check if dependencies are installed
if ! python -c "import streamlit" 2>/dev/null; then
    echo "📦 Installing dependencies..."
    pip install -e . > /dev/null 2>&1
    echo "✅ Dependencies installed"
fi

# Initialize database if it doesn't exist
if [ ! -f "data/triage.db" ]; then
    echo "🗄️  Initializing database..."
    python -m src.cli init-db
    python -m src.cli seed-agents
    echo "✅ Database initialized with demo agents"
fi

echo ""
echo "🚀 Starting Streamlit UI on http://localhost:8501"
echo ""
echo "📊 You'll see:"
echo "   • Manager Dashboard with empty metrics"
echo "   • Agent Workspace with 5 demo agents"
echo "   • Full UI layout and features"
echo ""
echo "Press Ctrl+C to stop"
echo ""

# Start Streamlit
streamlit run src/ui/app.py
