import streamlit as st
from modules.utils import init_state, safe_error
from modules.auth import auth_screen, logout
from modules.database import rows, insert_row, update_row, delete_row
from modules.rag_engine import index_pdf, retrieve, list_documents, delete_document
from modules.groq_client import answer_question, active_config, test_connection, DEFAULT_MODEL

st.set_page_config(page_title="ApplyWise AI", page_icon="🎓", layout="wide", initial_sidebar_state="expanded")
init_state()
with open("assets/style.css", encoding="utf-8") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

def uid():
    return st.session_state.user.id

def section_title(title, subtitle=""):
    st.title(title)
    if subtitle: st.caption(subtitle)

def card(title, body, foot=""):
    st.markdown(f'<div class="aw-card"><div class="aw-eyebrow">{title}</div><div style="margin-top:8px">{body}</div><div class="aw-muted" style="font-size:12px;margin-top:10px">{foot}</div></div>', unsafe_allow_html=True)

if not st.session_state.user:
    st.markdown('<div class="aw-hero"><div class="aw-eyebrow" style="color:#D8D5FF">SMART APPLICATION INTELLIGENCE</div><h1>ApplyWise AI</h1><p>Find Opportunities. Understand Requirements. Apply Smarter.</p></div>', unsafe_allow_html=True)
    try:
        auth_screen()
    except Exception as e:
        st.error(f"Authentication service unavailable: {safe_error(e)}")
    st.stop()

with st.sidebar:
    st.markdown("## 🎓 ApplyWise AI")
    st.caption("Your opportunity intelligence workspace")
    pages = ["Dashboard", "AI Assistant", "Eligibility Checker", "Explore Opportunities",
             "Document Library", "Application Tracker", "Settings"]
    page = st.radio("NAVIGATION", pages, label_visibility="collapsed",
                    index=pages.index(st.session_state.get("page", "Dashboard")))
    st.session_state.page = page
    st.divider()
    st.caption(st.session_state.user.email)
    if st.button("Log out", use_container_width=True):
        logout()

page = st.session_state.page
try:
    docs = list_documents()
except Exception as e:
    docs = []
    st.error(f"Could not load your documents: {safe_error(e)}")

if page == "Dashboard":
    st.markdown('<div class="aw-hero"><div class="aw-eyebrow" style="color:#D8D5FF">YOUR APPLICATION WORKSPACE</div><h1>Welcome back!</h1><p>Your next opportunity starts here.</p></div>', unsafe_allow_html=True)
    try:
        apps = rows("applications", user_id=uid())
        saved = rows("saved_opportunities", user_id=uid())
        chats = rows("chat_history", user_id=uid())
    except Exception:
        apps, saved, chats = [], [], []
    a,b,c,d = st.columns(4)
    a.metric("Documents uploaded", len(docs))
    b.metric("Questions asked", len(chats))
    c.metric("Saved opportunities", len(saved))
    d.metric("Active applications", sum(x.get("status") in ("Planning","In Progress","Submitted") for x in apps))
    st.subheader("Your workspace")
    x,y = st.columns(2)
    with x:
        card("AI ASSISTANT", "Ask questions about scholarship and admission PDFs. Answers include source pages.", "Evidence-based document intelligence")
        if st.button("Open AI Assistant", type="primary"): st.session_state.page="AI Assistant"; st.rerun()
    with y:
        card("DOCUMENT LIBRARY", "Upload official PDFs and build your searchable personal knowledge base.", "Private user-scoped documents")
        if st.button("Manage documents"): st.session_state.page="Document Library"; st.rerun()
    st.subheader("Application progress")
    if apps:
        for item in apps[:5]:
            st.write(f"**{item['opportunity_name']}** · {item['status']}")
            st.progress({"Planning":.1,"In Progress":.5,"Submitted":.85,"Accepted":1,"Rejected":1}.get(item["status"],0))
    else:
        st.info("No applications tracked yet. Add one from Application Tracker.")
    st.caption("Opportunity recommendations and activity are personalized when you add and save records. Sample opportunity content is labelled demo.")

