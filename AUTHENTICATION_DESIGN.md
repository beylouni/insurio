# Authentication & Authorization Design Document

## Overview

This document describes how to add authentication and user management to the Email Triage System, supporting:
1. **Traditional Auth**: Username + password with secure hashing
2. **OAuth2 Social Login**: Google (Gmail) and Microsoft (Outlook)
3. **Role-Based Access Control (RBAC)**: Manager vs. Agent permissions
4. **Session Management**: Secure, persistent sessions

---

## Architecture

### Authentication Flow

```mermaid
sequenceDiagram
    participant User
    participant Streamlit
    participant AuthService
    participant Database
    participant OAuth2Provider

    alt Username/Password Login
        User->>Streamlit: Enter credentials
        Streamlit->>AuthService: authenticate(username, password)
        AuthService->>Database: SELECT user WHERE username=?
        Database-->>AuthService: User record
        AuthService->>AuthService: verify_password(password, hashed_password)
        alt Valid credentials
            AuthService-->>Streamlit: Session token
            Streamlit->>Streamlit: Store session in st.session_state
            Streamlit-->>User: Redirect to dashboard
        else Invalid credentials
            AuthService-->>Streamlit: Authentication error
            Streamlit-->>User: Show error message
        end
    else OAuth2 Login (Google/Microsoft)
        User->>Streamlit: Click "Login with Google"
        Streamlit->>OAuth2Provider: Redirect to authorization URL
        OAuth2Provider-->>User: Show consent screen
        User->>OAuth2Provider: Approve access
        OAuth2Provider->>Streamlit: Redirect with authorization code
        Streamlit->>AuthService: exchange_code_for_token(code)
        AuthService->>OAuth2Provider: POST /token (exchange code)
        OAuth2Provider-->>AuthService: Access token + user info
        AuthService->>Database: SELECT or CREATE user
        AuthService-->>Streamlit: Session token
        Streamlit-->>User: Redirect to dashboard
    end
```

---

## Database Schema Changes

### New Tables

#### `users` Table
```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE,  -- NULL for OAuth-only users
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT,  -- NULL for OAuth-only users
    full_name TEXT,
    role TEXT NOT NULL DEFAULT 'agent',  -- 'manager', 'agent', 'admin'
    
    -- OAuth fields
    oauth_provider TEXT,  -- 'google', 'microsoft', NULL for local
    oauth_user_id TEXT,  -- Provider's user ID
    oauth_access_token TEXT,  -- Encrypted token
    oauth_refresh_token TEXT,  -- Encrypted token
    oauth_token_expires_at TIMESTAMP,
    
    -- Account status
    is_active BOOLEAN DEFAULT TRUE,
    is_email_verified BOOLEAN DEFAULT FALSE,
    email_verification_token TEXT,
    password_reset_token TEXT,
    password_reset_expires_at TIMESTAMP,
    
    -- Audit
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login_at TIMESTAMP,
    last_password_change_at TIMESTAMP,
    
    -- Link to agent profile (if user is an agent)
    agent_id INTEGER REFERENCES agents(id),
    
    CONSTRAINT valid_role CHECK (role IN ('admin', 'manager', 'agent'))
);

CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_oauth ON users(oauth_provider, oauth_user_id);
```

#### `sessions` Table
```sql
CREATE TABLE sessions (
    id TEXT PRIMARY KEY,  -- UUID
    user_id INTEGER NOT NULL REFERENCES users(id),
    token_hash TEXT NOT NULL,  -- Hashed session token
    ip_address TEXT,
    user_agent TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP NOT NULL,
    last_activity_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT fk_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX idx_sessions_token ON sessions(token_hash);
CREATE INDEX idx_sessions_user ON sessions(user_id);
```

#### `audit_log` Table
```sql
CREATE TABLE audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(id),
    action TEXT NOT NULL,  -- 'login', 'logout', 'password_change', 'task_reassign', etc.
    resource_type TEXT,  -- 'task', 'agent', 'user'
    resource_id INTEGER,
    ip_address TEXT,
    user_agent TEXT,
    details TEXT,  -- JSON with additional context
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_audit_user ON audit_log(user_id);
CREATE INDEX idx_audit_action ON audit_log(action);
CREATE INDEX idx_audit_created ON audit_log(created_at);
```

### Modified Tables

