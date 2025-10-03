import streamlit as st
import os
from dotenv import load_dotenv
import pymongo
from pymongo import MongoClient
import bcrypt
import jwt
from datetime import datetime, timedelta, timezone
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import re
from bson import ObjectId

# Load environment variables
load_dotenv()

# Global button color override for auth pages
st.markdown("""
<style>
	div.stButton > button {
		background: #f43a09 !important;
		border: 2px solid #f43a09 !important;
		color: #f43a09 !important;
		border-radius: 12px !important;
		font-weight: 600 !important;
		transition: all 0.3s ease !important;
	}
	div.stButton > button:hover {
		background: #d83508 !important;
		border-color: #d83508 !important;
		transform: translateY(-2px) !important;
	}
	div.stButton > button:active {
		transform: translateY(0px) !important;
	}
	
	/* Enhanced Select City Styling */
	.stSelectbox > div > div {
		background: white;
		border: 2px solid #f43a09;
		border-radius: 15px;
		box-shadow: 0 8px 25px rgba(244, 58, 9, 0.15);
		padding: 0.5rem;
		transition: all 0.3s ease;
	}
	
	.stSelectbox > div > div:hover {
		box-shadow: 0 12px 35px rgba(244, 58, 9, 0.25);
		transform: translateY(-2px);
	}
	
	.stSelectbox > div > div > select {
		border: none;
		background: transparent;
		font-size: 1.1rem;
		font-weight: 600;
		color: #333;
		padding: 0.5rem;
	}
	
	/* Footer Styling */
	.auth-footer {
		background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
		padding: 2rem;
		border-radius: 15px;
		margin-top: 3rem;
		text-align: center;
		border: 1px solid rgba(244, 58, 9, 0.1);
	}
	
	.auth-footer h4 {
		color: #f43a09;
		margin-bottom: 1rem;
		font-weight: 600;
	}
	
	.auth-footer p {
		color: #666;
		margin: 0.5rem 0;
		font-size: 0.9rem;
	}
	
	.auth-footer .footer-links {
		display: flex;
		justify-content: center;
		gap: 2rem;
		margin-top: 1rem;
	}
	
	.auth-footer .footer-links a {
		color: #f43a09;
		text-decoration: none;
		font-weight: 500;
		transition: all 0.3s ease;
	}
	
	.auth-footer .footer-links a:hover {
		color: #d83508;
		text-decoration: underline;
	}
</style>
""", unsafe_allow_html=True)

# Configuration
MONGODB_URI = os.getenv("MONGODB_URI")
MONGODB_DB = os.getenv("MONGODB_DB")
APP_SECRET = os.getenv("APP_SECRET", "your-secret-key-change-in-production")
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD")
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASS = os.getenv("SMTP_PASS")
FROM_EMAIL = os.getenv("FROM_EMAIL")
RESET_BASE_URL = os.getenv("RESET_BASE_URL", "http://localhost:8501")

# Initialize MongoDB connection
@st.cache_resource
def init_connection():
    try:
        if not MONGODB_URI:
            st.error("MongoDB URI not configured. Please set MONGODB_URI in your .env file.")
            st.stop()
        
        client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)
        client.admin.command("ping")
        return client[MONGODB_DB]
    except Exception as e:
        st.error(f"Database connection failed: {e}")
        st.stop()

# Initialize database
db = init_connection()

# Helper Functions
def hash_password(password):
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password, hashed):
    try:
        return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
    except:
        return False

def validate_email(email):
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def create_jwt_token(username, role):
    payload = {
        'username': username,
        'role': role,
        'exp': datetime.utcnow() + timedelta(hours=24)
    }
    return jwt.encode(payload, APP_SECRET, algorithm='HS256')

def verify_jwt_token(token):
    try:
        payload = jwt.decode(token, APP_SECRET, algorithms=['HS256'])
        return payload
    except:
        return None

# New helper to read SMTP settings from DB with env fallbacks

def get_smtp_settings():
    config = db.system_config.find_one({}) or {}
    host = (config.get("smtp_host") or SMTP_HOST)
    try:
        port = int(config.get("smtp_port") or SMTP_PORT)
    except Exception:
        port = SMTP_PORT
    user = (config.get("smtp_user") or SMTP_USER)
    password = (config.get("smtp_pass") or SMTP_PASS)
    from_email = (
        (config.get("from_email") or FROM_EMAIL or user)
        or config.get("support_email")
    )
    return host, port, user, password, from_email