elif page == "AI Assistant":
    section_title("AI Document Assistant", "Ask questions grounded in your uploaded official documents.")
    if not docs:
        st.info("Upload and index a PDF in Document Library before asking document-specific questions.")
    else:
        chosen = st.multiselect("Search within documents", [d["id"] for d in docs],
                                default=[d["id"] for d in docs],
                                format_func=lambda v: next((d["file_name"] for d in docs if d["id"]==v), v))
        for m in st.session_state.chat_messages:
            with st.chat_message(m["role"]): st.markdown(m["content"])
        prompt = st.chat_input("Ask about eligibility, deadlines, required documents...")
        if prompt:
            st.session_state.chat_messages.append({"role":"user","content":prompt})
            with st.chat_message("user"): st.markdown(prompt)
            with st.chat_message("assistant"):
                with st.spinner("Searching your documents and preparing an answer..."):
                    try:
                        chunks = retrieve(prompt, chosen)
                        if not chunks:
                            response = "I couldn't find relevant text in the selected documents. Try uploading a text-based PDF or asking a more specific question."
                        else:
                            response, provider, model = answer_question(prompt, chunks, st.session_state.chat_messages[:-1])
                            st.caption(f"AI: {provider} · {model}")
                        st.markdown(response)
                        st.session_state.chat_messages.append({"role":"assistant","content":response})
                        try:
                            insert_row("chat_history", {"user_id":uid(),"role":"user","content":prompt})
                            insert_row("chat_history", {"user_id":uid(),"role":"assistant","content":response})
                        except Exception: pass
                    except Exception as e:
                        st.error(f"AI request failed: {safe_error(e)}")
        with st.expander("Suggested questions"):
            st.write("- Am I eligible for this scholarship?")
            st.write("- What documents are required?")
            st.write("- Explain the application process.")
            st.write("- What is the application deadline?")
            st.write("- Summarize this document.")
    if st.button("Clear current chat"):
        st.session_state.chat_messages=[]; st.rerun()

elif page == "Eligibility Checker":
    section_title("Eligibility Checker", "Compare your profile with requirements found in an uploaded document.")
    if not docs:
        st.info("Upload a scholarship or admission PDF in Document Library first.")
    else:
        with st.form("eligibility_form"):
            name=st.text_input("Full name")
            education=st.selectbox("Education level",["Intermediate","Bachelor's","Master's","PhD","Other"])
            degree=st.text_input("Degree program")
            semester=st.text_input("Current semester")
            cgpa=st.text_input("CGPA (if applicable)")
            country=st.text_input("Country", "Pakistan")
            year=st.number_input("Expected graduation year", min_value=2026, max_value=2040, value=2029)
            doc_id=st.selectbox("Source document", [d["id"] for d in docs],
                                format_func=lambda v: next(d["file_name"] for d in docs if d["id"]==v))
            go=st.form_submit_button("Analyze eligibility", type="primary")
        if go:
            profile=f"Name: {name}; education: {education}; degree: {degree}; semester: {semester}; CGPA: {cgpa}; country: {country}; graduation year: {year}."
            with st.spinner("Comparing your profile with source requirements..."):
                try:
                    chunks=retrieve("Extract all eligibility requirements, thresholds, exclusions and required applicant details. " + profile,[doc_id],8)
                    if not chunks: st.warning("No relevant eligibility text was found.")
                    else:
                        from modules.groq_client import answer_question
                        result,_,_=answer_question("Evaluate this student profile against the document. Profile: "+profile+
                        "\nReturn: potential status (Potentially Eligible / Requirements Not Met / More Information Needed), requirements found, matches, unmet requirements, missing information. Do not claim confirmed eligibility. Cite every requirement with [filename, page N].",chunks)
                        st.markdown(result)
                except Exception as e: st.error(safe_error(e))

elif page == "Explore Opportunities":
    section_title("Explore Opportunities", "Discover and organize scholarships, internships and admissions.")
    st.info("The opportunities below are clearly labelled sample records. Connect a verified provider/API before treating listings or deadlines as current.")
    demo=[
      {"title":"Merit-Based Undergraduate Scholarship","org":"Demo University","country":"Pakistan","kind":"Scholarship","deadline":"Demo deadline — verify with provider","funding":"Funding details not verified","desc":"Sample listing for demonstrating opportunity cards."},
      {"title":"AI Research Internship","org":"Demo Research Lab","country":"Remote","kind":"Internship","deadline":"Demo deadline — verify with provider","funding":"Not specified","desc":"Sample listing; not an active verified vacancy."},
      {"title":"International Master's Admission","org":"Demo Institute","country":"Germany","kind":"Admission","deadline":"Demo deadline — verify with provider","funding":"Not specified","desc":"Sample listing for interface testing."}
    ]
    query=st.text_input("Search opportunities")
    kind=st.selectbox("Category",["All","Scholarship","Internship","Admission"])
    for i,item in enumerate(demo):
        if kind!="All" and item["kind"]!=kind: continue
        if query and query.lower() not in str(item).lower(): continue
        with st.container(border=True):
            st.markdown(f"### {item['title']}")
            st.caption(f"{item['org']} · {item['country']} · {item['kind']}")
            st.write(item["desc"])
            st.write(f"**Deadline:** {item['deadline']}  ·  **Funding:** {item['funding']}")
            if st.button("Save demo opportunity",key=f"save{i}"):
                try:
                    insert_row("saved_opportunities",{"user_id":uid(),"title":item["title"],"organization":item["org"],"details":item["desc"]})
                    st.success("Saved.")
                except Exception as e: st.error(safe_error(e))