#### `agents` Table - Add User Link
```sql
ALTER TABLE agents ADD COLUMN user_id INTEGER REFERENCES users(id);
```

#### `tasks` Table - Track User Actions
```sql
ALTER TABLE tasks ADD COLUMN created_by_user_id INTEGER REFERENCES users(id);
ALTER TABLE tasks ADD COLUMN assigned_by_user_id INTEGER REFERENCES users(id);
```

---

## Implementation Components

### 1. Authentication Service

**Location**: `src/core/auth.py`

```python
"""Authentication and authorization service."""

import secrets
from datetime import datetime, timedelta
from typing import Optional

import bcrypt
from sqlmodel import Session, select

from src.models.auth import User, Session as UserSession, AuditLog


class AuthService:
    """Handle user authentication and session management."""
    
    def __init__(self, session: Session):
        self.session = session
        
    def hash_password(self, password: str) -> str:
        """Hash password using bcrypt."""
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
    
    def verify_password(self, password: str, password_hash: str) -> bool:
        """Verify password against hash."""
        return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))
    
    def authenticate_local(
        self, 
        username: str, 
        password: str,
        ip_address: Optional[str] = None
    ) -> Optional[User]:
        """Authenticate user with username/password."""
        # Find user
        statement = select(User).where(
            (User.username == username) | (User.email == username)
        )
        user = self.session.exec(statement).first()
        
        if not user:
            self._log_failed_login(username, ip_address, "user_not_found")
            return None
        
        if not user.is_active:
            self._log_failed_login(username, ip_address, "account_disabled")
            return None
        
        # Verify password
        if not user.password_hash:
            self._log_failed_login(username, ip_address, "oauth_only_user")
            return None
            
        if not self.verify_password(password, user.password_hash):
            self._log_failed_login(username, ip_address, "invalid_password")
            return None
        
        # Update last login
        user.last_login_at = datetime.utcnow()
        self.session.commit()
        
        self._log_audit(user.id, "login_success", ip_address=ip_address)
        
        return user
    
    def create_session(
        self,
        user: User,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        duration_hours: int = 24
    ) -> str:
        """Create a new session for user."""
        # Generate session token
        token = secrets.token_urlsafe(32)
        token_hash = bcrypt.hashpw(token.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        
        # Create session record
        session = UserSession(
            id=secrets.token_urlsafe(16),
            user_id=user.id,
            token_hash=token_hash,
            ip_address=ip_address,
            user_agent=user_agent,
            expires_at=datetime.utcnow() + timedelta(hours=duration_hours)
        )
        
        self.session.add(session)
        self.session.commit()
        
        # Return unhashed token (only time client sees it)
        return f"{session.id}:{token}"
    
    def validate_session(self, session_token: str) -> Optional[User]:
        """Validate session token and return user."""
        try:
            session_id, token = session_token.split(":", 1)
        except ValueError:
            return None
        
        # Find session
        statement = select(UserSession).where(UserSession.id == session_id)
        session = self.session.exec(statement).first()
        
        if not session:
            return None
        
        # Check expiration
        if session.expires_at < datetime.utcnow():
            self.session.delete(session)
            self.session.commit()
            return None
        
        # Verify token
        if not bcrypt.checkpw(token.encode('utf-8'), session.token_hash.encode('utf-8')):
            return None
        
        # Update last activity
        session.last_activity_at = datetime.utcnow()
        self.session.commit()
        
        # Get user
        user = self.session.get(User, session.user_id)
        
        if not user or not user.is_active:
            return None
        
        return user
    
    def logout(self, session_token: str):
        """Logout user by invalidating session."""
        try:
            session_id, _ = session_token.split(":", 1)
        except ValueError:
            return
        
        statement = select(UserSession).where(UserSession.id == session_id)
        session = self.session.exec(statement).first()
        
        if session:
            self._log_audit(session.user_id, "logout")
            self.session.delete(session)
            self.session.commit()
    
    def _log_audit(
        self,
        user_id: int,
        action: str,
        resource_type: Optional[str] = None,
        resource_id: Optional[int] = None,
        ip_address: Optional[str] = None,
        details: Optional[str] = None
    ):
        """Log audit event."""
        log = AuditLog(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            ip_address=ip_address,
            details=details
        )
        self.session.add(log)
        self.session.commit()
    
    def _log_failed_login(self, username: str, ip_address: Optional[str], reason: str):
        """Log failed login attempt."""
        log = AuditLog(
            user_id=None,
            action="login_failed",
            ip_address=ip_address,
            details=f'{{"username": "{username}", "reason": "{reason}"}}'
        )
        self.session.add(log)
        self.session.commit()
```

