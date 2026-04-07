#!/usr/bin/env bash
# Startup script for Email Triage System

set -e

echo "============================================================"
echo "Email Triage & Load Balancing System"
echo "Production-Ready MVP Startup"
echo "============================================================"
echo ""

# Check if database exists
if [ ! -f "data/triage.db" ]; then
    echo "🔧 Database not found. Initializing..."
    python -m src.cli init-db
    python -m src.cli seed-agents
    echo "✅ Database initialized with demo agents"
    echo ""
fi

# Show current database stats
echo "📊 Current Database Stats:"
python -m src.cli stats
echo ""

# Ask user which mode to run
echo "Select startup mode:"
echo "  1) Backend + UI (Recommended for full demo)"
echo "  2) Backend only (Mock emails)"
echo "  3) UI only (View existing data)"
echo ""
read -p "Enter choice [1]: " choice
choice=${choice:-1}

case $choice in
    1)
        echo ""
        echo "Starting FULL SYSTEM (Backend + UI)..."
        echo ""
        echo "This will open 2 terminal windows:"
        echo "  • Backend services (mock emails + processor + retry)"
        echo "  • Streamlit UI (dashboard)"
        echo ""

        # Check if running on macOS
        if [[ "$OSTYPE" == "darwin"* ]]; then
            # macOS - use open to spawn new terminals
            osascript <<EOF
tell application "Terminal"
    activate
    do script "cd $(pwd) && echo 'Starting Backend Services...' && python -m src.services.orchestrator --mock"
    do script "cd $(pwd) && sleep 3 && echo 'Starting Streamlit UI...' && streamlit run src/ui/app.py"
end tell
EOF
            echo "✅ Services launched in separate Terminal windows"
        else
            # Linux/WSL - use tmux or provide manual instructions
            if command -v tmux &> /dev/null; then
                echo "Using tmux to manage services..."
                tmux new-session -d -s triage 'python -m src.services.orchestrator --mock'
                tmux split-window -h 'sleep 3 && streamlit run src/ui/app.py'
                tmux attach -t triage
            else
                echo "Please open 2 terminal windows and run:"
                echo ""
                echo "Terminal 1: python -m src.services.orchestrator --mock"
                echo "Terminal 2: streamlit run src/ui/app.py"
            fi
        fi
        ;;

    2)
        echo ""
        echo "Starting BACKEND ONLY (mock emails)..."
        python -m src.services.orchestrator --mock
        ;;

    3)
        echo ""
        echo "Starting STREAMLIT UI ONLY..."
        echo "Note: No new emails will be processed"
        streamlit run src/ui/app.py
        ;;

    *)
        echo "Invalid choice. Exiting."
        exit 1
        ;;
esac
