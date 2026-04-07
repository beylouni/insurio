# 🎯 Production MVP - Complete Testing Guide

## ✅ What's Been Built

Your Email Triage System now has **ALL production MVP features**:

### Core Features
1. ✅ **Mock Email Generator** - Simulates incoming emails without IMAP
2. ✅ **Groq LLM Processing** - Fast AI-powered email classification
3. ✅ **Intelligent Routing** - Load-balanced agent assignment
4. ✅ **Agent Workspace** - Complete task functionality
5. ✅ **Manager Dashboard** - Task reassignment + oversight
6. ✅ **Capacity Retry Service** - Auto-retry pending tasks
7. ✅ **Failed Task Recovery** - Manual review UI for errors
8. ✅ **Real-Time UI** - Auto-refresh every 5 seconds

---

## 🚀 Quick Start (3 Steps)

### Step 1: Initialize Database

```bash
cd /Users/I774568/Documents/logfire-workshop/management-system

# Initialize database and create demo agents
python -m src.cli init-db
python -m src.cli seed-agents

# Verify setup
python -m src.cli stats
```

**Expected Output:**
```
=== Database Statistics ===
Total Agents: 5
Total Tasks: 0

=== Agent Details ===
Sarah Johnson: 0/5 tasks | Specialties: commercial_auto, workers_comp, liability
Michael Chen: 0/7 tasks | Specialties: personal_auto, property
...
```

---

### Step 2: Start the System

**Option A: Automated Startup (Recommended)**

```bash
./start.sh
```

Choose option 1 for full system (Backend + UI).

**Option B: Manual Startup (2 Terminals)**

**Terminal 1 - Backend Services:**
```bash
python -m src.services.orchestrator --mock
```

**Terminal 2 - Streamlit UI:**
```bash
streamlit run src/ui/app.py
```

---

### Step 3: Access Dashboard

Open browser: **http://localhost:8501**

---

## 🧪 Complete Testing Workflow

### Test 1: End-to-End Email Processing

#### What Happens:
1. Mock generator creates email every 30-90 seconds
2. Email goes to task queue
3. Task processor extracts data using Groq
4. Router assigns to optimal agent
5. Task appears in UI

#### How to Test:

1. **Start backend** (Terminal 1):
   ```bash
   python -m src.services.orchestrator --mock
   ```

   **Watch for:**
   ```
   📧 Generated mock email: 'Need commercial auto insurance...' from John Customer
   Processing email: Need commercial auto insurance...
   ✅ Extraction Successful!
   Category: commercial_auto
   Urgency Level: 3
   Optimal agent for task 1: Sarah Johnson (current load: 1/5)
   Task 1 assigned to Sarah Johnson
   ```

2. **Open UI** (Terminal 2):
   ```bash
   streamlit run src/ui/app.py
   ```

3. **Verify in Manager Dashboard:**
   - Go to Manager Dashboard
   - Check "Pending Tasks" tab
   - Task should appear with:
     - ✅ Category extracted
     - ✅ Urgency level
     - ✅ Assigned to correct agent
     - ✅ Summary generated

---

### Test 2: Agent Workspace - Complete Task

#### What Happens:
- Agent views assigned tasks
- Agent marks task complete
- Agent's workload decrements
- Task status changes to COMPLETED

#### How to Test:

1. **Open Agent Workspace** in UI
2. **Select agent** (e.g., "Sarah Johnson")
3. **View assigned tasks**
4. **Click "✅ Complete"** on a task
5. **Verify:**
   - Task disappears from active list
   - Agent's active task count decreases
   - Go to "All Tasks" tab → filter by "COMPLETED"
   - Task shows as completed with timestamp

---

### Test 3: Manager Reassignment

#### What Happens:
- Manager overrides AI routing
- Task moves to different agent
- Old agent's workload decrements
- New agent's workload increments
- History is recorded

#### How to Test:

1. **Go to Manager Dashboard → Pending Tasks**
2. **Click "Reassign"** on any task
3. **Select different agent** from dropdown
4. **Enter reason:** "Agent has specific expertise"
5. **Click "Confirm Reassignment"**
6. **Verify:**
   - Task shows new agent assignment
   - Old agent's count decreased
   - New agent's count increased
   - Task marked as "manually_overridden = true"

---

### Test 4: Capacity Overflow

#### What Happens:
- All agents reach max capacity
- New task marked as PENDING_CAPACITY
- Capacity retry service checks every 60s
- Task auto-routes when agent available

#### How to Test:

1. **Manually assign tasks to fill all agents:**
   ```bash
   python scripts/add_demo_tasks.py
   # Run multiple times until all agents at capacity
   ```

2. **Wait for new mock email** to generate

3. **Check logs:**
   ```
   ⚠️ All agents with specialty 'commercial_auto' are at capacity
   Task X marked as PENDING_CAPACITY
   ```

4. **Go to Manager Dashboard → Pending Tasks**
   - Task shows "⚠️ Pending Capacity" status

5. **Complete a task as an agent**

6. **Wait 60 seconds** (capacity retry service runs)

7. **Check logs:**
   ```
   Found 1 tasks waiting for capacity
   Retrying task X...
   ✅ Successfully routed task X
   ```

8. **Verify in UI:**
   - Task now shows as ROUTED
   - Assigned to available agent

---

### Test 5: Failed Task Recovery

#### What Happens:
- LLM extraction fails (simulated)
- Task stored in FailedTask table
- Manager can review in UI
- Manager can retry or dismiss

#### How to Test:

1. **Simulate failed task** (edit task_processor.py temporarily):
   ```python
   # Add to extract_task_data() before LLM call:
   if "FAIL" in email_content.subject:
       raise Exception("Simulated LLM failure")
   ```