---

### 2. OAuth2 Integration

**Location**: `src/core/oauth.py`

```python
"""OAuth2 providers (Google, Microsoft)."""

import os
from typing import Optional
from urllib.parse import urlencode

import httpx
from authlib.integrations.base_client import OAuthError
from authlib.integrations.httpx_client import OAuth2Client

from src.core.config import get_settings


class OAuth2Provider:
    """Base OAuth2 provider."""
    
    def __init__(self, client_id: str, client_secret: str, redirect_uri: str):
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri
    
    def get_authorization_url(self, state: str) -> str:
        """Get OAuth2 authorization URL."""
        raise NotImplementedError
    
    def exchange_code(self, code: str) -> dict:
        """Exchange authorization code for access token."""
        raise NotImplementedError
    
    def get_user_info(self, access_token: str) -> dict:
        """Get user information from provider."""
        raise NotImplementedError


class GoogleOAuthProvider(OAuth2Provider):
    """Google OAuth2 provider."""
    
    AUTHORIZATION_URL = "https://accounts.google.com/o/oauth2/v2/auth"
    TOKEN_URL = "https://oauth2.googleapis.com/token"
    USER_INFO_URL = "https://www.googleapis.com/oauth2/v2/userinfo"
    
    def get_authorization_url(self, state: str) -> str:
        """Get Google authorization URL."""
        params = {
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "access_type": "offline",
            "prompt": "consent"
        }
        return f"{self.AUTHORIZATION_URL}?{urlencode(params)}"
    
    def exchange_code(self, code: str) -> dict:
        """Exchange code for tokens."""
        with httpx.Client() as client:
            response = client.post(
                self.TOKEN_URL,
                data={
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "code": code,
                    "redirect_uri": self.redirect_uri,
                    "grant_type": "authorization_code"
                }
            )
            response.raise_for_status()
            return response.json()
    
    def get_user_info(self, access_token: str) -> dict:
        """Get user info from Google."""
        with httpx.Client() as client:
            response = client.get(
                self.USER_INFO_URL,
                headers={"Authorization": f"Bearer {access_token}"}
            )
            response.raise_for_status()
            return response.json()


class MicrosoftOAuthProvider(OAuth2Provider):
    """Microsoft OAuth2 provider."""
    
    AUTHORIZATION_URL = "https://login.microsoftonline.com/common/oauth2/v2.0/authorize"
    TOKEN_URL = "https://login.microsoftonline.com/common/oauth2/v2.0/token"
    USER_INFO_URL = "https://graph.microsoft.com/v1.0/me"
    
    def get_authorization_url(self, state: str) -> str:
        """Get Microsoft authorization URL."""
        params = {
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "response_type": "code",
            "scope": "openid email profile User.Read",
            "state": state,
            "response_mode": "query"
        }
        return f"{self.AUTHORIZATION_URL}?{urlencode(params)}"
    
    def exchange_code(self, code: str) -> dict:
        """Exchange code for tokens."""
        with httpx.Client() as client:
            response = client.post(
                self.TOKEN_URL,
                data={
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "code": code,
                    "redirect_uri": self.redirect_uri,
                    "grant_type": "authorization_code"
                }
            )
            response.raise_for_status()
            return response.json()
    
    def get_user_info(self, access_token: str) -> dict:
        """Get user info from Microsoft."""
        with httpx.Client() as client:
            response = client.get(
                self.USER_INFO_URL,
                headers={"Authorization": f"Bearer {access_token}"}
            )
            response.raise_for_status()
            data = response.json()
            # Normalize to match Google format
            return {
                "id": data["id"],
                "email": data["mail"] or data["userPrincipalName"],
                "name": data["displayName"],
                "picture": None
            }


def get_oauth_provider(provider_name: str) -> OAuth2Provider:
    """Factory function to get OAuth provider."""
    settings = get_settings()
    
    redirect_uri = f"{settings.app_base_url}/auth/callback/{provider_name}"
    
    if provider_name == "google":
        return GoogleOAuthProvider(
            client_id=settings.google_client_id,
            client_secret=settings.google_client_secret,
            redirect_uri=redirect_uri
        )
    elif provider_name == "microsoft":
        return MicrosoftOAuthProvider(
            client_id=settings.microsoft_client_id,
            client_secret=settings.microsoft_client_secret,
            redirect_uri=redirect_uri
        )
    else:
        raise ValueError(f"Unknown OAuth provider: {provider_name}")
```

