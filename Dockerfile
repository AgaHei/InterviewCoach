# ── Base image ────────────────────────────────────────────────────────────────
FROM python:3.11-slim

# ── Métadonnées HuggingFace Spaces ───────────────────────────────────────────
# Ces labels sont lus par HF pour configurer le Space automatiquement
LABEL org.opencontainers.image.title="InterviewCoach"
LABEL org.opencontainers.image.description="Agentic interview coach — LangGraph + Mistral AI"

# ── Variables d'environnement système ────────────────────────────────────────
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# ── Dépendances système (PyMuPDF en a besoin) ─────────────────────────────────
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# ── Utilisateur non-root (obligatoire sur HuggingFace Spaces) ────────────────
RUN useradd -m -u 1000 appuser
WORKDIR /app

# ── Dépendances Python ────────────────────────────────────────────────────────
# Copier requirements en premier pour profiter du cache Docker
COPY --chown=appuser:appuser requirements.txt .
RUN pip install --upgrade pip \
    && pip install -r requirements.txt

# ── Code applicatif ───────────────────────────────────────────────────────────
COPY --chown=appuser:appuser . .

# ── Passer sur l'utilisateur non-root ────────────────────────────────────────
USER appuser

# ── Port HuggingFace Spaces (obligatoire : 7860) ─────────────────────────────
EXPOSE 7860

# ── Point d'entrée ───────────────────────────────────────────────────────────
# --server.address=0.0.0.0 obligatoire pour que HF puisse router le trafic
# --server.port=7860 obligatoire
# --server.fileWatcherType=none évite les erreurs inotify dans le container
# --browser.gatherUsageStats=false désactive la télémétrie Streamlit
CMD ["streamlit", "run", "app.py", \
     "--server.port=7860", \
     "--server.address=0.0.0.0", \
     "--server.fileWatcherType=none", \
     "--browser.gatherUsageStats=false"]
