"""Streamlit UI preview with mock data and authentication."""

import time
from datetime import datetime, timedelta

import streamlit as st

# Import authentication
import sys
from pathlib import Path

# Add src to path so we can import auth
sys.path.insert(0, str(Path(__file__).parent))

from src.core.auth_simple import init_session_state, login_page, require_auth, show_user_info_sidebar

# Page configuration
st.set_page_config(
    page_title="Email Triage Dashboard",
    page_icon="📧",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Mock data
MOCK_AGENTS = [
    {
        "id": 1,
        "name": "Sarah Johnson",
        "email": "sarah.johnson@agency.com",
        "specialties": ["commercial_auto", "workers_comp", "liability"],
        "current_active_tasks": 3,
        "max_concurrent_tasks": 5,
        "is_available": True,
    },
    {
        "id": 2,
        "name": "Michael Chen",
        "email": "michael.chen@agency.com",
        "specialties": ["personal_auto", "property"],
        "current_active_tasks": 2,
        "max_concurrent_tasks": 7,
        "is_available": True,
    },
    {
        "id": 3,
        "name": "Emily Rodriguez",
        "email": "emily.rodriguez@agency.com",
        "specialties": ["life_insurance", "health"],
        "current_active_tasks": 1,
        "max_concurrent_tasks": 4,
        "is_available": True,
    },
    {
        "id": 4,
        "name": "David Thompson",
        "email": "david.thompson@agency.com",
        "specialties": ["generalist"],
        "current_active_tasks": 0,
        "max_concurrent_tasks": 6,
        "is_available": True,
    },
    {
        "id": 5,
        "name": "Lisa Williams",
        "email": "lisa.williams@agency.com",
        "specialties": ["claim", "policy_change", "quote_request"],
        "current_active_tasks": 4,
        "max_concurrent_tasks": 8,
        "is_available": True,
    },
]

MOCK_TASKS = [
    {
        "id": 1,
        "subject": "Need commercial auto insurance for delivery fleet",
        "sender_email": "john.customer@example.com",
        "sender_name": "John Customer",
        "category": "commercial_auto",
        "urgency_level": 3,
        "status": "ROUTED",
        "assigned_agent_id": 1,
        "short_summary": "Customer requesting quotes for fleet of 5 delivery trucks. Needs urgent coverage for new business operations.",
        "received_at": datetime.utcnow() - timedelta(hours=2),
        "full_body": """Hi there,

I need insurance for 5 Ford F-150 trucks for my delivery business.
We're starting operations next week and need coverage ASAP.

Business: Fast Deliveries LLC
Contact: (555) 123-4567
VIN: 1FTFW1E89NFA12345

Thanks!""",
        "extracted_entities": {
            "business_name": "Fast Deliveries LLC",
            "phone_number": "(555) 123-4567",
            "vehicle_count": "5",
        },
    },
    {
        "id": 2,
        "subject": "URGENT - Car accident claim",
        "sender_email": "jane.smith@example.com",
        "sender_name": "Jane Smith",
        "category": "claim",
        "urgency_level": 4,
        "status": "ROUTED",
        "assigned_agent_id": 5,
        "short_summary": "Urgent claim submission for car accident on I-95. Customer has documentation and needs immediate assistance.",
        "received_at": datetime.utcnow() - timedelta(hours=1),
        "full_body": """I was in an accident this morning and need to file a claim immediately.

Policy #: POL-2024-98765
Location: I-95, Miami, FL
Date/Time: Today, 9:00 AM

Please call me ASAP at (555) 987-6543.""",
        "extracted_entities": {
            "policy_number": "POL-2024-98765",
            "phone_number": "(555) 987-6543",
            "location": "I-95, Miami, FL",
        },
    },
    {
        "id": 3,
        "subject": "Question about life insurance options",
        "sender_email": "bob.wilson@example.com",
        "sender_name": "Bob Wilson",
        "category": "life_insurance",
        "urgency_level": 1,
        "status": "PENDING",
        "assigned_agent_id": None,
        "short_summary": "General inquiry about term life insurance options. Customer seeking information for $500K coverage.",
        "received_at": datetime.utcnow() - timedelta(minutes=30),
        "full_body": """Hi,

I'm interested in learning more about your life insurance policies.
I'm 45 years old and looking for term life insurance around $500K coverage.

Can someone send me information?

Thanks,
Bob""",
        "extracted_entities": {
            "coverage_amount": "$500K",
            "insurance_type": "term life",
        },
    },
    {
        "id": 4,
        "subject": "Adding new vehicle to policy",
        "sender_email": "mary.johnson@example.com",
        "sender_name": "Mary Johnson",
        "category": "policy_change",
        "urgency_level": 2,
        "status": "ROUTED",
        "assigned_agent_id": 2,
        "short_summary": "Existing customer wants to add a new vehicle to their auto insurance policy.",
        "received_at": datetime.utcnow() - timedelta(hours=3),
        "full_body": """Hi,

I just bought a new car and need to add it to my existing policy.

Policy #: AUTO-2023-45678
New vehicle: 2024 Honda Accord
VIN: 1HGCV1F36LA123456

Thanks!""",
        "extracted_entities": {
            "policy_number": "AUTO-2023-45678",
            "vehicle": "2024 Honda Accord",
            "vin": "1HGCV1F36LA123456",
        },
    },
]


def format_urgency(level: int) -> str:
    """Format urgency level with emoji."""
    urgency_map = {
        1: "🔵 Low",
        2: "🟡 Medium",
        3: "🟠 High",
        4: "🔴 Critical",
    }
    return urgency_map.get(level, "❓ Unknown")


def format_status(status: str) -> str:
    """Format task status with emoji."""
    status_map = {
        "PENDING": "⏳ Pending",
        "ROUTED": "✅ Routed",
        "IN_PROGRESS": "🔄 In Progress",
        "COMPLETED": "✔️ Completed",
        "FAILED": "❌ Failed",
        "PENDING_CAPACITY": "⚠️ Pending Capacity",
    }
    return status_map.get(status, "❓ Unknown")


def get_agent_by_id(agent_id):
    """Get agent by ID."""
    return next((a for a in MOCK_AGENTS if a["id"] == agent_id), None)


def manager_view():
    """Manager dashboard view."""
    st.title("📊 Manager Dashboard")

    # Metrics
    tasks_today = len(MOCK_TASKS)
    pending = len([t for t in MOCK_TASKS if t["status"] == "PENDING"])
    active = len([t for t in MOCK_TASKS if t["status"] == "ROUTED"])
    completed = 12  # Mock

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Tasks Today", tasks_today)
    col2.metric("Pending", pending)
    col3.metric("Active", active)
    col4.metric("Completed Today", completed)
    col5.metric("Avg Processing Time", "3.2s")

    st.divider()

    # Tabs
    tab1, tab2, tab3, tab4 = st.tabs(["🔔 Pending Tasks", "📋 All Tasks", "👥 Agents", "📈 Analytics"])

    with tab1:
        st.subheader("Pending Tasks Requiring Action")

        pending_tasks = [t for t in MOCK_TASKS if t["status"] in ["PENDING", "ROUTED"]]

        if not pending_tasks:
            st.info("✅ No pending tasks")
        else:
            for task in pending_tasks:
                with st.container():
                    col1, col2, col3 = st.columns([3, 2, 1])

                    with col1:
                        st.markdown(f"**{task['subject']}**")
                        st.caption(f"From: {task['sender_name'] or task['sender_email']}")
                        st.caption(f"Summary: {task['short_summary']}")

                    with col2:
                        st.write(f"**Category:** {task['category']}")
                        st.write(f"**Urgency:** {format_urgency(task['urgency_level'])}")
                        st.write(f"**Status:** {format_status(task['status'])}")

                        if task["assigned_agent_id"]:
                            agent = get_agent_by_id(task["assigned_agent_id"])
                            st.write(f"**Assigned to:** {agent['name'] if agent else 'Unknown'}")

                    with col3:
                        if st.button("Reassign", key=f"reassign_{task['id']}"):
                            st.info("Reassignment feature (demo only)")

                        if st.button("Details", key=f"details_{task['id']}"):
                            with st.expander("📄 Task Details", expanded=True):
                                st.write(f"**Received:** {task['received_at']}")
                                st.write(f"**Entities:** {task['extracted_entities']}")
                                st.text_area("Full Email", task["full_body"], height=200, disabled=True)

                    st.divider()

    with tab2:
        st.subheader("All Tasks")

        for task in MOCK_TASKS:
            cols = st.columns([2, 2, 1, 1, 1, 1])
            cols[0].write(f"**{task['subject'][:40]}...**")
            cols[1].write(task["category"])
            cols[2].write(format_urgency(task["urgency_level"]))
            cols[3].write(format_status(task["status"]))

            if task["assigned_agent_id"]:
                agent = get_agent_by_id(task["assigned_agent_id"])
                cols[4].write(agent["name"] if agent else "Unknown")
            else:
                cols[4].write("Unassigned")

            cols[5].write(task["received_at"].strftime("%m/%d %H:%M"))

    with tab3:
        st.subheader("Agent Overview")

        for agent in MOCK_AGENTS:
            with st.container():
                col1, col2, col3, col4 = st.columns([2, 2, 1, 1])

                col1.write(f"**{agent['name']}**")
                col1.caption(agent["email"])

                col2.write(f"**Specialties:** {', '.join(agent['specialties'])}")

                col3.metric("Active Tasks", f"{agent['current_active_tasks']}/{agent['max_concurrent_tasks']}")

                col4.write(f"**Status:** {'🟢 Available' if agent['is_available'] else '🔴 Unavailable'}")

                st.divider()

    with tab4:
        st.subheader("Analytics")

        # Category distribution
        st.write("**Tasks by Category**")
        category_data = {
            "commercial_auto": 15,
            "personal_auto": 12,
            "claim": 8,
            "life_insurance": 6,
            "policy_change": 10,
            "quote_request": 9,
        }
        st.bar_chart(category_data)

        st.write("**Tasks by Urgency**")
        urgency_data = {
            "🔵 Low": 8,
            "🟡 Medium": 18,
            "🟠 High": 12,
            "🔴 Critical": 6,
        }
        st.bar_chart(urgency_data)


def agent_view():
    """Agent workspace view."""
    st.title("📋 Agent Workspace")

    # Agent selection
    agent_names = {agent["name"]: agent["id"] for agent in MOCK_AGENTS}

    selected_agent_name = st.selectbox("Select Agent", list(agent_names.keys()))
    selected_agent_id = agent_names[selected_agent_name]

    agent = get_agent_by_id(selected_agent_id)

    # Agent stats
    col1, col2, col3 = st.columns(3)
    col1.metric("Active Tasks", f"{agent['current_active_tasks']}/{agent['max_concurrent_tasks']}")
    col2.metric("Specialties", ", ".join(agent["specialties"]))
    col3.metric("Status", "🟢 Available" if agent["is_available"] else "🔴 Unavailable")

    st.divider()

    # Get assigned tasks
    my_tasks = [t for t in MOCK_TASKS if t["assigned_agent_id"] == selected_agent_id]

    st.subheader(f"My Tasks ({len(my_tasks)})")

    if not my_tasks:
        st.info("✅ No active tasks assigned to you")
    else:
        for task in my_tasks:
            with st.container():
                col1, col2, col3 = st.columns([4, 2, 1])

                with col1:
                    st.markdown(f"### {task['subject']}")
                    st.write(f"**From:** {task['sender_name']} ({task['sender_email']})")
                    st.write(f"**Summary:** {task['short_summary']}")
                    st.write(f"**Category:** {task['category']}")

                with col2:
                    st.write(f"**Urgency:** {format_urgency(task['urgency_level'])}")
                    st.write(f"**Received:** {task['received_at'].strftime('%Y-%m-%d %H:%M')}")

                    if task["extracted_entities"]:
                        st.write("**Key Info:**")
                        for key, value in task["extracted_entities"].items():
                            st.caption(f"• {key}: {value}")

                with col3:
                    if st.button("View Email", key=f"view_{task['id']}"):
                        with st.expander("📧 Full Email", expanded=True):
                            st.text_area("Email Body", task["full_body"], height=300, disabled=True)

                    if st.button("✅ Complete", key=f"complete_{task['id']}", type="primary"):
                        st.success("✅ Task completed! (Demo only)")

                st.divider()


def main():
    """Main application."""
    # Initialize session state
    init_session_state()

    # Require authentication
    require_auth()

    # Sidebar navigation
    st.sidebar.title("📧 Email Triage System")
    st.sidebar.info("🎨 **UI PREVIEW MODE**\n\nShowing mock data for demonstration.\nNo database or backend required.")

    # Get current user
    user = st.session_state.user

    # Show navigation based on role
    if user["role"] in ["admin", "manager"]:
        view_mode = st.sidebar.radio("View Mode", ["Manager Dashboard", "Agent Workspace"])
    else:
        view_mode = "Agent Workspace"
        st.sidebar.info(f"👋 Welcome, {user['full_name']}!\n\nYou're viewing your agent workspace.")

    # Show user info and logout button
    show_user_info_sidebar()

    st.sidebar.divider()
    st.sidebar.caption("Automated Email Triage & Load Balancing System")
    st.sidebar.caption("Built with ❤️ for Insurance Agencies")

    # Render selected view
    if view_mode == "Manager Dashboard":
        manager_view()
    else:
        agent_view()


if __name__ == "__main__":
    main()