---

### 3. Streamlit Authentication UI

**Location**: `src/ui/auth_pages.py`

```python
"""Authentication UI components for Streamlit."""

import streamlit as st
from sqlmodel import Session

from src.core.auth import AuthService
from src.core.database import get_sync_session
from src.core.oauth import get_oauth_provider
from src.models.auth import User


def init_session_state():
    """Initialize session state variables."""
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False
    if "user" not in st.session_state:
        st.session_state.user = None
    if "session_token" not in st.session_state:
        st.session_state.session_token = None


def login_page():
    """Display login page."""
    st.title("🔐 Email Triage System - Login")
    
    tab1, tab2 = st.tabs(["Username/Password", "Social Login"])
    
    with tab1:
        st.subheader("Sign In")
        
        with st.form("login_form"):
            username = st.text_input("Username or Email")
            password = st.text_input("Password", type="password")
            remember_me = st.checkbox("Remember me (30 days)")
            
            col1, col2 = st.columns(2)
            submit = col1.form_submit_button("Sign In", type="primary")
            forgot_password = col2.form_submit_button("Forgot Password?")
            
            if submit:
                if not username or not password:
                    st.error("Please enter both username and password")
                else:
                    session = get_sync_session()
                    auth_service = AuthService(session)
                    
                    user = auth_service.authenticate_local(username, password)
                    
                    if user:
                        # Create session
                        duration = 720 if remember_me else 24  # 30 days or 24 hours
                        session_token = auth_service.create_session(user, duration_hours=duration)
                        
                        # Store in session state
                        st.session_state.authenticated = True
                        st.session_state.user = user
                        st.session_state.session_token = session_token
                        
                        st.success(f"Welcome back, {user.full_name}!")
                        st.rerun()
                    else:
                        st.error("Invalid username or password")
            
            if forgot_password:
                st.info("Password reset feature coming soon!")
    
    with tab2:
        st.subheader("Sign in with")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("🔵 Continue with Google", use_container_width=True):
                # Generate state token for CSRF protection
                import secrets
                state = secrets.token_urlsafe(32)
                st.session_state.oauth_state = state
                
                # Get authorization URL
                provider = get_oauth_provider("google")
                auth_url = provider.get_authorization_url(state)
                
                # Redirect to Google (Streamlit limitation: need to use link)
                st.markdown(f'<meta http-equiv="refresh" content="0; url={auth_url}">', 
                           unsafe_allow_html=True)
        
        with col2:
            if st.button("🔷 Continue with Microsoft", use_container_width=True):
                import secrets
                state = secrets.token_urlsafe(32)
                st.session_state.oauth_state = state
                
                provider = get_oauth_provider("microsoft")
                auth_url = provider.get_authorization_url(state)
                
                st.markdown(f'<meta http-equiv="refresh" content="0; url={auth_url}">', 
                           unsafe_allow_html=True)
        
        st.info("👆 Social login redirects to provider. You'll be returned here after authentication.")
    
    st.divider()
    st.caption("Don't have an account? Contact your administrator.")


def handle_oauth_callback(provider_name: str, code: str, state: str):
    """Handle OAuth callback."""
    # Verify state token
    if state != st.session_state.get("oauth_state"):
        st.error("Invalid state token. Possible CSRF attack.")
        return False
    
    try:
        # Exchange code for token
        provider = get_oauth_provider(provider_name)
        token_response = provider.exchange_code(code)
        access_token = token_response["access_token"]
        refresh_token = token_response.get("refresh_token")
        
        # Get user info
        user_info = provider.get_user_info(access_token)
        
        # Create or update user
        session = get_sync_session()
        auth_service = AuthService(session)
        
        # Find or create user
        user = session.query(User).filter(
            User.oauth_provider == provider_name,
            User.oauth_user_id == user_info["id"]
        ).first()
        
        if not user:
            # Create new user from OAuth
            user = User(
                email=user_info["email"],
                full_name=user_info.get("name"),
                oauth_provider=provider_name,
                oauth_user_id=user_info["id"],
                oauth_access_token=access_token,  # TODO: Encrypt
                oauth_refresh_token=refresh_token,  # TODO: Encrypt
                role="agent",  # Default role
                is_email_verified=True  # Trust OAuth provider
            )
            session.add(user)
            session.commit()
        else:
            # Update tokens
            user.oauth_access_token = access_token
            user.oauth_refresh_token = refresh_token
            user.last_login_at = datetime.utcnow()
            session.commit()
        
        # Create session
        session_token = auth_service.create_session(user)
        
        # Store in session state
        st.session_state.authenticated = True
        st.session_state.user = user
        st.session_state.session_token = session_token
        
        return True
        
    except Exception as e:
        st.error(f"Authentication failed: {str(e)}")
        return False


def logout():
    """Logout current user."""
    if st.session_state.session_token:
        session = get_sync_session()
        auth_service = AuthService(session)
        auth_service.logout(st.session_state.session_token)
    
    # Clear session state
    st.session_state.authenticated = False
    st.session_state.user = None
    st.session_state.session_token = None
    
    st.rerun()


def require_auth(required_role: Optional[str] = None):
    """Decorator to require authentication."""
    if not st.session_state.get("authenticated"):
        login_page()
        st.stop()
    
    if required_role:
        user = st.session_state.get("user")
        if user.role != required_role and user.role != "admin":
            st.error(f"Access denied. This page requires '{required_role}' role.")
            st.stop()
```

