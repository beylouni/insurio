# 🚀 Quick Start - Email Triage System

## One-Line Startup

```bash
cd /Users/I774568/Documents/logfire-workshop/management-system && ./start.sh
```

Choose option **1** for full system (Backend + UI).

Then open: **http://localhost:8501**

---

## Manual Startup (2 Terminals)

**Terminal 1 - Backend:**
```bash
cd /Users/I774568/Documents/logfire-workshop/management-system
python -m src.services.orchestrator --mock
```

**Terminal 2 - UI:**
```bash
cd /Users/I774568/Documents/logfire-workshop/management-system
streamlit run src/ui/app.py
```

---

## What You'll See

### 1. Backend Logs (Terminal 1)
```
============================================================
Starting Email Triage System...
============================================================

Active Services:
  • Mock Email Generator
  • Task Processor (Groq LLM)
  • Capacity Retry Service

📊 Open Streamlit UI: streamlit run src/ui/app.py
🛑 Press Ctrl+C to stop
============================================================

📧 Generated mock email: 'Need commercial auto insurance...' from John Customer
Processing email: Need commercial auto insurance...
✅ Extraction Successful!
Category: commercial_auto
Urgency Level: 3
Confidence: 90.00%
Optimal agent for task 1: Sarah Johnson (current load: 1/5)
Task 1 assigned to Sarah Johnson
```

### 2. Streamlit UI (Browser)

**Manager Dashboard:**
- 📊 Metrics at top (Tasks Today, Pending, Active, Completed)
- 🔔 **Pending Tasks** tab - View and reassign
- 📋 **All Tasks** tab - Filter and search
- 👥 **Agents** tab - Monitor workloads
- 📈 **Analytics** tab - Charts
- ❌ **Failed Tasks** tab - Error recovery

**Agent Workspace:**
- Select agent from dropdown
- View assigned tasks (sorted by urgency)
- Click "✅ Complete" to finish tasks
- View full email content

---

## Testing the Full Flow

### Test 1: Watch Email Process (3 min)

1. Start system
2. Wait for mock email (30-90 seconds)
3. Watch logs show extraction
4. Check Manager Dashboard → Pending Tasks
5. Task appears with AI-extracted data

### Test 2: Agent Completes Task (1 min)

1. Switch to Agent Workspace
2. Select agent (e.g., "Sarah Johnson")
3. Click "✅ Complete" on a task
4. Task disappears
5. Agent's active count decrements

### Test 3: Manager Reassignment (2 min)

1. Manager Dashboard → Pending Tasks
2. Click "Reassign" on any task
3. Select different agent
4. Enter reason
5. Confirm
6. Workloads rebalance

---

## Stop the System

Press **Ctrl+C** in Terminal 1 (backend) and Terminal 2 (UI).

---

## Troubleshooting

**No tasks appearing?**
```bash
# Check if services are running
ps aux | grep orchestrator
ps aux | grep streamlit
```

**Test LLM extraction:**
```bash
export GROQ_API_KEY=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
python scripts/test_llm.py
```

**View logs:**
```bash
tail -f logs/triage_$(date +%Y-%m-%d).log
```

**Run full test suite:**
```bash
export GROQ_API_KEY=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
python tests/test_integration.py
```

---

## Key Files

| File | Purpose |
|------|---------|
| [MVP_COMPLETE.md](MVP_COMPLETE.md) | Full production MVP documentation |
| [TESTING_GUIDE.md](TESTING_GUIDE.md) | Comprehensive testing walkthrough |
| [start.sh](start.sh) | Automated startup script |
| [tests/test_integration.py](tests/test_integration.py) | Full test suite (all passing ✅) |

---

## System Status: ✅ PRODUCTION READY

All features complete. All tests passing. Ready for 5-day PoV!

**Start now:** `./start.sh`
