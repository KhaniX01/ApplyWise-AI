import streamlit as st
from groq import Groq

DEFAULT_MODEL = "llama-3.3-70b-versatile"

def active_config():
    personal = st.session_state.get("personal_groq_key", "").strip()
    if personal:
        return personal, (st.session_state.get("personal_groq_model") or DEFAULT_MODEL), "Personal API"
    key = st.secrets.get("GROQ_API_KEY", "")
    model = st.secrets.get("GROQ_MODEL", DEFAULT_MODEL)
    if not key:
        raise RuntimeError("No Groq API key configured. Add the platform key in Streamlit Secrets or your own in Settings.")
    return key, model, "Platform API"

def get_client():
    key, model, label = active_config()
    return Groq(api_key=key), model, label

def test_connection(api_key=None, model=None):
    if api_key is None:
        client, selected_model, _ = get_client()
    else:
        client, selected_model = Groq(api_key=api_key), model or DEFAULT_MODEL
    result = client.chat.completions.create(
        model=selected_model,
        messages=[{"role": "user", "content": "Reply with OK."}],
        max_tokens=8, temperature=0
    )
    return bool(result.choices)

def answer_question(question, chunks, history=None):
    client, model, provider = get_client()
    context = "\n\n".join(
        f"[Source: {c['filename']}, page {c['page']}]\n{c['text']}" for c in chunks
    )
    system = (
        "You are ApplyWise AI, an educational application-document assistant. "
        "Answer only from the supplied document context. Do not invent eligibility rules, "
        "deadlines, fees, or requirements. If the context does not contain the answer, say so. "
        "Cite factual claims using [filename, page N]. Distinguish explicit facts from interpretation."
    )
    messages = [{"role": "system", "content": system},
                {"role": "user", "content": f"DOCUMENT CONTEXT:\n{context}\n\nQUESTION:\n{question}"}]
    for item in (history or [])[-6:]:
        if item.get("role") in ("user", "assistant"):
            messages.insert(-1, {"role": item["role"], "content": item["content"]})
    result = client.chat.completions.create(
        model=model, messages=messages, temperature=0.2, max_tokens=1200
    )
    return result.choices[0].message.content, provider, model