---

### 4. Updated Main App with Auth

**Location**: `src/ui/app_with_auth.py`

```python
"""Main Streamlit app with authentication."""

import streamlit as st
from streamlit.components.v1 import html

from src.ui.auth_pages import init_session_state, login_page, logout, require_auth
from src.ui.app import manager_view, agent_view  # Import existing views


def main():
    """Main application with authentication."""
    st.set_page_config(
        page_title="Email Triage Dashboard",
        page_icon="📧",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    
    # Initialize session state
    init_session_state()
    
    # Check for OAuth callback
    query_params = st.query_params
    if "code" in query_params and "state" in query_params:
        # Handle OAuth callback
        provider = query_params.get("provider", ["google"])[0]
        code = query_params["code"][0]
        state = query_params["state"][0]
        
        if handle_oauth_callback(provider, code, state):
            st.success("Authentication successful!")
            # Clear query params
            st.query_params.clear()
            st.rerun()
    
    # Require authentication
    if not st.session_state.get("authenticated"):
        login_page()
        return
    
    # Get current user
    user = st.session_state.user
    
    # Sidebar with user info
    st.sidebar.title("📧 Email Triage System")
    st.sidebar.write(f"👤 **{user.full_name}**")
    st.sidebar.caption(f"Role: {user.role.title()}")
    
    # Logout button
    if st.sidebar.button("🚪 Logout"):
        logout()
    
    st.sidebar.divider()
    
    # Navigation based on role
    if user.role == "manager" or user.role == "admin":
        view_mode = st.sidebar.radio("View Mode", ["Manager Dashboard", "Agent Workspace"])
    else:
        view_mode = "Agent Workspace"
    
    st.sidebar.divider()
    st.sidebar.caption("Automated Email Triage & Load Balancing System")
    
    # Render appropriate view
    if view_mode == "Manager Dashboard":
        manager_view()
    else:
        agent_view()


if __name__ == "__main__":
    main()
```

---

## Configuration Updates

### `.env` Additions

```bash
# Authentication
SECRET_KEY=your-secret-key-here-min-32-chars
APP_BASE_URL=http://localhost:8501
SESSION_DURATION_HOURS=24
SESSION_REMEMBER_DURATION_HOURS=720  # 30 days

# Google OAuth2
GOOGLE_CLIENT_ID=your-google-client-id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your-google-client-secret

# Microsoft OAuth2
MICROSOFT_CLIENT_ID=your-microsoft-client-id
MICROSOFT_CLIENT_SECRET=your-microsoft-client-secret

# Security
BCRYPT_ROUNDS=12
ENFORCE_PASSWORD_COMPLEXITY=true
MIN_PASSWORD_LENGTH=8
```

---

## Setup Instructions

