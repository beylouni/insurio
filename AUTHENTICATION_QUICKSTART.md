# Quick Start: Authentication Preview

## Overview

I've added authentication to the Email Triage System! The preview now includes:
- ✅ **Login page** with username/password
- ✅ **Role-based access** (Admin, Manager, Agent)
- ✅ **Session management** (stays logged in)
- ✅ **User info in sidebar** with logout button

---

## 🚀 Try It Now

Run the authenticated preview:

```bash
cd /Users/I774568/Documents/logfire-workshop/management-system
streamlit run preview_ui_mock.py
```

**Open**: http://localhost:8501

---

## 🔑 Demo Credentials

### Admin Account (Full Access)
- **Username**: `admin`
- **Password**: `admin123`
- **Access**: Manager Dashboard + Agent Workspace

### Manager Account
- **Username**: `manager`  
- **Password**: `manager123`
- **Access**: Manager Dashboard + Agent Workspace

### Agent Accounts
**Sarah Johnson:**
- **Username**: `sarah`
- **Password**: `sarah123`
- **Access**: Agent Workspace only (sees her 3 assigned tasks)

**Michael Chen:**
- **Username**: `michael`
- **Password**: `michael123`
- **Access**: Agent Workspace only (sees his 2 assigned tasks)

---

## 🎯 What's Different

### Before Authentication:
```
[Start App] → [Dashboard Immediately]
```

### After Authentication:
```
[Start App] → [Login Page] → [Enter Credentials] → [Dashboard]
              ↓
         Session stored
         User role determines access
         Logout button in sidebar
```

---

## 📸 What You'll See

### 1. Login Page
- Clean login form with username/password
- "Sign In" button
- Demo credentials expandable section
- Error messages for invalid credentials

### 2. After Login (Admin/Manager)
**Sidebar shows:**
```
📧 Email Triage System
---
👤 Admin User
📧 admin@agency.com
🎭 Role: Admin
[🚪 Logout]
```

**Main area:**
- Can access both Manager Dashboard and Agent Workspace
- Full permissions to reassign tasks, view analytics

### 3. After Login (Agent)
**Sidebar shows:**
```
📧 Email Triage System
👋 Welcome, Sarah Johnson!
You're viewing your agent workspace.
---
👤 Sarah Johnson
📧 sarah.johnson@agency.com
🎭 Role: Agent
[🚪 Logout]
```

**Main area:**
- Agent Workspace only (no Manager Dashboard access)
- Sees only their assigned tasks

---

## 🔒 Security Features (Current Implementation)

### ✅ Implemented:
1. **Password Hashing**: SHA256 (basic for demo)
2. **Session State**: Streamlit session_state
3. **Role-Based Access**: Admin, Manager, Agent roles
4. **Logout Functionality**: Clears session
5. **Protected Routes**: Pages check authentication

### 🚧 For Production (See AUTHENTICATION_DESIGN.md):
- Bcrypt password hashing (stronger)
- Database-backed sessions
- OAuth2 (Google, Microsoft)
- Password reset via email
- 2FA/MFA
- Audit logging
- Rate limiting

---

## 🧪 Testing Authentication

### Test 1: Login as Admin
```
1. Start app: streamlit run preview_ui_mock.py
2. Enter: admin / admin123
3. Verify: Can access Manager Dashboard
4. Verify: Sidebar shows "Role: Admin"
```

### Test 2: Login as Agent
```
1. Click logout (or refresh page)
2. Enter: sarah / sarah123
3. Verify: Only sees Agent Workspace
4. Verify: Sidebar shows "Role: Agent"
5. Try: Radio button only shows "Agent Workspace"
```

### Test 3: Invalid Credentials
```
1. Enter: admin / wrongpassword
2. Verify: Error message appears
3. Verify: Not logged in
```

### Test 4: Session Persistence
```
1. Login as manager / manager123
2. Navigate between views
3. Verify: Still logged in
4. Refresh browser (F5)
5. Verify: Session lost (Streamlit limitation)
```

---

## 📁 Files Created

### 1. Authentication Module
**File**: `src/core/auth_simple.py`

Simple authentication implementation:
- In-memory user database (5 demo users)
- Password hashing with SHA256
- Session management with Streamlit
- Role-based access control

### 2. Updated Preview UI
**File**: `preview_ui_mock.py` (modified)

Now includes:
- Login page requirement
- User info in sidebar
- Role-based navigation
- Logout button

### 3. Design Document
**File**: `AUTHENTICATION_DESIGN.md`

Complete authentication architecture:
- Database schema (users, sessions, audit_log)
- OAuth2 integration (Google, Microsoft)
- Bcrypt password hashing
- Advanced security features
- Migration guide

### 4. Auth Models
**File**: `src/models/auth.py`

SQLModel models for production:
- User model with OAuth fields
- Session model with expiration
- AuditLog model for security events

---

## 🎨 UI Flow

### Login Flow
```
┌─────────────────┐
│   Login Page    │
│  ┌───────────┐  │
│  │ Username  │  │
│  │ Password  │  │
│  └───────────┘  │
│  [  Sign In  ]  │
└─────────────────┘
        ↓
  Valid credentials?
        ↓
   ┌────┴────┐
   │  Yes    │  No → Error message
   └────┬────┘
        ↓
┌───────────────────┐
│  Store in session │
│  - authenticated  │
│  - user info      │
│  - role           │
└───────────────────┘
        ↓
┌───────────────────┐
│    Dashboard      │
│  Based on role    │
└───────────────────┘
```

