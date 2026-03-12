import os
import streamlit as st


def _get_env_creds():
    user = os.getenv("PHARMAIQ_USER", "admin")
    pwd = os.getenv("PHARMAIQ_PASSWORD", "admin")
    return user, pwd


def is_authenticated():
    return st.session_state.get("pharmaiq_authenticated", False)


def check_credentials(username: str, password: str) -> bool:
    env_user, env_pwd = _get_env_creds()
    return username == env_user and password == env_pwd


def show_login():
    """Render a simple login form in the sidebar. Does not perform network calls.

    Credentials are read from the environment variables PHARMAIQ_USER / PHARMAIQ_PASSWORD.
    Default fallback is 'admin' / 'admin'. This is intended for demo/dev only.
    """
    st.sidebar.markdown("### Login")
    username = st.sidebar.text_input("Username")
    password = st.sidebar.text_input("Password", type="password")
    if st.sidebar.button("Login"):
        if check_credentials(username, password):
            st.session_state["pharmaiq_authenticated"] = True
            st.sidebar.success("Logged in")
        else:
            st.sidebar.error("Invalid credentials")


def show_logout():
    if st.sidebar.button("Logout"):
        st.session_state["pharmaiq_authenticated"] = False
        st.sidebar.info("Logged out")