### 1. Google OAuth Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create new project: "Email Triage System"
3. Enable **Google+ API**
4. Create OAuth 2.0 credentials:
   - Application type: Web application
   - Authorized redirect URIs: `http://localhost:8501/auth/callback/google`
5. Copy Client ID and Client Secret to `.env`

### 2. Microsoft OAuth Setup

1. Go to [Azure Portal](https://portal.azure.com/)
2. Register new app in Azure AD
3. Add redirect URI: `http://localhost:8501/auth/callback/microsoft`
4. Add API permissions: `User.Read`, `email`, `profile`, `openid`
5. Create client secret
6. Copy Application (client) ID and secret to `.env`

### 3. Initialize Auth Database

```bash
# Run migration
python -m src.cli migrate-auth

# Create admin user
python -m src.cli create-user \
    --username admin \
    --email admin@agency.com \
    --password YourSecurePassword123! \
    --role admin \
    --full-name "Admin User"

# Create manager user
python -m src.cli create-user \
    --username manager \
    --email manager@agency.com \
    --password ManagerPass123! \
    --role manager \
    --full-name "Manager User"
```

---

## Security Best Practices

### 1. Password Requirements
- Minimum 8 characters
- At least 1 uppercase, 1 lowercase, 1 number, 1 special character
- Cannot contain username or email
- Must not be in common password list

### 2. Session Security
- Sessions expire after 24 hours (or 30 days with "Remember me")
- Tokens are hashed in database
- Sessions invalidated on password change
- IP address and user agent logged for audit

### 3. OAuth Security
- State parameter prevents CSRF attacks
- Tokens encrypted at rest (use Fernet)
- Refresh tokens stored securely
- OAuth sessions also expire

### 4. Audit Logging
- All login attempts logged (success/failure)
- Failed login tracking (implement rate limiting after 5 failures)
- Password changes logged
- Admin actions logged with details

---

## Role-Based Access Control (RBAC)

### Roles

| Role | Permissions |
|------|-------------|
| **Admin** | Full access: manage users, agents, tasks, system settings |
| **Manager** | View all tasks, reassign tasks, view analytics, manage agents |
| **Agent** | View own assigned tasks, mark tasks complete, update task status |

### Permission Matrix

| Action | Admin | Manager | Agent |
|--------|-------|---------|-------|
| View all tasks | ✅ | ✅ | ❌ |
| View own tasks | ✅ | ✅ | ✅ |
| Reassign tasks | ✅ | ✅ | ❌ |
| Complete tasks | ✅ | ✅ | ✅ |
| Manage agents | ✅ | ✅ | ❌ |
| View analytics | ✅ | ✅ | ❌ |
| Manage users | ✅ | ❌ | ❌ |
| System settings | ✅ | ❌ | ❌ |

---

## Migration Guide

### Step 1: Update Database Models

Add new models to `src/models/auth.py` (User, Session, AuditLog)

### Step 2: Run Database Migration

```bash
python -m src.cli migrate-auth
```

### Step 3: Link Existing Agents to Users

```bash
python -m src.cli link-agents-to-users
```

This creates user accounts for existing agents.

### Step 4: Configure OAuth Providers

Update `.env` with Google and Microsoft credentials.

### Step 5: Deploy Updated UI

Replace `src/ui/app.py` with `src/ui/app_with_auth.py`.

---

## Testing Authentication

### Test Local Login

```bash
# Create test user
python -m src.cli create-user \
    --username testuser \
    --email test@example.com \
    --password Test123! \
    --role agent \
    --full-name "Test User"

# Start app
streamlit run src/ui/app_with_auth.py

# Login with testuser / Test123!
```

### Test OAuth

1. Start app
2. Click "Continue with Google"
3. Authorize with your Google account
4. Verify redirect back to app
5. Check user created in database

---

## Future Enhancements

1. **Two-Factor Authentication (2FA)**: TOTP with QR codes
2. **Password Reset via Email**: Send reset link to user email
3. **Email Verification**: Verify email address on signup
4. **Rate Limiting**: Prevent brute force attacks
5. **Account Lockout**: Lock account after N failed attempts
6. **Session Management UI**: View/revoke active sessions
7. **LDAP/Active Directory Integration**: Enterprise SSO
8. **API Keys**: For programmatic access

---

**Document Version**: 1.0  
**Last Updated**: 2026-04-07  
**Status**: Design Complete, Ready for Implementation
