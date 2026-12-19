import streamlit as st
from modules.database import get_supabase

def auth_screen():
    st.markdown("## Welcome to ApplyWise AI")
    st.caption("Sign in to manage your opportunities and documents.")
    tab1, tab2, tab3 = st.tabs(["Login", "Create account", "Reset password"])
    with tab1:
        with st.form("login_form"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login", use_container_width=True)
        if submitted:
            try:
                result = get_supabase().auth.sign_in_with_password({"email": email.strip(), "password": password})
                st.session_state.user = result.user
                st.session_state.session = result.session
                st.rerun()
            except Exception as e:
                st.error(f"Login failed: {e}")
    with tab2:
        with st.form("signup_form"):
            name = st.text_input("Full name")
            email = st.text_input("Email", key="signup_email")
            password = st.text_input("Password (minimum 8 characters)", type="password", key="signup_password")
            submitted = st.form_submit_button("Create account", use_container_width=True)
        if submitted:
            if len(password) < 8:
                st.error("Use a password with at least 8 characters.")
            elif not name.strip() or "@" not in email:
                st.error("Enter a valid name and email.")
            else:
                try:
                    result = get_supabase().auth.sign_up({"email": email.strip(), "password": password,
                                                          "options": {"data": {"full_name": name.strip()}}})
                    st.success("Account created. Check your email if confirmation is enabled, then sign in.")
                except Exception as e:
                    st.error(f"Sign up failed: {e}")
    with tab3:
        with st.form("reset_form"):
            email = st.text_input("Account email", key="reset_email")
            submitted = st.form_submit_button("Send password reset link")
        if submitted:
            try:
                get_supabase().auth.reset_password_for_email(email.strip())
                st.success("If the account exists, a password reset email has been sent.")
            except Exception as e:
                st.error(f"Could not send reset email: {e}")

def logout():
    try:
        get_supabase().auth.sign_out()
    finally:
        for key in ("user", "session", "chat_messages", "active_doc_ids"):
            st.session_state.pop(key, None)
        st.rerun()
