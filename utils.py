
import streamlit as st
from datetime import datetime, timezone


def init_state():
    defaults = {
        "user": None,
        "session": None,
        "page": "Dashboard",
        "personal_groq_key": "",
        "personal_groq_model": "",
        "chat_messages": [],
        "active_doc_ids": []
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def current_user_id():
    user = st.session_state.get("user")

    if user is None:
        return None

    if isinstance(user, dict):
        return user.get("id")

    return getattr(user, "id", None)


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def safe_error(exc):
    msg = str(exc)

    for secret_name in (
        "GROQ_API_KEY",
        "SUPABASE_ANON_KEY",
        "SUPABASE_KEY"
    ):
        try:
            secret = st.secrets.get(secret_name, "")

            if secret:
                msg = msg.replace(secret, "[REDACTED]")

        except Exception:
            pass

    return msg[:500]
