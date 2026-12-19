import streamlit as st
import numpy as np
from sentence_transformers import SentenceTransformer

@st.cache_resource
def get_embedding_model():
    # CPU-friendly multilingual model; first use downloads model weights.
    return SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", device="cpu")

def embed_texts(texts):
    vectors = get_embedding_model().encode(
        texts, convert_to_numpy=True, normalize_embeddings=True,
        show_progress_bar=False
    )
    return np.asarray(vectors, dtype="float32")
