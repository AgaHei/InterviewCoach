"""
ui/act2.py — Acte 2 : simulation d'entretien
"""
import streamlit as st
from graph.nodes.collect import inject_user_answer, end_session

QUESTION_TYPE_LABELS = {
    "technical":    ("🔧", "Technique"),
    "behavioral":   ("🌟", "Comportemental · STAR"),
    "situational":  ("💡", "Situationnel"),
}


def render_progress(turn_count: int, max_turns: int) -> None:
    """Barre de progression et compteur de questions."""
    col1, col2 = st.columns([4, 1])
    with col1:
        st.progress(min(turn_count / max_turns, 1.0))
    with col2:
        st.caption(f"{turn_count} / {max_turns}")


def render_chat_history(messages: list, feedback_history: list) -> None:
    """
    Affiche l'historique complet du chat avec les feedbacks intercalés.
    Les feedbacks sont injectés après chaque réponse du candidat
    si immediate_feedback est activé.
    """
    feedback_by_turn = {
        f.get("turn", i + 1): f
        for i, f in enumerate(feedback_history)
    }

    for msg in messages:
        is_ai = (hasattr(msg, "type") and msg.type == "ai") or \
                (isinstance(msg, dict) and msg.get("role") == "assistant")
        content = msg.content if hasattr(msg, "content") else msg.get("content", "")

        if is_ai:
            with st.chat_message("assistant", avatar="🤖"):
                # Badge type de question (extrait du dernier état connu)
                q_type = st.session_state.get("last_question_type", "technical")
                icon, label = QUESTION_TYPE_LABELS.get(q_type, ("❓", q_type))
                st.caption(f"{icon} {label}")
                st.markdown(content)
        else:
            with st.chat_message("user", avatar="🧑‍💼"):
                st.markdown(content)


def render_feedback_card(entry: dict) -> None:
    """Affiche un feedback structuré après une réponse."""
    scores = entry.get("scores", {})

    col1, col2, col3 = st.columns(3)
    metrics = [
        ("Pertinence", scores.get("pertinence", 0)),
        ("Structure", scores.get("structure", 0)),
        ("Complétude", scores.get("completude", 0)),
    ]
    for col, (label, val) in zip([col1, col2, col3], metrics):
        with col:
            color = "🟢" if val >= 4 else "🟡" if val >= 3 else "🔴"
            st.metric(label, f"{color} {val}/5")

    if entry.get("strengths"):
        with st.expander("✅ Points forts", expanded=True):
            st.markdown(entry["strengths"])

    if entry.get("improvements"):
        with st.expander("⚠️ À renforcer", expanded=True):
            st.markdown(entry["improvements"])

    if entry.get("reformulation"):
        with st.expander("✏️ Suggestion de reformulation"):
            st.info(entry["reformulation"])


def render_act2(graph, config: dict) -> bool:
    """
    Affiche l'interface de simulation d'entretien.
    Retourne True quand la session est terminée.
    """
    state = graph.get_state(config).values

    turn_count = state.get("turn_count", 0)
    max_turns = state.get("max_turns", 8)
    messages = state.get("messages", [])
    feedback_history = state.get("feedback_history", [])
    immediate_feedback = state.get("immediate_feedback", True)
    session_active = state.get("session_active", True)

    # Progression
    render_progress(turn_count, max_turns)

    # Toggle feedback (modifiable en cours de session)
    immediate_feedback = st.toggle(
        "Feedback immédiat",
        value=immediate_feedback,
        key="feedback_toggle",
    )

    st.divider()

    # Historique
    render_chat_history(messages, feedback_history if immediate_feedback else [])

    # Dernier feedback immédiat (si activé et réponse vient d'être soumise)
    if immediate_feedback and feedback_history:
        last_feedback = feedback_history[-1]
        if last_feedback.get("turn") == turn_count:
            with st.container():
                st.caption("─── Feedback sur ta dernière réponse ───")
                render_feedback_card(last_feedback)

    # Input ou fin de session
    if not session_active or turn_count >= max_turns:
        st.success("Session terminée. Génération du rapport…")
        return True

    col_input, col_end = st.columns([5, 1])

    with col_end:
        if st.button("🏁 Terminer", use_container_width=True):
            graph.update_state(config, end_session(), as_node="collect_answer")
            return True

    with col_input:
        user_input = st.chat_input("Votre réponse…")

    if user_input:
        st.session_state["last_question_type"] = state.get("question_type", "technical")
        partial = inject_user_answer(user_input)
        graph.update_state(config, partial, as_node="collect_answer")

        with st.spinner("L'agent réfléchit…"):
            for _ in graph.stream(None, config, stream_mode="values"):
                pass

        st.rerun()

    return False
