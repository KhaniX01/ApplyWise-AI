# ApplyWise AI — Smart Application Intelligence

A Streamlit application for managing education opportunities and asking evidence-grounded questions about uploaded PDF documents.

## Features implemented

- Supabase email/password sign-up, login, logout and reset-email flow.
- User-scoped documents, chunks, chat records, saved opportunities and application tracking.
- PDF text extraction, chunking, local Sentence Transformers embeddings, FAISS similarity retrieval and Groq answers with filename/page citations.
- Eligibility analysis grounded in selected documents.
- Session-only personal Groq key configuration and platform-key fallback.
- Responsive custom CSS and mobile-friendly Streamlit layouts.

## Important implementation notes

- Scanned/image-only PDFs are not OCR processed. Upload a text-based PDF.
- FAISS is rebuilt from the signed-in user's stored chunk embeddings at retrieval time. This avoids depending on ephemeral local disk storage on Streamlit Cloud.
- `document_chunks.embedding` uses JSONB for portable storage on Supabase free tier. This is suitable for a small MVP; for larger collections, migrate to pgvector and add an ANN index.
- The Explore page contains sample/demo records only. Do not treat them as active opportunities.
- Personal Groq credentials live in Streamlit session state only. They are not persisted.
- Supabase Auth email confirmation and password reset redirect URLs must be configured in Supabase Auth settings.
- For a production multi-tenant deployment, consider adding rate limits, file malware scanning, audit logging, account deletion/export, and server-side job processing.

## Local setup

1. Create a Supabase project.
2. Run `sql/schema.sql` in the Supabase SQL Editor.
3. In Supabase Storage, confirm the private `user-documents` bucket and policies exist (the SQL also creates them).
4. Create `.streamlit/secrets.toml` using `.streamlit/secrets.toml.example` as a template.
5. Create a virtual environment and install dependencies:

   ```bash
   python -m venv .venv
   # Windows:
   .venv\\Scripts\\activate
   # macOS/Linux:
   source .venv/bin/activate
   pip install -r requirements.txt
   streamlit run app.py
   ```

## Supabase setup

- Enable Email provider under Authentication → Providers.
- Configure Site URL and Redirect URLs for local development and your deployed Streamlit app.
- Use the Supabase Project URL and anon/public key in Streamlit Secrets.
- Never use the Supabase service-role key in this client application.
- RLS is enabled for all user-owned tables. The app sends the authenticated user's JWT through the Supabase client after sign-in.

## Streamlit Secrets

```toml
SUPABASE_URL = "https://YOUR_PROJECT.supabase.co"
SUPABASE_ANON_KEY = "YOUR_SUPABASE_ANON_KEY"
GROQ_API_KEY = "YOUR_PLATFORM_GROQ_API_KEY"
GROQ_MODEL = "llama-3.3-70b-versatile"
```

Add these values in Streamlit Community Cloud → App → Settings → Secrets. Do not commit `secrets.toml`.

## GitHub and Streamlit Cloud deployment

1. Create a GitHub repository named `ApplyWise-AI`.
2. Add the project files, excluding `.streamlit/secrets.toml`.
3. Push the repository to GitHub.
4. In Streamlit Community Cloud, create an app from the repository, branch and `app.py`.
5. Add the four secrets above in the app settings.
6. Deploy and test sign-up, login, PDF indexing, retrieval, eligibility analysis and application CRUD.

## Operational cautions

- Streamlit Community Cloud has finite memory and CPU. The embedding model downloads on first use and may make the first request slower.
- Groq model availability and rate limits change. Select a currently available model in Settings and test the connection.
- The application currently uses Streamlit session state for active auth state. If a session expires, sign in again.
- For reset-password completion, configure the Supabase redirect URL and implement the provider's recovery callback flow before public production launch.
- Review current package compatibility and provider limits before upgrading dependencies.
