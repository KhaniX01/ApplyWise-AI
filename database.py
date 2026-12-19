import streamlit as st
from supabase import create_client

@st.cache_resource
def get_supabase():
    url = st.secrets.get("SUPABASE_URL")
    key = st.secrets.get("SUPABASE_ANON_KEY")
    if not url or not key:
        raise RuntimeError("Supabase credentials are missing in Streamlit Secrets.")
    return create_client(url, key)

def current_user_id():
    user = st.session_state.get("user")
    if not user:
        raise RuntimeError("Please sign in.")
    return user.id

def rows(table, **filters):
    q = get_supabase().table(table).select("*")
    for k, v in filters.items():
        q = q.eq(k, v)
    return q.execute().data or []

def insert_row(table, data):
    return get_supabase().table(table).insert(data).execute().data

def update_row(table, row_id, data):
    return get_supabase().table(table).update(data).eq("id", row_id).execute().data

def delete_row(table, row_id):
    return get_supabase().table(table).delete().eq("id", row_id).execute().data

def upload_file(path, content, content_type="application/pdf"):
    return get_supabase().storage.from_("user-documents").upload(
        path, content, {"content-type": content_type, "upsert": "true"}
    )

def download_file(path):
    return get_supabase().storage.from_("user-documents").download(path)

def remove_file(path):
    return get_supabase().storage.from_("user-documents").remove([path])
