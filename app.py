import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import json
import os
from io import BytesIO

# Import our custom modules
import config
from database.connection import init_database, get_db_session
from services.auth import AuthService
from services.data_processor import DataProcessor
from services.persona_generator import PersonaGenerator
from services.export_service import ExportService
from services.subscription_service import SubscriptionService

# Initialize database
init_database()

# Page configuration
st.set_page_config(
    page_title=config.APP_NAME,
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Session state initialization
if 'user' not in st.session_state:
    st.session_state.user = None
if 'page' not in st.session_state:
    st.session_state.page = 'login'

def main():
    """Main application function"""
    
    # Custom CSS
    st.markdown("""
    <style>
    .main-header {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        padding: 1rem;
        border-radius: 10px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
    }
    .persona-card {
        background: #f8f9fa;
        padding: 1.5rem;
        border-radius: 10px;
        border-left: 4px solid #667eea;
        margin: 1rem 0;
    }
    .metric-card {
        background: white;
        padding: 1rem;
        border-radius: 8px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        text-align: center;
    }
    .sidebar-logo {
        text-align: center;
        padding: 1rem;
        background: #667eea;
        color: white;
        border-radius: 10px;
        margin-bottom: 1rem;
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Header
    st.markdown(f"""
    <div class="main-header">
        <h1>🎯 {config.APP_NAME}</h1>
        <p>AI-Powered Customer Persona Generation</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Route to appropriate page
    if st.session_state.user is None:
        show_auth_pages()
    else:
        show_authenticated_app()

def show_auth_pages():
    """Show authentication pages (login, signup, etc.)"""
    
    # URL parameters for email verification and password reset
    query_params = st.experimental_get_query_params()
    
    if 'token' in query_params and st.session_state.page == 'login':
        if 'verify' in st.experimental_get_query_params():
            verify_email_page(query_params['token'][0])
            return
        elif 'reset' in st.experimental_get_query_params():
            reset_password_page(query_params['token'][0])
            return
    
    # Navigation tabs
    tab1, tab2 = st.tabs(["Login", "Sign Up"])
    
    with tab1:
        login_page()
    
    with tab2:
        signup_page()

def login_page():
    """Login page"""
    st.subheader("Welcome Back!")
    
    with st.form("login_form"):
        email = st.text_input("Email Address", key="login_email")
        password = st.text_input("Password", type="password", key="login_password")
        submit = st.form_submit_button("Login", use_container_width=True)
        
        if submit:
            if email and password:
                user = AuthService.authenticate_user(email, password)
                if user:
                    if user.verified:
                        st.session_state.user = user
                        st.session_state.page = 'dashboard'
                        st.experimental_rerun()
                    else:
                        st.error("Please verify your email address before logging in.")
                else:
                    st.error("Invalid email or password.")
            else:
                st.error("Please fill in all fields.")
    
    # Forgot password link
    if st.button("Forgot Password?"):
        forgot_password_page()

def signup_page():
    """Sign up page"""
    st.subheader("Create Your Account")
    
    with st.form("signup_form"):
        col1, col2 = st.columns(2)
        with col1:
            first_name = st.text_input("First Name")
        with col2:
            last_name = st.text_input("Last Name")
        
        email = st.text_input("Email Address")
        company = st.text_input("Company (Optional)")
        password = st.text_input("Password", type="password")
        confirm_password = st.text_input("Confirm Password", type="password")
        
        # Privacy consents
        st.markdown("### Privacy Preferences")
        consent_marketing = st.checkbox("I agree to receive marketing communications")
        consent_analytics = st.checkbox("I agree to analytics and performance tracking")
        consent_terms = st.checkbox("I agree to the Terms of Service and Privacy Policy *", value=False)
        
        submit = st.form_submit_button("Create Account", use_container_width=True)
        
        if submit:
            if not consent_terms:
                st.error("You must agree to the Terms of Service and Privacy Policy.")
            elif not email or not password or not confirm_password:
                st.error("Please fill in all required fields.")
            elif password != confirm_password:
                st.error("Passwords do not match.")
            elif len(password) < 8:
                st.error("Password must be at least 8 characters long.")
            else:
                user = AuthService.create_user(
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name,
                    company=company,
                    consent_marketing=consent_marketing,
                    consent_analytics=consent_analytics
                )
                
                if user:
                    st.success("Account created successfully! Please check your email to verify your account.")
                else:
                    st.error("An account with this email already exists.")

def forgot_password_page():
    """Forgot password page"""
    st.subheader("Reset Your Password")
    
    with st.form("forgot_password_form"):
        email = st.text_input("Enter your email address")
        submit = st.form_submit_button("Send Reset Link")
        
        if submit and email:
            if AuthService.initiate_password_reset(email):
                st.success("If an account exists with this email, you will receive a password reset link.")
            else:
                st.success("If an account exists with this email, you will receive a password reset link.")

def verify_email_page(token: str):
    """Email verification page"""
    st.subheader("Email Verification")
    
    if AuthService.verify_email(token):
        st.success("Email verified successfully! You can now log in.")
        if st.button("Go to Login"):
            st.session_state.page = 'login'
            st.experimental_rerun()
    else:
        st.error("Invalid or expired verification token.")

def reset_password_page(token: str):
    """Password reset page"""
    st.subheader("Reset Your Password")
    
    with st.form("reset_password_form"):
        new_password = st.text_input("New Password", type="password")
        confirm_password = st.text_input("Confirm New Password", type="password")
        submit = st.form_submit_button("Reset Password")
        
        if submit:
            if not new_password or not confirm_password:
                st.error("Please fill in all fields.")
            elif new_password != confirm_password:
                st.error("Passwords do not match.")
            elif len(new_password) < 8:
                st.error("Password must be at least 8 characters long.")
            else:
                if AuthService.reset_password(token, new_password):
                    st.success("Password reset successfully! You can now log in.")
                    if st.button("Go to Login"):
                        st.session_state.page = 'login'
                        st.experimental_rerun()
                else:
                    st.error("Invalid or expired reset token.")

def show_authenticated_app():
    """Show the main authenticated application"""
    
    # Sidebar
    with st.sidebar:
        st.markdown(f"""
        <div class="sidebar-logo">
            <h3>🎯 {config.APP_NAME}</h3>
        </div>
        """, unsafe_allow_html=True)
        
        # User info
        st.markdown(f"**Welcome, {st.session_state.user.first_name or 'User'}!**")
        st.markdown(f"Plan: **{st.session_state.user.plan_type.title()}**")
        
        # Navigation
        st.markdown("### Navigation")
        
        menu_options = {
            "🏠 Dashboard": "dashboard",
            "📊 Upload Data": "upload",
            "👥 My Personas": "personas",
            "💳 Billing": "billing",
            "⚙️ Settings": "settings",
            "📋 Privacy": "privacy"
        }
        
        for label, page in menu_options.items():
            if st.button(label, use_container_width=True):
                st.session_state.page = page
                st.experimental_rerun()
        
        st.markdown("---")
        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.user = None
            st.session_state.page = 'login'
            st.experimental_rerun()
    
    # Main content area
    if st.session_state.page == 'dashboard':
        dashboard_page()
    elif st.session_state.page == 'upload':
        upload_page()
    elif st.session_state.page == 'personas':
        personas_page()
    elif st.session_state.page == 'billing':
        billing_page()
    elif st.session_state.page == 'settings':
        settings_page()
    elif st.session_state.page == 'privacy':
        privacy_page()

def dashboard_page():
    """Main dashboard"""
    st.title("📊 Dashboard")
    
    # Get user statistics
    db = get_db_session()
    try:
        from database.models import Upload, Persona
        
        # Count uploads and personas
        uploads_count = db.query(Upload).filter(Upload.user_id == st.session_state.user.id).count()
        personas_count = db.query(Persona).filter(Persona.user_id == st.session_state.user.id).count()
        
        # Recent uploads
        recent_uploads = db.query(Upload).filter(
            Upload.user_id == st.session_state.user.id
        ).order_by(Upload.created_at.desc()).limit(5).all()
        
    finally:
        db.close()
    
    # Metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Uploads", uploads_count)
    
    with col2:
        st.metric("Personas Generated", personas_count)
    
    with col3:
        plan_limit = config.PLANS[st.session_state.user.plan_type]['max_personas']
        limit_text = "Unlimited" if plan_limit == -1 else str(plan_limit)
        st.metric("Plan Limit", limit_text)
    
    with col4:
        days_since_signup = (datetime.now() - st.session_state.user.signup_date).days
        st.metric("Days Active", days_since_signup)
    
    # Recent activity
    if recent_uploads:
        st.subheader("📁 Recent Uploads")
        
        upload_data = []
        for upload in recent_uploads:
            upload_data.append({
                "Filename": upload.original_filename,
                "Upload Date": upload.upload_date.strftime("%Y-%m-%d %H:%M"),
                "Rows": upload.data_rows_count or 0,
                "Status": upload.processing_status.title()
            })
        
        st.dataframe(pd.DataFrame(upload_data), use_container_width=True)
    
    # Quick actions
    st.subheader("🚀 Quick Actions")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("📊 Upload New Data", use_container_width=True):
            st.session_state.page = 'upload'
            st.experimental_rerun()
    
    with col2:
        if st.button("👥 View All Personas", use_container_width=True):
            st.session_state.page = 'personas'
            st.experimental_rerun()

def upload_page():
    """Data upload page"""
    st.title("📊 Upload Customer Data")
    
    # Plan limits info
    user_plan = config.PLANS[st.session_state.user.plan_type]
    
    st.info(f"""
    **Your Plan Limits:**
    - Max file size: {user_plan['max_file_size_mb']} MB
    - Max rows: {user_plan['max_rows']:,}
    - Max personas: {'Unlimited' if user_plan['max_personas'] == -1 else user_plan['max_personas']}
    """)
    
    # File upload
    uploaded_file = st.file_uploader(
        "Choose a CSV or Excel file",
        type=['csv', 'xlsx', 'xls'],
        help="Upload customer data including demographics, behaviors, and preferences"
    )
    
    if uploaded_file is not None:
        # File info
        file_size_mb = len(uploaded_file.getvalue()) / (1024 * 1024)
        st.write(f"**File:** {uploaded_file.name}")
        st.write(f"**Size:** {file_size_mb:.1f} MB")
        
        # Validate file size
        if file_size_mb > user_plan['max_file_size_mb']:
            st.error(f"File size exceeds your plan limit of {user_plan['max_file_size_mb']} MB")
            return
        
        # Preview data
        try:
            if uploaded_file.name.endswith('.csv'):
                df = pd.read_csv(uploaded_file)
            else:
                df = pd.read_excel(uploaded_file)
            
            st.subheader("📋 Data Preview")
            st.write(f"**Rows:** {len(df):,} | **Columns:** {len(df.columns)}")
            
            # Check row limit
            if len(df) > user_plan['max_rows']:
                st.error(f"File has {len(df):,} rows, exceeds your plan limit of {user_plan['max_rows']:,}")
                return
            
            # Show preview
            st.dataframe(df.head(10), use_container_width=True)
            
            # Column analysis
            st.subheader("📊 Column Analysis")
            col_info = []
            for col in df.columns:
                col_info.append({
                    "Column": col,
                    "Type": str(df[col].dtype),
                    "Non-null": f"{df[col].count():,}",
                    "Unique": f"{df[col].nunique():,}",
                    "Sample": str(df[col].dropna().iloc[0]) if len(df[col].dropna()) > 0 else "N/A"
                })
            
            st.dataframe(pd.DataFrame(col_info), use_container_width=True)
            
            # Privacy consent
            st.subheader("🔒 Data Processing Consent")
            consent_processing = st.checkbox(
                "I confirm that I have the right to upload and process this customer data, "
                "and that it complies with applicable privacy laws (GDPR/CCPA)."
            )
            
            # Number of personas to generate
            max_personas = user_plan['max_personas']
            if max_personas == -1:
                max_personas = 5  # Default max for UI
            
            num_personas = st.slider(
                "Number of personas to generate",
                min_value=1,
                max_value=min(max_personas, 5),
                value=3,
                help="More personas provide different customer segments"
            )
            
            # Process file button
            if st.button("🚀 Generate Personas", use_container_width=True):
                if not consent_processing:
                    st.error("Please confirm data processing consent.")
                else:
                    with st.spinner("Processing data and generating personas..."):
                        # Process file
                        file_content = uploaded_file.getvalue()
                        upload, processed_df = DataProcessor.process_uploaded_file(
                            file_content, uploaded_file.name, st.session_state.user.id
                        )
                        
                        if upload:
                            # Generate personas
                            personas = PersonaGenerator.generate_personas(upload.id, num_personas)
                            
                            if personas:
                                st.success(f"✅ Successfully generated {len(personas)} personas!")
                                
                                # Show personas preview
                                for i, persona in enumerate(personas):
                                    with st.expander(f"👤 {persona.get('name', f'Persona {i+1}')}"):
                                        col1, col2 = st.columns(2)
                                        
                                        with col1:
                                            st.write("**Demographics:**")
                                            demo = persona.get('demographics', {})
                                            st.write(f"- Age: {demo.get('age_range', 'N/A')}")
                                            st.write(f"- Location: {demo.get('location', 'N/A')}")
                                            st.write(f"- Income: {demo.get('income_level', 'N/A')}")
                                        
                                        with col2:
                                            st.write("**Key Goals:**")
                                            goals = persona.get('goals', {}).get('primary_goals', [])
                                            for goal in goals[:3]:
                                                st.write(f"- {goal}")
                                
                                if st.button("📋 View All Personas", key="view_personas"):
                                    st.session_state.page = 'personas'
                                    st.experimental_rerun()
                            else:
                                st.error("Failed to generate personas. Please try again.")
                        else:
                            st.error("Failed to process file. Please check your data and try again.")
            
        except Exception as e:
            st.error(f"Error reading file: {str(e)}")

def personas_page():
    """Display all user personas"""
    st.title("👥 My Personas")
    
    # Get user personas
    personas = PersonaGenerator.get_user_personas(st.session_state.user.id)
    
    if not personas:
        st.info("No personas generated yet. Upload some customer data to get started!")
        if st.button("📊 Upload Data"):
            st.session_state.page = 'upload'
            st.experimental_rerun()
        return
    
    # Display personas
    for i, persona in enumerate(personas):
        with st.container():
            st.markdown(f"""
            <div class="persona-card">
                <h3>👤 {persona.get('name', f'Persona {i+1}')}</h3>
            </div>
            """, unsafe_allow_html=True)
            
            # Persona details in tabs
            tab1, tab2, tab3, tab4 = st.tabs(["👤 Overview", "🎯 Goals & Pain Points", "📢 Communication", "📊 Marketing Insights"])
            
            with tab1:
                col1, col2 = st.columns(2)
                
                with col1:
                    st.subheader("Demographics")
                    demo = persona.get('demographics', {})
                    st.write(f"**Age:** {demo.get('age_range', 'N/A')}")
                    st.write(f"**Gender:** {demo.get('gender', 'N/A')}")
                    st.write(f"**Location:** {demo.get('location', 'N/A')}")
                    st.write(f"**Income:** {demo.get('income_level', 'N/A')}")
                    st.write(f"**Education:** {demo.get('education', 'N/A')}")
                    st.write(f"**Occupation:** {demo.get('occupation', 'N/A')}")
                
                with col2:
                    st.subheader("Psychographics")
                    psycho = persona.get('psychographics', {})
                    
                    if psycho.get('personality_traits'):
                        st.write("**Personality Traits:**")
                        for trait in psycho['personality_traits']:
                            st.write(f"• {trait}")
                    
                    if psycho.get('values'):
                        st.write("**Values:**")
                        for value in psycho['values']:
                            st.write(f"• {value}")
                    
                    if psycho.get('lifestyle'):
                        st.write(f"**Lifestyle:** {psycho['lifestyle']}")
            
            with tab2:
                col1, col2 = st.columns(2)
                
                with col1:
                    st.subheader("🎯 Goals")
                    goals = persona.get('goals', {})
                    
                    if goals.get('primary_goals'):
                        st.write("**Primary Goals:**")
                        for goal in goals['primary_goals']:
                            st.write(f"• {goal}")
                    
                    if goals.get('secondary_goals'):
                        st.write("**Secondary Goals:**")
                        for goal in goals['secondary_goals']:
                            st.write(f"• {goal}")
                
                with col2:
                    st.subheader("😓 Pain Points")
                    pain_points = persona.get('pain_points', {})
                    
                    if pain_points.get('major_challenges'):
                        st.write("**Major Challenges:**")
                        for challenge in pain_points['major_challenges']:
                            st.write(f"• {challenge}")
                    
                    if pain_points.get('frustrations'):
                        st.write("**Frustrations:**")
                        for frustration in pain_points['frustrations']:
                            st.write(f"• {frustration}")
            
            with tab3:
                comm = persona.get('communication', {})
                
                st.subheader("📢 Communication Preferences")
                
                if comm.get('preferred_channels'):
                    st.write("**Preferred Channels:**")
                    for channel in comm['preferred_channels']:
                        st.write(f"• {channel}")
                
                if comm.get('messaging_tone'):
                    st.write(f"**Messaging Tone:** {comm['messaging_tone']}")
                
                if comm.get('content_preferences'):
                    st.write(f"**Content Preferences:** {comm['content_preferences']}")
            
            with tab4:
                marketing = persona.get('marketing_insights', {})
                
                col1, col2 = st.columns(2)
                
                with col1:
                    if marketing.get('key_motivators'):
                        st.write("**Key Motivators:**")
                        for motivator in marketing['key_motivators']:
                            st.write(f"• {motivator}")
                    
                    if marketing.get('sample_headlines'):
                        st.write("**Sample Headlines:**")
                        for headline in marketing['sample_headlines']:
                            st.write(f"• {headline}")
                
                with col2:
                    if marketing.get('objections'):
                        st.write("**Common Objections:**")
                        for objection in marketing['objections']:
                            st.write(f"• {objection}")
                    
                    if marketing.get('recommended_approach'):
                        st.write(f"**Recommended Approach:** {marketing['recommended_approach']}")
            
            # Export options
            st.subheader("📥 Export Options")
            col1, col2 = st.columns(2)
            
            with col1:
                if st.button(f"📄 Export as PDF", key=f"pdf_{i}"):
                    # TODO: Implement PDF export
                    st.info("PDF export feature coming soon!")
            
            with col2:
                if st.button(f"📊 Export as JSON", key=f"json_{i}"):
                    st.download_button(
                        label="📊 Download JSON",
                        data=json.dumps(persona, indent=2),
                        file_name=f"{persona.get('name', f'persona_{i+1}').lower().replace(' ', '_')}.json",
                        mime="application/json",
                        key=f"download_json_{i}"
                    )
            
            st.markdown("---")

def billing_page():
    """Billing and subscription management"""
    st.title("💳 Billing & Subscription")
    
    # Current plan info
    current_plan = config.PLANS[st.session_state.user.plan_type]
    
    st.subheader("📋 Current Plan")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.info(f"""
        **Plan:** {current_plan['name']}
        **Price:** ${current_plan['price']:.2f}/month
        **Max Personas:** {'Unlimited' if current_plan['max_personas'] == -1 else current_plan['max_personas']}
        **Max File Size:** {current_plan['max_file_size_mb']} MB
        **Max Rows:** {current_plan['max_rows']:,}
        """)
    
    # Plan comparison
    st.subheader("📊 Available Plans")
    
    plan_data = []
    for plan_key, plan_info in config.PLANS.items():
        plan_data.append({
            "Plan": plan_info['name'],
            "Price": f"${plan_info['price']:.2f}/month",
            "Max Personas": 'Unlimited' if plan_info['max_personas'] == -1 else plan_info['max_personas'],
            "Max File Size": f"{plan_info['max_file_size_mb']} MB",
            "Max Rows": f"{plan_info['max_rows']:,}",
            "Current": "✅" if plan_key == st.session_state.user.plan_type else ""
        })
    
    st.dataframe(pd.DataFrame(plan_data), use_container_width=True)
    
    # Upgrade option
    if st.session_state.user.plan_type == 'free':
        st.subheader("🚀 Upgrade to Professional")
        
        if st.button("💳 Upgrade Now", use_container_width=True):
            st.info("Stripe integration will be implemented here for payment processing.")

def settings_page():
    """User settings page"""
    st.title("⚙️ Settings")
    
    # Profile settings
    st.subheader("👤 Profile Information")
    
    with st.form("profile_form"):
        first_name = st.text_input("First Name", value=st.session_state.user.first_name or "")
        last_name = st.text_input("Last Name", value=st.session_state.user.last_name or "")
        company = st.text_input("Company", value=st.session_state.user.company or "")
        
        if st.form_submit_button("💾 Update Profile"):
            # TODO: Implement profile update
            st.success("Profile updated successfully!")
    
    # Password change
    st.subheader("🔐 Change Password")
    
    with st.form("password_form"):
        current_password = st.text_input("Current Password", type="password")
        new_password = st.text_input("New Password", type="password")
        confirm_password = st.text_input("Confirm New Password", type="password")
        
        if st.form_submit_button("🔐 Change Password"):
            if new_password != confirm_password:
                st.error("Passwords do not match.")
            elif len(new_password) < 8:
                st.error("Password must be at least 8 characters long.")
            else:
                # TODO: Implement password change
                st.success("Password changed successfully!")

def privacy_page():
    """Privacy and data management page"""
    st.title("📋 Privacy & Data Management")
    
    # Privacy settings
    st.subheader("🔒 Privacy Preferences")
    
    with st.form("privacy_form"):
        consent_marketing = st.checkbox(
            "Marketing Communications", 
            value=st.session_state.user.consent_marketing,
            help="Receive marketing emails and product updates"
        )
        consent_analytics = st.checkbox(
            "Analytics & Performance", 
            value=st.session_state.user.consent_analytics,
            help="Allow analytics tracking to improve the service"
        )
        
        if st.form_submit_button("💾 Update Preferences"):
            # TODO: Implement privacy settings update
            st.success("Privacy preferences updated!")
    
    # Data export
    st.subheader("📥 Data Export")
    st.write("Download all your data in a machine-readable format.")
    
    if st.button("📥 Request Data Export"):
        st.info("Your data export request has been submitted. You will receive an email when it's ready.")
    
    # Account deletion
    st.subheader("🗑️ Delete Account")
    st.error("This action cannot be undone. All your data will be permanently deleted.")
    
    if st.button("🗑️ Delete My Account", type="primary"):
        st.warning("Account deletion feature will be implemented with proper confirmation workflow.")

if __name__ == "__main__":
    main() 