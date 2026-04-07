#!/usr/bin/env bash
# Start ONLY the mocked Streamlit UI (no database, no backend)

echo "============================================================"
echo "Email Triage System - Mock UI Only"
echo "============================================================"
echo ""
echo "Starting mocked Streamlit UI..."
echo "✅ No database initialization"
echo "✅ No backend services"
echo "✅ Authentication enabled (use demo credentials)"
echo ""
echo "Demo Credentials:"
echo "  Manager: admin / admin123"
echo "  Agent:   sarah / agent123"
echo ""
echo "Opening browser at http://localhost:8501"
echo ""

streamlit run preview_ui_mock.py
