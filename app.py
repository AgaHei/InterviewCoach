"""
app.py — InterviewCoach
Point d'entrée Streamlit. Orchestre les 3 actes.

Lancer avec : streamlit run app.py
"""
import streamlit as st
from dotenv import load_dotenv
from uuid import uuid4

load_dotenv()

# ── Config page ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="InterviewCoach",
    page_icon="🎯",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ── CSS custom (palette violet, bulles de chat) ───────────────────────────────
st.markdown("""
<style>
[data-testid="stAppViewContainer"] { max-width: 760px; margin: auto; }
[data-testid="stChatMessage"] { border-radius: 12px; }
.stProgress > div > div { background-color: #534AB7; }
.stMetric label { font-size: 12px !important; }
</style>
""", unsafe_allow_html=True)

# ── Imports différés (après set_page_config) ──────────────────────────────────
from graph.graph import interview_graph
from graph.state import initial_state
from ui.act1 import render_act1, render_profile
from ui.act2 import render_act2
from ui.act3 import render_act3


def _new_graph_config() -> dict:
    return {"configurable": {"thread_id": f"session-{uuid4()}"}}

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("# 🎯 InterviewCoach")
st.caption("Préparez vos entretiens avec un coach IA — analyse, simulation, feedback.")

# ── State machine ─────────────────────────────────────────────────────────────
# Étapes : "upload" → "analyzing" → "interview" → "report"
if "step" not in st.session_state:
    st.session_state["step"] = "upload"

# Config LangGraph (thread unique par session Streamlit)
if "graph_config" not in st.session_state:
    st.session_state["graph_config"] = _new_graph_config()

config = st.session_state["graph_config"]

# ── Breadcrumb ────────────────────────────────────────────────────────────────
steps = {"upload": "1 · Analyse", "analyzing": "1 · Analyse",
         "interview": "2 · Entretien", "report": "3 · Rapport"}
current_step = st.session_state["step"]
cols = st.columns(3)
for i, (key, label) in enumerate(
    [("upload", "1 · Analyse"), ("interview", "2 · Entretien"), ("report", "3 · Rapport")]
):
    with cols[i]:
        is_active = current_step in (
            ["upload", "analyzing"] if key == "upload" else [key]
        )
        is_done = (
            (key == "upload" and current_step in ["interview", "report"]) or
            (key == "interview" and current_step == "report")
        )
        if is_done:
            st.markdown(f"~~{label}~~ ✓")
        elif is_active:
            st.markdown(f"**{label}**")
        else:
            st.markdown(f"_{label}_")

st.divider()

# ── Acte 1 : upload ───────────────────────────────────────────────────────────
if st.session_state["step"] == "upload":
    if render_act1():
        st.session_state["graph_config"] = _new_graph_config()
        st.session_state["step"] = "analyzing"
        st.rerun()

# ── Acte 1 : analyse en cours ─────────────────────────────────────────────────
elif st.session_state["step"] == "analyzing":
    with st.spinner("Analyse de votre profil en cours…"):
        state = initial_state(
            job_offer_raw=st.session_state.get("job_text", ""),
            cv_raw=st.session_state.get("cv_text", ""),
            max_turns=st.session_state.get("max_turns", 8),
            question_mix=st.session_state.get("question_mix", "balanced"),
            immediate_feedback=st.session_state.get("immediate_feedback", True),
        )
        # Lance le graphe jusqu'à la fin de l'Acte 1
        # (s'arrête avant route_question car on attend l'interaction)
        result = interview_graph.invoke(
            state,
            config=config,
            interrupt_before=["route_question"],
        )

    final_state = interview_graph.get_state(config).values
    job_profile = final_state.get("job_profile")
    candidate_profile = final_state.get("candidate_profile")

    if job_profile and candidate_profile:
        render_profile(job_profile, candidate_profile)
        st.divider()
        if st.button("🚀 Démarrer l'entretien", type="primary", use_container_width=True):
            # Lance la première question
            for _ in interview_graph.stream(None, config, stream_mode="values"):
                pass
            st.session_state["step"] = "interview"
            st.rerun()
    else:
        st.error("L'analyse a échoué. Vérifiez vos documents et réessayez.")
        if st.button("↩️ Retour"):
            st.session_state["step"] = "upload"
            st.rerun()

# ── Acte 2 : entretien ────────────────────────────────────────────────────────
elif st.session_state["step"] == "interview":
    session_done = render_act2(interview_graph, config)
    if session_done:
        # Lance les nœuds de feedback/rapport
        # Guard: if last turn already ran generate_feedback (graph at END), skip stream
        with st.spinner("Génération du rapport final…"):
            if interview_graph.get_state(config).next:
                for _ in interview_graph.stream(None, config, stream_mode="values"):
                    pass
        st.session_state["step"] = "report"
        st.rerun()

# ── Acte 3 : rapport ──────────────────────────────────────────────────────────
elif st.session_state["step"] == "report":
    final_state = interview_graph.get_state(config).values
    render_act3(
        final_report=final_state.get("final_report"),
        feedback_history=final_state.get("feedback_history", []),
    )
