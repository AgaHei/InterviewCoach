"""
Nœud ingest_documents
─────────────────────
Reçoit les documents bruts (PDF bytes ou texte) et peuple
job_offer_raw + cv_raw dans l'état. Pas d'appel LLM ici.
"""
import io
from graph.state import InterviewState


def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Extrait le texte d'un PDF via PyMuPDF."""
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        pages = [page.get_text() for page in doc]
        return "\n\n".join(pages).strip()
    except ImportError:
        raise ImportError("PyMuPDF n'est pas installé : pip install pymupdf")
    except Exception as e:
        raise ValueError(f"Erreur lors du parsing PDF : {e}")


def ingest_documents(state: InterviewState) -> dict:
    """
    Nœud LangGraph : normalise les inputs bruts.

    Utilisation depuis Streamlit :
        state["job_offer_raw"] peut déjà être du texte pur
        OU un marqueur spécial "PDF::<base64>" si upload fichier.

    Dans la version MVP, Streamlit passe directement le texte extrait.
    Ce nœud valide et nettoie.
    """
    job_raw = state.get("job_offer_raw", "").strip()
    cv_raw = state.get("cv_raw", "").strip()

    if not job_raw:
        raise ValueError("L'offre d'emploi est vide. Veuillez coller le texte ou uploader un PDF.")
    if not cv_raw:
        raise ValueError("Le CV est vide. Veuillez coller le texte ou uploader un PDF.")

    MIN_CHARS = 100
    if len(job_raw) < MIN_CHARS:
        raise ValueError(f"L'offre d'emploi semble trop courte ({len(job_raw)} caractères).")
    if len(cv_raw) < MIN_CHARS:
        raise ValueError(f"Le CV semble trop court ({len(cv_raw)} caractères).")

    MAX_CHARS = 15_000
    return {
        "job_offer_raw": job_raw[:MAX_CHARS],
        "cv_raw": cv_raw[:MAX_CHARS],
    }


def extract_text_from_uploaded_file(uploaded_file) -> str:
    """
    Helper Streamlit : convertit un st.file_uploader en texte.
    Appelé dans ui/act1.py, pas dans le graphe directement.
    """
    if uploaded_file is None:
        return ""

    name = uploaded_file.name.lower()
    raw_bytes = uploaded_file.read()

    if name.endswith(".pdf"):
        return extract_text_from_pdf(raw_bytes)
    elif name.endswith(".txt"):
        return raw_bytes.decode("utf-8", errors="replace")
    elif name.endswith(".docx"):
        try:
            from docx import Document
            doc = Document(io.BytesIO(raw_bytes))
            return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
        except ImportError:
            raise ImportError("python-docx n'est pas installé : pip install python-docx")
    else:
        raise ValueError(f"Format non supporté : {name}. Utilisez PDF, TXT ou DOCX.")