### Role Access Matrix
```
┌─────────────┬────────┬─────────┬───────┐
│ Feature     │ Admin  │ Manager │ Agent │
├─────────────┼────────┼─────────┼───────┤
│ Manager Tab │   ✅   │   ✅    │  ❌   │
│ Agent Tab   │   ✅   │   ✅    │  ✅   │
│ Reassign    │   ✅   │   ✅    │  ❌   │
│ Analytics   │   ✅   │   ✅    │  ❌   │
│ View All    │   ✅   │   ✅    │  ❌   │
│ View Own    │   ✅   │   ✅    │  ✅   │
└─────────────┴────────┴─────────┴───────┘
```

---

## 🔧 Customization

### Add New Users

Edit `src/core/auth_simple.py`:

```python
USERS_DB = {
    # ... existing users ...
    "newuser": {
        "password_hash": hashlib.sha256("newpassword".encode()).hexdigest(),
        "full_name": "New User",
        "email": "newuser@agency.com",
        "role": "agent",  # or "manager" or "admin"
    },
}
```

### Change Password Requirements

```python
def authenticate(username: str, password: str) -> Optional[dict]:
    """Authenticate user with username and password."""
    
    # Add password strength check
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters")
    
    # ... rest of authentication logic
```

### Customize Login Page

Edit the `login_page()` function in `src/core/auth_simple.py`:
- Change colors with CSS
- Add company logo
- Customize error messages
- Add "Remember me" checkbox

---

## 🚀 Next Steps: Production Authentication

For a production-ready system, see **[AUTHENTICATION_DESIGN.md](AUTHENTICATION_DESIGN.md)** which includes:

### Phase 1: Database-Backed Auth
```bash
# 1. Add bcrypt dependency
pip install bcrypt

# 2. Run database migration
python -m src.cli migrate-auth

# 3. Create admin user
python -m src.cli create-user \
    --username admin \
    --password SecurePass123! \
    --role admin
```

### Phase 2: OAuth2 Integration
```bash
# 1. Set up Google OAuth
# - Get credentials from Google Cloud Console
# - Add to .env: GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET

# 2. Set up Microsoft OAuth
# - Get credentials from Azure Portal
# - Add to .env: MICROSOFT_CLIENT_ID, MICROSOFT_CLIENT_SECRET

# 3. Install OAuth dependencies
pip install authlib httpx
```

### Phase 3: Advanced Features
- Email verification
- Password reset
- 2FA/TOTP
- Session management UI
- Audit logs
- Rate limiting

---

## 📊 Comparison: Simple vs. Production Auth

| Feature | Simple (Current) | Production (Design) |
|---------|-----------------|---------------------|
| **Storage** | In-memory dict | SQLite/PostgreSQL |
| **Hashing** | SHA256 | Bcrypt (12 rounds) |
| **Sessions** | Streamlit state | Database + tokens |
| **OAuth** | ❌ | Google + Microsoft |
| **Audit Log** | ❌ | Full event tracking |
| **Password Reset** | ❌ | Email-based |
| **2FA** | ❌ | TOTP support |
| **Rate Limiting** | ❌ | Redis-based |
| **Security** | Demo only | Production-grade |

---

## 🔍 Troubleshooting

### Issue: "Module not found: src.core.auth_simple"

**Solution**:
```bash
# Make sure you installed the package
uv pip install -e .

# Or add to PYTHONPATH
export PYTHONPATH=/Users/I774568/Documents/logfire-workshop/management-system:$PYTHONPATH
```

### Issue: Session lost after refresh

**Limitation**: Streamlit's session state is browser-based and doesn't persist across page refreshes.

**Solution** (for production):
- Use database-backed sessions
- Store session token in browser cookie
- Check token on app startup

### Issue: Can't access Manager Dashboard as agent

**Expected Behavior**: Agents should only see Agent Workspace.

**Verify**:
```python
# Check user role in session
st.write(st.session_state.user["role"])  # Should be "agent"
```

---

## 🎓 Learning Resources

### Understanding the Code

1. **Start here**: `src/core/auth_simple.py`
   - `authenticate()` - Checks username/password
   - `login_page()` - Renders login UI
   - `require_auth()` - Protects pages

2. **Then read**: `preview_ui_mock.py`
   - `init_session_state()` - Sets up auth state
   - `show_user_info_sidebar()` - Shows user info
   - `require_auth()` - Blocks unauthenticated users

3. **For production**: `AUTHENTICATION_DESIGN.md`
   - Complete architecture
   - OAuth2 flows
   - Security best practices

---

## 📝 Summary

You now have a **working authentication system** for the Email Triage UI!

**Try it**: `streamlit run preview_ui_mock.py`

**Login as**:
- `admin` / `admin123` → Full access
- `sarah` / `sarah123` → Agent view only

**Features**:
- ✅ Username/password login
- ✅ Role-based access (admin, manager, agent)
- ✅ Session management
- ✅ Logout functionality
- ✅ User info display

**Next**: Read `AUTHENTICATION_DESIGN.md` for production deployment with OAuth2, database sessions, and advanced security.

---

**Happy Testing!** 🚀