2. **Create email with "FAIL" in subject:**
   ```python
   # Run in Python console:
   from src.models.llm import EmailContent
   from src.services.task_processor import TaskProcessor
   import asyncio

   async def test():
       processor = TaskProcessor(asyncio.Queue())
       email = EmailContent(
           sender_email="test@example.com",
           subject="FAIL - Test failure",
           body="This should fail"
       )
       await processor.extract_task_data(email)

   asyncio.run(test())
   ```

3. **Check Manager Dashboard → Failed Tasks tab:**
   - Failed task appears
   - Shows error message
   - Shows raw email data
   - Can click "Retry" or "Dismiss"

---

### Test 6: Multiple Email Categories

#### How to Test:

Wait for mock generator to create diverse emails, or manually trigger:

**Expected Categories:**
- ✅ Commercial Auto
- ✅ Workers Comp
- ✅ Life Insurance
- ✅ Property/Home
- ✅ General Liability
- ✅ Claims
- ✅ Policy Changes
- ✅ Personal Auto

**Verify:**
1. Each category routes to agent with matching specialty
2. Analytics tab shows category distribution
3. Urgency levels correctly assigned (1-4)

---

## 📊 Metrics to Track

### Dashboard Metrics (Top of Manager Dashboard)

| Metric | What to Verify |
|--------|----------------|
| **Tasks Today** | Increments with each processed email |
| **Pending** | Shows unassigned + pending capacity |
| **Active** | Shows ROUTED + IN_PROGRESS tasks |
| **Completed Today** | Increments when agents complete tasks |
| **Avg Processing Time** | Should be 1-3 seconds (Groq is fast!) |

---

### Agent Workload Balance

**Go to Manager Dashboard → Agents tab**

Verify:
- Agents with more tasks get fewer new assignments
- No agent exceeds max_concurrent_tasks
- Specialties correctly displayed
- Availability status accurate

---

## 🎬 Demo Scenario (5-Minute Walk-Through)

### Setup (1 minute)
1. Start backend: `python -m src.services.orchestrator --mock`
2. Start UI: `streamlit run src/ui/app.py`
3. Navigate to Manager Dashboard

### Scene 1: Email Arrives (2 minutes)
1. **Wait for mock email** (watch logs)
2. **Show in Manager Dashboard:**
   - Email appears in Pending Tasks
   - AI extracted category, urgency, summary
   - Auto-assigned to agent
3. **Click "Details"** to show full extraction

### Scene 2: Agent Workspace (1 minute)
1. **Switch to Agent Workspace**
2. **Select agent** who received task
3. **Show task details:**
   - Summary
   - Extracted entities (phone, VIN, etc.)
   - Full email body
4. **Click "✅ Complete"**
5. **Show task disappears**

### Scene 3: Manager Override (1 minute)
1. **Go back to Manager Dashboard**
2. **Wait for another email**
3. **Click "Reassign"**
4. **Select different agent**
5. **Show workload rebalancing**

---

## 🔍 Troubleshooting

### Issue: No mock emails generating

**Check:**
```bash
# Verify orchestrator is running with --mock flag
python -m src.services.orchestrator --mock

# Check logs for:
"Using MOCK EMAIL GENERATOR (no real IMAP connection)"
"Next email in X seconds..."
```

### Issue: Tasks not routing

**Check:**
```bash
# Verify agents exist
python -m src.cli stats

# Should show 5 agents with specialties
```

**Solution:**
```bash
python -m src.cli seed-agents
```

### Issue: Groq API errors

**Check:**
```bash
# Verify API key is set
grep GROQ_API_KEY .env

# Should show:
# GROQ_API_KEY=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
```

**Test extraction:**
```bash
python scripts/test_llm.py
```

### Issue: UI not updating

**Solution:**
- Auto-refresh is enabled by default (5 seconds)
- Manually refresh browser if needed
- Check "Auto-refresh (5s)" checkbox in sidebar

---

## 📈 Performance Expectations

| Metric | Expected Value |
|--------|----------------|
| **Email processing time** | 1-3 seconds |
| **LLM extraction time** | 0.5-2 seconds |
| **Routing decision time** | <100ms |
| **UI refresh rate** | Every 5 seconds |
| **Mock email frequency** | Every 30-90 seconds |
| **Capacity retry check** | Every 60 seconds |

---

## 🎯 Success Criteria

Your MVP is production-ready when:

- ✅ Mock emails generate automatically
- ✅ LLM extracts category + urgency correctly
- ✅ Tasks route to agents with matching specialty
- ✅ Agent workspace shows assigned tasks
- ✅ Agents can complete tasks
- ✅ Manager can reassign tasks
- ✅ Capacity overflow handled gracefully
- ✅ Failed tasks captured and reviewable
- ✅ UI updates in real-time
- ✅ All 3 services run concurrently

---

## 🚀 Next Steps (Real Email)

When ready to connect real email:

1. **Update .env:**
   ```bash
   EMAIL_HOST=imap.gmail.com
   EMAIL_PORT=993
   EMAIL_USER=your-agency@gmail.com
   EMAIL_PASSWORD=your_app_specific_password
   ```

2. **Test IMAP connection:**
   ```bash
   python scripts/test_imap.py
   ```

3. **Start with real email:**
   ```bash
   python -m src.services.orchestrator --real
   ```

---

## 📞 Support

For issues during testing:
1. Check logs in `logs/triage_*.log`
2. Run `python -m src.cli stats` to verify database state
3. Restart services if needed
4. Check Groq API usage: https://console.groq.com/usage

---

**Built with ❤️ for Insurance Agencies**  
*Complete production MVP - ready for 5-day PoV!*
