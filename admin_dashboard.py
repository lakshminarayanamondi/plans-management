import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import random
from datetime import datetime, timedelta
from bson import ObjectId
from auth import db, navigate_to, hash_password

# Render Admin Sidebar
def render_admin_sidebar(user):
    with st.sidebar:
        st.markdown(f"""
        <div class="enhanced-sidebar">
            <div class="sidebar-header">
                <div class="sidebar-avatar">
                    {user["full_name"][0]}
                </div>
                <h3 class="sidebar-name">{user["full_name"]}</h3>
                <p class="sidebar-role">Administrator</p>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("---")  # Add a separator
        
        # Dashboard button
        if st.button("🏠 Dashboard", key="admin_dashboard", use_container_width=True):
            navigate_to("dashboard")
        
        # User Management button
        if st.button("👥 User Management", key="admin_user_management", use_container_width=True):
            navigate_to("user_management")
        
        # Plan Management button
        if st.button("📋 Plan Management", key="admin_plan_management", use_container_width=True):
            navigate_to("plan_management")
        
        # Ticket Management button
        if st.button("🎫 Ticket Management", key="admin_ticket_management", use_container_width=True):
            navigate_to("ticket_management")
        
        # Analytics button
        if st.button("📊 Analytics", key="admin_analytics", use_container_width=True):
            navigate_to("analytics")
        
        # System Config button
        if st.button("⚙️ System Config", key="admin_system_config", use_container_width=True):
            navigate_to("system_config")
        
         
        
        st.markdown("---")  # Add a separator
        
        # Logout button
        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.user = None
            st.session_state.token = None
            navigate_to("home")

def show_admin_dashboard():
    if 'user' not in st.session_state or not st.session_state.user or st.session_state.user['role'] != 'admin':
        navigate_to("home")
        return
    
    user = st.session_state.user
    render_admin_sidebar(user)
    
    st.title("🚀 Admin Dashboard")
    st.markdown('<div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 1.5rem; border-radius: 15px; margin-bottom: 2rem; box-shadow: 0 10px 30px rgba(102, 126, 234, 0.3);">You are logged in as Administrator with full system access.</div>', unsafe_allow_html=True)
    
    # Enhanced Stats Cards with better padding and styling
    col1, col2, col3, col4 = st.columns(4)
    
    total_users = db.users.count_documents({"role": "user"})
    active_plans = db.plans.count_documents({"active": True})
    open_tickets = db.tickets.count_documents({"status": "Open"})
    revenue = active_plans * 49.99
    
    stats = [
        (col1, "users", "👥", "Active Users", total_users),
        (col2, "plans", "📋", "Active Plans", active_plans),
        (col3, "tickets", "🎫", "Open Tickets", open_tickets),
        (col4, "revenue", "💰", "Monthly Revenue", f"₹{revenue:,.2f}")
    ]
    
    for col, card_type, icon, label, value in stats:
        with col:
            st.markdown(f"""
            <div class="enhanced-stats-card {card_type} fade-in">
                <div class="stats-icon">{icon}</div>
                <h2 class="stats-number">{value}</h2>
                <p class="stats-label">{label}</p>
            </div>
            """, unsafe_allow_html=True)
    
    # Quick Actions with enhanced styling
    st.markdown("## 🎯 Quick Actions")
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if st.button("👥 Manage Users", use_container_width=True, key="quick_users"):
            navigate_to("user_management")
    with col2:
        if st.button("📋 Add Plans", use_container_width=True, key="quick_plans"):
            navigate_to("plan_management")
    with col3:
        if st.button("🎫 Handle Tickets", use_container_width=True, key="quick_tickets"):
            navigate_to("ticket_management")
    with col4:
        if st.button("📈 View Analytics", use_container_width=True, key="quick_analytics"):
            navigate_to("analytics")
    
    # Recent Activity with enhanced UI
    st.markdown("## 📋 Recent Activity")
    
    tab1, tab2, tab3, tab4 = st.tabs(["New Users", "Recent Tickets", "System Stats", "Performance Metrics"])
    
    with tab1:
        recent_users = list(db.users.find({"role": "user"}, sort=[("created_at", -1)], limit=5))
        if recent_users:
            for user in recent_users:
                st.markdown(f"""
                <div class="enhanced-card" style="padding: 1.5rem; margin-bottom: 1rem;">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <div>
                            <h4 style="margin: 0; color: #667eea;">{user["full_name"]}</h4>
                            <p style="margin: 0; color: #666;">@{user["username"]} • {user["email"]}</p>
                        </div>
                        <div style="text-align: right;">
                            <span class="status-badge status-{'active' if user['active'] else 'inactive'}">
                                {'Active' if user['active'] else 'Inactive'}
                            </span>
                            <p style="margin: 0; font-size: 0.9rem; color: #888;">
                                {user["created_at"].strftime("%Y-%m-%d %H:%M")}
                            </p>
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.info("No recent users found")
    
    with tab2:
        recent_tickets = list(db.tickets.find({}, sort=[("created_at", -1)], limit=5))
        if recent_tickets:
            for ticket in recent_tickets:
                user = db.users.find_one({"_id": ticket["user_id"]})
                st.markdown(f"""
                <div class="enhanced-card" style="padding: 1.5rem; margin-bottom: 1rem;">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <div style="flex: 1;">
                            <h4 style="margin: 0; color: #667eea;">{ticket["subject"]}</h4>
                            <p style="margin: 0; color: #666;">By: {user["username"] if user else "Unknown"}</p>
                            <p style="margin: 0.5rem 0; font-size: 0.9rem;">{ticket["description"][:100]}...</p>
                        </div>
                        <div style="text-align: right;">
                            <span class="status-badge status-{ticket['status'].lower().replace(' ', '-')}">{ticket["status"]}</span>
                            <span class="status-badge priority-{ticket['priority'].lower()}">{ticket["priority"]}</span>
                            <p style="margin: 0; font-size: 0.9rem; color: #888;">
                                {ticket["created_at"].strftime("%Y-%m-%d %H:%M")}
                            </p>
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.info("No recent tickets found")
    
    with tab3:
        # System performance metrics with enhanced charts
        col1, col2 = st.columns(2)
        
        with col1:
            # User growth chart
            users_by_month = {}
            all_users = list(db.users.find({"role": "user"}))
            
            for user in all_users:
                month = user["created_at"].strftime("%Y-%m")
                users_by_month[month] = users_by_month.get(month, 0) + 1
            
            if users_by_month:
                months = sorted(users_by_month.keys())
                counts = [users_by_month[month] for month in months]
                
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    x=months,
                    y=counts,
                    mode='lines+markers',
                    name='New Users',
                    line=dict(color='#667eea', width=3),
                    marker=dict(size=8),
                    fill='tonexty'
                ))
                
                fig.update_layout(
                    title='📈 User Registration Trend',
                    xaxis_title='Month',
                    yaxis_title='New Users',
                    height=400,
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)'
                )
                
                st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Ticket status pie chart
            ticket_status = {}
            all_tickets = list(db.tickets.find({}))
            
            for ticket in all_tickets:
                status = ticket["status"]
                ticket_status[status] = ticket_status.get(status, 0) + 1
            
            if ticket_status:
                fig = go.Figure(data=[go.Pie(
                    labels=list(ticket_status.keys()),
                    values=list(ticket_status.values()),
                    hole=0.3,
                    marker_colors=['#667eea', '#764ba2', '#f093fb', '#f5576c']
                )])
                
                fig.update_layout(
                    title='🎫 Ticket Status Distribution',
                    height=400,
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)'
                )
                
                st.plotly_chart(fig, use_container_width=True)
    
    with tab4:
        # Additional performance metrics
        col1, col2 = st.columns(2)
        
        with col1:
            # Revenue trend
            st.markdown("### 💰 Revenue Analytics")
            months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun']
            revenue_data = [45000, 52000, 48000, 61000, 58000, 65000]
            
            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=months,
                y=revenue_data,
                name='Monthly Revenue',
                marker_color='#764ba2'
            ))
            
            fig.update_layout(
                title='Monthly Revenue Trend',
                xaxis_title='Month',
                yaxis_title='Revenue (₹)',
                height=350,
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)'
            )
            
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # System health metrics
            st.markdown("### 🔧 System Health")
            metrics = ['CPU Usage', 'Memory', 'Disk Space', 'Network']
            values = [65, 78, 45, 82]
            colors = ['#667eea', '#764ba2', '#f093fb', '#f5576c']
            
            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=metrics,
                y=values,
                marker_color=colors
            ))
            
            fig.update_layout(
                title='System Resource Usage (%)',
                xaxis_title='Resource',
                yaxis_title='Usage %',
                height=350,
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)'
            )
            
            st.plotly_chart(fig, use_container_width=True)

def show_user_management():
    if 'user' not in st.session_state or not st.session_state.user or st.session_state.user['role'] != 'admin':
        navigate_to("home")
        return
    
    user = st.session_state.user
    render_admin_sidebar(user)
    
    st.title("👥 User Management")
    st.markdown('<div style="background: linear-gradient(135deg, #e3f2fd 0%, #bbdefb 100%); padding: 1.5rem; border-radius: 15px; margin-bottom: 2rem; border-left: 5px solid #2196f3;">Manage all users registered with BroadConnect.</div>', unsafe_allow_html=True)
    
    # Add new user button
    if st.button("➕ Add New User", key="add_new_user", use_container_width=True):
        st.session_state.show_add_user_form = True
    
    # Add new user form
    if st.session_state.get('show_add_user_form', False):
        with st.form("add_user_form"):
            st.markdown("### ➕ Add New User")
            col1, col2 = st.columns(2)
            with col1:
                new_username = st.text_input("Username", key="new_username")
                new_full_name = st.text_input("Full Name", key="new_full_name")
            with col2:
                new_email = st.text_input("Email", key="new_email")
                new_password = st.text_input("Password", type="password", key="new_password")
            
            col1, col2 = st.columns(2)
            with col1:
                new_role = st.selectbox("Role", ["user", "admin"], key="new_role")
            with col2:
                new_active = st.checkbox("Active", value=True, key="new_active")
            
            col1, col2 = st.columns(2)
            with col1:
                submit_add = st.form_submit_button("Create User", type="primary")
            with col2:
                cancel_add = st.form_submit_button("Cancel")
            
            if submit_add:
                if not all([new_username, new_full_name, new_email, new_password]):
                    st.error("All fields are required")
                elif db.users.find_one({"₹or": [{"username": new_username}, {"email": new_email}]}):
                    st.error("Username or email already exists")
                else:
                    user_data = {
                        "username": new_username,
                        "full_name": new_full_name,
                        "email": new_email,
                        "password_hash": hash_password(new_password),
                        "role": new_role,
                        "active": new_active,
                        "created_at": datetime.utcnow()
                    }
                    db.users.insert_one(user_data)
                    st.success("User created successfully")
                    st.session_state.show_add_user_form = False
                    st.rerun()
            
            if cancel_add:
                st.session_state.show_add_user_form = False
                st.rerun()
    
    # Search and filter
    col1, col2, col3 = st.columns([2,1,1])
    with col1:
        search_term = st.text_input("🔍 Search users", placeholder="Search by name, username, or email")
    with col2:
        filter_status = st.selectbox("Filter by status", ["All", "Active", "Inactive"])
    with col3:
        filter_role = st.selectbox("Filter by role", ["All", "user", "admin"])
    
    # Fetch users with filters
    query = {}
    if filter_status != "All":
        query["active"] = filter_status == "Active"
    if filter_role != "All":
        query["role"] = filter_role
    
    users_cursor = db.users.find(query)
    users = list(users_cursor)  # Convert cursor to list to fix len() issue
    
    # Filter by search term
    if search_term:
        users = [u for u in users if search_term.lower() in u['full_name'].lower() or 
                search_term.lower() in u['username'].lower() or 
                search_term.lower() in u['email'].lower()]
    
    st.markdown(f"**📊 Total Users Found: {len(users)}**")
    
    # User table
    if users:
        # Pagination
        users_per_page = 10
        total_pages = (len(users) - 1) // users_per_page + 1
        
        if 'user_page' not in st.session_state:
            st.session_state.user_page = 1
        
        col1, col2, col3 = st.columns([1,2,1])
        with col1:
            if st.button("← Previous", disabled=st.session_state.user_page == 1):
                st.session_state.user_page -= 1
                st.rerun()
        with col2:
            st.markdown(f"<div style='text-align: center;'>Page {st.session_state.user_page} of {total_pages}</div>", unsafe_allow_html=True)
        with col3:
            if st.button("Next →", disabled=st.session_state.user_page == total_pages):
                st.session_state.user_page += 1
                st.rerun()
        
        # Display users for current page
        start_idx = (st.session_state.user_page - 1) * users_per_page
        end_idx = start_idx + users_per_page
        page_users = users[start_idx:end_idx]
        
        for user_data in page_users:
            with st.expander(f"👤 {user_data['full_name']} (@{user_data['username']})"):
                col1, col2 = st.columns([2,1])
                
                with col1:
                    st.markdown(f"""
                    **📧 Email:** {user_data['email']}  
                    **🔄 Status:** {'✅ Active' if user_data['active'] else '❌ Inactive'}  
                    **👤 Role:** {user_data['role'].title()}  
                    **📅 Joined:** {user_data['created_at'].strftime('%Y-%m-%d %H:%M')}
                    """)
                    
                    # User's tickets
                    user_tickets = list(db.tickets.find({"user_id": user_data["_id"]}))
                    st.markdown(f"**🎫 Total Tickets:** {len(user_tickets)}")
                
                with col2:
                    # Action buttons
                    if st.button(f"{'🔴 Deactivate' if user_data['active'] else '🟢 Activate'}", 
                               key=f"toggle_{user_data['_id']}"):
                        db.users.update_one(
                            {"_id": user_data["_id"]},
                            {"₹set": {"active": not user_data["active"]}}
                        )
                        st.success(f"User {'deactivated' if user_data['active'] else 'activated'}")
                        st.rerun()
                    
                    if st.button("🔑 Reset Password", key=f"reset_{user_data['_id']}"):
                        new_password = "temp123"
                        db.users.update_one(
                            {"_id": user_data["_id"]},
                            {"₹set": {"password_hash": hash_password(new_password)}}
                        )
                        st.success(f"Password reset to: {new_password}")
                    
                    if user_data['role'] != 'admin' and st.button("🗑️ Delete User", key=f"delete_{user_data['_id']}"):
                        if st.session_state.get(f'confirm_delete_{user_data["_id"]}'):
                            db.users.delete_one({"_id": user_data["_id"]})
                            st.success("User deleted")
                            st.rerun()
                        else:
                            st.session_state[f'confirm_delete_{user_data["_id"]}'] = True
                            st.warning("Click again to confirm deletion")
    else:
        st.info("No users found matching the criteria")

def show_plan_management():
    if 'user' not in st.session_state or not st.session_state.user or st.session_state.user['role'] != 'admin':
        navigate_to("home")
        return
    
    user = st.session_state.user
    render_admin_sidebar(user)
    
    st.title("📋 Plan Management")
    st.markdown('<div style="background: linear-gradient(135deg, #e8f5e8 0%, #c8e6c9 100%); padding: 1.5rem; border-radius: 15px; margin-bottom: 2rem; border-left: 5px solid #4caf50;">Manage all broadband plans offered by BroadConnect.</div>', unsafe_allow_html=True)
    
    # Tabs for different operations
    tab1, tab2, tab3 = st.tabs(["📋 View Plans", "➕ Add Plan", "✏️ Edit Plan"])
    
    # View Plans Tab
    with tab1:
        plans_cursor = db.plans.find({})
        plans = list(plans_cursor)  # Convert cursor to list
        
        if plans:
            col1, col2 = st.columns([3,1])
            with col2:
                show_inactive = st.checkbox("Show inactive plans")
            
            display_plans = [p for p in plans if show_inactive or p.get('active', True)]
            
            for plan in display_plans:
                st.markdown(f"""
                <div class="enhanced-plan-card {'active-plan' if plan.get('active', True) else 'inactive-plan'}" style="padding: 1.5rem; margin-bottom: 1.5rem;">
                    <div class="plan-header">
                        <h3 class="plan-name">📡 {plan["name"]}</h3>
                        <div>
                            <h3 class="plan-price">₹{plan["price"]}/mo</h3>
                            <span class="status-badge status-{'active' if plan.get('active', True) else 'inactive'}">
                                {'✅ Active' if plan.get('active', True) else '❌ Inactive'}
                            </span>
                        </div>
                    </div>
                    <div style="margin-top: 1rem;">
                        <p><strong>📶 Speed:</strong> {plan["speed"]} Mbps</p>
                        <p><strong>📊 Data:</strong> {plan["data_limit"]}</p>
                        <p><strong>📝 Description:</strong> {plan["description"]}</p>
                    </div>
                </div>
                """, unsafe_allow_html=True)
                
                col1, col2, col3 = st.columns([1,1,1])
                with col1:
                    if st.button(f"✏️ Edit {plan['name']}", key=f"edit_{plan['_id']}"):
                        st.session_state.edit_plan_id = str(plan['_id'])
                        st.rerun()
                
                with col2:
                    toggle_text = "Deactivate" if plan.get('active', True) else "Activate"
                    if st.button(f"{'🔴' if plan.get('active', True) else '🟢'} {toggle_text} {plan['name']}", key=f"toggle_{plan['_id']}"):
                        db.plans.update_one(
                            {"_id": plan['_id']},
                            {"₹set": {"active": not plan.get('active', True)}}
                        )
                        st.success(f"Plan {toggle_text.lower()}d")
                        st.rerun()
                
                with col3:
                    if st.button(f"🗑️ Delete {plan['name']}", key=f"delete_{plan['_id']}", type="secondary"):
                        if st.session_state.get(f'confirm_delete_{plan["_id"]}'):
                            db.plans.delete_one({"_id": plan['_id']})
                            st.success(f"{plan['name']} deleted")
                            st.rerun()
                        else:
                            st.session_state[f'confirm_delete_{plan["_id"]}'] = True
                            st.warning("Click again to confirm deletion")
        else:
            st.info("No plans found")
    
    # Add Plan Tab
    with tab2:
        with st.form("add_plan_form"):
            st.markdown("### ➕ Add New Plan")
            
            col1, col2 = st.columns(2)
            with col1:
                name = st.text_input("Plan Name", placeholder="Enter plan name")
                speed = st.number_input("Speed (Mbps)", min_value=1, value=50)
                data_limit = st.text_input("Data Limit", placeholder="e.g., 100 GB or Unlimited")
            
            with col2:
                price = st.number_input("Price (₹)", min_value=0.0, value=29.99, step=0.01)
                active = st.checkbox("Active", value=True)
            
            description = st.text_area("Description", placeholder="Enter plan description")
            features = st.text_area("Features", placeholder="Enter features (one per line)", help="Enter each feature on a new line")
            
            submit = st.form_submit_button("Add Plan", type="primary")
            
            if submit:
                if not all([name, description, data_limit]):
                    st.error("Please fill in all required fields")
                else:
                    feature_list = [f.strip() for f in features.split('\n') if f.strip()]
                    
                    plan_data = {
                        "name": name,
                        "description": description,
                        "speed": speed,
                        "data_limit": data_limit,
                        "price": price,
                        "features": feature_list,
                        "active": active,
                        "created_at": datetime.utcnow()
                    }
                    
                    db.plans.insert_one(plan_data)
                    st.success(f"{name} has been added successfully")
                    st.rerun()
    
    # Edit Plan Tab
    with tab3:
        if 'edit_plan_id' in st.session_state and st.session_state.edit_plan_id:
            plan = db.plans.find_one({"_id": ObjectId(st.session_state.edit_plan_id)})
            
            if plan:
                with st.form("edit_plan_form"):
                    st.markdown(f"### ✏️ Edit {plan['name']}")
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        name = st.text_input("Plan Name", value=plan["name"])
                        speed = st.number_input("Speed (Mbps)", min_value=1, value=plan["speed"])
                        data_limit = st.text_input("Data Limit", value=plan["data_limit"])
                    
                    with col2:
                        price = st.number_input("Price (₹)", min_value=0.0, value=plan["price"], step=0.01)
                        active = st.checkbox("Active", value=plan.get("active", True))
                    
                    description = st.text_area("Description", value=plan["description"])
                    features = st.text_area("Features", value='\n'.join(plan.get("features", [])), help="Enter each feature on a new line")
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        submit = st.form_submit_button("Update Plan", type="primary")
                    with col2:
                        cancel = st.form_submit_button("Cancel")
                    
                    if submit:
                        if not all([name, description, data_limit]):
                            st.error("Please fill in all required fields")
                        else:
                            feature_list = [f.strip() for f in features.split('\n') if f.strip()]
                            
                            update_data = {
                                "name": name,
                                "description": description,
                                "speed": speed,
                                "data_limit": data_limit,
                                "price": price,
                                "features": feature_list,
                                "active": active,
                                "updated_at": datetime.utcnow()
                            }
                            
                            db.plans.update_one(
                                {"_id": plan["_id"]},
                                {"₹set": update_data}
                            )
                            
                            st.success(f"{name} has been updated successfully")
                            del st.session_state.edit_plan_id
                            st.rerun()
                    
                    if cancel:
                        del st.session_state.edit_plan_id
                        st.rerun()
            else:
                st.error("Plan not found")
                if st.button("Back to Plans"):
                    del st.session_state.edit_plan_id
                    st.rerun()
        else:
            st.info("Select a plan to edit from the 'View Plans' tab")

def show_ticket_management():
    if 'user' not in st.session_state or not st.session_state.user or st.session_state.user['role'] != 'admin':
        navigate_to("home")
        return
    
    user = st.session_state.user
    render_admin_sidebar(user)
    
    st.title("🎫 Ticket Management")
    st.markdown('<div style="background: linear-gradient(135deg, #fff3cd 0%, #ffeaa7 100%); padding: 1.5rem; border-radius: 15px; margin-bottom: 2rem; border-left: 5px solid #ffc107;">Manage support tickets raised by users.</div>', unsafe_allow_html=True)
    
    # Filters
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        status_filter = st.selectbox("Status", ["All", "Open", "In Progress", "Closed"])
    with col2:
        priority_filter = st.selectbox("Priority", ["All", "High", "Medium", "Low"])
    with col3:
        search_term = st.text_input("🔍 Search tickets", placeholder="Search by subject or description")
    with col4:
        sort_by = st.selectbox("Sort by", ["Created Date", "Updated Date", "Priority"])
    
    # Fetch tickets with filters
    query = {}
    if status_filter != "All":
        query["status"] = status_filter
    if priority_filter != "All":
        query["priority"] = priority_filter
    
    sort_field = "created_at" if sort_by == "Created Date" else "updated_at" if sort_by == "Updated Date" else "priority"
    tickets_cursor = db.tickets.find(query, sort=[(sort_field, -1)])
    tickets = list(tickets_cursor)  # Convert cursor to list
    
    # Filter by search term
    if search_term:
        tickets = [t for t in tickets if search_term.lower() in t['subject'].lower() or 
                  search_term.lower() in t['description'].lower()]
    
    st.markdown(f"**📊 Total Tickets Found: {len(tickets)}**")
    
    # Ticket stats with enhanced styling
    col1, col2, col3, col4 = st.columns(4)
    all_tickets = list(db.tickets.find({}))
    open_count = len([t for t in all_tickets if t['status'] == 'Open'])
    in_progress_count = len([t for t in all_tickets if t['status'] == 'In Progress'])
    closed_count = len([t for t in all_tickets if t['status'] == 'Closed'])
    high_priority = len([t for t in all_tickets if t['priority'] == 'High'])
    
    with col1:
        st.metric("🔴 Open", open_count)
    with col2:
        st.metric("🟡 In Progress", in_progress_count)
    with col3:
        st.metric("🟢 Closed", closed_count)
    with col4:
        st.metric("⚠️ High Priority", high_priority)
    
    # Display tickets
    if tickets:
        for ticket in tickets:
            ticket_user = db.users.find_one({"_id": ticket["user_id"]})
            username = ticket_user["username"] if ticket_user else "Unknown User"
            
            with st.expander(f"🎫 {ticket['subject']} - 👤 {username}"):
                col1, col2 = st.columns([2,1])
                
                with col1:
                    st.markdown(f"""
                    **📝 Description:** {ticket['description']}  
                    **👤 User:** {username}  
                    **📅 Created:** {ticket['created_at'].strftime('%Y-%m-%d %H:%M')}  
                    **🔄 Updated:** {ticket['updated_at'].strftime('%Y-%m-%d %H:%M')}
                    """)
                
                with col2:
                    st.markdown(f"""
                    <div style="text-align: right;">
                        <span class="status-badge status-{ticket['status'].lower().replace(' ', '-')}">{ticket['status']}</span><br>
                        <span class="status-badge priority-{ticket['priority'].lower()}">{ticket['priority']} Priority</span>
                    </div>
                    """, unsafe_allow_html=True)
                
                # Update ticket form
                with st.form(f"update_ticket_{ticket['_id']}"):
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        new_status = st.selectbox("Status", 
                                                ["Open", "In Progress", "Closed"], 
                                                index=["Open", "In Progress", "Closed"].index(ticket["status"]),
                                                key=f"status_{ticket['_id']}")
                    
                    with col2:
                        new_priority = st.selectbox("Priority", 
                                                  ["Low", "Medium", "High"], 
                                                  index=["Low", "Medium", "High"].index(ticket["priority"]),
                                                  key=f"priority_{ticket['_id']}")
                    
                    with col3:
                        pass  # Space for alignment
                    
                    response = st.text_area("Admin Response", 
                                          placeholder="Enter your response to the user",
                                          key=f"response_{ticket['_id']}")
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        if st.form_submit_button("✅ Update Ticket", type="primary"):
                            update_data = {
                                "status": new_status,
                                "priority": new_priority,
                                "updated_at": datetime.utcnow()
                            }
                            
                            if response.strip():
                                update_data["admin_response"] = response
                                update_data["response_at"] = datetime.utcnow()
                            
                            db.tickets.update_one(
                                {"_id": ticket["_id"]},
                                {"₹set": update_data}
                            )
                            
                            st.success("Ticket updated successfully")
                            st.rerun()
                    
                    with col2:
                        if st.form_submit_button("🔒 Close Ticket"):
                            db.tickets.update_one(
                                {"_id": ticket["_id"]},
                                {"₹set": {
                                    "status": "Closed",
                                    "updated_at": datetime.utcnow()
                                }}
                            )
                            st.success("Ticket closed")
                            st.rerun()
    else:
        st.info("No tickets found matching the criteria")

def show_analytics():
    if 'user' not in st.session_state or not st.session_state.user or st.session_state.user['role'] != 'admin':
        navigate_to("home")
        return
    
    user = st.session_state.user
    render_admin_sidebar(user)
    
    st.title("📊 Analytics Dashboard")
    st.markdown('<div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 1.5rem; border-radius: 15px; margin-bottom: 2rem; box-shadow: 0 10px 30px rgba(102, 126, 234, 0.3);">Comprehensive analytics and insights about BroadConnect services.</div>', unsafe_allow_html=True)
    
    # Key Metrics with enhanced styling
    col1, col2, col3, col4 = st.columns(4)
    
    total_users = db.users.count_documents({"role": "user"})
    total_revenue = db.plans.count_documents({"active": True}) * 49.99 * total_users * 0.3  # Simulated
    avg_tickets_per_user = db.tickets.count_documents({}) / max(total_users, 1)
    user_satisfaction = 4.2  # Simulated
    
    metrics = [
        (col1, "Total Revenue", f"₹{total_revenue:,.0f}", "💰"),
        (col2, "Active Users", total_users, "👥"),
        (col3, "Avg Tickets/User", f"{avg_tickets_per_user:.1f}", "🎫"),
        (col4, "Satisfaction", f"{user_satisfaction}/5.0", "⭐")
    ]
    
    for col, label, value, icon in metrics:
        with col:
            st.markdown(f"""
            <div class="enhanced-stats-card fade-in" style="text-align: center; padding: 1.5rem;">
                <div class="stats-icon">{icon}</div>
                <h2 class="stats-number">{value}</h2>
                <p class="stats-label">{label}</p>
            </div>
            """, unsafe_allow_html=True)
    
    # Charts and Analytics with enhanced tabs
    tab1, tab2, tab3, tab4 = st.tabs(["👥 User Analytics", "💰 Revenue Analytics", "🎫 Support Analytics", "⚡ Performance Metrics"])
    
    with tab1:
        col1, col2 = st.columns(2)
        
        with col1:
            # User growth over time
            st.markdown("### 📈 User Growth Trend")
            users = list(db.users.find({"role": "user"}))
            user_months = {}
            
            for user_data in users:
                month = user_data["created_at"].strftime("%Y-%m")
                user_months[month] = user_months.get(month, 0) + 1
            
            if user_months:
                months = sorted(user_months.keys())
                cumulative = []
                total = 0
                
                for month in months:
                    total += user_months[month]
                    cumulative.append(total)
                
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    x=months,
                    y=cumulative,
                    mode='lines+markers',
                    name='Total Users',
                    line=dict(color='#667eea', width=3),
                    fill='tonexty'
                ))
                
                fig.update_layout(
                    title='Cumulative User Growth',
                    xaxis_title='Month',
                    yaxis_title='Total Users',
                    height=400,
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)'
                )
                
                st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # User status distribution
            st.markdown("### 🔄 User Status Distribution")
            all_users = list(db.users.find({"role": "user"}))
            active_users = len([u for u in all_users if u.get('active', True)])
            inactive_users = len(all_users) - active_users
            
            fig = go.Figure(data=[go.Pie(
                labels=['Active', 'Inactive'],
                values=[active_users, inactive_users],
                hole=0.4,
                marker_colors=['#667eea', '#764ba2']
            )])
            
            fig.update_layout(
                title='User Status',
                height=400,
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)'
            )
            
            st.plotly_chart(fig, use_container_width=True)
    
    with tab2:
        col1, col2 = st.columns(2)
        
        with col1:
            # Plan popularity
            st.markdown("### 📊 Plan Popularity")
            plans = list(db.plans.find({"active": True}))
            plan_data = []
            
            for plan in plans:
                # Simulate subscription counts
                subscribers = random.randint(50, 500)
                plan_data.append({
                    'Plan': plan['name'],
                    'Subscribers': subscribers,
                    'Revenue': subscribers * plan['price']
                })
            
            if plan_data:
                df = pd.DataFrame(plan_data)
                
                fig = go.Figure(data=[
                    go.Bar(
                        x=df['Plan'],
                        y=df['Subscribers'],
                        name='Subscribers',
                        marker_color='#667eea'
                    )
                ])
                
                fig.update_layout(
                    title='Plan Subscribers',
                    xaxis_title='Plan',
                    yaxis_title='Subscribers',
                    height=400,
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)'
                )
                
                st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Revenue by plan
            st.markdown("### 💰 Revenue by Plan")
            
            if plan_data:
                fig = go.Figure(data=[
                    go.Bar(
                        x=df['Plan'],
                        y=df['Revenue'],
                        name='Revenue',
                        marker_color='#764ba2'
                    )
                ])
                
                fig.update_layout(
                    title='Plan Revenue',
                    xaxis_title='Plan',
                    yaxis_title='Revenue (₹)',
                    height=400,
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)'
                )
                
                st.plotly_chart(fig, use_container_width=True)
    
    with tab3:
        col1, col2 = st.columns(2)
        
        with col1:
            # Ticket trends
            st.markdown("### 📈 Support Ticket Trends")
            tickets = list(db.tickets.find({}))
            ticket_months = {}
            
            for ticket in tickets:
                month = ticket["created_at"].strftime("%Y-%m")
                ticket_months[month] = ticket_months.get(month, 0) + 1
            
            if ticket_months:
                months = sorted(ticket_months.keys())
                counts = [ticket_months[month] for month in months]
                
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    x=months,
                    y=counts,
                    mode='lines+markers',
                    name='Tickets',
                    line=dict(color='#f5576c', width=3)
                ))
                
                fig.update_layout(
                    title='Monthly Ticket Volume',
                    xaxis_title='Month',
                    yaxis_title='Tickets',
                    height=400,
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)'
                )
                
                st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Response time analysis
            st.markdown("### ⏱️ Support Performance")
            
            # Simulated response time data
            response_times = [
                {'Category': 'Avg Response Time', 'Hours': 2.5},
                {'Category': 'Avg Resolution Time', 'Hours': 24},
                {'Category': 'First Contact Resolution', 'Hours': 4}
            ]
            
            categories = [item['Category'] for item in response_times]
            times = [item['Hours'] for item in response_times]
            
            fig = go.Figure(data=[
                go.Bar(
                    x=categories,
                    y=times,
                    marker_color='#f093fb'
                )
            ])
            
            fig.update_layout(
                title='Support Response Times',
                xaxis_title='Metric',
                yaxis_title='Hours',
                height=400,
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)'
            )
            
            st.plotly_chart(fig, use_container_width=True)
    
    with tab4:
        # System performance metrics
        st.markdown("### ⚡ System Performance Metrics")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Uptime monitoring
            st.markdown("#### 🔄 Network Uptime")
            uptime_data = [99.9, 99.8, 99.95, 99.7, 99.9]
            months = ['Jan', 'Feb', 'Mar', 'Apr', 'May']
            
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=months,
                y=uptime_data,
                mode='lines+markers',
                name='Uptime %',
                line=dict(color='#28a745', width=3)
            ))
            
            fig.update_layout(
                title='Monthly Network Uptime',
                xaxis_title='Month',
                yaxis_title='Uptime %',
                yaxis=dict(range=[99, 100]),
                height=300,
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)'
            )
            
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Speed performance
            st.markdown("#### 📶 Average Speeds Delivered")
            speed_data = {
                'Plan': ['Basic', 'Standard', 'Premium', 'Ultra'],
                'Promised': [50, 200, 500, 1000],
                'Delivered': [48, 195, 485, 980]
            }
            
            fig = go.Figure()
            fig.add_trace(go.Bar(
                name='Promised Speed',
                x=speed_data['Plan'],
                y=speed_data['Promised'],
                marker_color='#667eea'
            ))
            fig.add_trace(go.Bar(
                name='Delivered Speed',
                x=speed_data['Plan'],
                y=speed_data['Delivered'],
                marker_color='#764ba2'
            ))
            
            fig.update_layout(
                title='Speed Performance by Plan',
                xaxis_title='Plan',
                yaxis_title='Speed (Mbps)',
                barmode='group',
                height=300,
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)'
            )
            
            st.plotly_chart(fig, use_container_width=True)

def show_system_config():
    if 'user' not in st.session_state or not st.session_state.user or st.session_state.user['role'] != 'admin':
        navigate_to("home")
        return
    
    user = st.session_state.user
    render_admin_sidebar(user)
    
    st.title("⚙️ System Configuration")
    st.markdown('<div style="background: linear-gradient(135deg, #f8d7da 0%, #f5c6cb 100%); padding: 1.5rem; border-radius: 15px; margin-bottom: 2rem; border-left: 5px solid #dc3545;">Configure system-wide settings for BroadConnect.</div>', unsafe_allow_html=True)
    
    # Get current config
    config = db.system_config.find_one({})
    
    if not config:
        config = {
            "smtp_host": "smtp.gmail.com",
            "smtp_port": 587,
            "smtp_user": "",
            "company_name": "BroadConnect",
            "support_email": "support@broadconnect.com"
        }
    
    tab1, tab2, tab3 = st.tabs(["📧 Email Settings", "🏢 Company Settings", "🔐 Security Settings"])
    
    with tab1:
        with st.form("email_settings"):
            st.markdown("### 📧 SMTP Configuration")
            
            col1, col2 = st.columns(2)
            with col1:
                smtp_host = st.text_input("SMTP Host", value=config.get("smtp_host", ""))
                smtp_port = st.number_input("SMTP Port", value=config.get("smtp_port", 587))
            
            with col2:
                smtp_user = st.text_input("SMTP User", value=config.get("smtp_user", ""))
                smtp_pass = st.text_input("SMTP Password", type="password", value="••••••••")
            
            from_email = st.text_input("From Email", value=config.get("from_email", ""))
            
            if st.form_submit_button("💾 Save Email Settings", type="primary"):
                update_data = {
                    "smtp_host": smtp_host,
                    "smtp_port": smtp_port,
                    "smtp_user": smtp_user,
                    "from_email": from_email,
                    "updated_at": datetime.utcnow()
                }
                
                if smtp_pass != "••••••••":
                    update_data["smtp_pass"] = smtp_pass
                
                if config.get("_id"):
                    db.system_config.update_one(
                        {"_id": config["_id"]},
                        {"₹set": update_data}
                    )
                else:
                    update_data["created_at"] = datetime.utcnow()
                    db.system_config.insert_one(update_data)
                
                st.success("Email settings updated successfully")
                st.rerun()
    
    with tab2:
        with st.form("company_settings"):
            st.markdown("### 🏢 Company Information")
            
            col1, col2 = st.columns(2)
            with col1:
                company_name = st.text_input("Company Name", value=config.get("company_name", "BroadConnect"))
                support_email = st.text_input("Support Email", value=config.get("support_email", ""))
                support_phone = st.text_input("Support Phone", value=config.get("support_phone", ""))
            
            with col2:
                company_address = st.text_area("Company Address", value=config.get("company_address", ""))
                website_url = st.text_input("Website URL", value=config.get("website_url", ""))
                reset_base_url = st.text_input("Reset Base URL", value=config.get("reset_base_url", ""))
            
            if st.form_submit_button("💾 Save Company Settings", type="primary"):
                update_data = {
                    "company_name": company_name,
                    "support_email": support_email,
                    "support_phone": support_phone,
                    "company_address": company_address,
                    "website_url": website_url,
                    "reset_base_url": reset_base_url,
                    "updated_at": datetime.utcnow()
                }
                
                if config.get("_id"):
                    db.system_config.update_one(
                        {"_id": config["_id"]},
                        {"₹set": update_data}
                    )
                else:
                    update_data["created_at"] = datetime.utcnow()
                    db.system_config.insert_one(update_data)
                
                st.success("Company settings updated successfully")
                st.rerun()
    
    with tab3:
        with st.form("security_settings"):
            st.markdown("### 🔐 Security Configuration")
            
            col1, col2 = st.columns(2)
            with col1:
                session_timeout = st.number_input("Session Timeout (hours)", 
                                                value=config.get("session_timeout", 24), 
                                                min_value=1, max_value=168)
                max_login_attempts = st.number_input("Max Login Attempts", 
                                                   value=config.get("max_login_attempts", 5),
                                                   min_value=3, max_value=10)
            
            with col2:
                password_min_length = st.number_input("Min Password Length", 
                                                    value=config.get("password_min_length", 6),
                                                    min_value=6, max_value=20)
                require_2fa = st.checkbox("Require 2FA for Admin", value=config.get("require_2fa", False))
            
            maintenance_mode = st.checkbox("Maintenance Mode", value=config.get("maintenance_mode", False))
            maintenance_message = st.text_area("Maintenance Message", 
                                             value=config.get("maintenance_message", "System under maintenance. Please try again later."))
            
            if st.form_submit_button("💾 Save Security Settings", type="primary"):
                update_data = {
                    "session_timeout": session_timeout,
                    "max_login_attempts": max_login_attempts,
                    "password_min_length": password_min_length,
                    "require_2fa": require_2fa,
                    "maintenance_mode": maintenance_mode,
                    "maintenance_message": maintenance_message,
                    "updated_at": datetime.utcnow()
                }
                
                if config.get("_id"):
                    db.system_config.update_one(
                        {"_id": config["_id"]},
                        {"₹set": update_data}
                    )
                else:
                    update_data["created_at"] = datetime.utcnow()
                    db.system_config.insert_one(update_data)
                
                st.success("Security settings updated successfully")
                st.rerun()
    
    # System Information
    st.markdown("---")
    st.markdown("### 📊 System Information")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("👥 Total Users", db.users.count_documents({}))
    with col2:
        st.metric("📋 Total Plans", db.plans.count_documents({}))
    with col3:
        st.metric("🎫 Total Tickets", db.tickets.count_documents({}))