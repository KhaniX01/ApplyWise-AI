import faiss
import numpy as np
from modules.embeddings import embed_texts
from modules.pdf_processor import extract_pdf_pages, chunk_pages
from modules.database import upload_file, insert_row, rows, download_file, delete_row, remove_file
from modules.utils import current_user_id, now_iso

def index_pdf(uploaded_file):
    user_id = current_user_id()
    raw = uploaded_file.getvalue()
    if len(raw) > 15 * 1024 * 1024:
        raise ValueError("PDF exceeds the 15 MB upload limit.")
    if not uploaded_file.name.lower().endswith(".pdf") or not raw.startswith(b"%PDF"):
        raise ValueError("Please upload a valid PDF file.")
    pages = extract_pdf_pages(raw)
    chunks = chunk_pages(pages)
    vectors = embed_texts([c["text"] for c in chunks])
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    # FAISS is rebuilt from user-authorized documents per session; source chunks are in Supabase.
    path = f"{user_id}/{uploaded_file.name}"
    upload_file(path, raw)
    doc = insert_row("documents", {
        "user_id": user_id, "file_name": uploaded_file.name,
        "storage_path": path, "file_size": len(raw),
        "status": "indexed", "uploaded_at": now_iso()
    })[0]
    for c, vector in zip(chunks, vectors):
        insert_row("document_chunks", {
            "user_id": user_id, "document_id": doc["id"],
            "file_name": uploaded_file.name, "page_number": c["page"],
            "content": c["text"], "embedding": vector.tolist()
        })
    return doc, len(chunks)

def retrieve(question, document_ids=None, top_k=5):
    user_id = current_user_id()
    query_vec = embed_texts([question])[0]
    q = __import__("modules.database", fromlist=["get_supabase"]).get_supabase().table("document_chunks").select("*").eq("user_id", user_id)
    if document_ids:
        q = q.in_("document_id", document_ids)
    data = q.limit(2000).execute().data or []
    if not data:
        return []
    matrix = np.asarray([x["embedding"] for x in data], dtype="float32")
    index = faiss.IndexFlatIP(matrix.shape[1])
    index.add(matrix)
    scores, ids = index.search(query_vec.reshape(1, -1), min(top_k, len(data)))
    return [dict(data[i], score=float(scores[0][rank]), page=data[i]["page_number"],
                 filename=data[i]["file_name"], text=data[i]["content"])
            for rank, i in enumerate(ids[0]) if i >= 0]

def list_documents():
    return rows("documents", user_id=current_user_id())

def delete_document(doc):
    delete_row("documents", doc["id"])
    # Chunk rows cascade through the database foreign key.
    remove_file(doc["storage_path"])