def send_reset_email(email, reset_link, full_name):
    try:
        host, port, user, password, from_email = get_smtp_settings()
        missing = []
        if not user:
            missing.append("SMTP user")
        if not password:
            missing.append("SMTP password")
        if not from_email:
            missing.append("From email")
        if missing:
            return False, f"Email not configured: missing {', '.join(missing)}"
        
        msg = MIMEMultipart('alternative')
        msg['From'] = from_email
        msg['To'] = email
        msg['Subject'] = "Password Reset - BroadConnect"
        
        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }}
                .content {{ background: white; padding: 30px; border: 1px solid #ddd; }}
                .button {{ display: inline-block; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; text-decoration: none; padding: 15px 30px; border-radius: 5px; font-weight: bold; }}
                .footer {{ background: #f8f9fa; padding: 20px; text-align: center; border-radius: 0 0 10px 10px; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>Password Reset Request</h1>
                <p>BroadConnect - Premium Broadband Services</p>
            </div>
            <div class="content">
                <h2>Hello {full_name},</h2>
                <p>We received a request to reset your password for your BroadConnect account.</p>
                <p>Click the button below to reset your password:</p>
                <p style="text-align: center; margin: 30px 0;">
                    <a href="{reset_link}" class="button">Reset My Password</a>
                </p>
                <p><strong>Important:</strong> This link will expire in 2 hours for security reasons.</p>
                <p>If you didn't request this password reset, please ignore this email.</p>
                <p>Link: {reset_link}</p>
            </div>
            <div class="footer">
                <p>BroadConnect Team<br>Premium Broadband Services</p>
            </div>
        </body>
        </html>
        """
        
        msg.attach(MIMEText(html_body, 'html'))
        
        with smtplib.SMTP(host, port) as server:
            server.starttls()
            server.login(user, password)
            server.send_message(msg)
        
        return True, "Email sent successfully"
    except Exception as e:
        return False, str(e)

# URL Navigation Helper Functions
def navigate_to(page, **params):
    """Navigate to a page and update URL parameters"""
    # Clear existing query params first
    st.query_params.clear()
    
    # Set the page parameter
    st.query_params["page"] = page
    
    # Add any additional parameters
    for key, value in params.items():
        if value:
            st.query_params[key] = str(value)
    
    # Update session state
    st.session_state.page = page
    for key, value in params.items():
        st.session_state[key] = value
    
    st.rerun()

def get_current_page():
    """Get current page from URL parameters or session state"""
    query_params = st.query_params
    
    # Check URL first
    if "page" in query_params:
        page = query_params["page"]
        st.session_state.page = page
        return page
    
    # Fall back to session state
    return st.session_state.get('page', 'home')

def sync_url_with_session():
    """Synchronize URL parameters with session state"""
    query_params = st.query_params
    
    # Handle reset token
    if "reset_token" in query_params:
        st.session_state.reset_token = query_params["reset_token"]
        if get_current_page() != "reset_password":
            navigate_to("reset_password", reset_token=query_params["reset_token"])
    
    # Handle other parameters
    for key in ["page"]:
        if key in query_params:
            st.session_state[key] = query_params[key]

# Initialize database with sample data
def init_database():
    # Create admin user
    if db.users.count_documents({"role": "admin"}) == 0:
        db.users.insert_one({
            "username": ADMIN_USERNAME,
            "full_name": "System Administrator",
            "email": "admin@broadconnect.com",
            "password_hash": hash_password(ADMIN_PASSWORD),
            "role": "admin",
            "active": True,
            "created_at": datetime.utcnow()
        })
    
    # Create demo user
    if db.users.count_documents({"username": "demo"}) == 0:
        db.users.insert_one({
            "username": "demo",
            "full_name": "Demo User",
            "email": "demo@example.com",
            "password_hash": hash_password("demo123"),
            "role": "user",
            "active": True,
            "created_at": datetime.utcnow()
        })

# Authentication Pages
def show_home_page():
    st.markdown("""
    <div class="hero-container">
        <div>
            <h1 class="hero-title">BroadConnect</h1>
            <h2 class="hero-subtitle">Lightning-Fast Internet for Everyone</h2>
            <p style="font-size: 1.1rem; margin-bottom: 3rem; opacity: 0.8;">
                Experience the future of connectivity with our premium fiber broadband services.
            </p>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Navigation buttons with enhanced styling
    col1, col2, col3 = st.columns([1,1,1])
    with col1:
        if st.button("Get Started Today", key="get_started", use_container_width=True):
            navigate_to("signup")
    
    with col2:
        if st.button("Sign In", key="signin_btn", use_container_width=True):
            navigate_to("signin")
    
    with col3:
        if st.button("View Plans", key="view_plans", use_container_width=True):
            navigate_to("browse_plans")
    
    # Features section
    st.markdown("<br><br>", unsafe_allow_html=True)
    st.markdown("## Why Choose BroadConnect?")
    
    col1, col2, col3, col4 = st.columns(4)
    
    features = [
        ("⚡", "Ultra-Fast Speeds", "Up to 1 Gbps download speeds for seamless streaming and gaming."),
        ("🌐", "Unlimited Data", "No data caps, no throttling. Use as much internet as you need."),
        ("🛡", "Reliable Connection", "99.9% uptime guarantee with redundant network infrastructure."),
        ("🎧", "24/7 Support", "Round-the-clock technical support from our expert team.")
    ]
    
    for i, (icon, title, desc) in enumerate(features):
        with [col1, col2, col3, col4][i]:
            st.markdown(f"""
            <div class="enhanced-card fade-in feature-card" style="text-align: center;">
                <div style="font-size: 3rem; margin-bottom: 1rem;">{icon}</div>
                <h3>{title}</h3>
                <p>{desc}</p>
            </div>
            """, unsafe_allow_html=True)
    
    # City Selection Section with Enhanced Styling
    st.markdown("<br><br>", unsafe_allow_html=True)
    st.markdown("## 🏙️ Select Your City")
    st.markdown("""
    <div style="background: linear-gradient(135deg, #fff3cd 0%, #ffeaa7 100%); 
                padding: 1.5rem; border-radius: 15px; margin-bottom: 2rem; 
                border: 2px solid #f43a09; box-shadow: 0 8px 25px rgba(244, 58, 9, 0.15);">
        <h4 style="color: #f43a09; margin: 0; text-align: center;">
            🎯 Choose your city to view available plans and pricing
        </h4>
    </div>
    """, unsafe_allow_html=True)
    
    # City dropdown with enhanced styling
    cities = [
        "Select your city",
        "Vijayawada", 
        "Hyderabad", 
        "Chennai", 
        "Mumbai", 
        "Rajahmundry", 
        "Vizag",
        "Bangalore",
        "Delhi",
        "Pune",
        "Kolkata"
    ]
    
    selected_city = st.selectbox("", cities, key="city_select")
    
    if selected_city != "Select your city":
        st.markdown(f"### 📍 Plans available in {selected_city}")
        
        # City-specific plans (simulated)
        city_plans = {
            "Vijayawada": [
                {"name": "Vijayawada Basic", "speed": "100 Mbps", "price": "₹599", "data": "Unlimited"},
                {"name": "Vijayawada Premium", "speed": "200 Mbps", "price": "₹899", "data": "Unlimited"},
                {"name": "Vijayawada Ultra", "speed": "500 Mbps", "price": "₹1299", "data": "Unlimited"}
            ],
            "Hyderabad": [
                {"name": "Hyderabad Fiber", "speed": "150 Mbps", "price": "₹699", "data": "Unlimited"},
                {"name": "Hyderabad Pro", "speed": "300 Mbps", "price": "₹999", "data": "Unlimited"},
                {"name": "Hyderabad Max", "speed": "1 Gbps", "price": "₹1599", "data": "Unlimited"}
            ],
            "Chennai": [
                {"name": "Chennai Connect", "speed": "100 Mbps", "price": "₹649", "data": "Unlimited"},
                {"name": "Chennai Speed", "speed": "250 Mbps", "price": "₹949", "data": "Unlimited"},
                {"name": "Chennai Lightning", "speed": "500 Mbps", "price": "₹1399", "data": "Unlimited"}
            ],
            "Mumbai": [
                {"name": "Mumbai Metro", "speed": "200 Mbps", "price": "₹799", "data": "Unlimited"},
                {"name": "Mumbai Express", "speed": "400 Mbps", "price": "₹1199", "data": "Unlimited"},
                {"name": "Mumbai Turbo", "speed": "1 Gbps", "price": "₹1799", "data": "Unlimited"}
            ]
        }
        
        # Default plans for other cities
        default_plans = [
            {"name": f"{selected_city} Basic", "speed": "100 Mbps", "price": "₹599", "data": "Unlimited"},
            {"name": f"{selected_city} Standard", "speed": "200 Mbps", "price": "₹899", "data": "Unlimited"},
            {"name": f"{selected_city} Premium", "speed": "500 Mbps", "price": "₹1299", "data": "Unlimited"}
        ]
        
        plans = city_plans.get(selected_city, default_plans)
        
        # Display plans in enhanced cards
        cols = st.columns(len(plans))
        for i, plan in enumerate(plans):
            with cols[i]:
                st.markdown(f"""
                <div class="city-plan-card">
                    <h4 style="color: #f43a09; margin-bottom: 1rem; text-align: center;">{plan['name']}</h4>
                    <div style="font-size: 2rem; font-weight: bold; color: #333; margin-bottom: 0.5rem; text-align: center;">{plan['price']}/month</div>
                    <div style="color: #666; margin-bottom: 1rem; text-align: center;">
                        <p><strong>Speed:</strong> {plan['speed']}</p>
                        <p><strong>Data:</strong> {plan['data']}</p>
                        <p><strong>Installation:</strong> Free</p>
                    </div>
                </div>
                """, unsafe_allow_html=True)
                
                if st.button(f"Choose {plan['name']}", key=f"city_plan_{i}", use_container_width=True):
                    st.success(f"Great choice! {plan['name']} selected for {selected_city}")
                    st.info("Please sign up to continue with your plan selection.")
    
    # Add Footer to Home Page
    st.markdown("""
    <div class="auth-footer">
        <h4>🌐 BroadConnect - Premium Broadband Services</h4>
        <p>Experience lightning-fast internet with our fiber broadband connections</p>
        <p>📞 Customer Support: 1800-123-4567 | 📧 Email: support@broadconnect.com</p>
        <div class="footer-links">
            <a href="#">About Us</a>
            <a href="#">Privacy Policy</a>
            <a href="#">Terms of Service</a>
            <a href="#">Contact</a>
        </div>
        <p style="margin-top: 1rem; font-size: 0.8rem; color: #888;">
            © 2024 BroadConnect. All rights reserved.
        </p>
    </div>
    """, unsafe_allow_html=True)

def show_signin_page():
    col1, col2, col3 = st.columns([1,2,1])
    with col1:
        if st.button("← Back to Home"):
            navigate_to("home")
    
    col1, col2, col3 = st.columns([1,2,1])
    with col2:
        st.markdown("""
        <div class="auth-container">
            <h1 class="auth-title">Welcome Back</h1>
            <p class="auth-subtitle">Sign in to your BroadConnect account</p>
        </div>
        """, unsafe_allow_html=True)
        
        with st.form("signin_form"):
            username = st.text_input("Username or Email", placeholder="Enter your username or email")
            password = st.text_input("Password", type="password", placeholder="Enter your password")
            
            col_btn1, col_btn2 = st.columns([1,1])
            with col_btn1:
                submit_signin = st.form_submit_button("Sign In", use_container_width=True, type="primary")
            with col_btn2:
                forgot_btn = st.form_submit_button("Forgot Password?", use_container_width=True)
            
            if submit_signin:
                if not username or not password:
                    st.markdown('<div class="error-alert">Please fill in all fields</div>', unsafe_allow_html=True)
                else:
                    user = db.users.find_one({"$or": [{"username": username}, {"email": username}]})
                    if user and verify_password(password, user["password_hash"]):
                        st.session_state.user = user
                        st.session_state.token = create_jwt_token(user["username"], user["role"])
                        st.markdown('<div class="success-alert">Welcome back!</div>', unsafe_allow_html=True)
                        navigate_to("dashboard")
                    else:
                        st.markdown('<div class="error-alert">Invalid credentials</div>', unsafe_allow_html=True)
            
            if forgot_btn:
                navigate_to("forgot_password")
        
        st.markdown("---")
        if st.button("Create New Account", use_container_width=True):
            navigate_to("signup")
    
    # Add Footer to Sign In Page
    st.markdown("""
    <div class="auth-footer">
        <h4>🌐 BroadConnect - Premium Broadband Services</h4>
        <p>Experience lightning-fast internet with our fiber broadband connections</p>
        <p>📞 Customer Support: 1800-123-4567 | 📧 Email: support@broadconnect.com</p>
        <div class="footer-links">
            <a href="#">About Us</a>
            <a href="#">Privacy Policy</a>
            <a href="#">Terms of Service</a>
            <a href="#">Contact</a>
        </div>
        <p style="margin-top: 1rem; font-size: 0.8rem; color: #888;">
            © 2024 BroadConnect. All rights reserved.
        </p>
    </div>
    """, unsafe_allow_html=True)

def show_signup_page():
    col1, col2, col3 = st.columns([1,2,1])
    with col1:
        if st.button("← Back to Home"):
            navigate_to("home")
    
    col1, col2, col3 = st.columns([1,2,1])
    with col2:
        st.markdown("""
        <div class="auth-container">
            <h1 class="auth-title">Join BroadConnect</h1>
            <p class="auth-subtitle">Create your account and get connected today</p>
        </div>
        """, unsafe_allow_html=True)
        
        with st.form("signup_form"):
            full_name = st.text_input("Full Name", placeholder="Enter your full name")
            username = st.text_input("Username", placeholder="Choose a unique username")
            email = st.text_input("Email Address", placeholder="your.email@example.com")
            password = st.text_input("Password", type="password", placeholder="Create a strong password")
            confirm_password = st.text_input("Confirm Password", type="password", placeholder="Confirm your password")
            
            agree_terms = st.checkbox("I agree to the Terms of Service and Privacy Policy")
            
            submit_signup = st.form_submit_button("Create Account", use_container_width=True, type="primary")
            
            if submit_signup:
                if not all([full_name, username, email, password, confirm_password]):
                    st.markdown('<div class="error-alert">Please fill in all required fields</div>', unsafe_allow_html=True)
                elif password != confirm_password:
                    st.markdown('<div class="error-alert">Passwords do not match</div>', unsafe_allow_html=True)
                elif len(password) < 6:
                    st.markdown('<div class="error-alert">Password must be at least 6 characters long</div>', unsafe_allow_html=True)
                elif not validate_email(email):
                    st.markdown('<div class="error-alert">Invalid email format</div>', unsafe_allow_html=True)
                elif not agree_terms:
                    st.markdown('<div class="error-alert">Please accept the Terms of Service</div>', unsafe_allow_html=True)
                else:
                    # Check if user exists
                    if db.users.find_one({"$or": [{"username": username}, {"email": email}]}):
                        st.markdown('<div class="error-alert">Username or email already exists</div>', unsafe_allow_html=True)
                    else:
                        # Create user
                        db.users.insert_one({
                            "username": username,
                            "full_name": full_name,
                            "email": email,
                            "password_hash": hash_password(password),
                            "role": "user",
                            "active": True,
                            "created_at": datetime.utcnow()
                        })
                        st.markdown('<div class="success-alert">Account created successfully! Please sign in.</div>', unsafe_allow_html=True)
                        st.balloons()
                        navigate_to("signin")
        
        st.markdown("---")
        if st.button("Sign In Instead", use_container_width=True):
            navigate_to("signin")
    
    # Add Footer to Sign Up Page
    st.markdown("""
    <div class="auth-footer">
        <h4>🌐 BroadConnect - Premium Broadband Services</h4>
        <p>Experience lightning-fast internet with our fiber broadband connections</p>
        <p>📞 Customer Support: 1800-123-4567 | 📧 Email: support@broadconnect.com</p>
        <div class="footer-links">
            <a href="#">About Us</a>
            <a href="#">Privacy Policy</a>
            <a href="#">Terms of Service</a>
            <a href="#">Contact</a>
        </div>
        <p style="margin-top: 1rem; font-size: 0.8rem; color: #888;">
            © 2024 BroadConnect. All rights reserved.
        </p>
    </div>
    """, unsafe_allow_html=True)

def show_forgot_password_page():
    col1, col2, col3 = st.columns([1,2,1])
    with col1:
        if st.button("← Back to Sign In"):
            navigate_to("signin")
    
    col1, col2, col3 = st.columns([1,2,1])
    with col2:
        st.markdown("""
        <div class="auth-container">
            <div style="text-align: center; font-size: 4rem; margin-bottom: 1rem;">🔐</div>
            <h1 class="auth-title">Forgot Password?</h1>
            <p class="auth-subtitle">No worries! We'll send you a reset link</p>
        </div>
        """, unsafe_allow_html=True)
        
        with st.form("forgot_password_form"):
            st.markdown('<div class="info-alert">Enter your username or email address below. We\'ll send you a link to reset your password.</div>', unsafe_allow_html=True)
            
            username_or_email = st.text_input("Username or Email", placeholder="Enter your username or email address")
            
            submit_reset = st.form_submit_button("Send Reset Link", use_container_width=True, type="primary")
            
            if submit_reset:
                if not username_or_email:
                    st.markdown('<div class="error-alert">Please enter your username or email address</div>', unsafe_allow_html=True)
                else:
                    user = db.users.find_one({"$or": [{"username": username_or_email}, {"email": username_or_email}]})
                    if not user:
                        st.markdown('<div class="error-alert">User not found</div>', unsafe_allow_html=True)
                    elif not user.get("email"):
                        st.markdown('<div class="error-alert">User has no email address registered</div>', unsafe_allow_html=True)
                    else:
                        # Clean up old tokens
                        db.password_resets.delete_many({"username": user["username"]})
                        
                        # Create reset token
                        now = datetime.now(timezone.utc)
                        token_payload = {
                            "sub": user["username"],
                            "type": "password_reset",
                            "iat": int(now.timestamp()),
                            "exp": int((now + timedelta(hours=2)).timestamp())
                        }
                        
                        reset_token = jwt.encode(token_payload, APP_SECRET, algorithm='HS256')
                        
                        # Store token
                        db.password_resets.insert_one({
                            "username": user["username"],
                            "token": reset_token,
                            "created_at": now,
                            "used": False
                        })
                        
                        reset_link = f"{RESET_BASE_URL}?page=reset_password&reset_token={reset_token}"
                        
                        # Send email
                        success, message = send_reset_email(user["email"], reset_link, user["full_name"])
                        
                        if success:
                            st.markdown('<div class="success-alert">Password reset email sent! Check your inbox.</div>', unsafe_allow_html=True)
                        else:
                            st.markdown(f'<div class="error-alert">Failed to send email: {message}</div>', unsafe_allow_html=True)
        
        st.markdown("---")
        col_a, col_b = st.columns(2)
        with col_a:
            if st.button("Sign In", use_container_width=True):
                navigate_to("signin")
        with col_b:
            if st.button("Create Account", use_container_width=True):
                navigate_to("signup")
    
    # Add Footer to Forgot Password Page
    st.markdown("""
    <div class="auth-footer">
        <h4>🌐 BroadConnect - Premium Broadband Services</h4>
        <p>Experience lightning-fast internet with our fiber broadband connections</p>
        <p>📞 Customer Support: 1800-123-4567 | 📧 Email: support@broadconnect.com</p>
        <div class="footer-links">
            <a href="#">About Us</a>
            <a href="#">Privacy Policy</a>
            <a href="#">Terms of Service</a>
            <a href="#">Contact</a>
        </div>
        <p style="margin-top: 1rem; font-size: 0.8rem; color: #888;">
            © 2024 BroadConnect. All rights reserved.
        </p>
    </div>
    """, unsafe_allow_html=True)

def show_reset_password_page():
    col1, col2, col3 = st.columns([1,2,1])
    with col1:
        if st.button("← Back to Sign In"):
            # Clear reset token and navigate to signin
            st.session_state.reset_token = None
            navigate_to("signin")
    
    # Get token from URL first, then fallback to session state
    query_params = st.query_params
    reset_token = query_params.get("reset_token", st.session_state.get("reset_token", ""))
    
    if not reset_token:
        st.markdown('<div class="error-alert">No reset token found. Please use the link from your email.</div>', unsafe_allow_html=True)
        col1, col2, col3 = st.columns([1,2,1])
        with col2:
            if st.button("Request New Reset", use_container_width=True):
                navigate_to("forgot_password")
    else:
        if "reset_token" in query_params:
            st.session_state.reset_token = reset_token
        
        col1, col2, col3 = st.columns([1,2,1])
        with col2:
            st.markdown("""
            <div class="auth-container">
                <div style="text-align: center; font-size: 4rem; margin-bottom: 1rem;">🔒</div>
                <h1 class="auth-title">Reset Password</h1>
                <p class="auth-subtitle">Choose a new secure password</p>
            </div>
            """, unsafe_allow_html=True)
            
            with st.form("reset_password_form"):
                st.markdown('<div class="info-alert">Please enter your new password below. Make sure it\'s secure and easy to remember.</div>', unsafe_allow_html=True)
                
                new_password = st.text_input("New Password", type="password", placeholder="Enter your new password")
                confirm_new_password = st.text_input("Confirm New Password", type="password", placeholder="Confirm your new password")
                
                submit_reset = st.form_submit_button("Reset Password", use_container_width=True, type="primary")
                
                if submit_reset:
                    if not new_password or not confirm_new_password:
                        st.markdown('<div class="error-alert">Please enter both password fields</div>', unsafe_allow_html=True)
                    elif new_password != confirm_new_password:
                        st.markdown('<div class="error-alert">Passwords do not match</div>', unsafe_allow_html=True)
                    elif len(new_password) < 6:
                        st.markdown('<div class="error-alert">Password must be at least 6 characters long</div>', unsafe_allow_html=True)
                    else:
                        try:
                            # Decode token
                            payload = jwt.decode(reset_token, APP_SECRET, algorithms=['HS256'])
                            username = payload.get("sub")
                            
                            # Check if token exists and hasn't been used
                            reset_record = db.password_resets.find_one({
                                "username": username,
                                "token": reset_token,
                                "used": {"$ne": True}
                            })
                            
                            if not reset_record:
                                st.markdown('<div class="error-alert">Reset link not found or already used</div>', unsafe_allow_html=True)
                            else:
                                # Update password
                                db.users.update_one(
                                    {"username": username},
                                    {"$set": {"password_hash": hash_password(new_password)}}
                                )
                                
                                # Mark token as used
                                db.password_resets.update_one(
                                    {"_id": reset_record["_id"]},
                                    {"$set": {"used": True, "used_at": datetime.now(timezone.utc)}}
                                )
                                
                                st.markdown('<div class="success-alert">Password reset successfully!</div>', unsafe_allow_html=True)
                                st.balloons()
                                st.session_state.reset_token = None
                                navigate_to("signin")
                        
                        except jwt.ExpiredSignatureError:
                            st.markdown('<div class="error-alert">Reset link has expired. Please request a new one.</div>', unsafe_allow_html=True)
                        except jwt.InvalidTokenError:
                            st.markdown('<div class="error-alert">Invalid reset link</div>', unsafe_allow_html=True)
                        except Exception as e:
                            st.markdown(f'<div class="error-alert">Password reset failed: {str(e)}</div>', unsafe_allow_html=True)
            
            st.markdown("---")
            if st.button("Cancel Reset", use_container_width=True):
                st.session_state.reset_token = None
                navigate_to("signin")
    
    # Add Footer to Reset Password Page
    st.markdown("""
    <div class="auth-footer">
        <h4>🌐 BroadConnect - Premium Broadband Services</h4>
        <p>Experience lightning-fast internet with our fiber broadband connections</p>
        <p>📞 Customer Support: 1800-123-4567 | 📧 Email: support@broadconnect.com</p>
        <div class="footer-links">
            <a href="#">About Us</a>
            <a href="#">Privacy Policy</a>
            <a href="#">Terms of Service</a>
            <a href="#">Contact</a>
        </div>
        <p style="margin-top: 1rem; font-size: 0.8rem; color: #888;">
            © 2024 BroadConnect. All rights reserved.
        </p>
    </div>
    """, unsafe_allow_html=True)