elif page == "Document Library":
    section_title("Document Library", "Upload official PDF documents to your private searchable library.")
    uploads=st.file_uploader("Upload PDF documents",type=["pdf"],accept_multiple_files=True,help="Maximum 15 MB per PDF. Text-based PDFs are supported; scanned PDFs require OCR.")
    if uploads and st.button("Process and index PDFs",type="primary"):
        for up in uploads:
            try:
                with st.spinner(f"Processing {up.name}..."):
                    doc,count=index_pdf(up)
                st.success(f"{up.name}: indexed {count} chunks.")
            except Exception as e: st.error(f"{up.name}: {safe_error(e)}")
        st.rerun()
    st.subheader("Your documents")
    if not docs: st.info("No documents uploaded yet.")
    for d in docs:
        with st.container(border=True):
            left,right=st.columns([4,1])
            left.markdown(f"**{d['file_name']}**")
            left.caption(f"{d.get('status','uploaded').title()} · {round(d.get('file_size',0)/1024)} KB · {str(d.get('uploaded_at',''))[:10]}")
            if right.button("Delete",key=f"del{d['id']}"):
                try: delete_document(d); st.success("Document deleted."); st.rerun()
                except Exception as e: st.error(safe_error(e))

elif page == "Application Tracker":
    section_title("Application Tracker", "Keep your application pipeline organized.")
    with st.form("add_application"):
        name=st.text_input("Opportunity name")
        org=st.text_input("Organization")
        deadline=st.date_input("Deadline")
        status=st.selectbox("Status",["Planning","In Progress","Submitted","Accepted","Rejected"])
        notes=st.text_area("Notes")
        submitted=st.form_submit_button("Add application",type="primary")
    if submitted and name.strip():
        try:
            insert_row("applications",{"user_id":uid(),"opportunity_name":name.strip(),"organization":org,
                "deadline":str(deadline),"status":status,"notes":notes})
            st.success("Application added."); st.rerun()
        except Exception as e: st.error(safe_error(e))
    try: apps=rows("applications",user_id=uid())
    except Exception as e: apps=[]; st.error(safe_error(e))
    for app in apps:
        with st.container(border=True):
            st.markdown(f"**{app['opportunity_name']}** · {app.get('organization','')}")
            st.caption(f"Deadline: {app.get('deadline','')} · Status: {app.get('status','Planning')}")
            with st.expander("Update application"):
                new_status=st.selectbox("Status",["Planning","In Progress","Submitted","Accepted","Rejected"],
                                        index=["Planning","In Progress","Submitted","Accepted","Rejected"].index(app.get("status","Planning")),
                                        key=f"status{app['id']}")
                new_notes=st.text_area("Notes",app.get("notes",""),key=f"notes{app['id']}")
                c1,c2=st.columns(2)
                if c1.button("Save changes",key=f"update{app['id']}"):
                    try: update_row("applications",app["id"],{"status":new_status,"notes":new_notes}); st.rerun()
                    except Exception as e: st.error(safe_error(e))
                if c2.button("Delete",key=f"remove{app['id']}"):
                    try: delete_row("applications",app["id"]); st.rerun()
                    except Exception as e: st.error(safe_error(e))

elif page == "Settings":
    section_title("Settings", "Manage your profile and AI provider configuration.")
    st.subheader("Profile")
    st.write(f"**Email:** {st.session_state.user.email}")
    st.write(f"**User ID:** `{uid()}`")
    st.divider()
    st.subheader("Use Your Own Groq API Key")
    st.info("If the default AI service is unavailable, your API key or selected model may not be working. You can configure your own Groq API key to continue using ApplyWise AI.")
    st.caption("Personal keys are stored only in this Streamlit session and are not saved to Supabase.")
    key=st.text_input("Groq API Key",type="password",placeholder="gsk_...",value="")
    model=st.text_input("Groq model name",value=st.session_state.get("personal_groq_model") or DEFAULT_MODEL)
    c1,c2,c3=st.columns(3)
    if c1.button("Save Configuration",type="primary"):
        if not key.strip(): st.warning("Enter your key first.")
        else:
            st.session_state.personal_groq_key=key.strip()
            st.session_state.personal_groq_model=model.strip()
            st.success("Personal API configuration saved for this session.")
    if c2.button("Test API Connection"):
        try:
            test_key=key.strip() or st.session_state.get("personal_groq_key")
            test_model=model.strip() or DEFAULT_MODEL
            if test_key: test_connection(test_key,test_model)
            else: test_connection()
            st.success("Connection successful.")
        except Exception as e: st.error(f"Connection test failed: {safe_error(e)}")
    if c3.button("Clear API Configuration"):
        st.session_state.personal_groq_key=""
        st.session_state.personal_groq_model=""
        st.success("Personal API configuration cleared.")
    try:
        _,active_model,provider=active_config()
        st.success(f"Active provider: {provider} · Model: {active_model}")
    except Exception as e: st.warning(safe_error(e))
