"""
ui/act1.py — Acte 1 : upload et analyse
"""
import streamlit as st
from graph.nodes.ingest import extract_text_from_uploaded_file


def render_act1() -> bool:
    """
    Affiche l'écran d'upload.
    Retourne True quand l'analyse peut démarrer.
    """
    st.markdown("### 📄 Offre d'emploi")

    input_mode = st.radio(
        "Mode de saisie",
        ["Upload PDF", "Coller le texte"],
        horizontal=True,
        label_visibility="collapsed",
    )

    job_text = ""
    if input_mode == "Upload PDF":
        job_file = st.file_uploader(
            "Déposez l'offre d'emploi",
            type=["pdf", "txt", "docx"],
            key="job_file",
        )
        if job_file:
            try:
                job_text = extract_text_from_uploaded_file(job_file)
                st.success(f"✓ {job_file.name} — {len(job_text)} caractères extraits")
            except Exception as e:
                st.error(f"Erreur de parsing : {e}")
    else:
        job_text = st.text_area(
            "Texte de l'offre",
            height=160,
            placeholder="Collez ici le texte de l'offre d'emploi…",
            key="job_text_input",
        )

    st.divider()
    st.markdown("### 🪪 Votre CV")

    cv_input_mode = st.radio(
        "Mode de saisie CV",
        ["Upload PDF", "Coller le texte"],
        horizontal=True,
        label_visibility="collapsed",
        key="cv_radio",
    )

    cv_text = ""
    if cv_input_mode == "Upload PDF":
        cv_file = st.file_uploader(
            "Déposez votre CV",
            type=["pdf", "txt", "docx"],
            key="cv_file",
        )
        if cv_file:
            try:
                cv_text = extract_text_from_uploaded_file(cv_file)
                st.success(f"✓ {cv_file.name} — {len(cv_text)} caractères extraits")
            except Exception as e:
                st.error(f"Erreur de parsing : {e}")
    else:
        cv_text = st.text_area(
            "Texte du CV",
            height=160,
            placeholder="Collez ici votre CV…",
            key="cv_text_input",
        )

    st.divider()

    col1, col2, col3 = st.columns([2, 1, 1])
    with col2:
        max_turns = st.select_slider(
            "Nombre de questions",
            options=[5, 8, 12],
            value=8,
        )
    with col3:
        question_mix_label = st.selectbox(
            "Mix des questions",
            options=["Équilibré", "Technique +", "Comportemental +"],
            index=0,
        )

    mix_mapping = {
        "Équilibré": "balanced",
        "Technique +": "technical_focus",
        "Comportemental +": "behavioral_focus",
    }
    question_mix = mix_mapping[question_mix_label]

    with col1:
        immediate_feedback = st.toggle(
            "Feedback immédiat après chaque réponse",
            value=True,
        )

    ready = bool(job_text.strip()) and bool(cv_text.strip())

    if st.button(
        "✨ Analyser et générer mon profil",
        type="primary",
        disabled=not ready,
        use_container_width=True,
    ):
        st.session_state["job_text"] = job_text
        st.session_state["cv_text"] = cv_text
        st.session_state["max_turns"] = max_turns
        st.session_state["question_mix"] = question_mix
        st.session_state["immediate_feedback"] = immediate_feedback
        return True

    if not ready:
        st.caption("⬆️ Renseignez l'offre et le CV pour continuer.")

    return False


def render_profile(job_profile: dict, candidate_profile: dict) -> None:
    """Affiche le profil généré sous forme de cards."""
    st.markdown("### 🎯 Profil d'entretien généré")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**Compétences clés**")
        skills = job_profile.get("required_skills", [])
        st.markdown(" ".join(f"`{s}`" for s in skills))

        st.markdown("**Contexte entreprise**")
        st.caption(job_profile.get("company_context", "—"))

    with col2:
        st.markdown("**Points forts**")
        for strength in candidate_profile.get("strengths", []):
            st.markdown(f"✅ {strength}")

        st.markdown("**Axes de vigilance**")
        for gap in candidate_profile.get("gaps", []):
            st.markdown(f"⚠️ {gap}")

    st.markdown("**Types de questions attendus**")
    types = job_profile.get("expected_question_types", [])
    st.markdown(" · ".join(f"_{t}_" for t in types))
