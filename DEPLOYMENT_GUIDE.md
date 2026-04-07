# 5-Day Proof of Value (PoV) Deployment Guide

## Executive Summary

This guide provides step-by-step instructions for deploying the Email Triage & Load Balancing System for a 5-day trial at an insurance agency. The system will demonstrate automated email classification, intelligent task routing, and real-time workload management.

---

## Pre-Deployment Checklist

### Infrastructure Requirements

- [ ] **Hardware**: Standard laptop/desktop (8GB+ RAM recommended)
- [ ] **Operating System**: macOS, Linux, or Windows with WSL2
- [ ] **Python**: Version 3.11 or higher
- [ ] **Internet**: For initial setup (Ollama model download ~4GB)
- [ ] **Email Account**: IMAP-enabled inbox (Gmail, Outlook, etc.)

### Credentials Needed

- [ ] Email IMAP hostname and port
- [ ] Email username (full email address)
- [ ] App-specific password (NOT your main email password)
  - Gmail: [Generate App Password](https://support.google.com/accounts/answer/185833)
  - Outlook: [Create App Password](https://support.microsoft.com/en-us/account-billing/using-app-passwords-with-apps-that-don-t-support-two-step-verification-5896ed9b-4263-e681-128a-a6f2979a7944)

---

## Day 0: Initial Setup (2-3 hours)

### Step 1: Install Core Dependencies

#### Install Python 3.11+

**macOS** (using Homebrew):
```bash
brew install python@3.11
python3.11 --version
```

**Ubuntu/Debian**:
```bash
sudo apt update
sudo apt install python3.11 python3.11-venv python3.11-dev
```

**Windows** (WSL2):
```bash
# Follow Ubuntu instructions above
```

#### Install Ollama

**macOS/Linux**:
```bash
curl -fsSL https://ollama.ai/install.sh | sh
```

**Windows**: Download from [ollama.ai](https://ollama.ai/)

**Verify Installation**:
```bash
ollama --version
```

### Step 2: Download LLM Model

```bash
# Start Ollama service (if not auto-started)
ollama serve &

# Download Qwen2 7B model (~4GB download)
ollama pull qwen2:7b

# Verify model is ready
ollama list
```

**Expected Output**:
```
NAME                ID              SIZE    MODIFIED
qwen2:7b            abc123def456    3.8 GB  5 minutes ago
```

### Step 3: Setup Application

```bash
# Navigate to project directory
cd /path/to/management-system

# Create virtual environment
python3.11 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -e .

# Verify installation
python -c "import sqlmodel, pydantic_ai, streamlit; print('✅ All dependencies installed')"
```

### Step 4: Configure Environment

```bash
# Copy environment template
cp .env.example .env

# Edit configuration
nano .env  # or use your preferred editor
```

**Required Configuration** (`.env`):

```bash
# Email Settings (Example for Gmail)
EMAIL_HOST=imap.gmail.com
EMAIL_PORT=993
EMAIL_USER=agency@yourdomain.com
EMAIL_PASSWORD=your_16_char_app_password  # Generate from Google Account
EMAIL_USE_SSL=true
EMAIL_FOLDER=INBOX

# Ollama Settings
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2:7b
OLLAMA_TIMEOUT=30

# Database
DATABASE_URL=sqlite:///./data/triage.db

# Application
POLLING_INTERVAL_SECONDS=30
MAX_CONCURRENT_PROCESSING=5
LOG_LEVEL=INFO
```

**Important**: Replace `EMAIL_USER` and `EMAIL_PASSWORD` with actual credentials.

### Step 5: Test Connections

**Test Ollama Connection**:
```bash
curl http://localhost:11434/api/tags
# Should return JSON with available models
```

**Test IMAP Connection**:
```bash
python scripts/test_imap.py
```

**Expected Output**:
```
==============================================================
Testing IMAP Connection
==============================================================

Host: imap.gmail.com:993
User: agency@yourdomain.com
Folder: INBOX

--------------------------------------------------------------
Connecting to IMAP server...
✅ Connected to server
✅ Login successful

Available folders:
  • INBOX
  • [Gmail]/Sent Mail
  • [Gmail]/Drafts

✅ Folder selected
✅ Found 3 unseen email(s)
✅ Test completed successfully!
==============================================================
```

If connection fails, troubleshoot credentials or firewall settings.

### Step 6: Initialize Database

```bash
# Create database tables
python -m src.cli init-db

# Seed demo agents
python -m src.cli seed-agents

# Verify agents created
python -m src.cli stats
```

**Expected Output**:
```
=== Database Statistics ===
Total Agents: 5
Total Tasks: 0

=== Agent Details ===
Sarah Johnson: 0/5 tasks | Specialties: commercial_auto, workers_comp, liability
Michael Chen: 0/7 tasks | Specialties: personal_auto, property
Emily Rodriguez: 0/4 tasks | Specialties: life_insurance, health
David Thompson: 0/6 tasks | Specialties: generalist
Lisa Williams: 0/8 tasks | Specialties: claim, policy_change, quote_request
```

### Step 7: Test LLM Extraction

```bash
python scripts/test_llm.py
```

**Expected Output**:
```
============================================================
Testing LLM Extraction
============================================================

Email Subject: Need commercial auto insurance for fleet
Email From: John Customer <john.customer@example.com>

------------------------------------------------------------
Processing with Ollama...
------------------------------------------------------------

✅ Extraction Successful!

Category: commercial_auto
Urgency Level: 3 (1=Low, 4=Critical)
Confidence: 89.00%

Summary:
Customer requesting insurance quotes for a fleet of 5 delivery trucks.
Needs coverage urgently as business operations starting next week.

Extracted Entities:
  • business_name: ABC Delivery Services
  • phone_number: (555) 123-4567
  • vehicle_count: 5
  • vin_1: 1FTFW1E89NFA12345

============================================================
```

---

## Day 1-3: Trial Period

### Starting the System

#### Option A: Manual Startup (Recommended for PoV)

**Terminal 1 - Backend**:
```bash
cd /path/to/management-system
source venv/bin/activate
python -m src.services.orchestrator
```

**Terminal 2 - UI**:
```bash
cd /path/to/management-system
source venv/bin/activate
streamlit run src/ui/app.py
```

**Terminal 3 - Monitor Logs** (optional):
```bash
tail -f logs/triage_$(date +%Y-%m-%d).log
```

#### Option B: Using Start Scripts

```bash
# Make scripts executable
chmod +x scripts/deploy.sh

# Run deployment script
./scripts/deploy.sh

# Start all services
./start_all.sh
```

### Accessing the Dashboard

Open browser to: **http://localhost:8501**

**Manager View**:
- View: "Manager Dashboard"
- Features: Task overview, reassignment, agent monitoring

**Agent View**:
- View: "Agent Workspace"
- Select agent from dropdown
- Mark tasks as complete

### Sending Test Emails

Use your personal email to send test messages to the configured inbox:

**Test Case 1: Commercial Auto**
```
Subject: Need insurance for delivery trucks

Hi, I need quotes for insuring 3 Ford F-150s for my delivery business.
Business name: Fast Deliveries LLC
Contact: John Doe, (555) 123-4567
VIN: 1FTFW1E89NFA12345

Thanks!
```

**Expected Result**: 
- Category: `commercial_auto`
- Urgency: 2-3
- Assigned to: Sarah Johnson or generalist

**Test Case 2: Urgent Claim**
```
Subject: URGENT - Car accident claim

I was in an accident this morning and need to file a claim immediately.
Policy #: POL-2024-12345
Location: Highway 95, Miami, FL
Date/Time: Today, 9:00 AM

Please call me ASAP at (555) 987-6543.
```

**Expected Result**:
- Category: `claim`
- Urgency: 4 (Critical)
- Assigned to: Lisa Williams (claim specialist)

**Test Case 3: General Inquiry**
```
Subject: Question about life insurance options

Hi, I'm interested in learning more about your life insurance policies.
Can someone send me information?

Thanks,
Jane Smith
jane@example.com
```

**Expected Result**:
- Category: `life_insurance`
- Urgency: 1 (Low)
- Assigned to: Emily Rodriguez (life insurance specialist)

### Monitoring System Performance

**View Real-Time Logs**:
```bash
tail -f logs/triage_*.log | grep -E "(SUCCESS|ERROR|WARNING)"
```

**Check Database Stats**:
```bash
python -m src.cli stats
```

**Inspect Specific Task**:
```bash
sqlite3 data/triage.db
SELECT id, subject, category, urgency_level, status 
FROM tasks 
ORDER BY received_at DESC 
LIMIT 10;
```

---

## Day 4: Review & Tuning

### Analyzing Performance

**Generate Metrics Report**:
```bash
sqlite3 data/triage.db << 'EOF'
SELECT 
    category,
    COUNT(*) as total,
    AVG(urgency_level) as avg_urgency,
    AVG(processing_duration_ms/1000.0) as avg_processing_seconds,
    AVG(routing_confidence) as avg_confidence
FROM tasks
WHERE received_at >= datetime('now', '-3 days')
GROUP BY category
ORDER BY total DESC;
EOF
```

### Common Adjustments

#### 1. Category Misclassifications

If LLM consistently misclassifies a specific type of email:

**Edit**: `src/services/task_processor.py`

Add more examples to system prompt:
```python
def _get_system_prompt(self) -> str:
    return """...
    
ADDITIONAL EXAMPLES:
- "I need to add a vehicle to my policy" → category: policy_change, urgency: 3
- "What's my premium payment?" → category: general_inquiry, urgency: 1
...
"""
```

#### 2. Urgency Miscalibration

If urgency levels seem off:

Edit the urgency rules in system prompt:
```python
URGENCY LEVELS (FLORIDA SPECIFIC):
1 (Low): General inquiries, information requests
2 (Medium): Quote requests without time pressure
3 (High): Policy changes needed within 7 days, upcoming renewals
4 (Critical): Claims, accidents, compliance deadlines (FL hurricane season!), lapses in coverage
```

#### 3. Agent Overload

If one agent is consistently overloaded:

**Option A**: Increase max capacity
```bash
sqlite3 data/triage.db
UPDATE agents SET max_concurrent_tasks = 10 WHERE name = 'Sarah Johnson';
```

**Option B**: Add another agent with same specialties
```python
# scripts/add_agent.py
from src.core.database import get_sync_session
from src.models.database import Agent

agent = Agent(
    name="New Agent",
    email="new@agency.com",
    specialties=["commercial_auto", "liability"],  # Copy from overloaded agent
    max_concurrent_tasks=7
)

with get_sync_session() as session:
    session.add(agent)
    session.commit()
```

---

## Day 5: Demo & Handoff

### Preparing for Client Demo

#### 1. Clean Demo Data

```bash
# Backup existing data
cp data/triage.db data/triage_backup_$(date +%Y%m%d).db

# Optional: Reset tasks for clean demo
sqlite3 data/triage.db << 'EOF'
DELETE FROM task_history;
DELETE FROM failed_tasks;
DELETE FROM tasks;
UPDATE agents SET current_active_tasks = 0;
EOF
```

#### 2. Create Demo Script

Send 5-10 diverse test emails covering different categories and urgencies. Wait 2-3 minutes, then open dashboard to show:

1. **Manager View**:
   - All tasks automatically classified
   - Intelligent routing to specialized agents
   - Balanced workload distribution
   - Override capability demo

2. **Agent View**:
   - Agent-specific task list
   - Email details with extracted entities
   - One-click completion

#### 3. Export Analytics

```bash
# Generate summary report
python -c "
from src.core.database import get_sync_session
from sqlmodel import select, func
from src.models.database import Task, Agent
import json

with get_sync_session() as session:
    total_tasks = session.exec(select(func.count(Task.id))).one()
    avg_processing = session.exec(select(func.avg(Task.processing_duration_ms))).one()
    
    category_dist = session.exec(
        select(Task.category, func.count(Task.id))
        .group_by(Task.category)
    ).all()
    
    report = {
        'total_tasks_processed': total_tasks,
        'avg_processing_time_seconds': round(avg_processing/1000, 2) if avg_processing else 0,
        'category_distribution': dict(category_dist),
        'total_agents': session.exec(select(func.count(Agent.id))).one()
    }
    
    print(json.dumps(report, indent=2))
" > pov_report.json

cat pov_report.json
```

### Client Training

**Manager Training** (15 minutes):
1. Navigate to Manager Dashboard
2. Explain each metric (tasks today, pending, active, completed)
3. Show how to override routing:
   - Click "Reassign" on any task
   - Select different agent
   - Provide reason
4. Demonstrate task details view
5. Review agent workloads in "Agents" tab

**Agent Training** (10 minutes):
1. Navigate to Agent Workspace
2. Select agent from dropdown
3. Show task list sorted by urgency
4. Demonstrate:
   - Viewing full email
   - Reading extracted entities
   - Clicking "Complete" button
5. Explain auto-refresh (dashboard updates every 5 seconds)

### Handoff Documentation

Provide client with:

- [ ] **README.md** - Full documentation
- [ ] **ARCHITECTURE.md** - System design details
- [ ] **.env.example** - Configuration template
- [ ] **scripts/** - Utility scripts for management
- [ ] **PoV Report** - Performance summary from trial
- [ ] **Training video** - Screen recording of dashboard usage (optional)

---

## Post-PoV: Production Roadmap

### Phase 1: Stability (Weeks 1-2)
- [ ] Monitor error logs daily
- [ ] Tune LLM prompts based on misclassifications
- [ ] Adjust agent capacities
- [ ] Add more agents as needed

### Phase 2: Enhancement (Weeks 3-4)
- [ ] Implement email auto-replies ("We received your request...")
- [ ] Add sentiment analysis for detecting frustrated customers
- [ ] Create custom categories specific to agency needs

### Phase 3: Scale (Month 2+)
- [ ] Migrate to PostgreSQL for better concurrency
- [ ] Add Redis queue for distributed processing
- [ ] Implement webhooks for external integrations (CRM, etc.)
- [ ] Deploy to cloud (AWS/GCP) with proper monitoring

---

## Troubleshooting Guide

### Issue: "No module named 'src'"

**Solution**:
```bash
# Ensure you're in project root
cd /path/to/management-system

# Reinstall in editable mode
pip install -e .
```

### Issue: Ollama connection refused

**Solution**:
```bash
# Check if Ollama is running
ps aux | grep ollama

# Start Ollama
ollama serve &

# Verify it's listening
curl http://localhost:11434/api/tags
```

### Issue: Tasks stuck in PENDING

**Solution**:
```bash
# Check agent availability
python -m src.cli stats

# Manually route stuck task
python << 'EOF'
from src.core.database import get_sync_session
from src.services.agent_router import AgentRouter
from src.models.database import Task

with get_sync_session() as session:
    task = session.get(Task, 1)  # Replace 1 with actual task ID
    router = AgentRouter()
    router.route_task(task, session)
EOF
```

### Issue: Dashboard not loading

**Solution**:
```bash
# Check if Streamlit is running
ps aux | grep streamlit

# Check port availability
lsof -i :8501

# Restart Streamlit
streamlit run src/ui/app.py --server.port=8501
```

---

## Support Contacts

**Technical Issues**:
- Check logs: `logs/triage_$(date +%Y-%m-%d).log`
- Review documentation: `README.md`, `ARCHITECTURE.md`
- Database inspection: `sqlite3 data/triage.db`

**Emergency Restart**:
```bash
# Stop all services
pkill -f "orchestrator"
pkill -f "streamlit"

# Restart
python -m src.services.orchestrator &
streamlit run src/ui/app.py &
```

---

## Success Metrics

Track these KPIs during the 5-day trial:

- [ ] **Email Detection Latency**: < 30 seconds
- [ ] **LLM Processing Time**: < 5 seconds per email
- [ ] **Routing Accuracy**: > 85% (measured by manual overrides)
- [ ] **Agent Satisfaction**: Survey agents on workload balance
- [ ] **Manager Time Saved**: Compare manual triage time vs. override time

---

**Document Version**: 1.0  
**Last Updated**: 2026-04-07  
**Prepared For**: 5-Day Insurance Agency PoV Trial
